import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { ContadorAcessos } from "@/components/ContadorAcessos";
import { GraficoUF } from "@/components/GraficoUF";
import { PainelVisaoGeral } from "@/components/PainelVisaoGeral";
import { BotaoLink, Cartao, ErroApi, Rotulo, TituloCartao } from "@/components/ui";
import { api } from "@/lib/api";
import { brlCompacto } from "@/lib/formato";
import { DESCRICAO, SITE, TITULO } from "@/lib/site";
import type { Resumo } from "@/lib/tipos";

export const metadata: Metadata = {
  alternates: { canonical: "/" },
  openGraph: { type: "website", locale: "pt_BR", siteName: "Rastro da Emenda", title: TITULO, description: DESCRICAO, url: SITE },
};

const dadosEstruturados = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "WebSite",
      "@id": `${SITE}/#website`,
      name: "Rastro da Emenda",
      url: SITE,
      description: DESCRICAO,
      inLanguage: "pt-BR",
      isAccessibleForFree: true,
      publisher: { "@id": `${SITE}/#organizacao` },
    },
    {
      "@type": "Organization",
      "@id": `${SITE}/#organizacao`,
      name: "Equipe QKV",
      description: "Equipe responsável pelo Rastro da Emenda, serviço público e gratuito de consulta a dados. Não é órgão público.",
      url: SITE,
    },
    {
      "@type": "Dataset",
      "@id": `${SITE}/#dados`,
      name: "Transferências especiais e evidências documentais desde 2024",
      description: "Dados de emendas Pix destinadas a municípios, estados e Distrito Federal desde 2024, cruzados com fontes públicas para localizar evidências documentais e indícios para apuração. Não comprova entrega física.",
      url: `${SITE}/emendas`,
      creator: { "@id": `${SITE}/#organizacao` },
      isAccessibleForFree: true,
      inLanguage: "pt-BR",
      spatialCoverage: "Brasil",
      temporalCoverage: "2024/..",
      measurementTechnique: "Cruzamento por CNPJ, objeto, valor e data; classificação documental e semáforo descritos em Como funciona.",
      isBasedOn: [
        "https://api.transferegov.gestao.gov.br/transferenciasespeciais/",
        "https://portaldatransparencia.gov.br/emendas",
        "https://pncp.gov.br",
        "https://queridodiario.ok.org.br",
        "https://apidatalake.tesouro.gov.br/docs/siconfi/",
      ],
      subjectOf: { "@type": "WebPage", url: `${SITE}/como-funciona` },
    },
  ],
};

async function Painel() {
  let r: Resumo;
  try {
    r = await api<Resumo>("/resumo");
  } catch {
    return <ErroApi />;
  }
  return (
    <div className="space-y-6">
      <PainelVisaoGeral
        resumo={r}
        lateral={
          <>
          <Cartao>
            <TituloCartao extra={<Link href="/emendas?status=vermelho" className="text-xs text-destaque hover:underline">ver todas</Link>}>
              Mais valor com indício
            </TituloCartao>
            <ol className="space-y-1">
              {r.ranking_indicios.map((m, i) => (
                <li key={m.codigo_ibge}>
                  <Link href={`/municipios/${m.codigo_ibge}`} className="flex items-center gap-3 rounded-lg px-2 py-2 transition hover:bg-superficie-3/70">
                    <span className="w-5 text-right text-xs tabular-nums text-discreto">{i + 1}</span>
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm text-texto">{m.municipio}</span>
                      <span className="text-xs text-discreto">
                        {m.uf} · {m.vermelhas} emenda(s)
                      </span>
                    </span>
                    <span className="text-sm tabular-nums text-vermelho-claro">{brlCompacto(m.repassado_vermelho)}</span>
                  </Link>
                </li>
              ))}
            </ol>
          </Cartao>
          <Cartao>
            <Rotulo>Aviso</Rotulo>
            <p className="mt-2 text-sm leading-relaxed text-apoio">
              Vermelho exige ausência de documento e um sinal contrário à execução após o prazo de referência: é indício para apuração,
              nunca acusação. Azul é sem evidência localizada e sem sinal contrário, com ou sem fonte disponível.
            </p>
            <Link href="/como-funciona" className="mt-3 inline-block text-sm text-destaque hover:underline">
              Entenda as regras →
            </Link>
          </Cartao>
          </>
        }
      />

      <GraficoUF porUf={r.por_uf} />
    </div>
  );
}

