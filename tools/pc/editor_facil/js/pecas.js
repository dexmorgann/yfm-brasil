/* As peças de que as telas são feitas: o caminho de uma para a outra, janelas,
 * avisos, cartas, listas e controles. */

const temMouse = matchMedia('(hover: hover) and (pointer: fine)').matches;

/* --- de uma tela para outra --------------------------------------------------- */

const TELAS = {};                 // nome -> função(argumentos, memória) que devolve os nós
const memorias = new Map();       // endereço -> o que a tela lembra: busca, filtros, rolagem
let enderecoAtual = null, pelaPagina = false, passos = 0;

const endereco = (...partes) => `#${partes.map(encodeURIComponent).join('/')}`;
function irPara(...partes) {
  const destino = endereco(...partes);
  if (location.hash === destino) return desenhar();
  pelaPagina = true;
  location.hash = destino;
}
/* Quantas telas da página ficaram para trás: zero é a primeira. */
const numeroDoPasso = () => { try { return history.state?.passo ?? -1; } catch { return -1; } };

document.addEventListener('click', e => {
  if (!e.defaultPrevented && e.target.closest?.('a[href^="#"]')) pelaPagina = true;
});
addEventListener('hashchange', () => {
  for (const aberta of document.querySelectorAll('dialog[open]')) aberta.close();
  try {
    if (numeroDoPasso() < 0) history.replaceState({passo: passos + 1}, '');
    passos = numeroDoPasso();
  } catch { /* sem histórico, o Voltar vai para a tela de cima */ }
  desenhar();
});
addEventListener('scroll', () => {
  const mem = memorias.get(enderecoAtual);
  if (mem) mem.rolagem = scrollY;
}, {passive: true});

function desenhar() {
  const agora = location.hash.length > 1 ? location.hash : '#inicio', trocou = agora !== enderecoAtual, primeira = !enderecoAtual;
  const [nome, ...argumentos] = agora.slice(1).split('/').map(decodeURIComponent), palco = $('#palco');
  const foco = !trocou && palco.contains(document.activeElement) ? document.activeElement : null;
  const trecho = foco?.matches('input:not([type]), input[type=text], input[type=search], textarea') ? [foco.selectionStart, foco.selectionEnd] : null;
  const rolagem = scrollY;
  enderecoAtual = agora;
  if (!memorias.has(agora)) memorias.set(agora, {});
  const mem = memorias.get(agora);
  let nos;
  try {
    nos = (TELAS[nome] || TELAS.inicio)(argumentos, mem);
  } catch (erro) {
    console.error(erro);
    nos = telaDeErro(erro);
  }
  palco.replaceChildren(...[nos].flat(Infinity).filter(Boolean));
  const titulo = $('h1', palco);
  document.title = titulo && nome !== 'inicio' ? `${titulo.textContent} · FM Editor` : 'FM Editor';
  marcarLugar(nome);
  if (trocou) {
    scrollTo(0, pelaPagina ? 0 : mem.rolagem || 0);
    if (!primeira && titulo) titulo.tabIndex = -1, titulo.focus({preventScroll: true});
  } else {
    scrollTo(0, rolagem);
    const mesmo = foco?.id && document.getElementById(foco.id);
    if (mesmo) {
      mesmo.focus({preventScroll: true});
      if (trecho) try { mesmo.setSelectionRange(...trecho); } catch { /* campo sem trecho */ }
    }
  }
  pelaPagina = false;
}
const telaDeErro = erro => [
  h('h1', 'Esta tela não abriu'),
  h('p', 'O seu mod continua guardado. Volte ao começo e tente de novo; se repetir, baixe o mod em "Levar para o jogo" e abra-o outra vez.'),
  h('p', h('a.botao', {href: '#inicio'}, 'Ir para o começo')),
  h('pre.erro', String(erro?.stack || erro))];

