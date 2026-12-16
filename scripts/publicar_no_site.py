"""
Publica uma notícia (ou documento) no site do OSBrasília pelo GitHub — para uso pelo robô de comunicação.

Fluxo: cria/atualiza src/content/noticias/<slug>.md (e a imagem em public/uploads/noticias/)
com UM commit via API do GitHub. O Cloudflare Pages detecta o commit e republica o site (~1 min).

Só usa a biblioteca padrão do Python. Pode ser copiado para o repositório osbrasilia-ai/comunicacao.

Variáveis de ambiente:
  GITHUB_TOKEN   token "fine-grained" com permissão Contents: Read and write SOMENTE no repositório do site
  SITE_REPO      ex.: osbrasilia-ai/site
  SITE_BRANCH    padrão: main

Exemplo:
  from publicar_no_site import publicar_noticia
  url = publicar_noticia(
      titulo='TCDF suspende contrato de R$ 98 milhões',
      texto_markdown='O Observatório Social de Brasília apresentou...',
      categoria='fiscalizacao',
      resumo='Representação do OSBrasília levou à suspensão dos pagamentos.',
      imagem_bytes=open('arte.jpg', 'rb').read(), imagem_nome='arte.jpg',
      imagem_alt='Arte com o texto ...',
      canais=['site', 'instagram'],
  )
"""
from __future__ import annotations

import base64
import json
import os
import re
import unicodedata
import urllib.request
from datetime import datetime, timedelta, timezone

API = 'https://api.github.com'
BRASILIA = timezone(timedelta(hours=-3))
CATEGORIAS = {'fiscalizacao', 'educacao-fiscal', 'institucional'}
TIPOS_DOC = {'ata', 'estatuto', 'relatorio', 'prestacao-contas', 'carta', 'outro'}


def slugify(texto: str, max_len: int = 80) -> str:
    t = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode().lower()
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')
    return t[:max_len].rstrip('-') or 'publicacao'


