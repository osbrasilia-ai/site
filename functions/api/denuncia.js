/**
 * Cloudflare Pages Function — recebe o formulário de /denuncie/ e envia por e-mail.
 * Rota: POST /api/denuncia
 *
 * Variáveis de ambiente (Cloudflare Pages → Settings → Variables and Secrets):
 *   RESEND_API_KEY      chave da API do Resend (https://resend.com), plano gratuito: 3.000 e-mails/mês
 *   DENUNCIA_DESTINO    e-mail que recebe os relatos (ex.: osbrasilia@gmail.com)
 *   DENUNCIA_REMETENTE  remetente verificado no Resend (ex.: "Site OSBrasília <site@osbrasilia.org>")
 *
 * Nenhum dado é gravado no site ou em banco de dados: o relato vai apenas para o e-mail de destino.
 * O IP de quem envia NÃO é incluído na mensagem, para preservar denúncias anônimas.
 */

const LIMITES = { tipo: 20, orgao: 300, relato: 8000, sugestao: 3000, nome: 200, contato: 200 };

const escapar = (s) =>
  String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

const voltar = (request, caminho) => Response.redirect(new URL(caminho, request.url).toString(), 303);

export async function onRequestPost({ request, env }) {
  let form;
  try {
    form = await request.formData();
  } catch {
    return voltar(request, '/denuncie/erro/');
  }

  // Armadilha para robôs: campo invisível preenchido = spam. Fingimos sucesso.
  if ((form.get('site_url') ?? '').toString().trim() !== '') return voltar(request, '/denuncie/obrigado/');

  const dados = {};
  for (const [campo, max] of Object.entries(LIMITES)) {
    dados[campo] = (form.get(campo) ?? '').toString().trim().slice(0, max);
  }
  if (!dados.orgao || !dados.relato) return voltar(request, '/denuncie/erro/');
  if (!['Denúncia', 'Elogio'].includes(dados.tipo)) dados.tipo = 'Denúncia';

  if (!env.RESEND_API_KEY || !env.DENUNCIA_DESTINO || !env.DENUNCIA_REMETENTE) {
    console.error('Formulário de denúncia sem configuração de e-mail.');
    return voltar(request, '/denuncie/erro/');
  }

  const linhas = [
    ['Tipo', dados.tipo],
    ['Órgão / empresa / pessoa', dados.orgao],
    ['Relato', dados.relato],
    ['Sugestões', dados.sugestao || '—'],
    ['Nome', dados.nome || 'Anônimo'],
    ['Contato', dados.contato || 'Não informado'],
  ];
  const html =
    `<h2>${escapar(dados.tipo)} recebida pelo site</h2>` +
    linhas.map(([k, v]) => `<p><strong>${escapar(k)}:</strong><br>${escapar(v).replace(/\n/g, '<br>')}</p>`).join('');
  const texto = linhas.map(([k, v]) => `${k}:\n${v}`).join('\n\n');

  const resposta = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { Authorization: `Bearer ${env.RESEND_API_KEY}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({
      from: env.DENUNCIA_REMETENTE,
      to: env.DENUNCIA_DESTINO.split(',').map((s) => s.trim()),
      subject: `[Site] ${dados.tipo}: ${dados.orgao.slice(0, 80)}`,
      html,
      text: texto,
    }),
  });

  if (!resposta.ok) {
    console.error('Falha ao enviar e-mail de denúncia', resposta.status, await resposta.text());
    return voltar(request, '/denuncie/erro/');
  }
  return voltar(request, '/denuncie/obrigado/');
}

export const onRequestGet = ({ request }) => voltar(request, '/denuncie/');