export default function VisaoGeral() {
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(dadosEstruturados).replace(/</g, "\\u003c") }} />
      <section className="mb-8 overflow-hidden rounded-2xl border border-borda/70 heroi px-6 py-9 sm:px-10">
        <Rotulo>Emendas Pix · 2024 até hoje</Rotulo>
        <h2 className="mt-3 max-w-3xl text-3xl font-semibold leading-tight tracking-tight sm:text-[40px]">
          Segue cada real da emenda parlamentar até o contrato no município — e avisa quando o rastro some.
        </h2>
        <p className="mt-4 max-w-2xl text-[15px] leading-relaxed text-apoio">
          Cruzamos Transferegov, Portal da Transparência, PNCP, Tribunais de Contas e diários oficiais para mostrar, emenda por emenda, se há evidência
          de que o dinheiro virou licitação e contrato.
        </p>
        <div className="mt-6 flex flex-wrap gap-2">
          <BotaoLink href="/emendas" primario>
            Explorar emendas
          </BotaoLink>
          <BotaoLink href="/mapa">Ver o mapa</BotaoLink>
          <span className="ml-auto self-center">
            <ContadorAcessos />
          </span>
        </div>
      </section>
      <section className="mb-8 space-y-4" aria-labelledby="acesso-publico">
        <h2 id="acesso-publico" className="text-xl font-semibold">Acesso público e gratuito, da equipe QKV</h2>
        <p className="max-w-4xl text-sm leading-relaxed text-apoio">
          Um serviço de consulta para jornalistas, Tribunais de Contas (TCs), Ministérios Públicos (MPs), controladorias,
          câmaras municipais e vereadores, ONGs e cidadãos. Sem monetização, planos ou preços. A equipe QKV não é órgão público.
        </p>
        <p className="max-w-4xl text-sm leading-relaxed text-apoio">
          Acompanhe transferências especiais (“emendas Pix”) desde 2024 para municípios, estados e Distrito Federal.
          O objetivo é identificar onde há evidência documental de execução e onde o rastro público é insuficiente.
          Contratos e declarações não comprovam a entrega física de uma obra, bem ou serviço.
        </p>
        <ol className="grid gap-4 md:grid-cols-3">
          <li className="cartao p-5"><h3 className="font-semibold">1. Localizar</h3><p className="mt-2 text-sm text-apoio">Busque a emenda, o município, o estado ou o parlamentar nas listas e no mapa.</p></li>
          <li className="cartao p-5"><h3 className="font-semibold">2. Conferir evidências e fontes</h3><p className="mt-2 text-sm text-apoio">Abra a ficha, leia a justificativa da cor e confira os documentos nas fontes oficiais.</p></li>
          <li className="cartao p-5"><h3 className="font-semibold">3. Compartilhar e apurar</h3><p className="mt-2 text-sm text-apoio">Compartilhe o link da ficha e use as evidências para orientar perguntas e apuração. Indícios nunca são acusações.</p></li>
        </ol>
      </section>
      <section className="mb-8 space-y-5" aria-labelledby="perguntas-frequentes">
        <h2 id="perguntas-frequentes" className="text-xl font-semibold">Perguntas frequentes</h2>
        <div className="space-y-2"><h3 className="font-semibold">Qual é o escopo e o período?</h3><p className="text-sm leading-relaxed text-apoio">Transferências especiais, conhecidas como emendas Pix, desde 2024, destinadas a municípios, estados e ao Distrito Federal. O portal não cobre todas as modalidades de emendas parlamentares.</p></div>
        <div className="space-y-2"><h3 className="font-semibold">Como consultar uma emenda?</h3><p className="text-sm leading-relaxed text-apoio">Acesse <Link href="/emendas" className="text-destaque hover:underline">Explorar emendas</Link> e use os filtros. Também é possível navegar por município, estado ou parlamentar. Na ficha estão pagamentos, evidências, justificativas e links para as fontes.</p></div>
        <div className="space-y-2"><h3 className="font-semibold">O que significam as seis cores?</h3><p className="text-sm leading-relaxed text-apoio">Verde: contrato compatível localizado. Amarelo: evidência parcial ou execução declarada pelo ente. Laranja: documento em revisão. Vermelho: indício para apuração com sinal contrário à execução. Azul: sem evidência localizada e sem sinal contrário. Cinza: dados insuficientes, prazo de referência ou verificação/execução em andamento. As condições e os limiares estão em <Link href="/como-funciona" className="text-destaque hover:underline">Como funciona</Link>.</p></div>
        <div className="space-y-2"><h3 className="font-semibold">Qual é a diferença entre vermelho e azul?</h3><p className="text-sm leading-relaxed text-apoio">Vermelho exige pagamento há mais de 180 dias, ausência de documento nas fontes consultadas e sinal contrário à execução: contabilidade aplicável do SICONFI com menos de 30% dos recursos empenhados ou pré-empenhados, ou relatório de gestão final com menos de 70% executado, conforme as regras do semáforo. Azul significa que não foi localizada evidência e não há sinal contrário; pode haver fontes consultáveis ou nenhuma fonte cobrindo o ente. A ausência de documento, sozinha, não é indício de problema.</p></div>
        <div className="space-y-2"><h3 className="font-semibold">Quais são as fontes, a atualização e as limitações?</h3><p className="text-sm leading-relaxed text-apoio">Usamos Transferegov, Portal da Transparência, PNCP, diários oficiais via Querido Diário, dados abertos de Tribunais de Contas, SICONFI, IBGE, Câmara e Senado. A rotina de atualização é semanal; o rodapé informa a data disponível. Cobertura incompleta, atrasos de publicação e erros de associação ou de IA podem afetar os resultados. O vínculo entre emenda e contrato é uma evidência, não prova de entrega física. Confira a <Link href="/cobertura" className="text-destaque hover:underline">cobertura das fontes</Link> e os documentos oficiais antes de concluir.</p></div>
      </section>
      <section className="mb-8 rounded-xl border border-borda p-5" aria-labelledby="em-breve">
        <h2 id="em-breve" className="text-xl font-semibold">Em breve</h2>
        <p className="mt-2 text-sm text-apoio">No roadmap, ainda indisponíveis: receber no WhatsApp informações sobre como a sua cidade recebe emendas e seguir parlamentares favoritos para acompanhar a atuação deles no município. Não há cadastro para esses recursos nesta versão.</p>
      </section>
      <Suspense fallback={<p className="text-sm text-apoio">Carregando indicadores…</p>}>
        <Painel />
      </Suspense>
    </>
  );
}
