/**
 * Proxy para a API FastAPI. Permite que componentes de cliente chamem `/api/...` e que a URL real da API
 * (API_URL) seja definida em tempo de execução, sem rebuild.
 */
const API = () => (process.env.API_URL ?? "http://localhost:8000").replace(/\/$/, "");

async function repassar(req: Request, caminho: string[]): Promise<Response> {
  const origem = new URL(req.url);
  const destino = `${API()}/${caminho.map(encodeURIComponent).join("/")}${origem.search}`;
  const resp = await fetch(destino, {
    method: req.method,
    headers: {
      "content-type": req.headers.get("content-type") ?? "application/json",
      accept: "*/*",
      // IP do visitante (posto pelo Caddy), para os limites por IP da API.
      ...(req.headers.get("x-forwarded-for") ? { "x-forwarded-for": req.headers.get("x-forwarded-for")! } : {}),
      // Assinatura do webhook do WhatsApp: a API confere o HMAC sobre o corpo exato, por isso o corpo vai em bytes.
      ...(req.headers.get("x-hub-signature-256")
        ? { "x-hub-signature-256": req.headers.get("x-hub-signature-256")! }
        : {}),
    },
    body: req.method === "POST" ? await req.arrayBuffer() : undefined,
  });
  return new Response(resp.body, {
    status: resp.status,
    headers: { "content-type": resp.headers.get("content-type") ?? "application/json" },
  });
}

export async function GET(req: Request, ctx: { params: Promise<{ caminho: string[] }> }) {
  return repassar(req, (await ctx.params).caminho);
}

export async function POST(req: Request, ctx: { params: Promise<{ caminho: string[] }> }) {
  const { caminho } = await ctx.params;
  const rota = caminho.join("/");
  // dossie-com-analise: só POST (botão da ficha); um GET nesse caminho recebe 405 da API e nunca chama a IA.
  if (
    rota !== "assinaturas" &&
    rota !== "acessos" &&
    rota !== "assistente/perguntar" &&
    rota !== "whatsapp/webhook" &&
    !/^emendas\/\d+\/(assistente|dossie-com-analise)$/.test(rota)
  ) {
    return Response.json({ detail: "não permitido" }, { status: 405 });
  }
  return repassar(req, caminho);
}