/* O topo de uma tela de dentro: a volta, o título e o que se faz nela. */
function cabeca({pai, textoDoPai, titulo, texto, acoes, figura}) {
  const daPraVoltar = numeroDoPasso() > 0;
  return h('header.cabeca',
    pai && h('a.voltar', {href: endereco(...[pai].flat()), onclick: e => { if (daPraVoltar) e.preventDefault(), history.back(); }},
      ico('voltar'), daPraVoltar ? 'Voltar' : textoDoPai),
    h('div.cabeca-linha', figura, h('div.cabeca-texto', h('h1', titulo), texto && h('p', texto)), acoes && h('div.acoes', acoes)));
}
const secao = (titulo, ...resto) => h('section.secao', titulo && h('h2', titulo), ...resto);

/* --- janelas e avisos ------------------------------------------------------------ */

const botao = (texto, ao, {icone, classe = '', ...resto} = {}) =>
  h('button.botao', {type: 'button', classe, onclick: ao, ...resto}, icone && ico(icone), h('span', texto));
const botaoIcone = (icone, rotulo, ao, extra = {}) =>
  h('button.icone', {type: 'button', 'aria-label': rotulo, title: rotulo, onclick: ao, ...extra}, ico(icone));

function abrirJanela(titulo, corpo, {pe, classe = '', aoFechar} = {}) {
  const caixa = h('dialog.janela', {classe, 'aria-label': titulo},
    h('div.janela-topo', h('h2', titulo), botaoIcone('fechar', 'Fechar', () => caixa.close())),
    h('div.janela-corpo', corpo), pe && h('div.janela-pe', pe));
  let comecouFora = false;
  caixa.addEventListener('pointerdown', e => { comecouFora = e.target === caixa; });
  caixa.addEventListener('click', e => { if (comecouFora && e.target === caixa) caixa.close(); });
  caixa.addEventListener('close', () => { caixa.remove(); aoFechar?.(); });
  document.body.append(caixa);
  caixa.showModal();
  if (temMouse) $('[data-primeiro]', caixa)?.focus();
  return caixa;
}
/* Pergunta com botões: [[texto, valor, classe]]. Fechar devolve null. */
function perguntar(titulo, texto, opcoes) {
  return new Promise(pronto => {
    let resposta = null;
    const caixa = abrirJanela(titulo, [texto].flat().map(t => typeof t === 'string' ? h('p', t) : t), {
      classe: 'pequena', aoFechar: () => pronto(resposta),
      pe: opcoes.map(([nome, valor, classe]) => botao(nome, () => { resposta = valor; caixa.close(); }, {classe}))});
  });
}
function pedirTexto(titulo, {valor = '', rotulo, dica, botao: nome = 'Pronto', maximo} = {}) {
  return new Promise(pronto => {
    let resposta = null;
    const campo = h('input', {id: 'texto-pedido', value: valor, maxlength: maximo, autocomplete: 'off', 'data-primeiro': true});
    const enviar = e => { e.preventDefault(); if (!campo.value.trim()) return campo.focus(); resposta = campo.value.trim(); caixa.close(); };
    const caixa = abrirJanela(titulo, h('form#pedido', {onsubmit: enviar}, h('label.campo', h('span', rotulo || titulo), campo), dica && h('p.dica', dica)),
      {classe: 'pequena', aoFechar: () => pronto(resposta), pe: h('button.botao.forte', {form: 'pedido'}, nome)});
  });
}

let avisoNaTela = null;
/* Um aviso que some sozinho, com um botão se `acao` vier: [texto, função]. */
function avisar(texto, acao, segundos = acao ? 7 : 4) {
  avisoNaTela?.tirar();
  const el = h('div.aviso', {role: 'status'}, h('span', texto), acao && h('button', {type: 'button', onclick: () => { el.tirar(); acao[1](); }}, acao[0]));
  el.tirar = () => { clearTimeout(el.relogio); el.remove(); };
  el.relogio = setTimeout(el.tirar, segundos * 1000);
  ([...document.querySelectorAll('dialog[open]')].pop() || document.body).append(el);
  avisoNaTela = el;
}
/* Faz a mudança e diz o que fez, com o Desfazer ao lado. */
function aplicar(frase, fazer) {
  mudar(frase, fazer);
  avisar(frase, ['Desfazer', () => { desfazer(); }]);
}

