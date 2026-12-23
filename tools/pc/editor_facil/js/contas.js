/* As contas do equilíbrio, as mesmas de tools/pc/torneio/gerar.py: pesos que
 * somam 2048, a força de um deck, os prêmios pela raridade e o deck
 * automático. testes/ confere que dão o mesmo que o Python. */

const soma = pesos => Object.values(pesos).reduce((a, b) => a + b, 0);
const ehRara = id => CARTAS[id].raridade >= FAIXA.super;
/* A força de um monstro com as mudanças da pessoa (projeto.js a troca). */
let atkDe = id => CARTAS[id].atk;
let defDe = id => CARTAS[id].def;

/* Pesos inteiros, na mesma proporção, que somam `total`. */
function arredondar(pesos, total = TOTAL, minimo = 1) {
  const chaves = Object.keys(pesos);
  if (!chaves.length) return {};
  let s = soma(pesos);
  const exatos = {};
  for (const k of chaves) exatos[k] = Math.max(minimo, pesos[k] * total / s);
  s = soma(exatos);
  const inteiros = {};
  for (const k of chaves) {
    exatos[k] = exatos[k] * total / s;
    inteiros[k] = Math.max(minimo, Math.floor(exatos[k]));
  }
  let resto = total - soma(inteiros);
  const ordem = chaves.slice().sort((a, b) => (exatos[b] % 1) - (exatos[a] % 1) || a - b);
  for (let i = 0, voltas = 0; resto && voltas < 100000; i = (i + 1) % ordem.length, voltas++) {
    if (resto > 0) inteiros[ordem[i]]++, resto--;
    else if (inteiros[ordem[i]] > minimo) inteiros[ordem[i]]--, resto++;
  }
  return inteiros;
}

/* Os pesos levados a somar `total` sem que nenhum passe do seu máximo: o que
 * sobra de um vai para os outros. */
function encher(pesos, total, maximo) {
  const preso = {};
  for (;;) {
    const livres = Object.keys(pesos).filter(k => !(k in preso));
    const resta = total - soma(preso);
    if (!livres.length) {
      const s = soma(preso);
      return Object.fromEntries(Object.entries(preso).map(([k, w]) => [k, w * total / s]));
    }
    const s = livres.reduce((a, k) => a + pesos[k], 0);
    const cheios = livres.filter(k => pesos[k] * resta / s > maximo(k));
    if (!cheios.length) return {...preso, ...Object.fromEntries(livres.map(k => [k, pesos[k] * resta / s]))};
    for (const k of cheios) preso[k] = maximo(k);
  }
}

/* Quantas cópias de cada carta há, em média, num deck de 40 tirado desses
 * pesos: o jogo não dá mais de três da mesma. */
function copias(deck) {
  const s = soma(deck);
  return s ? encher(Object.fromEntries(Object.entries(deck).map(([k, w]) => [k, w * 40 / s])), 40, () => 3) : {};
}

/* O ATK esperado do monstro mais forte numa mão de cinco: é o que o
 * adversário põe em campo, e a dificuldade que o jogador sente. */
function maoForte(numeros, quantas = 5) {
  const degraus = {};
  let todas = 0;
  for (const [k, n] of Object.entries(numeros)) {
    const atk = CARTAS[k].magia ? 0 : atkDe(k);
    degraus[atk] = (degraus[atk] || 0) + n;
    todas += n;
  }
  let forca = 0, antes = 0, acumulado = 0;
  for (const atk of Object.keys(degraus).map(Number).sort((a, b) => a - b)) {
    acumulado += degraus[atk] / todas;
    forca += atk * (acumulado ** quantas - antes ** quantas);
    antes = acumulado;
  }
  return forca;
}

/* --- quanto cai --------------------------------------------------------- */

/* Peso de costume de uma carta nos prêmios, pela raridade. */
const PESO_DE_COSTUME = [128, 85, 58, 38, 26, 17];
const PESO_BASE = [0, 0, 0, 34, 22, 14], PESO_MAXIMO = [170, 130, 85, 50, 32, 21], PESO_MINIMO = [0, 0, 0, 12, 9, 7];
const GENEROSIDADE = [[1500, .6], [1950, .75], [2300, .88], [1e9, 1]];
const ASSINATURA = 1.4;
/* Fora disto, em vitórias, a carta cai fácil demais ou quase nunca. */
const LIMITE_DE_VITORIAS = [[10, 75], [14, 80], [20, 90], [38, 100], [60, 130], [90, 180]];

