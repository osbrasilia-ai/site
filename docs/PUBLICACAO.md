# Como colocar o site no ar (Cloudflare Pages)

Tudo abaixo usa planos gratuitos. Faça na ordem; nada afeta o site atual até o passo 6 (troca de DNS).

## 1. Repositório no GitHub
1. Crie o repositório (sugestão: `osbrasilia-ai/site`, pode ser público — combina com transparência).
2. Nesta pasta:
   ```powershell
   git init -b main
   git add .
   git commit -m "Novo portal OSBrasília"
   git remote add origin https://github.com/osbrasilia-ai/site.git
   git push -u origin main
   ```

## 2. Cloudflare Pages
1. Crie a conta da ONG em https://dash.cloudflare.com → **Workers & Pages → Create → Pages → Connect to Git**.
2. Escolha o repositório e configure:
   - Framework preset: **Astro**
   - Build command: `npm run build`
   - Build output directory: `dist`
   - Variável `NODE_VERSION` = `22`
3. Salve. Em ~2 minutos o site estará em `https://<projeto>.pages.dev` para revisão.

## 3. Formulário de denúncia (e-mail)
1. Crie conta gratuita em https://resend.com e verifique o domínio `osbrasilia.org` (registros DNS que o Resend indicar).
2. No projeto do Cloudflare Pages → **Settings → Variables and Secrets** (Production):
   - `RESEND_API_KEY` (secret)
   - `DENUNCIA_DESTINO` = `osbrasilia@gmail.com` (aceita vários, separados por vírgula)
   - `DENUNCIA_REMETENTE` = `Site OSBrasília <site@osbrasilia.org>`
3. Republique (Deployments → Retry). Teste enviando um relato.

## 4. Login do painel /admin
O painel (Sveltia CMS) entra com conta do GitHub através de um pequeno Worker gratuito:
1. Siga https://github.com/sveltia/sveltia-cms-auth (botão *Deploy to Cloudflare Workers*).
2. Crie um **GitHub OAuth App** (Settings → Developer settings) com callback `https://<worker>.workers.dev/callback`.
3. Coloque `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` e `ALLOWED_DOMAINS=osbrasilia.org` no Worker.
4. Edite `public/admin/config.yml`: `repo:` e `base_url:` (endereço do Worker).
5. Dê acesso de escrita ao repositório apenas para as contas da Diretoria de Comunicação.

## 5. Robô de comunicação
Veja [ROBO.md](ROBO.md).

## 6. Domínio
1. No Cloudflare Pages → **Custom domains** → adicione `osbrasilia.org` e `www.osbrasilia.org`.
2. O ideal é mover o DNS do domínio para o Cloudflare (gratuito). Verifique antes onde o domínio está registrado e se há e-mails ou outros serviços usando o DNS atual.
3. Após a troca, os endereços antigos do WordPress são redirecionados automaticamente (`public/_redirects`).

## 7. Desligar o WordPress
Só depois de conferir o site novo por alguns dias: faça um backup completo na Hostinger e então cancele a hospedagem (não renove).
