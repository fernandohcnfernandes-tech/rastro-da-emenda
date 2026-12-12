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
      <Suspense fallback={<p className="text-sm text-apoio">Carregando indicadores…</p>}>
        <Painel />
      </Suspense>
    </>
  );
}
