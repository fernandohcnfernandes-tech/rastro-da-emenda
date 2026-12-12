"use client";

import { AlertTriangle, CheckCircle2, FileText, Landmark } from "lucide-react";
import dynamic from "next/dynamic";
import { useEffect, useRef, useState } from "react";

import { CORES, brlCompacto, numero } from "@/lib/formato";
import type { Resumo, Status } from "@/lib/tipos";

import { BarraSemaforo, BotaoLink, Cartao, Indicador, TituloCartao } from "./ui";

// O import só é executado quando o componente é renderizado após o gatilho.
const MapaBrasil = dynamic(() => import("./MapaBrasil").then((m) => m.MapaBrasil), {
  ssr: false,
  loading: () => <p role="status" className="text-sm text-apoio">Carregando mapa…</p>,
});

const EVIDENCIA: Status[] = ["verde", "amarelo"];

/** Cartões, semáforo e mapa compartilham o mesmo filtro: clicar num cartão ou na legenda filtra o mapa. */
export function PainelVisaoGeral({ resumo: r, lateral }: { resumo: Resumo; lateral: React.ReactNode }) {
  const [filtro, setFiltro] = useState<Status[]>([]);
  const mapa = useRef<HTMLDivElement>(null);
  const [mapaAtivo, setMapaAtivo] = useState(false);
  const igual = (a: Status[]) => a.length === filtro.length && a.every((s) => filtro.includes(s));

  useEffect(() => {
    if (mapaAtivo || !mapa.current || !("IntersectionObserver" in window)) return;
    const observador = new IntersectionObserver((entradas) => {
      if (entradas.some((entrada) => entrada.isIntersecting)) {
        setMapaAtivo(true);
        observador.disconnect();
      }
    }, { rootMargin: "200px" });
    observador.observe(mapa.current);
    return () => observador.disconnect();
  }, [mapaAtivo]);

  function filtrar(novo: Status[]) {
    setFiltro(igual(novo) ? [] : novo);
    setMapaAtivo(true);
    mapa.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  return (
    <>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Indicador
          rotulo="Emendas Pix (planos de ação)"
          valor={numero(r.emendas)}
          detalhe={`${numero(r.parlamentares)} parlamentares · ${numero(r.entes)} entes`}
          icone={FileText}
          aoClicar={() => filtrar([])}
          ativo={filtro.length === 0}
          dica="Mostrar todas as emendas no mapa"
        />
        <Indicador
          rotulo="Valor repassado"
          valor={brlCompacto(r.valor_repassado)}
          detalhe={`de ${brlCompacto(r.valor_previsto)} previstos`}
          icone={Landmark}
          aoClicar={() => filtrar([])}
          dica="Mostrar todas as emendas no mapa"
        />
        <Indicador
          rotulo="Evidência ou execução declarada"
          valor={r.percentual_com_evidencia === null ? "—" : `${r.percentual_com_evidencia.toLocaleString("pt-BR")}%`}
          detalhe="entre as emendas com fonte verificável · clique para ver no mapa"
          icone={CheckCircle2}
          tom={CORES.verde}
          aoClicar={() => filtrar(EVIDENCIA)}
          ativo={igual(EVIDENCIA)}
          dica="Destacar no mapa os municípios com evidência ou execução declarada (verde e amarelo)"
        />
        <Indicador
          rotulo="Indícios para apuração"
          valor={numero(r.status.vermelho ?? 0)}
          detalhe="pagas há mais de 180 dias, sem documento localizado e com sinal contrário à execução"
          icone={AlertTriangle}
          tom={CORES.vermelho}
          aoClicar={() => filtrar(["vermelho"])}
          ativo={igual(["vermelho"])}
          dica="Destacar no mapa os municípios com indício"
        />
      </div>

      <Cartao>
        <TituloCartao extra={filtro.length > 0 && <button onClick={() => setFiltro([])} className="text-xs text-destaque hover:underline">limpar filtro</button>}>
          Semáforo de execução
        </TituloCartao>
        <BarraSemaforo contagem={r.status} selecionados={filtro} aoSelecionar={(s) => filtrar([s])} />
        <p className="mt-2 text-xs text-discreto">Clique numa cor para destacá-la no mapa.</p>
      </Cartao>

      <div ref={mapa} className="grid scroll-mt-24 gap-6 xl:grid-cols-[minmax(0,1fr)_360px]">
        <Cartao>
          <TituloCartao extra={<BotaoLink href="/mapa">Abrir mapa</BotaoLink>}>Mapa por município</TituloCartao>
          <div className="min-h-[520px]">
            {mapaAtivo ? (
              <MapaBrasil filtro={filtro} aoFiltrar={setFiltro} />
            ) : (
              <div className="flex min-h-[520px] flex-col items-center justify-center gap-4 rounded-lg bg-superficie-3/40 p-6 text-center">
                <p className="max-w-md text-sm text-apoio">
                  O mapa será carregado ao se aproximar desta seção. Você também pode carregá-lo agora ou consultar as listas de municípios e estados.
                </p>
                <button type="button" onClick={() => setMapaAtivo(true)} className="rounded-lg border border-borda px-4 py-2 text-sm text-destaque hover:bg-superficie-3">
                  Carregar mapa
                </button>
              </div>
            )}
          </div>
          <div className="mt-4 flex flex-wrap gap-2">
            <BotaoLink href="/municipios">Consultar municípios</BotaoLink>
            <BotaoLink href="/estados">Consultar estados e DF</BotaoLink>
          </div>
        </Cartao>
        <div className="space-y-6">{lateral}</div>
      </div>
    </>
  );
}
