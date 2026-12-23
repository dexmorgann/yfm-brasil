/* O começo: a busca de tudo, os caminhos, o que já mudou e as ideias prontas. */

const CAMINHOS = [
  ['premio', 'Prêmios (drops)', 'Que cartas cada adversário dá, e com que chance', ['adversarios', 'premios']],
  ['cartas', 'Decks', 'Com que cartas cada adversário joga', ['adversarios', 'deck']],
  ['novo', 'Criar adversário', 'Nome, foto, força, deck e lugar no torneio', ['criar']],
  ['carta', 'Cartas', 'Nome, texto, ataque, figura e senha', ['cartas']],
  ['fusao', 'Fusões', 'O que nasce quando duas cartas se juntam', ['fusoes']],
  ['regra', 'Regras do jogo', 'Vida, starchips, cópias e bônus', ['regras']]];

/* O que a busca acha além de cartas e adversários. */
const ATALHOS = [
  ['Regras do jogo', 'regra', ['regras'], 'vida lp pontos starchips moedas copias bonus campo terreno espadas luz'],
  ['Equipamentos', 'equipar', ['equipamentos'], 'equipamento equipar equip bonus ataque arma'],
  ['Rituais', 't22', ['rituais'], 'ritual tributo invocar sacrificio'],
  ['Deck inicial', 'cartas', ['inicial'], 'deck inicial comeco novo jogo primeiras cartas'],
  ['Fusões', 'fusao', ['fusoes'], 'fusao fusoes fundir juntar'],
  ['Criar adversário', 'novo', ['criar'], 'criar novo adversario oponente duelista rival'],
  ['Figuras do disco', 'disco', ['figuras'], 'figura imagem desenho disco bin arte foto'],
  ['Levar para o jogo', 'levar', ['levar'], 'baixar exportar salvar zip instalar levar jogo celular'],
  ['Abrir um mod', 'abrir', ['mais'], 'abrir mod importar carregar zip json'],
  ['Ajuda', 'ajuda', ['ajuda'], 'ajuda duvida como raridade pow tec']];

function buscaDeTudo(mem) {
  const lugar = h('ul.achados', {'aria-label': 'Resultados'});
  const mostrar = texto => {
    mem.texto = texto;
    const pedido = simples(texto), linhas = [];
    if (pedido.length > 1) {
      const combina = alvo => pedido.split(' ').every(p => simples(alvo).split(' ').some(q => q.startsWith(p)));
      /* Quem tem só esse nome vem antes: "kaiba" é o Kaiba, e depois o Mokuba Kaiba. */
      const sobra = a => simples(a.nome).length - pedido.length;
      for (const a of adversarios().filter(a => combina(`${a.nome} ${a.chave}`)).sort((a, b) => sobra(a) - sobra(b)).slice(0, 5)) {
        linhas.push(h('li', h('a.achado', {href: endereco('adversario', a.chave, 'premios')}, retrato(a.chave), h('span.linha-texto', h('b', a.nome), h('span.linha-sub', nomeDaFase(a))))));
      }
      for (const [nome, icone, destino, palavras] of ATALHOS.filter(a => combina(`${a[0]} ${a[3]}`)).slice(0, 3)) {
        linhas.push(h('li', h('a.achado', {href: endereco(...destino)}, h('span.bolha', ico(icone)), h('span.linha-texto', h('b', nome)))));
      }
      const cartas = procurarCarta(texto, IDS);
      for (const id of cartas.slice(0, 8)) {
        linhas.push(h('li', h('a.achado', {href: endereco('carta', id)}, mini(id), h('span.linha-texto', h('b', nomeDaCarta(id)), h('span.linha-sub', resumoDaCarta(carta(id)), seloDeRaridade(CARTAS[id].raridade))))));
      }
      if (cartas.length > 8) linhas.push(h('li', h('a.achado.todos', {href: '#cartas', onclick: () => { memorias.set('#cartas', {texto}); }}, `Ver as ${cartas.length} cartas`, ico('ir'))));
      if (!linhas.length) linhas.push(h('li.nada', `Nada com "${texto}".`));
    }
    lugar.replaceChildren(...linhas);
    lugar.hidden = !linhas.length;
  };
  mostrar(mem.texto || '');
  return h('div.busca-de-tudo', campoDeBusca('busca-de-tudo', 'Procure uma carta ou um adversário', mem.texto, mostrar), lugar);
}

/* A cena do launcher. Na tela estreita, só o sol e a pirâmide, com o texto na
 * areia, embaixo deles. */
