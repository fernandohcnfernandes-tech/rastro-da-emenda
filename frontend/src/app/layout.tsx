import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { Suspense } from "react";

import { AppShell } from "@/components/AppShell";
import { Rodape } from "@/components/Rodape";
import { SCRIPT_TEMA } from "@/components/SeletorTema";
import { WidgetWhatsApp } from "@/components/WhatsApp";
import { DESCRICAO, IMAGEM_SOCIAL, SITE, TITULO } from "@/lib/site";

import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter", display: "swap" });

export const metadata: Metadata = {
  metadataBase: new URL(SITE),
  title: {
    default: TITULO,
    template: "%s · Rastro da Emenda",
  },
  description: DESCRICAO,
  authors: [{ name: "Equipe QKV", url: "https://www.qkv.com.br" }],
  creator: "Equipe QKV",
  publisher: "Equipe QKV",
  openGraph: {
    type: "website",
    locale: "pt_BR",
    siteName: "Rastro da Emenda",
    title: TITULO,
    description: DESCRICAO,
    images: [IMAGEM_SOCIAL],
  },
  twitter: { card: "summary_large_image", title: TITULO, description: DESCRICAO, images: [IMAGEM_SOCIAL.url] },
  icons: { icon: "/marca/qkvworks-simbolo.svg" },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="pt-BR" className={inter.variable} data-tema="escuro" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: SCRIPT_TEMA }} />
      </head>
      <body className="font-sans antialiased">
        <AppShell
          rodape={
            <Suspense fallback={<p>Base: carregando…</p>}>
              <Rodape />
            </Suspense>
          }
        >
          {children}
        </AppShell>
        <WidgetWhatsApp />
      </body>
    </html>
  );
}
