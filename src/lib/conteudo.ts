import { getCollection } from 'astro:content';

export const CATEGORIAS = {
  fiscalizacao: { nome: 'Fiscalização', descricao: 'Representações, denúncias e acompanhamento de contratos, licitações e gastos públicos do Distrito Federal.' },
  'educacao-fiscal': { nome: 'Educação Fiscal', descricao: 'Conteúdos para entender o orçamento público, os tributos e como fiscalizar o uso do dinheiro de todos.' },
  institucional: { nome: 'Institucional', descricao: 'Eventos, parcerias, relatórios de atividades e a vida do Observatório.' },
} as const;

export type Categoria = keyof typeof CATEGORIAS;

export const TIPOS_DOCUMENTO = {
  ata: 'Atas',
  estatuto: 'Estatuto e normas',
  relatorio: 'Relatórios',
  'prestacao-contas': 'Prestação de contas',
  carta: 'Cartas e manifestos',
  outro: 'Outros documentos',
} as const;

export const POR_PAGINA = 12;

export async function noticiasPublicadas() {
  const todas = await getCollection('noticias', ({ data }) => !data.rascunho);
  return todas.sort((a, b) => b.data.data.valueOf() - a.data.data.valueOf());
}

export async function documentosPublicados() {
  const todos = await getCollection('documentos', ({ data }) => !data.rascunho);
  return todos.sort((a, b) => b.data.data.valueOf() - a.data.data.valueOf());
}

const fmt = new Intl.DateTimeFormat('pt-BR', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'America/Sao_Paulo' });
export const formatarData = (d: Date) => fmt.format(d);

/** Gera um resumo curto a partir do corpo em Markdown/HTML quando não há "resumo". */
export function resumir(texto: string | undefined, max = 180) {
  if (!texto) return '';
  const limpo = texto
    .replace(/<[^>]+>/g, ' ')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, '')
    .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/[#>*_`]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
  return limpo.length > max ? limpo.slice(0, max).replace(/\s+\S*$/, '') + '…' : limpo;
}