function cena() {
  const desenho = $('#cena').content.cloneNode(true);
  if (innerWidth < 700) $('svg', desenho).setAttribute('viewBox', '545 84 480 480');
  return desenho;
}

TELAS.inicio = (_, mem) => [
  h('section.capa', cena(), h('div.capa-texto', h('h1', 'O que você quer mudar no jogo?'), buscaDeTudo(mem.busca ||= {}))),
  guardaFalhou && avisoDeGuarda(),
  h('nav.caminhos', {'aria-label': 'O que mudar'}, CAMINHOS.map(([icone, nome, texto, destino]) =>
    h('a.caminho', {href: endereco(...destino)}, h('span.bolha', ico(icone)), h('span', h('b', nome), h('small', texto))))),
  secao('Seu mod até agora', listaDeMudancas(6)),
  secao('Ideias prontas', h('p.sob-titulo', 'Um toque muda o jogo todo de uma vez. Dá para desfazer.'), h('div.ideias', IDEIAS.map(ideia =>
    h('button.ideia', {type: 'button', onclick: () => abrirIdeia(ideia)}, h('span.bolha', ico(ideia.icone)), h('b', ideia.nome), h('small', ideia.texto))))),
  !Figuras.tem && secao(null, convidarParaODisco())];

const avisoDeGuarda = () => h('p.recado', ico('aviso'), h('span', 'Este navegador não guarda o seu mod quando a página fecha. Antes de sair, baixe-o em ',
  h('a', {href: '#levar'}, 'Levar para o jogo'), '; depois é só abri-lo de novo aqui.'));

function convidarParaODisco() {
  return h('div.convite', h('span.bolha', ico('disco')), h('div', h('b', 'Quer ver as figuras das cartas?'),
    h('p', 'Abra o .bin do seu jogo. O arquivo é lido aqui mesmo e não sai do seu aparelho.')), botao('Abrir o disco', abrirDisco));
}
async function abrirDisco(solto) {
  const arquivo = solto instanceof File ? solto : await escolherArquivo('.bin,.iso,.img');
  if (!arquivo) return;
  try {
    await comEspera('Lendo as figuras', async passo => {
      await Figuras.lerDisco(arquivo, quanto => passo(quanto, `Pintando as ${IDS.length} cartas e os retratos...`));
    });
    avisar('Pronto: as figuras do seu disco já aparecem.');
  } catch (erro) {
    avisar(erro.message || 'Não consegui ler este arquivo.', null, 8);
  }
  desenhar();
}

/* O que já mudou, cada coisa com o seu desfazer. */
function listaDeMudancas(quantas = Infinity) {
  const lista = mudancas();
  if (!lista.length) return h('p.vazio', 'Nada mudou ainda. Escolha um caminho aqui em cima, ou uma ideia pronta.');
  return h('ul.lista', lista.slice(0, quantas).map(m => h('li.linha',
    h('a.linha-corpo', {href: endereco(...m.rota.split('/').map(decodeURIComponent))}, h('span.bolha', ico(m.icone)),
      h('span.linha-texto', h('b', m.titulo), m.detalhe && h('span.linha-sub.solta', m.detalhe))),
    h('div.linha-lado', botaoIcone('desfazer', `Voltar ao do jogo: ${m.titulo}`, () => aplicar(`${m.titulo}: voltou ao do jogo.`, m.tirar))))),
  lista.length > quantas && h('li.linha', h('a.linha-corpo.todos', {href: '#levar'}, `Ver as ${lista.length} mudanças`, ico('ir'))));
}

/* --- ideias prontas -------------------------------------------------------------- */

const TEMAS = [['Dragões', [0]], ['Magos e Demônios', [1, 7]], ['Guerreiros', [3, 4]], ['Bestas', [5, 6]], ['Zumbis', [2]], ['Máquinas e Trovão', [14, 15]],
  ['Mar', [12, 13, 16]], ['Fadas', [8, 1]], ['Insetos e Plantas', [9, 19]], ['Dinossauros e Rochas', [10, 18]], ['Fogo', [17, 0]]];