const vitoriasPara = peso => TOTAL / peso;
function emPalavras(peso) {
  if (peso >= TOTAL) return 'sempre';
  const n = vitoriasPara(peso);
  return n < 1.5 ? 'quase sempre' : `1 em ${num(n, n < 5 ? 1 : 0)}`;
}

/* Uma curva por pontos [x, y], reta entre eles. */
function curva(pontos, x) {
  if (x <= pontos[0][0]) return pontos[0][1];
  for (let i = 1; i < pontos.length; i++) {
    const [x0, y0] = pontos[i - 1], [x1, y1] = pontos[i];
    if (x <= x1) return y0 + (y1 - y0) * (x - x0) / (x1 - x0);
  }
  return pontos[pontos.length - 1][1];
}
/* A fração de super raras ou melhores nos prêmios, pela força: a mesma escada
 * dos adversários desta edição. */
const rarasPara = forca => curva([[440, .03], [880, .05], [1130, .08], [1430, .12], [1685, .15], [1900, .185], [2010, .22],
  [2200, .27], [2520, .32], [2700, .37], [2900, .42], [3020, .45]], forca);

function montarPremio(ficha, deck, fracao, ajuste) {
  const raras = {}, comuns = {};
  for (const k of Object.keys(deck)) {
    const quanto = ajuste(CARTAS[k]), faixa = CARTAS[k].raridade;
    if (quanto <= 0) continue;
    if (faixa >= FAIXA.super) raras[k] = PESO_BASE[faixa] * quanto * (ficha.ases.includes(Number(k)) ? ASSINATURA : 1);
    else comuns[k] = quanto * [1, .95, .8][faixa];
  }
  const alvo = fracao * TOTAL, generoso = GENEROSIDADE.find(([ate]) => ficha.forca < ate)[1];
  const nomes = Object.keys(raras);
  for (let volta = 0; nomes.length && volta < 40; volta++) {
    const escala = alvo / soma(raras);
    for (const k of nomes) {
      const faixa = CARTAS[k].raridade;
      raras[k] = Math.min(PESO_MAXIMO[faixa] * generoso, Math.max(PESO_MINIMO[faixa], raras[k] * escala));
    }
  }
  if (!Object.keys(comuns).length) return arredondar(raras);
  const fixo = Math.min(TOTAL - Object.keys(comuns).length, Math.round(soma(raras)));
  const cheio = encher(comuns, TOTAL - fixo, k => PESO_MAXIMO[CARTAS[k].raridade]);
  return {...(nomes.length ? arredondar(raras, fixo) : {}), ...arredondar(cheio, TOTAL - fixo)};
}

/* Os três conjuntos de prêmios de quem joga com esse deck: tudo o que está no
 * deck cai, e a raridade diz quanto. ficha: {forca, raras, ases: [cartas]} */
function montarPremios(ficha, deck) {
  const premios = {
    pow: montarPremio(ficha, deck, ficha.raras, c => c.magia ? (c.tipo === EQUIPAMENTO ? .12 : 0) : 1),
    bcd: montarPremio(ficha, deck, ficha.raras * .35, c => c.raridade >= FAIXA.ultra ? 0
      : c.magia ? (c.raridade <= FAIXA.incomum ? .5 : .3) : 1),
    tec: montarPremio(ficha, deck, ficha.raras * .9, c => c.magia ? 2.2 : .45)};
  for (const qual of CONJUNTOS) if (!Object.keys(premios[qual]).length) premios[qual] = {...premios.tec};
  return premios;
}

/* --- o deck automático -------------------------------------------------- */

const INCLINACAO = 3, MAIOR_PESO = 100, MONSTROS_POR_DECK = 46, SIMPLES_POR_DECK = 30, MAX_PARCEIRAS = 8;
const centroDe = forca => Math.max(250, forca * .96 - 240);
const tetoPara = forca => curva([[440, 480], [840, 1000], [965, 1250], [1130, 1650], [1430, 1850], [1795, 2000],
  [2010, 2100], [2200, 2350], [2520, 2650], [2860, 2900], [3020, 3000]], forca);
