import { BellRing, MapPin, MessageSquareText, ShieldCheck, Users } from "lucide-react";
import type { Metadata } from "next";

import { IconeWhatsApp } from "@/components/WhatsApp";
import { BotaoLink, CabecalhoPagina, Cartao, TituloCartao } from "@/components/ui";
import { IMAGEM_SOCIAL, SITE } from "@/lib/site";
import { WHATSAPP_NUMERO_FORMATADO, WHATSAPP_URL } from "@/lib/whatsapp";

const DESCRICAO_WHATSAPP = "Converse com o Rastro da Emenda no WhatsApp para consultar emendas Pix, acompanhar cidades e parlamentares e receber novidades.";

export const metadata: Metadata = {
  title: "Use o WhatsApp",
  description: DESCRICAO_WHATSAPP,
  alternates: { canonical: "/whatsapp" },
  openGraph: {
    type: "website",
    locale: "pt_BR",
    siteName: "Rastro da Emenda",
    title: "Use o Rastro da Emenda no WhatsApp",
    description: DESCRICAO_WHATSAPP,
    url: `${SITE}/whatsapp`,
    images: [IMAGEM_SOCIAL],
  },
  twitter: { card: "summary_large_image", title: "Use o Rastro da Emenda no WhatsApp", description: DESCRICAO_WHATSAPP, images: [IMAGEM_SOCIAL.url] },
};

const COMANDOS = [
  ["CIDADE", "Escolher ou trocar as cidades acompanhadas."],
  ["PARLAMENTARES", "Acompanhar deputados e senadores de seu interesse."],
  ["RESUMO", "Receber um retrato das emendas das cidades cadastradas."],
  ["FREQUÊNCIA", "Escolher entre resumo semanal e somente novidades importantes."],
  ["MEUS DADOS", "Ver as informações guardadas para prestar o serviço."],
  ["SAIR", "Apagar seus dados e interromper as mensagens."],
];

export default function PaginaWhatsApp() {
  return (
    <article className="max-w-5xl">
      <CabecalhoPagina
        rotulo="Serviço gratuito"
        titulo="Use o Rastro no WhatsApp"
        descricao="Consulte as emendas Pix em linguagem simples, acompanhe cidades e parlamentares e receba avisos sobre mudanças encontradas nas fontes públicas."
        acoes={
          <BotaoLink href={WHATSAPP_URL} primario externo>
            <IconeWhatsApp className="h-5 w-5" /> Abrir nova conversa
          </BotaoLink>
        }
      />

      <div className="space-y-6">
        <section className="rounded-2xl border border-[#25D366]/40 bg-[#25D366]/10 p-6">
          <div className="flex items-start gap-4">
            <span className="grid h-12 w-12 shrink-0 place-items-center rounded-full bg-[#25D366] text-white">
              <IconeWhatsApp className="h-7 w-7" />
            </span>
            <div>
              <h2 className="text-lg font-semibold text-texto">Como começar</h2>
              <ol className="mt-3 list-decimal space-y-2 pl-5 text-sm leading-relaxed text-apoio">
                <li>Clique em “Abrir nova conversa” e envie a mensagem que já aparece preenchida.</li>
                <li>Pesquise emendas, parlamentares, cidades e obras sem precisar de cadastro.</li>
                <li>Para acompanhar uma cidade ou parlamentar, autorize o armazenamento e escolha como receber novidades.</li>
              </ol>
              <p className="mt-4 text-sm text-apoio">
                Número oficial: <strong className="text-texto">{WHATSAPP_NUMERO_FORMATADO}</strong>
              </p>
            </div>
          </div>
        </section>

        <div className="grid gap-4 md:grid-cols-2">
          <Cartao>
            <TituloCartao>O que você pode fazer</TituloCartao>
            <ul className="space-y-3 text-sm leading-relaxed text-apoio">
              <li className="flex gap-3"><MapPin className="mt-0.5 h-5 w-5 shrink-0 text-[#25D366]" />Acompanhar até três cidades e consultar valores, emendas e a distribuição do semáforo.</li>
              <li className="flex gap-3"><Users className="mt-0.5 h-5 w-5 shrink-0 text-[#25D366]" />Seguir até cinco parlamentares e verificar o que destinaram às cidades acompanhadas.</li>
              <li className="flex gap-3"><MessageSquareText className="mt-0.5 h-5 w-5 shrink-0 text-[#25D366]" />Perguntar com suas palavras, por exemplo: “quanto Natal recebeu?”</li>
              <li className="flex gap-3"><BellRing className="mt-0.5 h-5 w-5 shrink-0 text-[#25D366]" />Receber avisos quando a atualização semanal identificar mudanças nas emendas.</li>
            </ul>
          </Cartao>

          <Cartao>
            <TituloCartao>Privacidade e segurança</TituloCartao>
            <ul className="space-y-3 text-sm leading-relaxed text-apoio">
              <li className="flex gap-3"><ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-[#25D366]" />A conversa é apagada em 24 horas. O número, as preferências e a frequência só ficam guardados para avisos autorizados.</li>
              <li>O serviço não pede CPF, endereço, dados bancários, senha ou pagamento.</li>
              <li>O telefone não é enviado à inteligência artificial. O texto da pergunta é enviado à Anthropic para gerar a resposta.</li>
              <li>Envie <strong className="text-texto">MEUS DADOS</strong> para conferir o que está guardado.</li>
              <li>Envie <strong className="text-texto">SAIR</strong> para apagar seus dados e interromper as mensagens.</li>
            </ul>
          </Cartao>
        </div>

        <Cartao>
          <TituloCartao>Comandos disponíveis</TituloCartao>
          <dl className="grid gap-3 sm:grid-cols-2">
            {COMANDOS.map(([comando, descricao]) => (
              <div key={comando} className="rounded-lg border border-borda/70 bg-superficie-2 p-3">
                <dt className="font-mono text-sm font-semibold text-destaque">{comando}</dt>
                <dd className="mt-1 text-sm text-apoio">{descricao}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-4 text-sm text-apoio">Envie <strong className="text-texto">MENU</strong> ou <strong className="text-texto">AJUDA</strong> a qualquer momento para receber a lista no WhatsApp.</p>
        </Cartao>

        <section className="space-y-3 rounded-xl border border-borda p-5 text-sm leading-relaxed text-apoio">
          <h2 className="font-semibold text-texto">Limites do serviço</h2>
          <p>As respostas usam os dados do Rastro da Emenda e podem conter erros de associação ou de inteligência artificial. Confira sempre os documentos e links oficiais antes de concluir.</p>
          <p>As cores são indícios para orientar a fiscalização, nunca acusações. O assistente não recebe denúncias; para isso, use a Ouvidoria Fala.BR, o Ministério Público ou o Tribunal de Contas competente.</p>
          <p>A Meta permite mensagens livres por 24 horas após a sua última mensagem. Avisos posteriores dependem de um modelo de mensagem previamente aprovado pela plataforma.</p>
          <p>Quem só pesquisa e não autoriza avisos tem o contato apagado após 30 dias sem conversar. Preferências autorizadas são apagadas após 12 meses sem interação ou imediatamente com o comando SAIR.</p>
          <p>Ao abrir a conversa, o uso do aplicativo também fica sujeito aos termos e à política de privacidade do WhatsApp.</p>
        </section>
      </div>
    </article>
  );
}