const CHEFES = ['Guardian Sebek', 'Guardian Neku', 'Heishin 2nd', 'Seto 3rd', 'DarkNite', 'Nitemare'];
const sortear = (lista, quantos = 1) => {
  const resto = lista.slice(), saiu = [];
  while (saiu.length < quantos && resto.length) saiu.push(...resto.splice(Math.floor(Math.random() * resto.length), 1));
  return saiu;
};
/* Os tipos que mais aparecem no deck de alguém. */
function tiposDoDeck(chave, quantos = 3) {
  const pesos = {};
  for (const [k, w] of Object.entries(pesosDe(chave, 'deck'))) if (!CARTAS[k].magia) pesos[CARTAS[k].tipo] = (pesos[CARTAS[k].tipo] || 0) + w;
  return Object.keys(pesos).sort((a, b) => pesos[b] - pesos[a]).slice(0, quantos).map(Number);
}

/* {nome, texto, icone, escolhas: [{id, rotulo, opcoes, padrao}], fazer(valores,
 * passo) -> a mudança pronta para mudar(), feito: a frase} */
const IDEIAS = [
  {nome: 'Decks sorteados', icone: 'dado', texto: 'Todo adversário ganha outro deck, com a mesma força de antes.',
    explica: 'Os prêmios mudam junto: quem joga com uma carta dá essa carta. A dificuldade continua subindo na mesma escada.',
    escolhas: [
      {id: 'quem', rotulo: 'Quem muda', padrao: 'todos', opcoes: [['todos', 'Todos'], ['torneio', 'Só o torneio']]},
      {id: 'estilo', rotulo: 'Como sortear', padrao: 'misturar', opcoes: [['misturar', 'Misturar tudo'], ['manter', 'Manter o estilo de cada um']]}],
    async fazer({quem, estilo}, passo) {
      const alvos = adversarios().filter(a => temDeck(a.chave) && (quem === 'todos' || a.fase === 'torneio')), feitos = {};
      for (const [i, a] of alvos.entries()) {
        await passo(i / alvos.length, `Montando o deck de ${a.nome}...`);
        const forca = Math.round(forcaDe(a.chave)), tipos = estilo === 'manter' ? tiposDoDeck(a.chave, 2) : sortear([...TIPOS.keys()].slice(0, MAGIA), 2);
        const perto = IDS.filter(id => !CARTAS[id].magia && CARTAS[id].atk > forca * 1.03 && CARTAS[id].atk < forca * 1.4), ases = sortear(perto, 3);
        const deck = montarDeck({forca, tipos, ases});
        feitos[a.chave] = {deck: {p: deck, f: []}, premios: montarPremios({forca, raras: rarasPara(forca), ases}, deck)};
      }
      return p => {
        for (const [chave, {deck, premios}] of Object.entries(feitos)) {
          p.pools[chave] = {deck};
          for (const qual of CONJUNTOS) p.pools[chave][qual] = {p: premios[qual], f: []};
        }
      };
    }, feito: 'Os adversários ganharam decks sorteados.'},
  {nome: 'Cartas raras: mais ou menos', icone: 'premio', texto: 'Deixa as cartas raras mais fáceis ou mais difíceis de ganhar.',
    explica: 'Muda a chance das raras, super raras, ultra raras e lendárias em todos os adversários. As comuns ocupam o que sobra.',
    escolhas: [{id: 'vezes', rotulo: 'As raras caem', padrao: '1.6', opcoes: [['2.5', 'Bem mais'], ['1.6', 'Um pouco mais'], ['0.6', 'Menos']]}],
    async fazer({vezes}) {
      return p => {
        for (const a of adversarios()) for (const qual of CONJUNTOS) {
          const pesos = {...pesosDe(a.chave, qual)}, raras = Object.keys(pesos).filter(k => CARTAS[k].raridade >= FAIXA.rara);
          if (!raras.length || raras.length === Object.keys(pesos).length) continue;
          const antes = raras.reduce((s, k) => s + pesos[k], 0), escala = Math.min(Number(vezes), TOTAL * .75 / antes);
          for (const k of raras) pesos[k] *= escala;
          const sobra = TOTAL - antes * escala, simplesAntes = TOTAL - antes;
          for (const k of Object.keys(pesos)) if (CARTAS[k].raridade < FAIXA.rara) pesos[k] *= sobra / simplesAntes;
          (p.pools[a.chave] ||= {})[qual] = {p: arredondar(pesos), f: p.pools[a.chave]?.[qual]?.f || []};
        }
      };
    }, feito: 'A chance das cartas raras mudou em todos os adversários.'},
  {nome: 'Deck inicial com tema', icone: 'cartas', texto: 'O jogo novo começa com 40 cartas de um tipo só.',
    explica: 'Vale para quem começa um jogo novo. As cartas do deck fundem entre si.',
    escolhas: [
      {id: 'tema', rotulo: 'Tema', padrao: '0', lista: true, opcoes: TEMAS.map((t, i) => [String(i), t[0]])},
      {id: 'forca', rotulo: 'Força', padrao: '800', opcoes: [['800', 'Como o do jogo'], ['1000', 'Um pouco melhor'], ['1300', 'Forte']]}],
    async fazer({tema, forca}) {
      const [nome, tipos] = TEMAS[tema], cartas = contarInicial({forca: Number(forca), tipos});
      return p => { p.inicial = [{nome, cartas}]; };
    }, feito: 'O jogo novo começa com o deck que você escolheu.', ver: ['inicial']},
  {nome: 'Chefões com mais vida', icone: 'coroa', texto: 'Os seis da batalha final começam com mais pontos de vida.',
    explica: `Vale para ${juntar(CHEFES.map(nome => POR_CHAVE.get(nome).nome))}. O jogo normal dá 8.000 a todos.`,
    escolhas: [{id: 'vida', rotulo: 'Vida deles', padrao: '12000', opcoes: [['10000', '10.000'], ['12000', '12.000'], ['16000', '16.000']]}],
    async fazer({vida}) {
      return p => { p.regras.vidas = {...(p.regras.vidas || {}), ...Object.fromEntries(CHEFES.map(chave => [chave, Number(vida)]))}; };
    }, feito: 'Os chefões da batalha final têm mais vida.', ver: ['regras']},
  {nome: 'Um tipo mais forte', icone: 'atk', texto: 'Aumenta o ataque e a defesa de todos os monstros de um tipo.',
    explica: 'Vale para você e para os adversários.',
    escolhas: [
      {id: 'tipo', rotulo: 'Tipo', padrao: '0', lista: true, opcoes: TIPOS.slice(0, MAGIA).map((t, i) => [String(i), t])},
      {id: 'mais', rotulo: 'Quanto', padrao: '200', opcoes: [['100', '+100'], ['200', '+200'], ['400', '+400']]}],
    async fazer({tipo, mais}) {
      return p => {
        for (const id of IDS) {
          if (carta(id).tipo !== Number(tipo)) continue;
          p.cartas[id] = {...(p.cartas[id] || {}), atk: Math.min(5110, atkDe(id) + Number(mais)), def: Math.min(5110, defDe(id) + Number(mais))};
        }
      };
    }, feito: 'O tipo escolhido ficou mais forte.'},
  {nome: 'Força embaralhada', icone: 'embaralhar', texto: 'Os monstros trocam de ataque e defesa entre si.',
    explica: 'Um jogo em que você não sabe mais de cor quem é forte. No "de leve", cada monstro troca com outro de força parecida.',
    escolhas: [{id: 'quanto', rotulo: 'Quanto embaralhar', padrao: 'leve', opcoes: [['leve', 'De leve'], ['tudo', 'Tudo']]}],
    async fazer({quanto}) {
      const ordem = ordenar(IDS.filter(id => !CARTAS[id].magia), 'forte'), trocas = {};
      for (let i = 0, bloco = quanto === 'leve' ? 24 : ordem.length; i < ordem.length; i += bloco) {
        const grupo = ordem.slice(i, i + bloco), forcas = sortear(grupo, grupo.length);
        grupo.forEach((id, j) => { trocas[id] = {atk: atkDe(forcas[j]), def: defDe(forcas[j])}; });
      }
      return p => { for (const [id, t] of Object.entries(trocas)) p.cartas[id] = {...(p.cartas[id] || {}), ...t}; };
    }, feito: 'Os monstros trocaram de força entre si.'}];

function abrirIdeia(ideia) {
  const valores = Object.fromEntries(ideia.escolhas.map(e => [e.id, e.padrao]));
  const caixa = abrirJanela(ideia.nome, [h('p', ideia.explica), ideia.escolhas.map(e => e.lista
    ? campoDeEscolha(e.rotulo, e.opcoes, e.padrao, v => { valores[e.id] = v; })
    : segmentos(e.rotulo, e.opcoes, e.padrao, v => { valores[e.id] = v; }))], {
    pe: botao('Aplicar', async () => {
      caixa.close();
      let fazer = null;
      const trabalho = passo => ideia.fazer(valores, passo);
      if (ideia.nome === 'Decks sorteados') await comEspera('Sorteando os decks', async passo => { fazer = await trabalho(passo); });
      else fazer = await trabalho(async () => {});
      aplicar(ideia.feito, fazer);
      if (ideia.ver) irPara(...ideia.ver);
    }, {classe: 'forte'})});
}