/* As magias de um deck automático, pela força de quem joga. */
const MAGIAS_DE_DECK = [
  [0, ['Sparks', 'Red Medicine', 'Hinotama', 'Stop Defense']],
  [1000, ['Hinotama', 'Red Medicine', 'Final Flame', 'Stop Defense', 'Spellbinding Circle']],
  [1600, ['Ookazi', 'Dark Hole', 'Spellbinding Circle', 'Soul of the Pure', 'Bear Trap', 'Invisible Wire']],
  [2200, ['Raigeki', 'Dark Hole', 'Swords of Revealing Light', 'Shadow Spell', 'Acid Trap Hole', 'Tremendous Fire']],
  [2700, ['Raigeki', 'Dark Hole', 'Swords of Revealing Light', 'Crush Card', 'Widespread Ruin', 'Megamorph']]];

const parceirasDe = (() => {
  const mapa = new Map();
  return id => {
    if (!mapa.size) {
      for (const [par, r] of FUSOES) {
        const a = Math.floor(par / 1024), b = par % 1024;
        if (CARTAS[a].magia || CARTAS[b].magia) continue;
        if (!mapa.has(a)) mapa.set(a, new Map());
        if (!mapa.has(b)) mapa.set(b, new Map());
        mapa.get(a).set(b, r), mapa.get(b).set(a, r);
      }
    }
    return mapa.get(Number(id)) || new Map();
  };
})();

/* A chance de uma mão ter cada fusão que valha a pena: as duas cartas juntas,
 * e nenhuma das outras três melhor do que o resultado. */
function chanceDeFusao(numeros, forca, so = 0) {
  const degraus = {};
  for (const [k, n] of Object.entries(numeros)) degraus[CARTAS[k].atk] = (degraus[CARTAS[k].atk] || 0) + n / 40;
  const ordem = Object.keys(degraus).map(Number).sort((a, b) => a - b), abaixo = [];
  let s = 0, quanto = 0;
  for (const atk of ordem) abaixo.push(s), s += degraus[atk];
  const nenhumaMelhor = atk => {
    const i = ordem.findIndex(x => x >= atk);
    return (i < 0 ? 1 : abaixo[i]) ** 3;
  };
  for (const a of so ? [so] : Object.keys(numeros)) {
    for (const [b, r] of parceirasDe(a)) {
      if (!(b in numeros) || (!so && Number(a) >= b)) continue;
      const atk = CARTAS[r].atk;
      if (atk <= Math.max(CARTAS[a].atk, CARTAS[b].atk) || atk > forca + 1000) continue;
      quanto += numeros[a] * numeros[b] * 20 / 1560 * nenhumaMelhor(atk);
    }
  }
  return quanto;
}

/* As cartas de destaque de quem não pediu nenhuma: um pouco acima da força. */
function asesPara(forca, tipos, quantos = 3) {
  const alvo = forca * 1.18;
  return IDS.filter(id => !CARTAS[id].magia && CARTAS[id].atk > forca * 1.03 && CARTAS[id].atk < forca * 1.35)
    .map(id => [Math.abs(CARTAS[id].atk - alvo) + (tipos.includes(CARTAS[id].tipo) ? 0 : 900) + CARTAS[id].raridade * 20, id])
    .sort((a, b) => a[0] - b[0] || a[1] - b[1]).slice(0, quantos).map(par => par[1]);
}

/* Um deck com a força pedida: {forca, tipos: [números], ases: [cartas]} ->
 * {carta: peso}. O que a pessoa escolhe entra sempre; o resto combina com os
 * tipos e com a força. Quando sai mais fraco ou mais forte do que o pedido,
 * procura de novo entre cartas um pouco acima ou abaixo. */
function montarDeck({forca, tipos, ases = []}) {
  const destaques = ases.some(id => !CARTAS[id].magia) ? ases : [...ases, ...asesPara(forca, tipos)];
  let meio = centroDe(forca), melhor = null;
  for (let volta = 0; volta < 8; volta++) {
    const deck = umDeck(forca, meio, tipos, destaques), erro = forca - maoForte(copias(deck));
    if (!melhor || Math.abs(erro) < Math.abs(melhor.erro)) melhor = {deck, erro};
    if (Math.abs(erro) < forca * .012) break;
    meio = Math.max(150, meio + erro);
  }
  return melhor.deck;
}

