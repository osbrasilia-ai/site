# Integração do robô de comunicação com o site

O robô (`osbrasilia-ai/comunicacao`) publica no site **gravando um arquivo Markdown no repositório do site no GitHub**. O Cloudflare Pages percebe o commit e republica o site em cerca de 1 minuto. Não há banco de dados nem senha de administrador envolvidos.

```
Diretores aprovam pauta ──► robô ──┬──► Instagram (API da Meta)
                                   └──► GitHub: src/content/noticias/<slug>.md ──► Cloudflare Pages ──► osbrasilia.org
```

## 1. Credencial

Crie um **fine-grained personal access token** no GitHub (ou, melhor, um GitHub App da organização):

- Repository access: **somente** o repositório do site
- Permissions → Repository → **Contents: Read and write** (nada mais)
- Guarde no robô como variável de ambiente `GITHUB_TOKEN` (nunca no código)

Variáveis usadas: `GITHUB_TOKEN`, `SITE_REPO` (ex.: `osbrasilia-ai/site`), `SITE_BRANCH` (padrão `main`).

## 2. Código pronto

Copie [`scripts/publicar_no_site.py`](../scripts/publicar_no_site.py) para o repositório do robô. Ele só usa a biblioteca padrão do Python.

```python
from publicar_no_site import publicar_noticia, publicar_documento

# Pauta aprovada: vai para o site E para o Instagram (o envio ao Instagram continua no robô)
url = publicar_noticia(
    titulo='TCDF aceita representação e suspende contrato de R$ 98 milhões',
    texto_markdown=texto_em_markdown,
    categoria='fiscalizacao',            # fiscalizacao | educacao-fiscal | institucional
    resumo='Pagamentos da Secretaria de Educação foram suspensos após representação do OSBrasília.',
    imagem_bytes=arte_png, imagem_nome='arte.png',
    imagem_alt='Arte com o título da notícia sobre fundo verde',
    canais=['site', 'instagram'],
    tags=['educação', 'TCDF'],
)
# use `url` como link na legenda do Instagram / bio

# Documento somente para o site (atas, relatórios...)
publicar_documento(titulo='Ata da AGO de março de 2027', tipo='ata',
                   pdf_bytes=pdf, pdf_nome='ata.pdf', descricao='Aprovação das contas de 2026.')
```

Cada chamada gera **um único commit** (texto e imagem juntos), com mensagem `Robô: publicar ...`, deixando histórico auditável.

## 3. Formato do arquivo (contrato)

`src/content/noticias/<slug>.md`

```markdown
---
titulo: "Título da notícia"                 # obrigatório
data: "2026-12-15T10:30:00-03:00"            # obrigatório (ISO 8601)
categoria: "fiscalizacao"                    # fiscalizacao | educacao-fiscal | institucional
resumo: "Uma ou duas frases."                # recomendado (listas, Google, WhatsApp)
imagem: "/uploads/noticias/2026-12-arte.jpg" # opcional; arquivo em public/uploads/noticias/
imagem_alt: "Descrição da imagem"            # recomendado (acessibilidade)
canais: ["site", "instagram"]                # informativo: onde a pauta foi publicada
tags: ["saúde", "TCDF"]                      # opcional
destaque: true                               # opcional: fixa no topo da página inicial
rascunho: true                               # opcional: grava mas NÃO publica
---
Corpo em **Markdown**. Parágrafos separados por linha em branco, [links](https://...), listas com "-".
```

`src/content/documentos/<slug>.md`

```markdown
---
titulo: "Ata da Assembleia Geral Ordinária"
data: "2027-03-20"
tipo: "ata"          # ata | estatuto | relatorio | prestacao-contas | carta | outro
arquivo: "/uploads/documentos/2027-03-ata-ago.pdf"
descricao: "Opcional"
---
```

Regras:

- **slug** = nome do arquivo = endereço (`/noticias/<slug>/`). Só letras minúsculas sem acento, números e hífen. Publicar de novo com o mesmo slug **atualiza** a notícia.
- Campos fora do contrato são ignorados; valores inválidos (ex.: categoria desconhecida) **quebram a compilação** e o site não é atualizado — o Cloudflare mantém a versão anterior no ar e mostra o erro no painel de deploys.
- Imagens: prefira JPG/WebP até ~500 KB e 1600 px de largura. O limite por arquivo no Cloudflare Pages é 25 MB.
- Use `rascunho: true` se quiser que a Diretoria de Comunicação revise no painel `/admin` antes de ir ao ar.
