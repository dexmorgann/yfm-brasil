/* Liga tudo: o topo, os atalhos do teclado, soltar um arquivo na página e a
 * primeira tela. */

/* Em que item do menu cada tela mora. */
const MORA_EM = {adversario: 'adversarios', criar: 'adversarios', carta: 'cartas', equipamento: 'mais', equipamentos: 'mais', ritual: 'mais', rituais: 'mais',
  inicial: 'mais', regras: 'mais', figuras: 'mais', ajuda: 'mais'};
function marcarLugar(nome) {
  const lugar = MORA_EM[nome] || nome;
  for (const link of document.querySelectorAll('#menu a')) {
    if (link.dataset.lugar === lugar) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
  if (nome === 'levar') $('#levar').setAttribute('aria-current', 'page');
  else $('#levar').removeAttribute('aria-current');
}
function atualizarTopo() {
  const quantas = mudancas().length;
  $('#nome-do-mod').textContent = P.info.nome;
  $('#quantas').textContent = quantas ? plural(quantas, 'mudança', 'mudanças') : 'nada mudou';
  for (const [id, lista, frase] of [['desfazer', desfeitos, 'Desfazer'], ['refazer', refeitos, 'Refazer']]) {
    const ultimo = lista[lista.length - 1], botaoDoTopo = $(`#${id}`);
    botaoDoTopo.disabled = !ultimo;
    botaoDoTopo.title = ultimo ? `${frase}: ${ultimo.titulo}` : frase;
  }
}

$('#desfazer').addEventListener('click', () => { const que = desfazer(); if (que) avisar(`Desfeito: ${que}`); });
$('#refazer').addEventListener('click', () => { const que = refazer(); if (que) avisar(`Refeito: ${que}`); });
$('#mod').addEventListener('click', async () => {
  const nome = await pedirTexto('Nome do seu mod', {valor: P.info.nome, maximo: 60, dica: 'É o nome que aparece no menu Mods do jogo.'});
  if (nome) mudar('Nome do mod', p => { if (p.info.id === apelido(p.info.nome) || p.info.id === 'meu-mod') p.info.id = apelido(nome); p.info.nome = nome; });
});
document.addEventListener('keydown', e => {
  const escrevendo = e.target.closest?.('input, textarea, select');
  if ((e.ctrlKey || e.metaKey) && !e.altKey && !escrevendo && 'zyZY'.includes(e.key)) {
    e.preventDefault();
    (e.key.toLowerCase() === 'y' || e.shiftKey ? $('#refazer') : $('#desfazer')).click();
  } else if (e.key === '/' && !escrevendo && !$('dialog[open]')) {
    const busca = $('#palco input[type=search]');
    if (busca) e.preventDefault(), busca.focus();
  }
});
/* Soltar um .zip abre o mod; soltar um .bin lê as figuras. */
addEventListener('dragover', e => { if ([...e.dataTransfer?.types || []].includes('Files')) e.preventDefault(); });
addEventListener('drop', e => {
  const arquivo = e.dataTransfer?.files[0];
  if (!arquivo) return;
  e.preventDefault();
  if (/\.(zip|json)$/i.test(arquivo.name)) abrirArquivoDeMod(arquivo);
  else if (/\.(bin|iso|img)$/i.test(arquivo.name)) abrirDisco(arquivo);
});

aoMudar(() => { atualizarTopo(); desenhar(); });
(async () => {
  try { history.scrollRestoration = 'manual'; if (numeroDoPasso() < 0) history.replaceState({passo: 0}, ''); passos = numeroDoPasso(); } catch { /* segue sem histórico */ }
  lerGuardado();
  atualizarTopo();
  desenhar();
  /* As figuras e os desenhos chegam depois: a página já serve sem eles. */
  await Promise.all([Figuras.carregar(), Desenhos.carregar()]);
  desenhar();
})();
