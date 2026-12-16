"""
Migra o conteúdo público do WordPress atual (osbrasilia.org) para o novo site Astro.

O que faz:
  * posts            -> src/content/noticias/<slug>.md
  * relatorios (CPT) -> src/content/documentos/<slug>.md
  * solucoes (CPT)   -> src/content/paginas/<slug>.md
  * FAQ              -> src/content/paginas/perguntas-frequentes.md
  * baixa imagens e PDFs de /wp-content/uploads/ para public/uploads/wp/...
  * gera public/_redirects (endereços antigos -> novos, 301)

Uso (a partir da pasta do projeto):
  scripts\\.venv\\Scripts\\python -I scripts\\migrar_wordpress.py [--sem-arquivos] [--sobrescrever]

Pode ser executado de novo: por padrão não sobrescreve arquivos .md já existentes
(para não apagar edições feitas depois no painel).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from markdownify import markdownify

WP = 'https://osbrasilia.org'
RAIZ = Path(__file__).resolve().parent.parent
CONTEUDO = RAIZ / 'src' / 'content'
UPLOADS = RAIZ / 'public' / 'uploads' / 'wp'
UA = {'User-Agent': 'osbrasilia-migracao/1.0'}

# Palavras-chave para classificar notícias antigas (67 de 71 estavam em "Sem categoria").
# É uma classificação inicial: revise no painel se algo ficou na categoria errada.
PALAVRAS_FISCALIZACAO = [
    'represent', 'denúncia', 'denuncia', 'tcdf', 'tribunal de contas', 'ministério público', 'mpdft', 'mp de contas',
    'mpc', 'contrato', 'licitaç', 'pede', 'questiona', 'suspens', 'cassação', 'irregular', 'fiscaliza', 'afastamento',
    'nomeação', 'refis', 'multas', 'gastos', 'verba', 'superfatur', 'auditoria', 'cadeado de chumbo', 'lai ',
    'acesso à informação', 'emendas', 'cldf', 'câmara legislativa',
]
PALAVRAS_EDUCACAO = [
    'educação fiscal', 'educacao fiscal', 'como fiscalizar', 'cidadania', 'eleiç', 'voto', 'partidos', 'carta compromisso',
    'carta-compromisso', 'escola', 'curso', 'capacitação', 'oficina', 'aprenda', 'saiba como', 'orçamento',
]

# Páginas antigas -> novas
REDIRECTS_FIXOS = {
    '/sobre-o-osbrasilia/': '/quem-somos/',
    '/ajude-o-observatorio/': '/doe/',
    '/denuncie-elogie/': '/denuncie/',
    '/seja-um-voluntario/': '/voluntario/',
    '/perguntas-e-respostas-mais-frequentes/': '/perguntas-frequentes/',
    '/relatorios/': '/transparencia/',
    '/solucoes/': '/noticias/',
    '/homepage/': '/',
    '/cidadonos/': '/transparencia/',
    '/category/*': '/noticias/',
    '/author/*': '/noticias/',
    '/tag/*': '/noticias/',
}


def baixar_json(caminho: str):
    """GET paginado na API REST do WordPress."""
    itens, pagina = [], 1
    while True:
        sep = '&' if '?' in caminho else '?'
        url = f'{WP}/wp-json/wp/v2/{caminho}{sep}per_page=100&page={pagina}'
        req = urllib.request.Request(url, headers=UA)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                dados = json.load(r)
                total_paginas = int(r.headers.get('X-WP-TotalPages', '1'))
        except urllib.error.HTTPError as e:
            if e.code == 400 and pagina > 1:
                break
            raise
        itens.extend(dados)
        if pagina >= total_paginas:
            break
        pagina += 1
    return itens


def nome_local(url: str) -> Path | None:
    """Converte https://osbrasilia.org/wp-content/uploads/2024/09/x.pdf -> public/uploads/wp/2024/09/x.pdf"""
    p = urllib.parse.urlparse(url)
    if p.netloc.replace('www.', '') != 'osbrasilia.org' or '/wp-content/uploads/' not in p.path:
        return None
    rel = urllib.parse.unquote(p.path.split('/wp-content/uploads/', 1)[1])
    rel = re.sub(r'[^\w.\-/]', '-', rel)
    return UPLOADS / rel