/* Um trabalho demorado com barra; `fazer(passo)` recebe quem mexe nela. */
async function comEspera(titulo, fazer) {
  const barra = h('progress', {max: 1, value: 0, 'aria-label': titulo}), texto = h('p', 'Só um instante...');
  const caixa = abrirJanela(titulo, [texto, barra], {classe: 'pequena esperando'});
  caixa.addEventListener('cancel', e => e.preventDefault());
  try {
    return await fazer(async (quanto, frase) => {
      barra.value = quanto;
      if (frase) texto.textContent = frase;
      await esperar(0);
    });
  } finally {
    caixa.close();
  }
}

/* --- cartas ------------------------------------------------------------------------ */

const quadroDe = c => c.tipo < MAGIA ? 'monstro' : ['magia', 'armadilha', 'ritual', 'equipamento'][c.tipo - MAGIA];
const fundoDaFolha = id => ({'--c': (id - 1) % COLUNAS, '--l': Math.floor((id - 1) / COLUNAS)});

/* A miniatura: a figura da pessoa, a do disco ou o símbolo do tipo. */
function mini(id, classe = '') {
  const c = carta(id), arte = c.arte && Desenhos.url(c.arte);
  return h('span.mini', {classe: `${classe} q-${quadroDe(c)} ${!arte && Figuras.tem ? 'do-disco' : ''}`, 'aria-hidden': 'true', estilo: fundoDaFolha(id)},
    arte ? h('img', {src: arte, alt: '', loading: 'lazy'}) : !Figuras.tem && ico(`t${c.tipo}`));
}
const seloDeRaridade = faixa => h('span.raridade', {classe: `r${faixa}`}, RARIDADES[faixa]);
const resumoDaCarta = c => c.magia ? TIPOS[c.tipo] : `${TIPOS[c.tipo]} · ${num(c.atk)}/${num(c.def)}`;

/* Uma carta numa lista: a parte grande é um botão ou link, e `lado` fica à
 * direita, fora dele. */
function linhaDeCarta(id, {ao, href, lado, nota, marcada, antes} = {}) {
  const c = carta(id), miolo = [antes, mini(id), h('span.linha-texto', h('b', c.nome),
    h('span.linha-sub', h('span', resumoDaCarta(c)), seloDeRaridade(c.raridade), nota && h('span.nota', nota)))];
  return h('li.linha', {classe: marcada ? 'marcada' : ''},
    href ? h('a.linha-corpo', {href}, miolo)
      : h('button.linha-corpo', {type: 'button', onclick: ao, 'aria-pressed': marcada == null ? null : String(marcada), id: `carta-${id}`}, miolo),
    lado && h('div.linha-lado', lado));
}

/* A carta inteira, como na tela de detalhes do jogo. */
function cartaInteira(id) {
  const c = carta(id), figura = h('div.carta-figura', ico(`t${c.tipo}`)), arte = c.arte && Desenhos.url(c.arte);
  const por = url => { if (url) figura.replaceChildren(h('img', {src: url, alt: '', classe: arte ? '' : 'pixel'})); };
  if (arte) por(arte);
  else if (Figuras.grandes) Figuras.grande(id).then(por);
  return h('div.carta-inteira', {classe: `q-${quadroDe(c)}`},
    h('div.carta-nome', h('span', c.nome), !c.magia && c.atributo >= 0 && h('span.atributo', {title: ATRIBUTOS[c.atributo]}, ico(`a${c.atributo}`))),
    h('div.carta-nivel', {'aria-hidden': 'true'}, c.magia ? TIPOS[c.tipo] : Array.from({length: c.nivel}, () => ico('estrela'))),
    figura,
    c.magia ? h('div.carta-pe', TIPOS[c.tipo]) : h('div.carta-pe', h('span', TIPOS[c.tipo]), h('span.carta-forca', `ATK ${num(c.atk)}`, h('i'), `DEF ${num(c.def)}`)));
}