function umDeck(forca, meio, tipos, ases) {
  const magias = curva([[440, .08], [1430, .15], [2200, .2], [3020, .2]], forca);
  const teto = Math.max(tetoPara(forca), 480);
  const piso = meio < 700 ? 0 : meio * (meio < 1500 ? .42 : meio < 2000 ? .58 : .66);
  const tema = id => tipos.length ? (tipos.includes(CARTAS[id].tipo) ? 1 : 0) : .8;
  const monstros = IDS.filter(id => !CARTAS[id].magia), escolhidos = new Set(ases);
  const nota = id => {
    const c = CARTAS[id], perto = Math.exp(-(((c.atk - meio) / 700) ** 2));
    if (c.atk > teto || Math.max(c.atk, c.def * .5) < piso || c.raridade === FAIXA.lendaria) return 0;
    return tema(id) ? tema(id) * (.5 + perto) : perto > .8 ? perto * .3 : 0;
  };
  const notas = new Map(monstros.map(id => [id, nota(id)]));
  const base = monstros.filter(id => notas.get(id) > 0 && !escolhidos.has(id))
    .sort((a, b) => notas.get(b) - notas.get(a) || a - b).slice(0, Math.max(14, MONSTROS_POR_DECK - ases.length));
  base.forEach(id => escolhidos.add(id));
  const nomesDeMagia = MAGIAS_DE_DECK.filter(([desde]) => forca >= desde).pop()[1];
  const feiticos = [...new Set([...nomesDeMagia.map(cartaNomeada).filter(Boolean),
    ...ases.filter(id => CARTAS[id].magia)])];
  feiticos.push(...equipamentosPara(base).filter(id => !feiticos.includes(id)).slice(0, 2));
  /* Sem cartas simples o bastante, nada mais raro cairia raramente. */
  const simplesQueFaltam = SIMPLES_POR_DECK - [...escolhidos, ...feiticos].filter(id => !ehRara(id)).length;
  if (simplesQueFaltam > 0) {
    monstros.filter(id => !ehRara(id) && !escolhidos.has(id))
      .sort((a, b) => (tema(b) * 400 + CARTAS[b].atk) - (tema(a) * 400 + CARTAS[a].atk) || a - b)
      .slice(0, simplesQueFaltam).forEach(id => base.push(id));
  }
  const pesoDoAs = id => ({0: 50, 1: 45, 2: 34, 3: 26, 4: 20, 5: 12})[CARTAS[id].raridade];
  const monstrosAses = ases.filter(id => !CARTAS[id].magia);

  const com = (inclinacao, vezes, parceiras) => {
    const deck = {}, deMagia = TOTAL * magias;
    for (const id of feiticos) deck[id] = Math.max(1, (CARTAS[id].raridade >= FAIXA.ultra ? .5 : 1) * deMagia / feiticos.length);
    for (const id of monstrosAses) deck[id] = Math.min(MAIOR_PESO, Math.max(1, pesoDoAs(id) * vezes));
    for (const id of parceiras) deck[id] = 1.7 * TOTAL / 40;
    const resto = TOTAL - soma(deck), livres = base.filter(id => !parceiras.includes(id));
    const pesos = {};
    for (const id of livres) pesos[id] = Math.max(.2, tema(id)) * Math.exp(inclinacao * (CARTAS[id].atk - meio) / 1000);
    const s = soma(pesos);
    for (const id of livres) pesos[id] = Math.max(2, pesos[id] * resto / s);
    return {...encher(pesos, resto, () => MAIOR_PESO), ...deck};
  };
  const pesar = parceiras => {
    const buscar = (baixo, alto, deck) => {
      for (let i = 0; i < 30; i++) {
        const x = (baixo + alto) / 2;
        if (maoForte(copias(deck(x))) < forca) baixo = x;
        else alto = x;
      }
      return arredondar(deck((baixo + alto) / 2));
    };
    if (maoForte(copias(com(INCLINACAO, 1, parceiras))) < forca) return buscar(1, 12, x => com(INCLINACAO, x, parceiras));
    if (maoForte(copias(com(-INCLINACAO, 1, parceiras))) > forca) return buscar(0, 1, x => com(-INCLINACAO, x, parceiras));
    return buscar(-INCLINACAO, INCLINACAO, x => com(x, 1, parceiras));
  };
  let deck = pesar([]);
  const numeros = {...copias(deck)}, parceiras = [];
  const candidatas = monstros.filter(id => !ehRara(id) && !ases.includes(id) && CARTAS[id].atk <= teto && parceirasDe(id).size);
  while (parceiras.length < MAX_PARCEIRAS && 1 - Math.exp(-chanceDeFusao(numeros, forca)) < .4) {
    let melhor = 0, ganho = .004;
    for (const id of candidatas) {
      if (parceiras.includes(id)) continue;
      const g = chanceDeFusao({...numeros, [id]: 1.7}, forca, id) * (1 + .4 * tema(id));
      if (g > ganho) melhor = id, ganho = g;
    }
    if (!melhor) break;
    parceiras.push(melhor), numeros[melhor] = 1.7;
  }
  if (parceiras.length) deck = pesar(parceiras);
  return deck;
}

