import type { MetadataRoute } from "next";

import { SITE } from "@/lib/site";

/** Páginas principais do portal. As fichas (emendas, municípios, parlamentares) são alcançadas pelas listas. */
const PAGINAS: { caminho: string; prioridade: number }[] = [
  { caminho: "/", prioridade: 1 },
  { caminho: "/como-funciona", prioridade: 0.9 },
  { caminho: "/whatsapp", prioridade: 0.9 },
  { caminho: "/emendas", prioridade: 0.9 },
  { caminho: "/mapa", prioridade: 0.8 },
  { caminho: "/municipios", prioridade: 0.8 },
  { caminho: "/estados", prioridade: 0.8 },
  { caminho: "/parlamentares", prioridade: 0.8 },
  { caminho: "/alertas", prioridade: 0.6 },
  { caminho: "/assistente", prioridade: 0.6 },
  { caminho: "/cobertura", prioridade: 0.6 },
  { caminho: "/emendas/80874", prioridade: 0.7 },
  { caminho: "/emendas/65689", prioridade: 0.7 },
  { caminho: "/emendas/64947", prioridade: 0.7 },
  { caminho: "/emendas/72099", prioridade: 0.7 },
];

export default function sitemap(): MetadataRoute.Sitemap {
  return PAGINAS.map(({ caminho, prioridade }) => ({
    url: `${SITE}${caminho}`,
    changeFrequency: "weekly",
    priority: prioridade,
  }));
}
