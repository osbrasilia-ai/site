import rss from '@astrojs/rss';
import type { APIContext } from 'astro';
import site from '../data/site.json';
import { noticiasPublicadas, resumir } from '../lib/conteudo';

export async function GET(context: APIContext) {
  const noticias = await noticiasPublicadas();
  return rss({
    title: site.nome,
    description: site.descricao,
    site: context.site!,
    items: noticias.slice(0, 30).map((n) => ({
      title: n.data.titulo,
      pubDate: n.data.data,
      description: n.data.resumo ?? resumir(n.body, 300),
      link: `/noticias/${n.id}/`,
      categories: [n.data.categoria],
    })),
    customData: '<language>pt-br</language>',
  });
}
