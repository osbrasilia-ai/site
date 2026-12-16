# Como colocar o site no ar (Cloudflare Pages + DNS na Hostinger)

Tudo usa planos gratuitos. O WordPress atual continua no ar, intacto, até a etapa 5 (lançamento).

| Etapa | Quem faz | Resultado |
|---|---|---|
| 1. Repositório no GitHub | Comunicação cria; o assistente envia os arquivos | Código guardado em `osbrasilia-ai/site` |
| 2. Projeto no Cloudflare Pages | Comunicação (cliques no painel) | Site em `https://<endereço-do-projeto>.pages.dev` |
| 3. Subdomínio `beta.osbrasilia.org` | Comunicação (1 registro DNS na Hostinger) | Versão de teste para a diretoria |
| 4. E-mail das denúncias | Comunicação (conta Resend + 3 registros DNS) | Formulário de denúncia funcionando |
| 5. Lançamento | Depois da aprovação da diretoria | `osbrasilia.org` passa a ser o site novo |
| 6. Login do painel `/admin` | Depois do beta | Comunicação edita pelo navegador |

---

## 1. Repositório no GitHub
1. Entre em https://github.com/organizations/osbrasilia-ai/repositories/new (conta com acesso à organização).
2. Nome: `site`. Visibilidade: **Private** ou **Public** (público combina com transparência, não há senhas no código).
3. **Não** marque "Add a README", nem .gitignore, nem licença: o repositório precisa nascer vazio.
4. Avise o assistente, que envia o código. Na primeira vez abrirá uma janela do navegador para você autorizar o Git no GitHub.

## 2. Cloudflare Pages
1. Crie a conta da ONG em https://dash.cloudflare.com/sign-up (use um e-mail da ONG).
2. Menu **Workers & Pages → Create application**. A tela abre em *Workers*: role até o fim e clique em **"Looking to deploy Pages? Get started"** → **Import an existing Git repository**. Tem que ser **Pages**: projeto do tipo Worker não aceita o subdomínio com o DNS na Hostinger e não roda o formulário de denúncia.
3. Autorize o Cloudflare no GitHub. Em "Repository access" escolha **Only select repositories → osbrasilia-ai/site**.
4. Selecione o repositório `site` e preencha:
   - Project name: `osbrasilia` ou, se recusar, `osbrasilia-site` (o endereço `.pages.dev` que o Cloudflare mostrar é o usado no CNAME da etapa 3)
   - Production branch: `main`
   - Framework preset: **Astro**
   - Build command: `npm run build`
   - Build output directory: `dist`
   - **Environment variables** (enquanto for teste):
     - `SITE_URL` = `https://osbrasilia.pages.dev` (ou `https://beta.osbrasilia.org`, se fizerem a etapa 3)
     - `PUBLIC_BETA` = `1`
5. **Save and Deploy**. Em ~2 minutos o site abre em `https://<endereço-do-projeto>.pages.dev`, com a faixa amarela "Versão de teste" e fora do Google.

A partir daí, toda alteração salva no GitHub (pelo assistente, pelo robô ou pelo painel) republica o site sozinha.

## 3. Subdomínio beta.osbrasilia.org (opcional: o endereço .pages.dev já serve para o teste)
1. No Cloudflare: projeto Pages → **Custom domains → Set up a custom domain** → digite `beta.osbrasilia.org` → Continue. Ele mostrará um registro **CNAME**.
2. Na Hostinger: **Domínios → osbrasilia.org → DNS / Nameservers → Gerenciar registros DNS** e adicione:
   - Tipo: `CNAME`
   - Nome: `beta`
   - Aponta para: `<endereço-do-projeto>.pages.dev`
   - TTL: padrão
3. Volte ao Cloudflare e clique em **Check DNS records**. Leva de minutos a algumas horas. Depois, `https://beta.osbrasilia.org` está pronto para os diretores.

Isso não muda nada no site atual nem no e-mail.

## 4. E-mail das denúncias (Resend)
1. Crie conta gratuita em https://resend.com → **Domains → Add domain** → `osbrasilia.org`.
2. O Resend mostra 3 ou 4 registros (TXT `resend._domainkey`, MX e TXT em `send`). Crie cada um na Hostinger, como na etapa 3. Eles ficam no subdomínio `send` e **não afetam** o e-mail atual.
3. Quando o Resend marcar o domínio como *Verified*, crie uma chave em **API Keys** (permissão *Sending access*).
4. No Cloudflare: projeto Pages → **Settings → Variables and Secrets** → Add:
   - `RESEND_API_KEY` (tipo **Secret**: cole a chave aqui, nunca em e-mail ou chat)
   - `DENUNCIA_DESTINO` = `osbrasilia@gmail.com` (aceita vários, separados por vírgula)
   - `DENUNCIA_REMETENTE` = `Site OSBrasília <site@osbrasilia.org>`
5. **Deployments → último → Retry deployment**. Teste enviando um relato pelo beta.

## 5. Lançamento (depois da aprovação)
1. No Cloudflare, **apague** as variáveis `SITE_URL` e `PUBLIC_BETA` e faça *Retry deployment*.
2. Aponte o domínio principal. O Cloudflare Pages só aceita o domínio "raiz" (`osbrasilia.org`, sem www) quando o DNS está no Cloudflare. Há duas opções:
   - **A (recomendada):** passar o DNS do domínio para o Cloudflare (gratuito). Ele copia os registros atuais; confira os de e-mail (MX, SPF) antes de trocar os nameservers na Hostinger. O domínio continua registrado e pago na Hostinger.
   - **B (DNS fica na Hostinger):** o site novo fica em `www.osbrasilia.org` (CNAME `www` → `<endereço-do-projeto>.pages.dev`), e a hospedagem da Hostinger só redireciona `osbrasilia.org/*` para `https://www.osbrasilia.org/*`. Nesse caso, peça ao assistente para trocar o endereço do site para `www` antes.
3. Os endereços antigos do WordPress são redirecionados automaticamente para os novos (`public/_redirects`).
4. Só depois de alguns dias com o site novo funcionando: backup completo do WordPress na Hostinger e desativação dele.

## 6. Login do painel /admin
O painel (Sveltia CMS) entra com a conta do GitHub, através de um pequeno Worker gratuito do Cloudflare:
1. https://github.com/sveltia/sveltia-cms-auth → botão *Deploy to Cloudflare Workers*.
2. Crie um **GitHub OAuth App** (GitHub → Settings → Developer settings) com callback `https://<worker>.workers.dev/callback`.
3. No Worker: `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` e `ALLOWED_DOMAINS=osbrasilia.org,beta.osbrasilia.org,<endereço-do-projeto>.pages.dev`.
4. Em `public/admin/config.yml`, ajuste `base_url:` para o endereço do Worker.
5. Dê acesso de escrita ao repositório só às contas da Diretoria de Comunicação e à do robô.

## Robô de comunicação
Veja [ROBO.md](ROBO.md).
