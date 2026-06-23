/** Minimal Env typings (avoid committing wrangler-generated mega-types). */
interface Hyperdrive {
  readonly connectionString: string;
}

interface Env {
  HYPERDRIVE: Hyperdrive;
  CORS_ORIGINS: string;
}

interface ExecutionContext {
  waitUntil(p: Promise<unknown>): void;
  passThroughOnException(): void;
}

type ExportedHandler<E> = {
  fetch(request: Request, env: E, ctx: ExecutionContext): Response | Promise<Response>;
};
