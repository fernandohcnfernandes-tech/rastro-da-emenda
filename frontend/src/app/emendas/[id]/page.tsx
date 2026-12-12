import { Download, ExternalLink } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { Abas } from "@/components/Abas";
import { Assistente } from "@/components/Assistente";
import { BotaoDossieIA } from "@/components/BotaoDossieIA";
import { LinhaDoTempo } from "@/components/LinhaDoTempo";
import { Aviso, BotaoLink, Cartao, ErroApi, Rotulo, Selo, TituloCartao, Vazio } from "@/components/ui";
import { ErroApi as ErroDaApi, api } from "@/lib/api";
import { CORES, NOME_FONTE, ROTULOS, brl, data, numero } from "@/lib/formato";
import { IMAGEM_SOCIAL, SITE } from "@/lib/site";
import type { Ficha } from "@/lib/tipos";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  if (!/^\d+$/.test(id)) return { title: "Ficha da emenda" };
  try {
    const f = await api<Ficha>(`/emendas/${id}`);
    const numeroEmenda = f.emenda_numero ?? id;
    const local = f.municipio && f.uf ? `${f.municipio}/${f.uf}` : f.beneficiario ?? "beneficiário não informado";
    const valor = brl(f.repassado ?? f.valor_previsto).replace(/\u00a0/g, " ");
    const titulo = `Emenda ${numeroEmenda} – ${local} – ${valor} | Rastro da Emenda`;
    const descricao = `Consulte pagamentos, documentos, fontes e a avaliação desta emenda Pix para ${local}. Situação: ${ROTULOS[f.status]}.`;
    return {
      title: { absolute: titulo },
      description: descricao,
      alternates: { canonical: `/emendas/${id}` },
      openGraph: {
        type: "article",
        locale: "pt_BR",
        siteName: "Rastro da Emenda",
        title: titulo,
        description: descricao,
        url: `${SITE}/emendas/${id}`,
        images: [IMAGEM_SOCIAL],
      },
      twitter: { card: "summary_large_image", title: titulo, description: descricao, images: [IMAGEM_SOCIAL.url] },
    };
  } catch {
    return { title: "Ficha da emenda" };
  }
}

function Campo({ rotulo, children }: { rotulo: string; children: React.ReactNode }) {
  return (
    <div>
      <dt className="text-xs text-discreto">{rotulo}</dt>
      <dd className="mt-0.5 text-sm text-texto">{children}</dd>
    </div>
  );
}

function BarraConfianca({ valor, conta }: { valor: number; conta: boolean }) {
  return (
    <div className="flex items-center gap-2" title={`Confiança ${Math.round(valor * 100)}%`}>
      <div className="relative h-1.5 w-24 overflow-hidden rounded-full bg-superficie-3">
        <div className="h-full" style={{ width: `${valor * 100}%`, background: conta ? CORES.verde : valor >= 0.45 ? CORES.amarelo : CORES.cinza }} />
        <span className="absolute inset-y-0 left-[60%] w-px bg-forte/40" aria-hidden />
      </div>
      <span className="text-xs tabular-nums text-apoio">{Math.round(valor * 100)}%</span>
    </div>
  );
}

