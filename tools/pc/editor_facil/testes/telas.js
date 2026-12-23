/* As telas num navegador de verdade, do jeito que a pessoa usa (Playwright):
 *
 *   node telas.js pagina.html disco.bin pontos.json mod.zip pasta [fotos]
 *
 * Percorre os caminhos no celular e no computador e olha cada tela em várias
 * larguras, clara e escura: nada pode dar erro, rolar de lado, ter letra miúda,
 * botão pequeno para o dedo ou cor que não se lê. Com "fotos", guarda uma de
 * cada tela. Sai com 77 se não há Playwright. */
const fs = require('fs'), path = require('path');
let chromium;
try { ({chromium} = require('playwright')); } catch { console.log('sem o Playwright: as telas não foram conferidas'); process.exit(77); }

const [pagina, disco, pontos, cheio, pasta, fotos] = process.argv.slice(2), ENDERECO = `file://${path.resolve(pagina)}`;
let certas = 0, erradas = 0;
const conferir = (certo, frase) => { if (certo) certas++; else erradas++, console.log('ERRADO ', frase); };
const igual = (a, b, frase) => conferir(JSON.stringify(a) === JSON.stringify(b), `${frase}: ${JSON.stringify(a)}, e não ${JSON.stringify(b)}`);

const CELULAR = {viewport: {width: 390, height: 844}, hasTouch: true, isMobile: true, userAgent: 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/130 Mobile Safari/537.36'};
const COMPUTADOR = {viewport: {width: 1280, height: 860}};

async function abrir(navegador, opcoes, nome, antes) {
  const contexto = await navegador.newContext({locale: 'pt-BR', acceptDownloads: true, ...opcoes}), p = await contexto.newPage();
  if (antes) await p.addInitScript(antes);
  p.setDefaultTimeout(4000);
  p.on('pageerror', e => conferir(false, `${nome}: erro na página: ${e.stack.split('\n').slice(0, 3).join(' | ')}`));
  p.on('console', m => { if (m.type() === 'error' && !p.recusando) conferir(false, `${nome}: ${m.text()}`); });
  await p.goto(ENDERECO);
  await p.waitForSelector('#palco h1');
  return p;
}
const ir = (p, ...partes) => p.evaluate(h => { location.hash = h; }, '#' + partes.map(encodeURIComponent).join('/')).then(() => p.waitForTimeout(60));
/* O que leva a outra tela: espera ela chegar. */
async function levar(p, acao) {
  const antes = await p.evaluate(() => enderecoAtual);
  await acao();
  await p.waitForFunction(a => enderecoAtual !== a, antes);
}
const apertar = (p, nome, onde = p) => onde.getByRole('button', {name: nome, exact: true}).first().click();
const topo = p => p.locator('#quantas').textContent();
/* O que muda depois de uma janela fechar leva um instante. */
async function ficar(ler, valor, frase) {
  let agora = await ler();
  for (let vez = 0; vez < 40 && agora !== valor; vez++) await new Promise(r => setTimeout(r, 50)), agora = await ler();
  igual(agora, valor, frase);
}
const titulo = p => p.locator('#palco h1').textContent();
const aviso = p => p.locator('.aviso span').first().textContent();
const janela = p => p.locator('dialog[open]').last();
/* Uma foto de 600x400 em que cada ponto tem uma cor (BMP, que não precisa de compressão). */
const foto = path.join(pasta, 'foto.bmp');
function fazerFoto() {
  const [largura, altura] = [600, 400], b = Buffer.alloc(54 + largura * altura * 3);
  b.write('BM');
  for (const [em, n] of [[2, b.length], [10, 54], [14, 40], [18, largura], [22, altura], [26, 1 | 24 << 16]]) b.writeUInt32LE(n, em);
  for (let y = 0, em = 54; y < altura; y++) for (let x = 0; x < largura; x++, em += 3) b[em] = x * 255 / largura, b[em + 1] = y * 255 / altura, b[em + 2] = 128;
  fs.writeFileSync(foto, b);
}
/* Escolhe um arquivo na janela do sistema. */
async function comArquivo(p, arquivo, abrirJanela) {
  const [escolha] = await Promise.all([p.waitForEvent('filechooser'), abrirJanela()]);
  await escolha.setFiles(arquivo);
}

/* --- os caminhos ------------------------------------------------------------------ */

async function premiosNoCelular(navegador) {
  const p = await abrir(navegador, CELULAR, 'prêmios');
  igual(await topo(p), 'nada mudou', 'mod novo');
  await p.fill('#busca-de-tudo', 'kaiba');
  await levar(p, () => p.locator('.achado', {hasText: 'Kaiba'}).first().tap());
  igual(await titulo(p), 'Kaiba', 'a busca leva ao adversário');
  const primeira = p.locator('.linha').first(), nome = await primeira.locator('b').first().textContent(), antes = await primeira.locator('.chance').textContent();
  await primeira.locator('.linha-corpo').tap();
  igual(await janela(p).locator('h2').first().textContent(), nome, 'a janela é a da carta tocada');
  await janela(p).locator('.escolha').first().tap();
  const depois = await janela(p).locator('.grande b').textContent();
  conferir(depois !== antes, `a chance mudou de ${antes} para ${depois}`);
  await janela(p).locator('.interruptor').tap();
  igual(await p.evaluate(n => ['pow', 'tec', 'bcd'].map(q => emPalavras(pesosDe('Kaiba', q)[cartaNomeada(n)])), nome), [depois, depois, depois], 'a mesma chance nas três vitórias');
  await apertar(p, 'Pronto', janela(p));
  igual(await topo(p), '1 mudança', 'o topo conta');
  await p.tap('#desfazer');
  await p.tap('#desfazer');
  igual(await topo(p), 'nada mudou', 'desfazer volta tudo');
  await p.tap('#refazer');
  igual(await topo(p), '1 mudança', 'refazer traz de volta');

  await apertar(p, 'Adicionar cartas');
  await janela(p).locator('input[type=search]').fill('kuriboh');
  await janela(p).locator('.linha-corpo').first().tap();
  await apertar(p, 'Adicionar 1 carta', janela(p));
  await ficar(() => aviso(p), 'Kaiba agora dá Kuriboh.', 'o aviso diz o que entrou');
  await p.fill('#busca', 'kuriboh');
  igual(await p.locator('#palco .linha b').first().textContent(), 'Kuriboh', 'e a carta está na lista');

  await levar(p, () => p.locator('.abas a', {hasText: 'Deck'}).tap());
  const forca = await p.locator('.placar b').textContent();
  await p.locator('label', {hasText: 'Sempre as mesmas 40'}).tap();
  await p.locator('.linha .contador button').last().tap();
  conferir((await p.locator('.dica.atencao').first().textContent()).startsWith('41 de 40 cartas'), 'o deck passa de 40');
  await levar(p, () => p.tap('#levar'));
  conferir(await p.locator('#baixar').isDisabled(), 'com 41 cartas, não se baixa');
  await p.locator('.pendencia button').first().tap();
  conferir(await p.locator('#baixar').isEnabled(), 'acertado, já se baixa');
  await ir(p, 'adversario', 'Kaiba', 'deck');
  const [a, b] = [forca, await p.locator('.placar b').textContent()].map(t => Number(t.replace(/\D/g, '')));
  conferir(Math.abs(a - b) < a * .04, `fixar o deck guarda a força: ${a} e ${b}`);

  await levar(p, () => p.locator('.abas a', {hasText: 'Quem é'}).tap());
  await p.fill('#nome-dele', 'Seto K.');
  await p.locator('#nome-dele').blur();
  igual(await titulo(p), 'Seto K.', 'o nome novo vale na hora');
  await comArquivo(p, foto, () => apertar(p, 'Escolher uma foto'));
  await janela(p).locator('canvas').waitFor();
  const cor = () => janela(p).locator('canvas').evaluate(c => [...c.getContext('2d').getImageData(8, 8, 1, 1).data].join());
  const inteira = await cor();
  await janela(p).locator('input[type=range]').evaluate(r => { r.value = 3; r.dispatchEvent(new Event('input')); });
  const perto = await cor(), caixa = await janela(p).locator('canvas').boundingBox();
  await p.mouse.move(caixa.x + 60, caixa.y + 60);
  await p.mouse.down();
  await p.mouse.move(caixa.x + 160, caixa.y + 150, {steps: 4});
  await p.mouse.up();
  conferir(inteira !== perto && perto !== await cor(), 'aproximar e arrastar mexem no quadro');
  await apertar(p, 'Usar esta imagem', janela(p));
  await p.locator('.cabeca .retrato img').waitFor();
  const lado = await p.locator('.cabeca .retrato img').evaluate(async i => { await i.decode(); return [i.naturalWidth, i.naturalHeight]; });
  igual(lado, [256, 256], 'a foto sai no tamanho certo');

  /* Fechar e voltar: tudo continua aqui. */
  const conta = await topo(p);
  await p.waitForTimeout(600);
  await p.reload();
  await p.locator('.cabeca .retrato img').waitFor();
  igual([await topo(p), await titulo(p)], [conta, 'Seto K.'], 'a página fechada e aberta de novo');
  await p.context().close();
}

async function criarNoComputador(navegador) {
  const p = await abrir(navegador, {...COMPUTADOR, colorScheme: 'dark'}, 'criar');
  await levar(p, () => p.click('a.caminho[href="#criar"]'));
  await apertar(p, 'Criar o adversário');
  igual(await aviso(p), 'Falta o nome dele.', 'sem nome não cria');
  await p.fill('#nome-dele', 'Rei das Trevas');
  await p.locator('#nome-dele').blur();
  await p.click('#tipo-2');
  await p.locator('#forca-do-deck').evaluate(r => { r.value = 1700; r.dispatchEvent(new Event('input')); r.dispatchEvent(new Event('change')); });
  await p.locator('label', {hasText: 'No torneio'}).click();
  await p.selectOption('#antes-de', 'Shadi');
  await p.fill('#fala-antes', 'Ninguém sai daqui.\n\nPrepare-se!');
  await p.locator('#fala-antes').blur();
  igual(await p.locator('.falas').first().locator('.fala').count(), 2, 'duas falas, duas telas');
  await levar(p, () => apertar(p, 'Criar o adversário'));
  igual(await titulo(p), 'Rei das Trevas', 'vai para o deck dele');
  const forca = Number((await p.locator('.placar b').textContent()).replace(/\D/g, ''));
  conferir(Math.abs(forca - 1700) < 120, `com a força pedida: ${forca}`);
  await ir(p, 'adversarios');
  const ordem = await p.locator('.pessoa-texto > b').evaluateAll(l => l.map(e => e.textContent));
  igual(ordem[ordem.indexOf('Rei das Trevas') + 1], 'Shadi', 'na fila, logo antes de quem se escolheu');

  /* Uma carta. */
  await ir(p, 'cartas');
  await p.fill('#busca', 'kuriboh');
  await levar(p, () => p.locator('.linha a').first().click());
  await p.fill('#carta-atk', '1234');
  await p.locator('#carta-atk').blur();
  igual(await p.locator('#carta-atk').inputValue(), '1.230', 'o ataque anda de dez em dez');
  await p.click('#carta-atk-mais');
  igual(await p.locator('.carta-forca').textContent(), 'ATK 1.330DEF 200', 'a carta mostra o ataque novo');
  await p.fill('#carta-texto', 'Uma bolinha de pelo que cansou de apanhar e agora bate de volta em quem passar pela frente dela, sem dó nem piedade, todos os dias, faça chuva ou faça sol.');
  await p.locator('#carta-texto').blur();
  conferir(await p.locator('.texto-no-jogo .fora').count() > 0 && /cabem 8/.test(await p.locator('small.atencao').textContent()), 'o texto comprido avisa');

  /* Uma fusão, a partir do que a carta já faz. */
  await levar(p, () => p.locator('a.botao', {hasText: 'O que funde com ela'}).click());
  conferir(/^O que nasce de Kuriboh/.test(await p.locator('.secao h2').last().textContent()), 'a exploração abre na carta');
  await ir(p, 'carta', '4');
  await levar(p, () => p.locator('a.botao', {hasText: 'O que funde com ela'}).click());
  const CARTA_4 = await p.evaluate(() => nomeDaCarta(4)), nasce = p.locator('.secao .linha').first(), filho = await nasce.locator('b').textContent();
  await nasce.locator('button').click();
  const par = await janela(p).locator('.linha b').first().textContent();
  await janela(p).locator('.linha button').first().click();
  igual(await p.locator('.resultado .dica').textContent(), `Hoje nasce ${filho}.`, 'o par escolhido diz o que nasce hoje');
  await p.click('#casa-r');
  await janela(p).locator('input[type=search]').fill('meteor b');
  await janela(p).locator('.linha button').first().click();
  await apertar(p, 'Guardar a fusão');
  conferir((await p.locator('.receita').first().textContent()).startsWith(`${CARTA_4} + ${par}`), 'a fusão fica na lista');

  /* O disco: as figuras aparecem, com as cores certas. */
  await ir(p, 'figuras');
  await comArquivo(p, disco, () => apertar(p, 'Abrir o disco'));
  await p.waitForFunction(() => document.documentElement.classList.contains('com-figuras'), null, {timeout: 30000});
  await p.waitForSelector('.amostra');
  const esperadas = JSON.parse(fs.readFileSync(pontos)), lidas = await p.evaluate(async pedidos => {
    const ler = async (url, x, y) => {
      const i = await createImageBitmap(await (await fetch(url)).blob()), c = Object.assign(document.createElement('canvas'), {width: i.width, height: i.height}).getContext('2d');
      c.drawImage(i, 0, 0);
      return [...c.getImageData(x, y, 1, 1).data.slice(0, 3)];
    };
    const saida = [];
    for (const [que, n, x, y] of pedidos) saida.push(que === 'grande' ? await ler(await Figuras.grande(n), x, y)
      : que === 'mini' ? await ler(Figuras.folha, (n - 1) % COLUNAS * 40 + x, Math.floor((n - 1) / COLUNAS) * 32 + y) : await ler(Figuras.retratos, n * 48 + x, y));
    return saida;
  }, esperadas.map(e => e.slice(0, 4)));
  igual(lidas, esperadas.map(e => e[4]), 'as cores das figuras');
  await ir(p, 'carta', '1');
  await p.locator('.carta-figura img').waitFor();
  await ir(p, 'ritual', '670');
  igual(await p.locator('.escolhidas li').count(), 4, 'a receita do ritual');
  await p.locator('.escolhidas button').first().click();
  await apertar(p, 'Qualquer um de um tipo');
  await apertar(p, 'Fada', janela(p));
  await ficar(() => p.locator('.escolhidas b').nth(2).textContent(), 'Qualquer Fada', 'um tributo pode ser qualquer um de um tipo');
  await p.reload();
  await p.waitForFunction(() => document.documentElement.classList.contains('com-figuras'));
  await comArquivo(p, pagina, async () => { await ir(p, 'figuras'); await apertar(p, 'Ler outro disco'); });
  conferir(/não é uma imagem de disco/.test(await aviso(p)), 'um arquivo que não é disco é recusado com uma frase');

  /* O arquivo do mod, baixado e aberto em outro navegador. */
  await ir(p, 'levar');
  await p.fill('#mod-nome', 'Mod da tela');
  await p.locator('#mod-nome').blur();
  const [baixado] = await Promise.all([p.waitForEvent('download'), p.click('#baixar')]), arquivo = path.join(pasta, baixado.suggestedFilename());
  await baixado.saveAs(arquivo);
  igual(baixado.suggestedFilename(), 'mod-da-tela.zip', 'o nome do arquivo');
  const lista = () => [...document.querySelectorAll('.secao .lista a b')].map(e => e.textContent);
  const daqui = await p.evaluate(lista), q = await abrir(navegador, CELULAR, 'abrir');
  await ir(q, 'mais');
  await comArquivo(q, arquivo, () => apertar(q, 'Abrir um mod'));
  await q.waitForFunction(() => location.hash === '#levar');
  igual(await q.evaluate(lista), daqui, 'o mod aberto em outro aparelho tem as mesmas mudanças');
  await ir(q, 'mais');
  q.recusando = true;
  await comArquivo(q, foto, () => apertar(q, 'Abrir um mod'));
  await apertar(q, 'Abrir', janela(q));
  await q.locator('dialog[open] h2', {hasText: 'Este arquivo não abriu'}).waitFor();
  await Promise.all([p, q].map(x => x.context().close()));
}

/* Aberta por um link do claude.ai, a página pede para entregar o arquivo. */
async function peloLinkDoClaude(navegador) {
  for (const [aparelho, nome] of [[CELULAR, 'link no celular'], [COMPUTADOR, 'link no computador']]) {
    const p = await abrir(navegador, aparelho, nome, () => {
      window.recusa = null;
      window.claude = {use: async qual => qual !== 'downloads' || window.recusa === 'sem' ? null : {save: async ({filename, data}) => {
        if (window.recusa) throw {code: window.recusa, message: 'x'};
        window.pedido = [filename, String.fromCharCode(...new Uint8Array(await data.arrayBuffer()).slice(0, 2)), data.size > 200];
        return {status: 'saved'};
      }}};
    });
    await p.locator('.ideia').first().click();
    await apertar(p, 'Aplicar', janela(p));
    await p.locator('.aviso button').waitFor({timeout: 20000});
    await ir(p, 'levar');
    for (const fora of ['Compartilhar', 'Gravar direto na pasta de mods']) igual(await p.getByRole('button', {name: fora}).count(), 0, `${nome}: sem ${fora}`);
    const recado = async (recusa, esperado) => {
      await p.evaluate(r => { window.recusa = r; }, recusa);
      await p.click('#baixar');
      await ficar(() => aviso(p), esperado, `${nome}: ${recusa || 'baixou'}`);
    };
    await recado(null, 'meu-mod.zip foi para os seus downloads.');
    igual(await p.evaluate(() => window.pedido), ['meu-mod.zip', 'PK', true], `${nome}: o arquivo entregue`);
    await recado('declined', 'O arquivo não foi baixado.');
    await recado('rate_limited', 'Espere um pouco e toque em Baixar de novo.');
    await recado('host_unavailable', 'Este aplicativo não baixa arquivos. Abra este link no navegador.');
    await recado('sem', 'Aqui não dá para baixar. Abra este link no navegador, com a sua conta.');
    await p.context().close();
  }
}

async function ideiasProntas(navegador) {
  const p = await abrir(navegador, CELULAR, 'ideias'), quantas = await p.locator('.ideia').count();
  igual(quantas, 6, 'as ideias prontas');
  for (let i = 0; i < quantas; i++) {
    await ir(p, 'inicio');
    const nome = await p.locator('.ideia b').nth(i).textContent();
    await p.locator('.ideia').nth(i).tap();
    await apertar(p, 'Aplicar', janela(p));
    await p.locator('.aviso button').waitFor({timeout: 20000});
    conferir(await topo(p) !== 'nada mudou', `${nome} mudou alguma coisa`);
  }
  await ir(p, 'levar');
  conferir(await p.locator('#baixar').isEnabled(), 'com todas as ideias, o mod ainda se baixa');
  await ir(p, 'regras');
  await p.locator('label', {hasText: 'Floresta'}).tap();
  await p.tap('#bonus-0-mais');
  await p.fill('#regra-vida', '12000');
  await p.locator('#regra-vida').blur();
  igual(await p.evaluate(() => [Object.keys(P.regras.campos).length, P.regras.vida]), [1, 12000], 'as regras guardam o que se escreveu');
  await ir(p, 'equipamento', '657');
  await p.tap('#serve-0');
  igual(await p.locator('#serve-0').getAttribute('aria-pressed') !== null, true, 'o equipamento muda por tipo');
  await ir(p, 'inicial');
  await p.locator('.contador button').last().tap();
  await apertar(p, 'Cortar para 40');
  conferir((await p.locator('.painel .dica').first().textContent()).startsWith('40 de 40'), 'o deck inicial volta a 40');
  await ir(p, 'mais');
  await apertar(p, 'Começar outro mod');
  await apertar(p, 'Começar do zero', janela(p));
  await ficar(() => topo(p), 'nada mudou', 'mod vazio');
  await p.context().close();
}

/* --- cada tela, em cada largura ------------------------------------------------------ */

const ROTAS = ['inicio', 'adversarios', 'adversarios/deck', 'adversario/Kaiba/premios', 'adversario/Kaiba/premios/bcd', 'adversario/Simon Muran/deck', 'adversario/Kaiba/quem',
  'adversario/grande-torneio:mokuba/quem', 'adversario/grande-torneio:yugi/premios', 'adversario/grande-torneio:kisara/quem', 'criar', 'cartas', 'cartas/sem-dono', 'carta/1', 'carta/735', 'carta/743', 'carta/778', 'carta/782', 'carta/657', 'carta/670', 'fusoes', 'mais', 'equipamentos', 'equipamento/657', 'equipamento/778', 'rituais', 'ritual/670', 'ritual/772', 'inicial', 'regras', 'figuras', 'ajuda', 'levar'];
/* As janelas: [tela, o que se aperta]. */
const JANELAS = [['adversario/Kaiba/premios', '.linha .linha-corpo'], ['adversario/Kaiba/premios', '.acoes-da-lista button:first-child'], ['adversario/Kaiba/premios', '.acoes-da-lista button:last-child'],
  ['adversario/Kaiba/deck', '.linha .linha-corpo'], ['carta/1', '.acoes-da-lista button:first-child'], ['inicio', '.ideia'], ['inicio', '#mod'], ['adversario/Kaiba/quem', '.foto button']];

function olhar() {
  const raiz = [...document.querySelectorAll('dialog[open]')].pop() || document.body, faltas = new Set(), pincel = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
  const cor = texto => { pincel.clearRect(0, 0, 1, 1); pincel.fillStyle = texto; pincel.fillRect(0, 0, 1, 1); return [...pincel.getImageData(0, 0, 1, 1).data]; };
  const luz = c => { const [r, g, b] = c.map(v => { v /= 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
  const quem = el => `${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ''}${typeof el.className === 'string' && el.className ? `.${el.className.trim().split(/\s+/).join('.')}` : ''} "${(el.textContent || el.getAttribute('aria-label') || '').trim().slice(0, 30)}"`;
  const some = el => !el.checkVisibility({opacityProperty: true, visibilityProperty: true, contentVisibilityAuto: true});
  /* A cor lisa atrás de um elemento, ou null se há um desenho no caminho. */
  const fundo = el => {
    const camadas = [];
    for (let e = el; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.backgroundImage !== 'none' || e.matches('.capa')) return null;
      const c = cor(s.backgroundColor);
      if (c[3]) camadas.push(c);
      if (c[3] === 255) break;
    }
    return camadas.reverse().reduce((atras, c) => atras.map((v, i) => v + (c[i] - v) * c[3] / 255), [255, 255, 255]);
  };
  if (document.documentElement.scrollWidth > innerWidth) faltas.add(`rola de lado: ${document.documentElement.scrollWidth} em ${innerWidth}`);
  const textos = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT);
  while (textos.nextNode()) {
    const no = textos.currentNode, el = no.parentElement;
    if (!no.data.trim() || ['SCRIPT', 'STYLE', 'OPTION', 'TEMPLATE', 'TITLE'].includes(el.tagName) || some(el) || el.closest('svg') || el.clientWidth === 1) continue;
    const s = getComputedStyle(el), tamanho = parseFloat(s.fontSize);
    if (tamanho < 13) faltas.add(`letra de ${tamanho}px: ${quem(el)}`);
    const trecho = document.createRange();
    trecho.selectNodeContents(no);
    const linhas = new Set([...trecho.getClientRects()].map(r => Math.round(r.top))).size;
    if (linhas > 2 && no.data.trim().length / linhas < 8) faltas.add(`espremido em ${linhas} linhas: ${quem(el)}`);
    if (el.closest(':disabled, [aria-hidden=true]')) continue;
    const f = fundo(el);
    if (!f) continue;
    const c = cor(s.color), [a, b] = [luz(c.slice(0, 3).map((v, i) => f[i] + (v - f[i]) * c[3] / 255)), luz(f)], contraste = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
    if (contraste < (tamanho >= 24 || tamanho >= 18.6 && s.fontWeight >= 700 ? 3 : 4.5)) faltas.add(`contraste ${contraste.toFixed(2)}: ${quem(el)}`);
  }
  for (const el of raiz.querySelectorAll('a[href], button, input, select, textarea, summary, label:has(input)')) {
    if (some(el) || el.closest('[hidden]')) continue;
    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    if (!r.width || r.width < 2 || el.matches('label input')) continue;
    if (s.display === 'inline' || el.matches('.solto')) continue;       // um link no meio da frase
    if (r.height < 43.5 || r.width < 43.5) faltas.add(`alvo de ${Math.round(r.width)}x${Math.round(r.height)}: ${quem(el)}`);
    if ((r.right > innerWidth + 1 || r.left < -1) && !el.closest('.filtros')) faltas.add(`fora da tela: ${quem(el)}`);
    if (el.matches('input:not([type=range]):not([type=checkbox]):not([type=radio]), select, textarea') && parseFloat(s.fontSize) < 16) faltas.add(`campo com letra de ${s.fontSize}: ${quem(el)}`);
    if (!(el.textContent.trim() || el.getAttribute('aria-label') || el.labels?.length || el.title)) faltas.add(`sem nome: ${quem(el)}`);
  }
  for (const el of raiz.querySelectorAll('button span, a span, a b, h1, h2, legend, .botao')) {
    if (some(el) || getComputedStyle(el).textOverflow === 'ellipsis' || el.closest('.retrato, .mini, .forca')) continue;
    if (el.scrollWidth > el.clientWidth + 1 && getComputedStyle(el).display !== 'inline' && getComputedStyle(el).overflowX !== 'visible') faltas.add(`texto cortado: ${quem(el)}`);
  }
  const ids = [...document.querySelectorAll('[id]')].map(e => e.id), repetidos = ids.filter((id, i) => ids.indexOf(id) !== i);
  if (repetidos.length) faltas.add(`id repetido: ${[...new Set(repetidos)].slice(0, 4)}`);
  return [...faltas];
}

async function varrer(navegador, largura, tema) {
  const celular = largura < 700, p = await abrir(navegador, {viewport: {width: largura, height: celular ? 780 : 860}, hasTouch: celular, isMobile: celular, colorScheme: tema}, `${largura} ${tema}`);
  await ir(p, 'mais');
  await comArquivo(p, cheio, () => apertar(p, 'Abrir um mod'));
  await p.waitForFunction(() => location.hash === '#levar');
  const ver = async (nome, n) => {
    const faltas = await p.evaluate(olhar);
    for (const falta of faltas) conferir(false, `${nome} em ${largura} ${tema === 'dark' ? 'escuro' : 'claro'}: ${falta}`);
    if (!faltas.length) certas++;
    if (fotos) await p.screenshot({path: path.join(pasta, `${largura}-${tema}-${String(n).padStart(2, '0')}-${nome.replace(/[^\w-]+/g, '_')}.png`)});
  };
  let n = 0;
  for (const rota of ROTAS) {
    await ir(p, ...rota.split('/'));
    conferir(!/não abriu|não existe|não está mais/.test(await titulo(p)), `${rota} abre`);
    await ver(rota, n++);
  }
  for (const [rota, botao] of JANELAS) {
    await ir(p, ...rota.split('/'));
    await p.locator(botao).first().click();
    await janela(p).waitFor().catch(() => {});
    if (await p.locator('dialog[open]').count()) await ver(`${rota} (janela ${botao})`, n++);
    else if (botao !== '.foto button') conferir(false, `${rota}: ${botao} não abriu janela`);
    await p.keyboard.press('Escape');
  }
  await p.context().close();
}

(async () => {
  fazerFoto();
  const navegador = await chromium.launch();
  const caminhos = [premiosNoCelular, criarNoComputador, ideiasProntas, peloLinkDoClaude].map(f => [f.name, () => f(navegador)]);
  const larguras = [[360, 'light'], [360, 'dark'], [720, 'light'], [1280, 'light'], [1280, 'dark']].map(([l, t]) => [`varredura ${l} ${t}`, () => varrer(navegador, l, t)]);
  const fila = [...caminhos, ...larguras], correr = async () => {
    for (let vez = fila.shift(); vez; vez = fila.shift()) await vez[1]().catch(e => conferir(false, `${vez[0]} parou: ${e.message.split('\n').slice(0, 6).join(' | ')}\n${e.stack.split('\n').filter(l => l.includes('telas.js')).slice(0, 2).join('\n')}`));
  };
  await Promise.all([correr(), correr(), correr(), correr()]);
  await navegador.close();
  console.log(`telas: ${certas} conferências certas, ${erradas} erradas`);
  process.exit(erradas ? 1 : 0);
})();