/* Os equipamentos que servem em mais monstros da lista. */
function equipamentosPara(monstros) {
  return Object.entries(EQUIPA).map(([id, serve]) => [Number(id), monstros.filter(m => serve.has(m)).length])
    .filter(([, n]) => n >= 5).sort((a, b) => b[1] - a[1] || a[0] - b[0]).map(([id]) => id);
}

/* Um deck fixo (40 cartas contadas) tirado desses pesos, sem passar de três
 * cópias e com a mesma força. */
function contar(deck) {
  return afinar(contarPorAlto(deck), maoForte(copias(deck)), Object.keys(deck).map(Number));
}
/* O mesmo para um jogo novo: com o que houver do tema, sem sair da força. */
function contarInicial({forca, tipos, ases = []}) {
  const cartas = contarPorAlto(montarDeck({forca, tipos, ases})), teto = forca * 1.9;
  const doTema = IDS.filter(id => tipos.includes(CARTAS[id].tipo) && !ehRara(id) && atkDe(id) <= teto && atkDe(id) + defDe(id) > 300);
  return afinar(cartas, forca, [...new Set([...doTema, ...Object.keys(cartas).map(Number)])], {tipos, presas: ases});
}
/* Troca uma carta por outra das candidatas, uma de cada vez, enquanto o deck
 * chega mais perto da força pedida e do tema. */
function afinar(cartas, forca, candidatas, {tipos = [], presas = []} = {}) {
  const monstros = candidatas.filter(id => !CARTAS[id].magia);
  const nota = () => {
    let fora = 0;
    if (tipos.length) for (const [k, n] of Object.entries(cartas)) if (!CARTAS[k].magia && !tipos.includes(CARTAS[k].tipo)) fora += n;
    return Math.max(0, Math.abs(maoForte(cartas) / forca - 1) - (tipos.length ? .03 : .008)) * 300 + fora;
  };
  let agora = nota();
  for (let volta = 0; volta < 40 && agora > 0; volta++) {
    let melhor = null;
    for (const sai of Object.keys(cartas).map(Number)) {
      if (CARTAS[sai].magia || presas.includes(sai)) continue;
      cartas[sai]--;
      for (const entra of monstros) {
        const tinha = cartas[entra] || 0;
        if (entra === sai || tinha >= 3) continue;
        cartas[entra] = tinha + 1;
        const n = nota();
        if (n < agora - 1e-6 && (!melhor || n < melhor.n)) melhor = {n, sai, entra};
        if (tinha) cartas[entra] = tinha;
        else delete cartas[entra];
      }
      cartas[sai]++;
    }
    if (!melhor) break;
    if (!--cartas[melhor.sai]) delete cartas[melhor.sai];
    cartas[melhor.entra] = (cartas[melhor.entra] || 0) + 1;
    agora = melhor.n;
  }
  return cartas;
}
function contarPorAlto(deck) {
  const media = copias(deck), numeros = {};
  let faltam = 40;
  for (const [k, n] of Object.entries(media)) if (Math.floor(n)) numeros[k] = Math.floor(n), faltam -= numeros[k];
  const ordem = Object.keys(media).sort((a, b) => (media[b] % 1) - (media[a] % 1) || media[b] - media[a] || a - b);
  for (let i = 0; faltam > 0 && i < ordem.length * 3; i++) {
    const k = ordem[i % ordem.length];
    if ((numeros[k] || 0) < 3) numeros[k] = (numeros[k] || 0) + 1, faltam--;
  }
  return numeros;
}