async function Conteudo({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();
  let f: Ficha;
  try {
    f = await api<Ficha>(`/emendas/${id}`);
  } catch (e) {
    if (e instanceof ErroDaApi && e.status === 404) notFound();
    return <ErroApi />;
  }
  // Consulta barata (não chama a IA): diz se o dossiê com análise está ligado (DOSSIE_COM_ANALISE + chave).
  const dossieComAnalise = await api<{ dossie_com_analise?: boolean }>("/assistente")
    .then((s) => s.dossie_com_analise === true)
    .catch(() => false);
  const validas = f.evidencias.filter((e) => e.conta_como_evidencia).length;
  const contabil = f.detalhes?.contabil ?? null;

  const resumo = (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
      <Cartao>
        <TituloCartao>Objeto declarado</TituloCartao>
        <p className="max-h-80 overflow-y-auto whitespace-pre-line text-sm leading-relaxed text-cinza-claro">{f.objeto_completo ?? "—"}</p>
        {f.executores.some((e) => e.nome_executor !== f.beneficiario) && (
          <p className="mt-4 text-xs text-discreto">Executor(es): {f.executores.map((e) => e.nome_executor).join("; ")}</p>
        )}
      </Cartao>
      <Cartao>
        <dl className="grid grid-cols-2 gap-4">
          <Campo rotulo="Parlamentar">
            {f.parlamentar ? (
              <Link className="text-destaque hover:underline" href={`/parlamentares/${encodeURIComponent(f.parlamentar)}`}>
                {f.parlamentar}
              </Link>
            ) : (
              "—"
            )}
          </Campo>
          <Campo rotulo="Município">
            {f.codigo_ibge && f.municipio ? (
              <Link className="text-destaque hover:underline" href={`/municipios/${f.codigo_ibge}`}>
                {f.municipio} · {f.uf}
              </Link>
            ) : (
              `${f.uf ?? ""} (${f.esfera ?? "—"})`
            )}
          </Campo>
          <Campo rotulo="População (IBGE)">{numero(f.populacao)}</Campo>
          <Campo rotulo="Situação do plano">{f.situacao ?? "—"}</Campo>
          <Campo rotulo="Valor previsto">{brl(f.valor_previsto)}</Campo>
          <Campo rotulo="Repassado">{brl(f.repassado)}</Campo>
          <Campo rotulo="Custeio">{brl(f.valor_custeio)}</Campo>
          <Campo rotulo="Investimento">{brl(f.valor_investimento)}</Campo>
        </dl>
      </Cartao>
    </div>
  );

  const evidencias =
    f.evidencias.length === 0 ? (
      <Vazio>Sem evidência encontrada nas fontes consultadas.</Vazio>
    ) : (
      <div className="space-y-3">
        <p className="text-xs text-discreto">
          Candidatos do mesmo CNPJ (beneficiário ou executor), a partir do 1º pagamento − 30 dias, com valor entre 10% e 200% do repasse e
          texto parecido. Só contam como evidência os compatíveis com confiança ≥ 60% (linha branca na barra).
        </p>
        {f.evidencias.map((e) => (
          <article key={e.id} className={`cartao p-4 ${e.conta_como_evidencia ? "border-verde/50" : ""}`}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="rounded-md bg-superficie-3 px-2 py-1 font-medium text-cinza-claro">{NOME_FONTE[e.fonte] ?? e.fonte}</span>
                <span className={e.conta_como_evidencia ? "font-medium text-verde-claro" : "text-apoio"}>
                  {e.conta_como_evidencia ? "conta como evidência" : e.compativel && e.confianca >= 0.45 ? "em revisão" : "não conta como evidência"}
                </span>
                {e.metodo === "heuristica" && <span className="text-discreto">· classificação heurística</span>}
                <span className="text-discreto">· {data(e.data_assinatura ?? e.data_publicacao)}</span>
                {e.modalidade && <span className="text-discreto">· {e.modalidade}</span>}
              </div>
              <BarraConfianca valor={e.confianca} conta={e.conta_como_evidencia} />
            </div>
            <p className="mt-3 text-sm leading-relaxed text-texto">{e.objeto ?? e.trecho}</p>
            <p className="mt-2 text-sm text-apoio">
              {brl(e.valor)}
              {e.fornecedor_nome && (
                <>
                  {" "}
                  · {e.fornecedor_nome} ({e.fornecedor_documento ?? "—"})
                </>
              )}
            </p>
            {e.justificativa_ia && <p className="mt-2 text-xs text-discreto">Análise: {e.justificativa_ia}</p>}
            {e.url && (
              <a href={e.url} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-sm text-destaque hover:underline">
                Abrir na fonte oficial <ExternalLink className="h-3.5 w-3.5" />
              </a>
            )}
          </article>
        ))}
      </div>
    );

  const pagamentos = (
    <div className="grid gap-6 lg:grid-cols-2">
      <Cartao>
        <TituloCartao>Pagamentos (ordens bancárias)</TituloCartao>
        <ul className="divide-y divide-borda/50 text-sm">
          {f.pagamentos.map((p, i) => (
            <li key={i} className="flex justify-between py-2">
              <span className="text-apoio">
                {data(p.data_pagamento)} · {p.numero_ordem_bancaria}
              </span>
              <span className="tabular-nums">{brl(p.valor)}</span>
            </li>
          ))}
          {f.pagamentos.length === 0 && <li className="py-2 text-apoio">Nenhum pagamento registrado.</li>}
        </ul>
      </Cartao>
      <Cartao>
        <TituloCartao>Relatórios de gestão</TituloCartao>
        <p className="mb-2 text-xs text-discreto">
          Declaração do próprio ente no Transferegov, não documento independente. O relatório final com 70% ou mais executado leva no
          máximo a amarelo (“execução declarada”).{" "}
          <a
            href={`https://especiais.transferegov.sistema.gov.br/transferencia-especial/plano-acao/detalhe/${f.id_plano_acao}/relatorio-gestao`}
            target="_blank"
            rel="noreferrer"
            className="text-destaque hover:underline"
          >
            Ver no Transferegov
          </a>
        </p>
        <ul className="divide-y divide-borda/50 text-sm">
          {f.relatorios_gestao.map((r, i) => (
            <li key={i} className="flex justify-between py-2">
              <span className="text-apoio">
                {r.tipo ?? "Relatório"} · {r.situacao ?? "—"}
              </span>
              {r.valor_executado !== null && <span className="tabular-nums">{brl(r.valor_executado)}</span>}
            </li>
          ))}
          {f.relatorios_gestao.length === 0 && <li className="py-2 text-apoio">Nenhum relatório de gestão registrado.</li>}
        </ul>
      </Cartao>
      <Cartao>
        <TituloCartao>Contabilidade do ente (SICONFI)</TituloCartao>
        <p className="mb-2 text-xs text-discreto">
          Quanto o ente empenhou e pagou com recursos de emendas Pix (fonte 706), segundo a contabilidade que envia ao Tesouro. Soma todas as
          emendas Pix do ente, não só esta, e é declarada pelo próprio ente.
        </p>
        {contabil ? (
          <ul className="divide-y divide-borda/50 text-sm">
            <li className="flex justify-between py-2">
              <span className="text-apoio">Recebido em emendas Pix até {data(contabil.data_referencia)}</span>
              <span className="tabular-nums">{brl(contabil.recebido)}</span>
            </li>
            <li className="flex justify-between py-2">
              <span className="text-apoio">Empenhado (fonte 706)</span>
              <span className="tabular-nums">{brl(contabil.empenhado)}</span>
            </li>
            {!!contabil.preempenhado && (
              <li className="flex justify-between py-2">
                <span className="text-apoio">Pré-empenhado em {data(contabil.data_referencia)} (licitação ou contrato em curso)</span>
                <span className="tabular-nums">{brl(contabil.preempenhado)}</span>
              </li>
            )}
            {!!contabil.bloqueado && (
              <li className="flex justify-between py-2">
                <span className="text-apoio">Crédito bloqueado em {data(contabil.data_referencia)} (não é execução)</span>
                <span className="tabular-nums">{brl(contabil.bloqueado)}</span>
              </li>
            )}
            <li className="flex justify-between py-2">
              <span className="text-apoio">Pago (fonte 706)</span>
              <span className="tabular-nums">{brl(contabil.pago)}</span>
            </li>
            <li className="flex justify-between py-2">
              <span className="text-apoio">Empenhado ÷ recebido há mais de 180 dias</span>
              <span className="tabular-nums">
                {contabil.usa_fonte && contabil.fracao_empenhada !== null ? `${Math.round(contabil.fracao_empenhada * 100)}%` : "—"}
              </span>
            </li>
            {!contabil.usa_fonte && (
              <li className="py-2 text-xs text-discreto">
                O ente não registra ou não orça as emendas Pix na fonte 706 (receita abaixo de metade do recebido ou dotação abaixo de metade da receita); o dado não é usado no semáforo.
              </li>
            )}
          </ul>
        ) : (
          <p className="text-sm text-apoio">Matriz contábil indisponível para este ente (não entregue ao Tesouro em algum ano desde 2024).</p>
        )}
      </Cartao>
    </div>
  );

  const fontes = (
    <Cartao>
      <TituloCartao>Fontes oficiais</TituloCartao>
      <ul className="space-y-2 text-sm">
        {Object.entries(f.fontes)
          .filter(([, url]) => url)
          .map(([nome, url]) => (
            <li key={nome}>
              <a href={url!} target="_blank" rel="noreferrer" className="text-destaque hover:underline">
                {nome}
              </a>
              <span className="block break-all text-xs text-discreto">{url}</span>
            </li>
          ))}
      </ul>
    </Cartao>
  );

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 space-y-3">
          <Rotulo>
            Emenda Pix {f.emenda_numero} · plano {f.codigo_plano_acao}
          </Rotulo>
          <h1 className="text-[28px] font-semibold leading-tight tracking-tight">{f.beneficiario}</h1>
          <Selo status={f.status} grande />
        </div>
        <div className="flex flex-wrap items-start gap-2">
          <BotaoLink href={`/api/emendas/${f.id_plano_acao}/dossie.pdf`} primario externo>
            <Download className="h-4 w-4" /> Baixar dossiê (PDF)
          </BotaoLink>
          {/* Botão (POST), não link: em 25/11/2026 robôs seguiam o link GET e geravam uma análise da IA por emenda. */}
          <BotaoDossieIA idPlano={f.id_plano_acao} disponivel={dossieComAnalise} />
        </div>
      </header>
      <p className="max-w-4xl text-[15px] leading-relaxed text-cinza-claro">{f.justificativa ?? "Ainda não avaliada."}</p>
      {f.alertas_detalhados.length > 0 && (
        <Aviso>
          <p className="font-semibold">Alertas — indícios para apuração</p>
          <ul className="mt-1 space-y-0.5">
            {f.alertas_detalhados.map((a) => (
              <li key={a.codigo}>
                <strong>{a.codigo}</strong> — {a.descricao}
              </li>
            ))}
          </ul>
        </Aviso>
      )}
      <Abas
        abas={[
          { id: "resumo", rotulo: "Resumo", conteudo: resumo },
          {
            id: "linha",
            rotulo: "Linha do tempo",
            conteudo: (
              <Cartao>
                <LinhaDoTempo eventos={f.linha_do_tempo} />
              </Cartao>
            ),
          },
          { id: "evidencias", rotulo: validas ? `Evidências (${validas} válida${validas > 1 ? "s" : ""})` : "Evidências", contador: f.evidencias.length, conteudo: evidencias },
          { id: "pagamentos", rotulo: "Pagamentos", contador: f.pagamentos.length, conteudo: pagamentos },
          { id: "fontes", rotulo: "Fontes", conteudo: fontes },
          { id: "assistente", rotulo: "Assistente IA", conteudo: <Assistente idPlano={f.id_plano_acao} /> },
        ]}
      />
    </div>
  );
}

export default function PaginaEmenda({ params }: { params: Promise<{ id: string }> }) {
  return (
    <Suspense fallback={<p className="text-sm text-apoio">Carregando ficha da emenda…</p>}>
      <Conteudo params={params} />
    </Suspense>
  );
}