def _req(metodo: str, caminho: str, corpo: dict | None = None) -> dict:
    token = os.environ['GITHUB_TOKEN']
    req = urllib.request.Request(
        f'{API}{caminho}',
        method=metodo,
        data=json.dumps(corpo).encode() if corpo is not None else None,
        headers={
            'Authorization': f'Bearer {token}',
            'Accept': 'application/vnd.github+json',
            'X-GitHub-Api-Version': '2022-11-28',
            'User-Agent': 'osbrasilia-robo-comunicacao',
        },
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def _frontmatter(dados: dict) -> str:
    linhas = ['---']
    for k, v in dados.items():
        if v in (None, '', []):
            continue
        linhas.append(f'{k}: {json.dumps(v, ensure_ascii=False)}')
    return '\n'.join(linhas + ['---', '', ''])


def _commit(arquivos: dict[str, bytes], mensagem: str) -> str:
    """Cria um único commit com vários arquivos (API Git Data). Devolve o SHA do commit."""
    repo = os.environ['SITE_REPO']
    branch = os.environ.get('SITE_BRANCH', 'main')
    ref = _req('GET', f'/repos/{repo}/git/ref/heads/{branch}')
    base_sha = ref['object']['sha']
    base_tree = _req('GET', f'/repos/{repo}/git/commits/{base_sha}')['tree']['sha']
    arvore = []
    for caminho, conteudo in arquivos.items():
        blob = _req('POST', f'/repos/{repo}/git/blobs', {'content': base64.b64encode(conteudo).decode(), 'encoding': 'base64'})
        arvore.append({'path': caminho, 'mode': '100644', 'type': 'blob', 'sha': blob['sha']})
    tree = _req('POST', f'/repos/{repo}/git/trees', {'base_tree': base_tree, 'tree': arvore})
    commit = _req('POST', f'/repos/{repo}/git/commits', {'message': mensagem, 'tree': tree['sha'], 'parents': [base_sha]})
    _req('PATCH', f'/repos/{repo}/git/refs/heads/{branch}', {'sha': commit['sha']})
    return commit['sha']


def publicar_noticia(
    titulo: str,
    texto_markdown: str,
    categoria: str = 'fiscalizacao',
    resumo: str | None = None,
    imagem_bytes: bytes | None = None,
    imagem_nome: str | None = None,
    imagem_alt: str | None = None,
    canais: list[str] | None = None,
    tags: list[str] | None = None,
    destaque: bool = False,
    rascunho: bool = False,
    data: datetime | None = None,
    slug: str | None = None,
) -> str:
    """Publica uma notícia/pauta. Devolve a URL pública prevista."""
    if categoria not in CATEGORIAS:
        raise ValueError(f'categoria inválida: {categoria} (use {sorted(CATEGORIAS)})')
    data = data or datetime.now(BRASILIA)
    slug = slug or slugify(titulo)
    arquivos: dict[str, bytes] = {}

    imagem_publica = None
    if imagem_bytes:
        ext = os.path.splitext(imagem_nome or 'imagem.jpg')[1].lower() or '.jpg'
        nome = f'{data:%Y-%m}-{slug[:60]}{ext}'
        arquivos[f'public/uploads/noticias/{nome}'] = imagem_bytes
        imagem_publica = f'/uploads/noticias/{nome}'

    fm = {
        'titulo': titulo,
        'data': data.isoformat(timespec='seconds'),
        'resumo': resumo,
        'categoria': categoria,
        'imagem': imagem_publica,
        'imagem_alt': imagem_alt,
        'canais': canais or ['site'],
        'tags': tags or [],
        'destaque': destaque or None,
        'rascunho': rascunho or None,
        'autor': 'Observatório Social de Brasília',
    }
    arquivos[f'src/content/noticias/{slug}.md'] = (_frontmatter(fm) + texto_markdown.strip() + '\n').encode('utf-8')
    _commit(arquivos, f'Robô: publicar notícia "{titulo[:60]}"')
    return f'https://osbrasilia.org/noticias/{slug}/'


def publicar_documento(
    titulo: str,
    tipo: str,
    pdf_bytes: bytes,
    pdf_nome: str,
    descricao: str | None = None,
    data: datetime | None = None,
) -> str:
    """Publica um documento de transparência (ata, relatório...). Nunca vai ao Instagram."""
    if tipo not in TIPOS_DOC:
        raise ValueError(f'tipo inválido: {tipo} (use {sorted(TIPOS_DOC)})')
    data = data or datetime.now(BRASILIA)
    slug = f'{data:%Y-%m}-{slugify(titulo, 70)}'
    nome_pdf = f'{slug}.pdf' if pdf_nome.lower().endswith('.pdf') else slugify(pdf_nome)
    fm = {
        'titulo': titulo,
        'data': f'{data:%Y-%m-%d}',
        'tipo': tipo,
        'arquivo': f'/uploads/documentos/{nome_pdf}',
        'descricao': descricao,
    }
    _commit(
        {
            f'public/uploads/documentos/{nome_pdf}': pdf_bytes,
            f'src/content/documentos/{slug}.md': _frontmatter(fm).encode('utf-8'),
        },
        f'Robô: publicar documento "{titulo[:60]}"',
    )
    return 'https://osbrasilia.org/transparencia/'


if __name__ == '__main__':
    import argparse

    ap = argparse.ArgumentParser(description='Publica uma notícia de teste no site.')
    ap.add_argument('--titulo', required=True)
    ap.add_argument('--texto', required=True, help='arquivo .md com o corpo da notícia')
    ap.add_argument('--categoria', default='fiscalizacao', choices=sorted(CATEGORIAS))
    ap.add_argument('--resumo')
    ap.add_argument('--imagem')
    ap.add_argument('--rascunho', action='store_true')
    a = ap.parse_args()
    with open(a.texto, encoding='utf-8') as f:
        corpo = f.read()
    img = open(a.imagem, 'rb').read() if a.imagem else None
    print(publicar_noticia(a.titulo, corpo, a.categoria, a.resumo, img, a.imagem, rascunho=a.rascunho))