/* --- quem joga ----------------------------------------------------------------------- */

const RETRATOS_DO_DISCO = 40;
function retrato(chave, classe = '') {
  const a = adversario(chave), foto = a?.foto && Desenhos.url(a.foto);
  const copia = a?.meu ? POR_CHAVE.get(a.copia) : a, doDisco = copia?.id || (!copia?.retrato && copia?.copia);
  const moldura = h('span.retrato', {classe, 'aria-hidden': 'true'});
  if (foto) moldura.append(h('img', {src: foto, alt: ''}));
  else if (copia?.retrato) moldura.append(h('img', {src: copia.retrato, alt: ''}));
  else if (Figuras.tem && doDisco) moldura.classList.add('do-disco'), moldura.style.setProperty('--d', doDisco);
  else moldura.append(iniciais(a?.nome || '?'));
  return moldura;
}
const iniciais = nome => nome.replace(/[^\p{L}\d ]/gu, '').split(/\s+/).filter(p => !/^(do|da|dos|de|e)$/i.test(p)).slice(0, 2).map(p => p[0]).join('').toUpperCase() || '?';

const FORCA_MAIOR = 3100;
/* Quanto ataque ele costuma ter na mão, numa barra. */
const barraDeForca = (forca, comTexto = true) => h('span.forca', {role: 'img', 'aria-label': `Força ${num(forca)}`},
  h('span.forca-trilho', h('span', {estilo: {width: `${limitar(forca / FORCA_MAIOR * 100, 2, 100)}%`}})), comTexto && h('b', num(forca)));
const adversarioDeForca = forca => ADVERSARIOS.filter(a => a.forca).reduce((a, b) => Math.abs(b.forca - forca) < Math.abs(a.forca - forca) ? b : a);

/* --- listas ----------------------------------------------------------------------------- */

/* Uma lista comprida, desenhada aos poucos enquanto se rola. */
function aosPoucos(itens, fazer, mem, {passo = 50, classe = 'lista'} = {}) {
  const lista = h('ul', {classe}), fim = h('li.mais-abaixo', {'aria-hidden': 'true'});
  let feitos = 0;
  const por = quantos => {
    const novos = itens.slice(feitos, feitos + quantos).map(fazer);
    feitos += novos.length;
    mem.quantos = feitos;
    fim.before(...novos);
    if (feitos >= itens.length) olho.disconnect(), fim.remove();
  };
  const olho = new IntersectionObserver(vistos => { if (vistos.some(v => v.isIntersecting)) por(passo); }, {rootMargin: '600px'});
  lista.append(fim);
  olho.observe(fim);
  por(Math.max(passo, mem.quantos || 0));
  return lista;
}

const ORDENS = [['numero', 'Pela ordem do jogo'], ['nome', 'De A a Z'], ['forte', 'Mais ataque'], ['fraca', 'Menos ataque'], ['defesa', 'Mais defesa'], ['rara', 'Mais raras']];
function ordenar(ids, ordem) {
  const por = {
    nome: (a, b) => nomeDaCarta(a).localeCompare(nomeDaCarta(b)), forte: (a, b) => atkDe(b) - atkDe(a) || a - b,
    fraca: (a, b) => CARTAS[a].magia - CARTAS[b].magia || atkDe(a) - atkDe(b) || a - b, defesa: (a, b) => defDe(b) - defDe(a) || a - b,
    rara: (a, b) => CARTAS[b].raridade - CARTAS[a].raridade || atkDe(b) - atkDe(a) || a - b}[ordem];
  return por ? ids.slice().sort(por) : ids;
}

/* Busca e filtros de cartas por cima de uma lista. mem guarda o que a pessoa
 * pôs; `fazer(id)` desenha cada linha; `outros` são filtros da própria tela:
 * [[valor, texto, ids => ids]]. */
