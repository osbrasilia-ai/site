import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// Versão de teste: no Cloudflare Pages defina SITE_URL=https://beta.osbrasilia.org e PUBLIC_BETA=1
// (tira o site do Google e mostra uma faixa de aviso). No lançamento, apague as duas variáveis.
export default defineConfig({
  site: process.env.SITE_URL || 'https://osbrasilia.org',
  trailingSlash: 'always',
  integrations: [sitemap({ filter: (page) => !page.includes('/admin/') })],
  build: { format: 'directory' },
});
