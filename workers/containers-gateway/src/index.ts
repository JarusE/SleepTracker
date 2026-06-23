import { Container, getContainer } from "@cloudflare/containers";

interface SecretsBinding {
	DATABASE_URL: string;
	JWT_SECRET: string;
	GCP_PROJECT: string;
	BOT_TOKEN: string;
	GOOGLE_APPLICATION_CREDENTIALS_JSON?: string;
}

type EnvWithSecrets = Env & SecretsBinding;

const BACKEND_PORT_READY_TIMEOUT_MS = 90_000;
const BACKEND_START_RETRIES = 2;

function gcpJsonEnvVars(
	env: Pick<EnvWithSecrets, "GOOGLE_APPLICATION_CREDENTIALS_JSON">,
): Record<string, string> {
	const v = env.GOOGLE_APPLICATION_CREDENTIALS_JSON;
	return v ? { GOOGLE_APPLICATION_CREDENTIALS_JSON: v } : {};
}

const API_HOST = "api.example.com";
const APP_HOST = "example.com";
const WWW_HOST = "www.example.com";

export class BotContainer extends Container<EnvWithSecrets> {
	defaultPort = 8002;
	sleepAfter = "30m";

	override async fetch(request: Request): Promise<Response> {
		await this.startAndWaitForPorts({
			ports: 8002,
			startOptions: {
				envVars: {
					APP_ENV: this.env.APP_ENV,
					DEBUG: this.env.DEBUG,
					LOG_LEVEL: this.env.LOG_LEVEL,
					LOG_JSON: this.env.LOG_JSON,
					SERVICE_ROLE: "bot",
					BACKEND_URL: `https://${APP_HOST}/api`,
					BOT_HEALTH_PORT: "8002",
					DATABASE_URL: this.env.DATABASE_URL,
					JWT_SECRET: this.env.JWT_SECRET,
					GCP_PROJECT: this.env.GCP_PROJECT,
					BOT_TOKEN: this.env.BOT_TOKEN,
					...gcpJsonEnvVars(this.env),
				},
			},
		});
		return this.containerFetch(request, 8002);
	}
}

export class BackendContainer extends Container<EnvWithSecrets> {
	defaultPort = 8001;
	sleepAfter = "30m";

	private backendEnvVars(): Record<string, string> {
		return {
			APP_ENV: this.env.APP_ENV,
			DEBUG: this.env.DEBUG,
			LOG_LEVEL: this.env.LOG_LEVEL,
			LOG_JSON: this.env.LOG_JSON,
			CORS_ORIGINS: this.env.CORS_ORIGINS,
			BACKEND_URL: this.env.BACKEND_URL,
			GEMINI_MODEL: this.env.GEMINI_MODEL,
			DATABASE_URL: this.env.DATABASE_URL,
			JWT_SECRET: this.env.JWT_SECRET,
			GCP_PROJECT: this.env.GCP_PROJECT,
			BOT_TOKEN: this.env.BOT_TOKEN,
			...gcpJsonEnvVars(this.env),
		};
	}

	private async ensureBackendReady(): Promise<void> {
		let lastError: unknown;
		for (let attempt = 1; attempt <= BACKEND_START_RETRIES; attempt++) {
			try {
				await this.startAndWaitForPorts({
					ports: 8001,
					cancellationOptions: {
						portReadyTimeoutMS: BACKEND_PORT_READY_TIMEOUT_MS,
						waitInterval: 500,
					},
					startOptions: {
						envVars: this.backendEnvVars(),
					},
				});
				return;
			} catch (error) {
				lastError = error;
				console.warn("Backend container start attempt failed", {
					attempt,
					maxAttempts: BACKEND_START_RETRIES,
					error: String(error),
				});
			}
		}
		throw lastError;
	}

	override async fetch(request: Request): Promise<Response> {
		console.log("Backend env present", {
			hasDatabaseUrl: Boolean(this.env.DATABASE_URL),
			hasJwtSecret: Boolean(this.env.JWT_SECRET),
			hasGcpProject: Boolean(this.env.GCP_PROJECT),
			hasBotToken: Boolean(this.env.BOT_TOKEN),
		});
		await this.ensureBackendReady();
		return this.containerFetch(request, 8001);
	}
}

// Kept for migration compatibility with existing Durable Object class.
export class FrontendContainer extends Container<Env> {}

function isAppHost(host: string): boolean {
	return host === APP_HOST || host === WWW_HOST;
}

export default {
	async fetch(
		request: Request,
		env: Env,
		ctx: ExecutionContext,
	): Promise<Response> {
		const url = new URL(request.url);
		const host = url.hostname.toLowerCase();

		try {
			// Worker-level health endpoint for quick DNS/route verification.
			if (url.pathname === "/_gateway/health") {
				return Response.json({ ok: true, host, service: "containers-gateway" });
			}

			if (host === API_HOST) {
				const backend = getContainer(env.BACKEND_CONTAINER, "backend-primary");
				return backend.fetch(request);
			}

			if (isAppHost(host)) {
				if (url.pathname === "/api" || url.pathname.startsWith("/api/")) {
					const backendPath = url.pathname.replace(/^\/api/, "") || "/";
					const backendUrl = new URL(request.url);
					backendUrl.pathname = backendPath;
					const backendRequest = new Request(backendUrl.toString(), request);
					const backend = getContainer(env.BACKEND_CONTAINER, "backend-primary");
					return backend.fetch(backendRequest);
				}
				const assetResponse = await env.ASSETS.fetch(request);
				if (assetResponse.status !== 404) {
					return assetResponse;
				}
				const fallbackRequest = new Request(new URL("/index.html", request.url), request);
				return env.ASSETS.fetch(fallbackRequest);
			}

			return new Response("Host is not configured for this gateway", { status: 404 });
		} catch (error) {
			console.error("Gateway routing error", { host, path: url.pathname, error });
			return Response.json(
				{
					ok: false,
					error: "gateway_container_error",
					host,
					path: url.pathname,
					message: String(error),
				},
				{ status: 503 },
			);
		}
	},

	/** Keep backend warm and dispatch sleep reminders (container sleeps after inactivity). */
	async scheduled(_event: ScheduledEvent, env: Env, _ctx: ExecutionContext): Promise<void> {
		const backend = getContainer(env.BACKEND_CONTAINER, "backend-primary");
		try {
			await backend.fetch(new Request("http://127.0.0.1:8001/health"));
		} catch (e) {
			console.error("scheduled backend wake failed", e);
		}
		try {
			const headers: Record<string, string> = {};
			const cronToken = (env as EnvWithSecrets).JWT_SECRET;
			if (cronToken) {
				headers["X-Cron-Token"] = cronToken;
			}
			const response = await backend.fetch(
				new Request("http://127.0.0.1:8001/internal/cron/reminders", {
					method: "POST",
					headers,
				}),
			);
			const body = await response.text();
			if (!response.ok) {
				console.error("scheduled reminder dispatch failed", {
					status: response.status,
					body,
				});
			} else {
				console.log("scheduled reminder dispatch ok", {
					status: response.status,
					body,
				});
			}
		} catch (e) {
			console.error("scheduled reminder dispatch error", e);
		}
	},
};
