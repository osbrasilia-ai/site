import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

/**
 * Datas sem horário ("2026-03-20") viram meio-dia de Brasília,
 * para não aparecerem como o dia anterior por causa do fuso.
 */
const dataBrasilia = z.preprocess((v) => {
  if (typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v)) return new Date(`${v}T12:00:00-03:00`);
  if (v instanceof Date && v.getUTCHours() === 0 && v.getUTCMinutes() === 0) return new Date(v.getTime() + 15 * 3600_000);
  return v;
}, z.coerce.date());

/**
 * Notícias e pautas. O robô de comunicação e o painel /admin gravam aqui.
 * Arquivo: src/content/noticias/<slug>.md  →  URL: /noticias/<slug>/
 */
const noticias = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/noticias' }),
  schema: z.object({
    titulo: z.string(),
    data: dataBrasilia,
    resumo: z.string().optional(),
    categoria: z.enum(['fiscalizacao', 'educacao-fiscal', 'institucional']).default('institucional'),
    imagem: z.string().optional(),
    imagem_alt: z.string().optional(),
    autor: z.string().default('Observatório Social de Brasília'),
    canais: z.array(z.enum(['site', 'instagram'])).default(['site']),
    destaque: z.boolean().default(false),
    rascunho: z.boolean().default(false),
    tags: z.array(z.string()).default([]),
  }),
});

/**
 * Documentos de transparência: atas, estatuto, relatórios, prestação de contas.
 * Somente no site (nunca vão ao Instagram).
 */
const documentos = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/documentos' }),
  schema: z.object({
    titulo: z.string(),
    data: dataBrasilia,
    tipo: z.enum(['ata', 'estatuto', 'relatorio', 'prestacao-contas', 'carta', 'outro']).default('outro'),
    descricao: z.string().optional(),
    arquivo: z.string().optional(),
    link_externo: z.string().optional(),
    rascunho: z.boolean().default(false),
  }),
});

/** Páginas livres criadas pela Comunicação. URL: /<slug>/ */
const paginas = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/paginas' }),
  schema: z.object({
    titulo: z.string(),
    descricao: z.string().optional(),
    imagem: z.string().optional(),
    rascunho: z.boolean().default(false),
  }),
});

export const collections = { noticias, documentos, paginas };