function buscaDeCartas(mem, {ids = IDS, fazer, outros = [], vazio: semNada = 'Nenhuma carta com esse nome. Tente só um pedaço dele.', nomeDaBusca = 'busca'}) {
  const lugar = h('div'), quantas = h('p.quantas', {'aria-live': 'polite'});
  const mostrar = (deNovo = true) => {
    if (deNovo) mem.quantos = 0;
    let lista = typeof ids === 'function' ? ids() : ids;
    const outro = outros.find(o => o[0] === mem.outro);
    if (outro) lista = outro[2](lista);
    if (mem.tipo) lista = lista.filter(id => mem.tipo === 'monstros' ? !CARTAS[id].magia : mem.tipo === 'magias' ? CARTAS[id].magia : carta(id).tipo === Number(mem.tipo));
    if (mem.raridade) lista = lista.filter(id => CARTAS[id].raridade === Number(mem.raridade));
    lista = procurarCarta(mem.texto || '', lista);
    if (mem.ordem && mem.ordem !== 'numero') lista = ordenar(lista, mem.ordem);
    quantas.textContent = plural(lista.length, 'carta', 'cartas');
    const temFiltro = mem.tipo || mem.raridade || mem.outro;
    lugar.replaceChildren(lista.length ? aosPoucos(lista, fazer, mem) : h('div.nada', h('p', semNada),
      temFiltro && botao('Tirar os filtros', () => { mem.tipo = mem.raridade = mem.outro = ''; for (const s of filtros.querySelectorAll('select')) if (!s.dataset.ordem) s.value = ''; marcar(); mostrar(); })));
  };
  const marcar = () => { for (const s of filtros.querySelectorAll('select')) s.classList.toggle('ligado', !!s.value && s.value !== 'numero'); };
  const seletor = (chave, rotulo, opcoes, extra = {}) => h('select', {'aria-label': rotulo, ...extra, onchange: e => { mem[chave] = e.target.value; marcar(); mostrar(); }},
    opcoes.map(([valor, texto]) => h('option', {value: valor, selected: String(mem[chave] || '') === String(valor)}, texto)));
  const filtros = h('div.filtros',
    outros.length > 0 && seletor('outro', 'Mostrar', [['', 'Todas as cartas'], ...outros]),
    seletor('tipo', 'Tipo', [['', 'Todos os tipos'], ['monstros', 'Só monstros'], ['magias', 'Só magias e afins'], ...TIPOS.map((t, i) => [i, t])]),
    seletor('raridade', 'Raridade', [['', 'Toda raridade'], ...RARIDADES.map((r, i) => [i, r])]),
    seletor('ordem', 'Ordem', ORDENS, {'data-ordem': true}));
  const campo = campoDeBusca(nomeDaBusca, 'Procurar carta pelo nome', mem.texto, texto => { mem.texto = texto; mostrar(); });
  marcar();
  mostrar(false);
  return {topo: h('div.busca-de-cartas', campo, filtros, quantas), lista: lugar, mostrar};
}
function campoDeBusca(id, rotulo, valor = '', ao) {
  const campo = h('input', {id, type: 'search', placeholder: rotulo, 'aria-label': rotulo, value: valor, autocomplete: 'off', autocapitalize: 'off',
    spellcheck: 'false', enterkeyhint: 'search', oninput: () => { limpar.hidden = !campo.value; ao(campo.value); }});
  const limpar = botaoIcone('fechar', 'Limpar a busca', () => { campo.value = ''; limpar.hidden = true; ao(''); campo.focus(); });
  limpar.hidden = !valor;
  return h('div.busca', ico('busca'), campo, limpar);
}

/* A janela de escolher cartas. varias: marca quantas quiser e confirma; senão,
 * o toque já escolhe. Devolve a lista de números, ou null. */
