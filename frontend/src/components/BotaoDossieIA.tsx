"use client";

import { LoaderCircle, Sparkles } from "lucide-react";
import { useRef, useState } from "react";

const CLASSE =
  "inline-flex min-h-10 items-center gap-2 rounded-lg border border-borda bg-superficie-2 px-4 text-sm font-medium";

function mensagemDeErro(status: number): string {
  if (status === 429) return "Muitos pedidos em pouco tempo. Tente de novo em alguns minutos.";
  if (status === 503) return "O dossiê com análise da IA está indisponível no momento. Baixe o dossiê sem análise.";
  if (status === 404) return "Emenda não encontrada.";
  return "A IA não conseguiu gerar a análise agora. Tente de novo mais tarde ou baixe o dossiê sem análise.";
}

/**
 * Dossiê com análise da IA. A análise custa uma chamada paga, então o pedido é um POST disparado só pelo clique:
 * não existe link (href) que um robô possa seguir. O PDF volta como blob e é baixado pelo navegador.
 */
export function BotaoDossieIA({ idPlano, disponivel }: { idPlano: number; disponivel: boolean }) {
  const [gerando, setGerando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [pronto, setPronto] = useState(false);
  const emCurso = useRef(false); // trava contra clique duplo, antes mesmo de o estado atualizar

  if (!disponivel) {
    return (
      <span aria-disabled="true" title="Indisponível no momento" className={`${CLASSE} cursor-not-allowed text-discreto opacity-60`}>
        <Sparkles className="h-4 w-4" aria-hidden="true" /> Dossiê com análise da IA (indisponível)
      </span>
    );
  }

  async function gerar() {
    if (emCurso.current) return;
    emCurso.current = true;
    setGerando(true);
    setErro(null);
    setPronto(false);
    try {
      const resp = await fetch(`/api/emendas/${idPlano}/dossie-com-analise`, { method: "POST" });
      const tipo = resp.headers.get("content-type") ?? "";
      if (!resp.ok || !tipo.includes("application/pdf")) {
        setErro(mensagemDeErro(resp.ok ? 502 : resp.status));
        return;
      }
      const url = URL.createObjectURL(await resp.blob());
      const link = document.createElement("a");
      link.href = url;
      link.download = `dossie-emenda-${idPlano}-com-analise.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 60_000);
      setPronto(true);
    } catch {
      setErro("Falha de conexão. Tente de novo.");
    } finally {
      emCurso.current = false;
      setGerando(false);
    }
  }

  return (
    <div className="flex flex-col items-start gap-1.5">
      <button
        type="button"
        onClick={gerar}
        disabled={gerando}
        aria-busy={gerando}
        aria-describedby={`dossie-ia-estado-${idPlano}`}
        className={`${CLASSE} text-cinza-claro transition hover:border-primaria hover:text-forte disabled:cursor-wait disabled:opacity-70`}
      >
        {gerando ? (
          <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
        ) : (
          <Sparkles className="h-4 w-4" aria-hidden="true" />
        )}
        {gerando ? "Gerando análise…" : "Dossiê com análise da IA"}
      </button>
      <p id={`dossie-ia-estado-${idPlano}`} role="status" aria-live="polite" className="max-w-64 text-xs text-apoio">
        {gerando && "A IA está redigindo a análise; pode levar até um minuto."}
        {!gerando && erro && <span className="text-vermelho-claro">{erro}</span>}
        {!gerando && pronto && "PDF com análise baixado. O texto da IA aponta indícios; confira os documentos oficiais."}
      </p>
    </div>
  );
}
