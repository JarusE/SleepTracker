import { Client } from "pg";

function corsHeaders(request: Request, env: Env): Headers {
  const h = new Headers();
  const origin = request.headers.get("Origin");
  const allowed = (env.CORS_ORIGINS || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  if (origin && allowed.includes(origin)) {
    h.set("Access-Control-Allow-Origin", origin);
  } else if (allowed.length === 1) {
    h.set("Access-Control-Allow-Origin", allowed[0]);
  }
  h.set("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS");
  h.set("Access-Control-Allow-Headers", request.headers.get("Access-Control-Request-Headers") || "*");
  h.set("Access-Control-Max-Age", "86400");
  h.set("Vary", "Origin");
  return h;
}

export default {
  async fetch(request: Request, env: Env, _ctx: ExecutionContext): Promise<Response> {
    const path = new URL(request.url).pathname;
    const baseHeaders = corsHeaders(request, env);

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: baseHeaders });
    }

    if (path === "/health" && request.method === "GET") {
      const client = new Client({ connectionString: env.HYPERDRIVE.connectionString });
      try {
        await client.connect();
        const result = await client.query("SELECT 1 AS ok");
        const body = {
          ok: true,
          service: "sleep-tracker-edge",
          database: "connected",
          check: result.rows[0],
        };
        const headers = new Headers(baseHeaders);
        headers.set("Content-Type", "application/json");
        return new Response(JSON.stringify(body), { status: 200, headers });
      } catch (e) {
        const msg = e instanceof Error ? e.message : String(e);
        const headers = new Headers(baseHeaders);
        headers.set("Content-Type", "application/json");
        return new Response(
          JSON.stringify({ ok: false, service: "sleep-tracker-edge", database: "error", detail: msg }),
          { status: 503, headers }
        );
      } finally {
        try {
          await client.end();
        } catch {
          /* ignore */
        }
      }
    }

    if (path === "/" && request.method === "GET") {
      const headers = new Headers(baseHeaders);
      headers.set("Content-Type", "application/json");
      return new Response(
        JSON.stringify({
          name: "Sleep Tracker edge (Hyperdrive)",
          health: "/health",
          note: "Full REST API is the FastAPI app; run on a Python host or port to Python Workers / split services.",
        }),
        { headers }
      );
    }

    return new Response("Not Found", { status: 404, headers: baseHeaders });
  },
} satisfies ExportedHandler<Env>;
