# Portal do Observatório Social de Brasília

Site institucional do OSBrasília feito com [Astro](https://astro.build) (gera páginas estáticas) e hospedado no Cloudflare Pages.

| Quero... | Onde |
|---|---|
| Editar notícias, atas, páginas e menus | Painel `https://osbrasilia.org/admin/` — guia em [docs/EDITAR.md](docs/EDITAR.md) |
| Integrar o robô de comunicação | [docs/ROBO.md](docs/ROBO.md) e [scripts/publicar_no_site.py](scripts/publicar_no_site.py) |
| Colocar no ar / configurar domínio e formulário | [docs/PUBLICACAO.md](docs/PUBLICACAO.md) |

## Rodar no computador

Requer Node.js 22+.

```powershell
npm install
npm run dev      # http://localhost:4321
npm run build    # gera a pasta dist/ (com busca)
npm run preview  # serve a versão compilada
```

## Estrutura

```
src/content/noticias/     notícias e pautas (.md)  → /noticias/<slug>/
src/content/documentos/   atas, estatuto, relatórios → /transparencia/
src/content/paginas/      páginas livres            → /<slug>/
src/data/site.json        contatos, doação, redes, textos da home
src/data/menu.json        menu principal e rodapé
src/data/diretoria.json   diretoria e conselhos
src/pages/                modelos das páginas
public/uploads/           imagens e PDFs
public/admin/             painel de edição (Sveltia CMS)
public/_redirects         endereços antigos do WordPress → novos
functions/api/denuncia.js recebe o formulário de denúncia (Cloudflare Pages Function)
scripts/                  migração do WordPress e publicação pelo robô
```

## Identidade visual

Verde Esmeralda `#009B3A` · Verde Folha `#89C540` · Verde Escuro `#0A5C2B` · Amarelo Limão `#D4E03B` · Fundo `#FBFBF9` — definidas em `src/styles/global.css`.

## Migração do WordPress

```powershell
python -m venv scripts\.venv
scripts\.venv\Scripts\pip install markdownify
scripts\.venv\Scripts\python -I scripts\migrar_wordpress.py
```

Não sobrescreve arquivos existentes (use `--sobrescrever` para forçar). As notícias antigas foram classificadas por palavras-chave; revise as categorias no painel.