function escolherCartas(titulo, {varias = true, ids = IDS, nota = () => '', confirmar = 'Adicionar', maximo = 99, dica} = {}) {
  return new Promise(pronto => {
    const escolhidas = new Set(), mem = {};
    let resposta = null;
    const pe = botao(confirmar, () => { resposta = [...escolhidas]; caixa.close(); }, {classe: 'forte', disabled: true});
    const contar = () => {
      pe.disabled = !escolhidas.size;
      $('span', pe).textContent = escolhidas.size ? `${confirmar} ${plural(escolhidas.size, 'carta', 'cartas')}` : confirmar;
    };
    const fazer = id => {
      const el = linhaDeCarta(id, {nota: nota(id), marcada: varias ? escolhidas.has(id) : undefined,
        antes: varias && h('span.caixinha', ico('certo')), ao: () => {
          if (!varias) { resposta = [id]; return caixa.close(); }
          if (!escolhidas.delete(id)) {
            if (escolhidas.size >= maximo) return avisar(`Dá para escolher até ${maximo}.`);
            escolhidas.add(id);
          }
          const tem = escolhidas.has(id);
          el.classList.toggle('marcada', tem);
          $('button', el).setAttribute('aria-pressed', tem);
          contar();
        }});
      return el;
    };
    const busca = buscaDeCartas(mem, {ids, fazer, nomeDaBusca: 'busca-da-escolha'});
    $('input', busca.topo).dataset.primeiro = '';
    const caixa = abrirJanela(titulo, [dica && h('p.dica', dica), busca.topo, busca.lista], {classe: 'grande', aoFechar: () => pronto(resposta), pe: varias && pe});
  });
}
const escolherUma = async (titulo, opcoes) => (await escolherCartas(titulo, {...opcoes, varias: false}))?.[0] || 0;

/* Escolher um adversário numa janela. */
function escolherAdversario(titulo, {lista = adversarios(), nota = () => ''} = {}) {
  return new Promise(pronto => {
    let resposta = null;
    const lugar = h('ul.lista');
    const mostrar = texto => {
      const pedido = simples(texto);
      lugar.replaceChildren(...lista.filter(a => simples(`${a.nome} ${a.chave}`).includes(pedido)).map(a => h('li.linha',
        h('button.linha-corpo', {type: 'button', onclick: () => { resposta = a.chave; caixa.close(); }}, retrato(a.chave),
          h('span.linha-texto', h('b', a.nome), h('span.linha-sub', nomeDaFase(a), nota(a) && h('span.nota', nota(a))))))));
    };
    const caixa = abrirJanela(titulo, [campoDeBusca('busca-de-quem', 'Procurar adversário', '', mostrar), lugar], {classe: 'grande', aoFechar: () => pronto(resposta)});
    mostrar('');
  });
}
const nomeDaFase = a => a.fase === 'seus' ? 'Seu adversário' : JOGO.fases.find(f => f[0] === a.fase)[1];

/* --- controles ------------------------------------------------------------------------------ */

