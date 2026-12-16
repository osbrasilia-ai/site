import type { APIRoute } from 'astro';

// Na versão de teste (PUBLIC_BETA=1) nenhum buscador indexa o site.
export const GET: APIRoute = ({ site }) => {
  const beta = import.meta.env.PUBLIC_BETA === '1';
  const corpo = beta
    ? 'User-agent: *\nDisallow: /\n'
    : `User-agent: *\nAllow: /\nDisallow: /admin/\n\nSitemap: ${new URL('/sitemap-index.xml', site)}\n`;
  return new Response(corpo, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};