class Arquivos:
    def __init__(self, baixar: bool):
        self.baixar = baixar
        self.falhas: list[str] = []
        self.total = 0

    def local(self, url: str) -> str:
        """Baixa (se preciso) e devolve o caminho público novo; se falhar, mantém a URL original."""
        destino = nome_local(url)
        if destino is None:
            return url
        publico = '/' + destino.relative_to(RAIZ / 'public').as_posix()
        if not self.baixar or destino.exists():
            return publico
        destino.parent.mkdir(parents=True, exist_ok=True)
        try:
            req = urllib.request.Request(url.replace('http://', 'https://'), headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                destino.write_bytes(r.read())
            self.total += 1
            time.sleep(0.2)  # gentil com o servidor atual
            return publico
        except Exception as e:  # noqa: BLE001
            self.falhas.append(f'{url} ({e})')
            return url

    def reescrever(self, texto: str) -> str:
        padrao = r'(?:https?:)?//(?:www\.)?osbrasilia\.org/wp-content/uploads/[^\s"\'()<>]+'

        def troca(m: re.Match) -> str:
            url = m.group(0)
            if url.startswith('//'):
                url = 'https:' + url
            return self.local(url)

        return re.sub(padrao, troca, texto)


def limpar_html(h: str) -> str:
    h = re.sub(r'<!--.*?-->', '', h, flags=re.S)
    # remove srcset/sizes (apontam para miniaturas que não serão migradas)
    h = re.sub(r'\s(srcset|sizes)="[^"]*"', '', h)
    return h


def para_markdown(h: str) -> str:
    h = limpar_html(h)
    # iframes (YouTube, Google Drive, Typeform...) não têm equivalente em Markdown: mantemos como HTML
    iframes: list[str] = []

    def guarda(m: re.Match) -> str:
        iframes.append(m.group(0))
        return f'<p>IFRAME{len(iframes) - 1}FIM</p>'

    h = re.sub(r'<iframe.*?</iframe>', guarda, h, flags=re.S | re.I)
    md = markdownify(h, heading_style='ATX', bullets='-', strip=['script', 'style'])
    for i, f in enumerate(iframes):
        md = md.replace(f'IFRAME{i}FIM', '\n' + re.sub(r'\s+', ' ', f) + '\n')
    md = re.sub(r'\n{3,}', '\n\n', md)
    return md.strip() + '\n'


def texto_simples(h: str) -> str:
    return html.unescape(re.sub(r'<[^>]+>', '', h or '')).strip()


def frontmatter(dados: dict) -> str:
    linhas = ['---']
    for k, v in dados.items():
        if v is None or v == '' or v == []:
            continue
        linhas.append(f'{k}: {json.dumps(v, ensure_ascii=False)}')
    linhas.append('---')
    return '\n'.join(linhas) + '\n\n'


def classificar(titulo: str, texto: str, cat_wp: list[str]) -> str:
    base = f'{titulo} {texto[:1500]}'.lower()
    if any('educa' in c.lower() for c in cat_wp):
        return 'educacao-fiscal'
    pontos_f = sum(p in base for p in PALAVRAS_FISCALIZACAO)
    pontos_e = sum(p in base for p in PALAVRAS_EDUCACAO)
    if pontos_f == 0 and pontos_e == 0:
        return 'institucional'
    return 'fiscalizacao' if pontos_f >= pontos_e else 'educacao-fiscal'


def tipo_documento(titulo: str) -> str:
    t = titulo.lower()
    if 'estatuto' in t or 'resolução' in t:
        return 'estatuto'
    if 'ata ' in t or t.startswith('ata'):
        return 'ata'
    if 'prestação de contas' in t or 'balanço' in t:
        return 'prestacao-contas'
    if 'carta' in t or 'manifesto' in t:
        return 'carta'
    if 'relatório' in t or 'relatorio' in t or 'atividades' in t or 'apresentação' in t:
        return 'relatorio'
    return 'relatorio'


def gravar(caminho: Path, conteudo: str, sobrescrever: bool) -> bool:
    if caminho.exists() and not sobrescrever:
        return False
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(conteudo, encoding='utf-8', newline='\n')
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--sem-arquivos', action='store_true', help='não baixa imagens/PDFs (mantém links locais previstos)')
    ap.add_argument('--sobrescrever', action='store_true', help='sobrescreve .md já existentes')
    args = ap.parse_args()

    arq = Arquivos(baixar=not args.sem_arquivos)
    redirects: list[tuple[str, str]] = list(REDIRECTS_FIXOS.items())
    relatorio = {'noticias': 0, 'documentos': 0, 'paginas': 0, 'categorias': {}}

    print('Lendo categorias...')
    cats = {c['id']: html.unescape(c['name']) for c in baixar_json('categories?_fields=id,name')}

    # ── Notícias ────────────────────────────────────────────────
    print('Lendo notícias...')
    posts = baixar_json('posts?_embed=wp:featuredmedia&status=publish')
    for p in posts:
        slug = urllib.parse.unquote(p['slug'])
        titulo = texto_simples(p['title']['rendered'])
        corpo_html = arq.reescrever(p['content']['rendered'])
        corpo = para_markdown(corpo_html)
        resumo = texto_simples(p['excerpt']['rendered']).replace('[…]', '').replace('[&hellip;]', '').strip()
        if len(resumo) > 260:
            resumo = resumo[:260].rsplit(' ', 1)[0] + '…'
        imagem = alt = None
        midia = (p.get('_embedded') or {}).get('wp:featuredmedia') or []
        if midia and isinstance(midia[0], dict) and midia[0].get('source_url'):
            imagem = arq.local(midia[0]['source_url'])
            alt = midia[0].get('alt_text') or None
        cat_wp = [cats.get(c, '') for c in p.get('categories', [])]
        categoria = classificar(titulo, texto_simples(p['content']['rendered']), cat_wp)
        relatorio['categorias'][categoria] = relatorio['categorias'].get(categoria, 0) + 1
        fm = {
            'titulo': titulo,
            'data': p['date'] + '-03:00',
            'resumo': resumo or None,
            'categoria': categoria,
            'imagem': imagem,
            'imagem_alt': alt,
            'canais': ['site'],
            'migrado_de': p['link'],
        }
        if gravar(CONTEUDO / 'noticias' / f'{slug}.md', frontmatter(fm) + corpo, args.sobrescrever):
            relatorio['noticias'] += 1
        antigo = urllib.parse.urlparse(p['link']).path
        redirects.append((antigo, f'/noticias/{slug}/'))

    # ── Documentos (CPT relatorios) ─────────────────────────────
    print('Lendo relatórios/documentos...')
    for r in baixar_json('relatorios?status=publish'):
        slug = urllib.parse.unquote(r['slug'])
        titulo = texto_simples(r['title']['rendered']).rstrip('.')
        bruto = r['content']['rendered']
        links = re.findall(r'href="([^"]+)"', bruto)
        pdfs = [l for l in links if l.lower().split('?')[0].endswith('.pdf')]
        arquivo = arq.local(pdfs[0]) if pdfs else None
        externo = None
        if not arquivo and links:
            externo = links[0]
        corpo = para_markdown(arq.reescrever(bruto)) if texto_simples(bruto) or '<iframe' in bruto else ''
        fm = {
            'titulo': titulo,
            'data': r['date'][:10],
            'tipo': tipo_documento(titulo),
            'arquivo': arquivo if arquivo and arquivo.startswith('/') else None,
            'link_externo': externo or (arquivo if arquivo and not arquivo.startswith('/') else None),
            'migrado_de': r['link'],
        }
        if gravar(CONTEUDO / 'documentos' / f'{slug}.md', frontmatter(fm) + corpo, args.sobrescrever):
            relatorio['documentos'] += 1
        redirects.append((urllib.parse.urlparse(r['link']).path, f'/transparencia/{slug}/' if corpo.strip() else '/transparencia/'))

    # ── Páginas (CPT solucoes + FAQ) ────────────────────────────
    print('Lendo páginas...')
    for s in baixar_json('solucoes?status=publish'):
        slug = urllib.parse.unquote(s['slug'])
        fm = {'titulo': texto_simples(s['title']['rendered']), 'migrado_de': s['link']}
        corpo = para_markdown(arq.reescrever(s['content']['rendered']))
        if gravar(CONTEUDO / 'paginas' / f'{slug}.md', frontmatter(fm) + corpo, args.sobrescrever):
            relatorio['paginas'] += 1
        redirects.append((urllib.parse.urlparse(s['link']).path, f'/{slug}/'))

    faq = baixar_json('pages?slug=perguntas-e-respostas-mais-frequentes')
    if faq:
        fm = {
            'titulo': 'Perguntas frequentes',
            'descricao': 'Tire suas dúvidas sobre o que é e como atua o Observatório Social de Brasília.',
            'migrado_de': faq[0]['link'],
        }
        corpo = para_markdown(arq.reescrever(faq[0]['content']['rendered']))
        if gravar(CONTEUDO / 'paginas' / 'perguntas-frequentes.md', frontmatter(fm) + corpo, args.sobrescrever):
            relatorio['paginas'] += 1

    # ── Redirecionamentos ───────────────────────────────────────
    vistos, linhas = set(), ['# Gerado por scripts/migrar_wordpress.py — endereços do site antigo (301)']
    for de, para in redirects:
        de = de if de.endswith('/') or de.endswith('*') else de + '/'
        if de in vistos or de == para:
            continue
        vistos.add(de)
        linhas.append(f'{de} {para} 301')
    (RAIZ / 'public' / '_redirects').write_text('\n'.join(linhas) + '\n', encoding='utf-8', newline='\n')

    print('\nResumo da migração')
    print(f"  notícias novas:   {relatorio['noticias']} (de {len(posts)})  categorias: {relatorio['categorias']}")
    print(f"  documentos novos: {relatorio['documentos']}")
    print(f"  páginas novas:    {relatorio['paginas']}")
    print(f'  arquivos baixados: {arq.total}')
    print(f'  redirecionamentos: {len(linhas) - 1}')
    if arq.falhas:
        print(f'  ATENÇÃO: {len(arq.falhas)} arquivos não puderam ser baixados (mantida a URL antiga):')
        for f in arq.falhas[:30]:
            print('   -', f)
    return 0


if __name__ == '__main__':
    sys.exit(main())