let ultimoCampo = 0;
/* Um campo com nome em cima e dica embaixo; `ao(valor)` quando a pessoa termina. */
function campoDeTexto(rotulo, valor, ao, {dica, linhas, id = `campo-${++ultimoCampo}`, aoDigitar, ...resto} = {}) {
  const el = h(linhas ? 'textarea' : 'input', {id, value: valor ?? '', autocomplete: 'off', rows: linhas, onchange: () => ao(el.value),
    oninput: aoDigitar && (() => aoDigitar(el.value, el)), ...resto});
  return h('label.campo', {for: id}, h('span', rotulo), el, dica && h('small', dica));
}
function campoDeEscolha(rotulo, opcoes, valor, ao, {dica, id = `campo-${++ultimoCampo}`} = {}) {
  return h('label.campo', {for: id}, h('span', rotulo), h('select', {id, onchange: e => ao(e.target.value)},
    opcoes.map(o => h('option', {value: o[0], selected: String(o[0]) === String(valor)}, o[1]))), dica && h('small', dica));
}
/* Um número com menos e mais. */
function campoDeNumero(rotulo, valor, ao, {menor = 0, maior = 9999, passo = 1, dica, id = `campo-${++ultimoCampo}`, vazio: semValor, unidade, valorNaTela = valor == null ? '' : num(valor)} = {}) {
  const acertar = n => limitar(Math.round(n / (passo === 1 ? 1 : 10)) * (passo === 1 ? 1 : 10), menor, maior);
  const ler = () => {
    const texto = campo.value.replace(/[^\d-]/g, '');
    return texto === '' ? null : acertar(Number(texto));
  };
  const campo = h('input', {id, inputmode: menor < 0 ? 'text' : 'numeric', value: valorNaTela, placeholder: semValor, autocomplete: 'off',
    onchange: () => { const n = ler(); if (n != null) ao(n); else if (semValor != null) ao(null); else campo.value = valorNaTela; },
    onfocus: () => campo.select(),
    onkeydown: e => { if (e.key === 'ArrowUp' || e.key === 'ArrowDown') e.preventDefault(), andar(e.key === 'ArrowUp' ? passo : -passo); }});
  const andar = quanto => { const n = acertar((ler() ?? Number(semValor?.replace?.(/\D/g, '') || 0)) + quanto); campo.value = num(n); ao(n); };
  return h('div.campo', h('label', {for: id}, rotulo), h('div.numero',
    botaoIcone('menos', `Menos ${rotulo}`, () => andar(-passo), {id: `${id}-menos`}), campo, unidade && h('span.unidade', unidade),
    botaoIcone('somar', `Mais ${rotulo}`, () => andar(passo), {id: `${id}-mais`})), dica && h('small', dica));
}
function interruptor(rotulo, ligado, ao, dica) {
  return h('label.interruptor', h('input', {type: 'checkbox', role: 'switch', checked: ligado, onchange: e => ao(e.target.checked)}),
    h('span', h('b', rotulo), dica && h('small', dica)));
}
/* Uma escolha entre poucas, lado a lado: [[valor, texto]]. */
function segmentos(rotulo, opcoes, valor, ao) {
  const nome = `seg-${++ultimoCampo}`;
  return h('fieldset.segmentos', h('legend', rotulo), opcoes.map(([v, texto]) =>
    h('label', h('input', {type: 'radio', name: nome, value: v, checked: v === valor, onchange: () => ao(v)}), h('span', texto))));
}
const abas = (rotulo, lista, atual) => h('nav.abas', {'aria-label': rotulo},
  lista.map(([valor, texto, href]) => h('a', {href, 'aria-current': valor === atual ? 'page' : null}, texto)));

/* As chances em barra: quanto dos prêmios é de cada raridade. */
function composicao(pesos, {de = 'prêmios'} = {}) {
  const total = soma(pesos) || 1, porFaixa = RARIDADES.map(() => 0);
  for (const [k, w] of Object.entries(pesos)) porFaixa[CARTAS[k].raridade] += w;
  const partes = porFaixa.map((w, i) => [i, w / total * 100]).filter(p => p[1] > 0);
  const frase = p => p < 1 ? 'menos de 1%' : `${num(p)}%`;
  return h('figure.composicao', h('figcaption', `De cada 100 ${de}`),
    h('div.composicao-barra', {'aria-hidden': 'true'}, partes.map(([i, p]) => h('span', {classe: `r${i}`, title: `${RARIDADES[i]}: ${frase(p)}`, estilo: {'flex-grow': p}}))),
    h('ul', partes.map(([i, p]) => h('li', h('i', {classe: `r${i}`}), `${RARIDADES[i]} `, h('b', frase(p))))));
}

/* --- arquivos e imagens ------------------------------------------------------------------------ */

function escolherArquivo(aceita) {
  return new Promise(pronto => {
    const campo = h('input', {type: 'file', accept: aceita, hidden: true, onchange: () => { pronto(campo.files[0] || null); campo.remove(); }});
    campo.addEventListener('cancel', () => { pronto(null); campo.remove(); });
    document.body.append(campo);
    campo.click();
  });
}
/* Escolhe uma imagem e deixa enquadrar: arrastar move, a barra (ou a pinça)
 * aproxima. Devolve o PNG do tamanho pedido, ou null. */
async function escolherImagem(titulo, largura, altura) {
  const arquivo = await escolherArquivo('image/*');
  if (!arquivo) return null;
  let imagem;
  try {
    imagem = await createImageBitmap(arquivo);
  } catch {
    avisar('Não consegui abrir esta imagem. Tente uma foto JPG ou PNG.');
    return null;
  }
  return new Promise(pronto => {
    const quadro = h('canvas', {width: largura, height: altura, 'aria-label': 'Arraste para enquadrar'}), pincel = quadro.getContext('2d');
    const cobrir = Math.max(largura / imagem.width, altura / imagem.height);
    let zoom = 1, x = 0, y = 0, resposta = null;
    const dedos = new Map();
    const pintarQuadro = () => {
      const escala = cobrir * zoom, w = imagem.width * escala, a = imagem.height * escala;
      x = limitar(x, -(w - largura) / 2, (w - largura) / 2), y = limitar(y, -(a - altura) / 2, (a - altura) / 2);
      pincel.imageSmoothingQuality = 'high';
      pincel.clearRect(0, 0, largura, altura);
      pincel.drawImage(imagem, (largura - w) / 2 + x, (altura - a) / 2 + y, w, a);
    };
    const aproximar = novo => { const antes = zoom; zoom = limitar(novo, 1, 5); x *= zoom / antes, y *= zoom / antes; barra.value = zoom; pintarQuadro(); };
    const barra = h('input', {type: 'range', min: 1, max: 5, step: .01, value: 1, 'aria-label': 'Aproximar', oninput: () => aproximar(Number(barra.value))});
    const distancia = () => { const [a, b] = [...dedos.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]); };
    quadro.addEventListener('pointerdown', e => { quadro.setPointerCapture(e.pointerId); dedos.set(e.pointerId, [e.clientX, e.clientY]); });
    quadro.addEventListener('pointermove', e => {
      const antes = dedos.get(e.pointerId);
      if (!antes) return;
      const d = dedos.size === 2 ? distancia() : 0, escala = largura / quadro.clientWidth;
      dedos.set(e.pointerId, [e.clientX, e.clientY]);
      if (d) aproximar(zoom * distancia() / d);
      else x += (e.clientX - antes[0]) * escala, y += (e.clientY - antes[1]) * escala, pintarQuadro();
    });
    for (const fim of ['pointerup', 'pointercancel']) quadro.addEventListener(fim, e => dedos.delete(e.pointerId));
    quadro.addEventListener('wheel', e => { e.preventDefault(); aproximar(zoom * (e.deltaY < 0 ? 1.1 : 1 / 1.1)); }, {passive: false});
    const caixa = abrirJanela(titulo, h('div.enquadrar', quadro, h('label.campo', h('span', 'Aproximar'), barra), h('p.dica', 'Arraste a imagem para enquadrar.')), {
      aoFechar: () => pronto(resposta),
      pe: botao('Usar esta imagem', async () => { resposta = await emImagem(quadro); caixa.close(); }, {classe: 'forte'})});
    pintarQuadro();
  });
}

/* Publicada no claude.ai e aberta por um link, a página não baixa nada por
 * conta própria: pede, e a pessoa confirma. */
const peloLink = () => typeof window.claude?.use === 'function';

/* Entrega um arquivo à pessoa. Devolve '' se foi, ou por que não foi. */
async function baixar(blob, nome) {
  if (peloLink()) {
    try {
      const entrega = await window.claude.use('downloads');
      if (!entrega) return 'Aqui não dá para baixar. Abra este link no navegador, com a sua conta.';
      await entrega.save({filename: nome, data: blob});
      return '';
    } catch (erro) {
      if (erro?.code === 'declined') return 'O arquivo não foi baixado.';
      if (erro?.code === 'rate_limited') return 'Espere um pouco e toque em Baixar de novo.';
      return 'Este aplicativo não baixa arquivos. Abra este link no navegador.';
    }
  }
  const url = URL.createObjectURL(blob), link = h('a', {href: url, download: nome, hidden: true});
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
  return '';
}
