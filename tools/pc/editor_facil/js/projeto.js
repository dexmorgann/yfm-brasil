/* O mod que a pessoa está fazendo: só o que difere do jogo. Toda mudança passa
 * por mudar(), que guarda o passo para o Desfazer, salva no aparelho e
 * redesenha a tela. */

const vazio = () => ({
  versao: 1,
  info: {id: 'meu-mod', nome: 'Meu mod', autor: '', versao: '1.0', descricao: ''},
  cartas: {},      // {id: {nome, texto, atk, def, tipo, atributo, nivel, estrelas, senha, preco, arte, extra}}
  pools: {},       // {adversário: {deck|pow|bcd|tec: {p: {carta: peso}, f: [cartas fixadas]}, deck: {fixo: {carta: n}}}}
  novos: [],       // [{id, nome, copia, retrato, depois, torneio: {antes, titulo, intro: [], venceu: []}, forca, tipos}]
  quem: {},        // {adversário do jogo: {nome, retrato}}
  fusoes: [],      // [{a: [cartas], b: [cartas], r: carta ou 0}]
  equips: {},      // {equipamento: {tipos: {tipo: bool}, cartas: {id: bool}, atk, def, extra}}
  rituais: {},     // {ritual: {tributos: [cartas ou {tipo}], resultado, de}}
  inicial: [],     // [{nome, cartas: {id: n}}]
  regras: {},      // {vida, vidaDele, vidas: {adversário: n}, copias, premio: {S..D}, starchips, equip, espadas, campos}
  ligar: true,     // o que entra num deck entra também nos prêmios
  resto: null,     // o que um mod aberto tinha e esta página não edita
});

/* Um projeto guardado, talvez por uma versão antiga da página. */
function aberto(guardado) {
  const p = {...vazio(), ...guardado};
  for (const e of Object.values(p.equips)) {        // até a 1.1, um bônus só para os dois
    if (e.bonus != null) e.atk ??= e.bonus, e.def ??= e.bonusDef ?? e.bonus;
    delete e.bonus, delete e.bonusDef;
  }
  return p;
}

let P = vazio();
const desfeitos = [], refeitos = [], ouvintes = [];
const aoMudar = f => ouvintes.push(f);
const avisarMudanca = () => ouvintes.forEach(f => f());

function mudar(titulo, fazer) {
  const antes = JSON.stringify(P);
  fazer(P);
  arrumar(P);
  if (JSON.stringify(P) === antes) return avisarMudanca();
  desfeitos.push({titulo, antes});
  if (desfeitos.length > 80) desfeitos.shift();
  refeitos.length = 0;
  guardar();
  avisarMudanca();
}
function voltarPasso(de, para) {
  const passo = de.pop();
  if (!passo) return null;
  para.push({titulo: passo.titulo, antes: JSON.stringify(P)});
  P = JSON.parse(passo.antes);
  guardar();
  avisarMudanca();
  return passo.titulo;
}
const desfazer = () => voltarPasso(desfeitos, refeitos);
const refazer = () => voltarPasso(refeitos, desfeitos);

/* --- cartas --------------------------------------------------------------- */

const CAMPOS_DE_CARTA = ['nome', 'texto', 'atk', 'def', 'tipo', 'atributo', 'nivel', 'estrelas', 'senha', 'preco'];
const carta = id => P.cartas[id] ? {...CARTAS[id], ...P.cartas[id]} : CARTAS[id];
const nomeDaCarta = id => P.cartas[id]?.nome ?? CARTAS[id].nome;
atkDe = id => P.cartas[id]?.atk ?? CARTAS[id].atk;
defDe = id => P.cartas[id]?.def ?? CARTAS[id].def;
const procurarCarta = (texto, ids) => procurar(texto, ids, nomeDaCarta);
const igual = (a, b) => JSON.stringify(a) === JSON.stringify(b);

/* --- quem joga --------------------------------------------------------------- */

const meuAdversario = chave => P.novos.find(n => n.id === chave);
/* {chave, nome, fase, meu, original, retrato...} de qualquer adversário. */
function adversario(chave) {
  const base = POR_CHAVE.get(chave);
  if (base) {
    const quem = P.quem[chave];
    return quem ? {...base, nome: quem.nome || base.nome, foto: quem.retrato} : base;
  }
  const meu = meuAdversario(chave);
  return meu && {...meu, chave, meu: true, fase: 'seus', foto: meu.retrato, busca: simples(meu.nome)};
}
const adversarios = () => [...ADVERSARIOS.map(a => adversario(a.chave)), ...P.novos.map(n => adversario(n.id))];
const nomeDe = chave => adversario(chave)?.nome || chave;
const temDeck = chave => chave !== 'Duel Master K';

/* O que o jogo dá antes de qualquer mudança. Um adversário novo parte do que
 * ele copia. */
function pesosBase(chave, qual) {
  const base = POR_CHAVE.get(chave);
  if (base) return base[qual] || {};
  const meu = meuAdversario(chave);
  return meu ? POR_CHAVE.get(meu.copia)?.[qual] || {} : {};
}
const mudou = (chave, qual) => P.pools[chave]?.[qual];
const deckFixo = chave => P.pools[chave]?.deck?.fixo || null;
/* {carta: peso}, somando 2048. */
function pesosDe(chave, qual) {
  const meu = mudou(chave, qual);
  if (meu?.fixo) return arredondar(meu.fixo);
  return meu ? meu.p : pesosBase(chave, qual);
}
/* {carta: quantas cópias, em média} do deck. */
const copiasDe = chave => deckFixo(chave) || copias(pesosDe(chave, 'deck'));
const forcaDe = chave => Object.keys(pesosDe(chave, 'deck')).length ? maoForte(copiasDe(chave)) : 0;
/* Em que etapa do jogo ele está, para os prêmios. O Duel Master K não tem deck
 * e só aparece com o jogo zerado. */
function etapaDe(chave) {
  const a = adversario(chave);
  return temDeck(chave) ? etapaPela(forcaDe(chave), a.fase === 'torneio' || !!a.torneio) : REGRA.ate.length;
}

/* Quem a pessoa fixou fica com o peso que pediu; os outros dividem o que
 * sobra na proporção em que estavam (é assim que o jogo faz também). */
function assentar(c) {
  c.f = [...new Set(c.f.map(Number))].filter(id => id in c.p);
  const fixos = {}, livres = {};
  for (const [k, w] of Object.entries(c.p)) (c.f.includes(Number(k)) ? fixos : livres)[k] = w;
  const quantos = Object.keys(livres).length;
  if (!quantos || !c.f.length) return void (c.p = arredondar(c.p));
  const cabem = Math.min(soma(fixos), TOTAL - quantos);
  c.p = {...arredondar(fixos, cabem), ...arredondar(livres, TOTAL - cabem)};
}
function editarPesos(p, chave, qual, fazer) {
  const atual = p.pools[chave]?.[qual];
  const c = atual?.p ? atual : {p: {...pesosDe(chave, qual)}, f: []};
  fazer(c);
  assentar(c);
  (p.pools[chave] ||= {})[qual] = c;
}
function porPeso(p, chave, qual, id, peso) {
  editarPesos(p, chave, qual, c => {
    c.p[id] = limitar(Math.round(peso), 1, TOTAL);
    c.f.push(Number(id));
  });
}
function tirarCarta(p, chave, qual, id) {
  if (qual === 'deck' && p.pools[chave]?.deck?.fixo) return void delete p.pools[chave].deck.fixo[id];
  editarPesos(p, chave, qual, c => delete c.p[id]);
}
/* Em que conjuntos uma carta entra quando entra nos prêmios: em todos, menos
 * as mais raras, que só caem com S ou A. */
const conjuntosPara = id => CONJUNTOS.filter(qual => qual !== 'bcd' || !REGRA.soComSouA[CARTAS[id].raridade]);
const caiDe = (chave, id) => CONJUNTOS.some(qual => id in pesosDe(chave, qual));
function porNosPremios(p, chave, ids) {
  for (const id of ids) {
    for (const qual of conjuntosPara(id)) if (!(id in pesosDe(chave, qual))) porPeso(p, chave, qual, id, pesoDeCostume(id, etapaDe(chave), qual));
  }
}
function porNoDeck(p, chave, ids) {
  const fixo = p.pools[chave]?.deck?.fixo;
  for (const id of ids) {
    if (fixo) fixo[id] = (fixo[id] || 0) + 1;
    else if (!(id in pesosDe(chave, 'deck'))) porPeso(p, chave, 'deck', id, CARTAS[id].raridade >= FAIXA.super ? 26 : 51);
  }
  if (p.ligar) porNosPremios(p, chave, ids.filter(id => !caiDe(chave, id)));
}
/* Os prêmios refeitos a partir do deck, pela raridade de cada carta. */
function refazerPremios(p, chave) {
  const premios = montarPremios(etapaDe(chave), pesosDe(chave, 'deck'));
  p.pools[chave] ||= {};
  for (const qual of CONJUNTOS) p.pools[chave][qual] = {p: premios[qual], f: []};
}

/* --- limpeza ------------------------------------------------------------------ */

/* O que ficou igual ao jogo sai do mod. */
function arrumar(p) {
  for (const [id, m] of Object.entries(p.cartas)) {
    for (const campo of CAMPOS_DE_CARTA) if (campo in m && igual(m[campo], CARTAS[id][campo])) delete m[campo];
    for (const campo of Object.keys(m)) if (m[campo] == null) delete m[campo];
    if (!Object.keys(m).length) delete p.cartas[id];
  }
  for (const [chave, tem] of Object.entries(p.pools)) {
    const meu = p.novos.some(n => n.id === chave);
    if (!meu && !POR_CHAVE.has(chave)) { delete p.pools[chave]; continue; }
    for (const [qual, c] of Object.entries(tem)) {
      if (c.fixo) for (const [id, n] of Object.entries(c.fixo)) if (!(n > 0)) delete c.fixo[id];
      if (!meu && c.p && mesmosPesos(c.p, POR_CHAVE.get(chave)[qual])) delete tem[qual];
    }
    if (!Object.keys(tem).length) delete p.pools[chave];
  }
  for (const [chave, quem] of Object.entries(p.quem)) {
    if (!POR_CHAVE.has(chave)) { delete p.quem[chave]; continue; }
    if (quem.nome != null && (!quem.nome.trim() || quem.nome === POR_CHAVE.get(chave).nome)) delete quem.nome;
    if (!quem.retrato) delete quem.retrato;
    if (!Object.keys(quem).length) delete p.quem[chave];
  }
  for (const [id, e] of Object.entries(p.equips)) {
    for (const [tipo, serve] of Object.entries(e.tipos || {})) if (serve === tipoServe(id, Number(tipo))) delete e.tipos[tipo];
    for (const [m, serve] of Object.entries(e.cartas || {})) {
      const tipo = CARTAS[m].tipo;
      if (serve === (e.tipos?.[tipo] ?? EQUIPA[id].has(Number(m)))) delete e.cartas[m];
    }
    bonusDoJogo(id).forEach((n, i) => { const qual = ['atk', 'def'][i]; if (e[qual] === n) delete e[qual]; });
    for (const parte of ['tipos', 'cartas']) if (e[parte] && !Object.keys(e[parte]).length) delete e[parte];
    for (const parte of Object.keys(e)) if (e[parte] == null) delete e[parte];
    if (!Object.keys(e).length) delete p.equips[id];
  }
  p.fusoes = p.fusoes.filter(f => f.a.length && f.b.length);
  const r = p.regras;
  for (const campo of Object.keys(r)) {
    if (r[campo] == null || (typeof r[campo] === 'object' && !Object.keys(r[campo]).length)) delete r[campo];
  }
}
function mesmosPesos(a, b) {
  const x = Object.keys(a);
  return b && x.length === Object.keys(b).length && x.every(k => a[k] === b[k]);
}

/* --- equipamentos, rituais e fusões --------------------------------------------- */

const monstrosDoTipo = (() => {
  const listas = TIPOS.map((_, tipo) => IDS.filter(id => CARTAS[id].tipo === tipo));
  return tipo => listas[tipo];
})();
/* true: serve em todos do tipo; false: em nenhum; null: em alguns. */
function tipoServe(equip, tipo) {
  const lista = monstrosDoTipo(tipo), n = lista.filter(id => EQUIPA[equip].has(id)).length;
  return n === lista.length ? true : n ? null : false;
}
function equipaEm(equip, monstro) {
  const e = P.equips[equip];
  return e?.cartas?.[monstro] ?? e?.tipos?.[carta(monstro).tipo] ?? EQUIPA[equip].has(Number(monstro));
}
/* Quanto um equipamento dá: [ataque, defesa]. */
const bonusDoJogo = id => JOGO.bonusDosEquips[id] || Array(2).fill(Number(id) === MEGAMORPH ? 1000 : P.regras.equip ?? 500);
const bonusDoEquip = id => bonusDoJogo(id).map((n, i) => P.equips[id]?.[['atk', 'def'][i]] ?? n);
const comSinal = n => `${n < 0 ? '' : '+'}${num(n)}`;
function emBonus([atk, def]) {
  return atk === def ? comSinal(atk) : !def ? `${comSinal(atk)} de ataque` : !atk ? `${comSinal(def)} de defesa` : `${comSinal(atk)}/${comSinal(def)}`;
}
/* O que um ritual pede e o que invoca: a receita da pessoa ou a do jogo. */
const receitaDe = id => P.rituais[id] || JOGO.rituais[id];
const nomeDoTributo = t => typeof t === 'object' ? `Qualquer ${TIPOS[t.tipo]}` : nomeDaCarta(t);
function fraseDaReceita({tributos, resultado}) {
  if (!resultado || !tributos?.length) return 'Receita incompleta.';
  const quantos = new Map();
  for (const t of tributos) quantos.set(JSON.stringify(t), (quantos.get(JSON.stringify(t)) || 0) + 1);
  const partes = [...quantos].map(([qual, n]) => [JSON.parse(qual), n]).map(([t, n]) =>
    typeof t === 'object' ? `${plural(n, 'monstro', 'monstros')} do tipo ${TIPOS[t.tipo]}` : `${n > 1 ? `${n} ` : ''}${nomeDaCarta(t)}`);
  return `${juntar(partes)} ${tributos.length > 1 ? 'invocam' : 'invoca'} ${nomeDaCarta(resultado)}.`;
}
/* O que nasce de duas cartas: {r: carta ou 0, minha: a regra do mod} */
function fusaoDe(a, b) {
  for (let i = P.fusoes.length - 1; i >= 0; i--) {
    const f = P.fusoes[i];
    if ((f.a.includes(a) && f.b.includes(b)) || (f.a.includes(b) && f.b.includes(a))) return {r: f.r, minha: f, indice: i};
  }
  return {r: FUSOES.get(chaveDoPar(a, b)) || 0};
}

/* --- de onde vem cada carta ----------------------------------------------------- */

/* [{chave, qual, peso}] dos adversários que dão a carta, o melhor primeiro. */
function quemDa(id) {
  const lista = [];
  for (const a of adversarios()) {
    let melhor = null;
    for (const qual of CONJUNTOS) {
      const peso = pesosDe(a.chave, qual)[id];
      if (peso && (!melhor || peso > melhor.peso)) melhor = {chave: a.chave, qual, peso};
    }
    if (melhor) lista.push(melhor);
  }
  return lista.sort((a, b) => b.peso - a.peso);
}
const quemTem = id => adversarios().filter(a => temDeck(a.chave) && id in pesosDe(a.chave, 'deck')).map(a => a.chave);
function semDono() {
  const caem = new Set();
  for (const a of ADVERSARIOS) for (const qual of CONJUNTOS) for (const k of Object.keys(pesosDe(a.chave, qual))) caem.add(Number(k));
  for (const n of P.novos) for (const qual of CONJUNTOS) for (const k of Object.keys(pesosDe(n.id, qual))) caem.add(Number(k));
  return IDS.filter(id => !caem.has(id));
}

/* --- guardar no aparelho --------------------------------------------------------- */

const LUGAR = 'fm-editor.projeto';
let guardaFalhou = false;
function guardar() {
  try {
    localStorage.setItem(LUGAR, JSON.stringify(P));
    guardaFalhou = false;
  } catch {
    guardaFalhou = true;
  }
}
function lerGuardado() {
  try {
    const texto = localStorage.getItem(LUGAR);
    if (texto) P = aberto(JSON.parse(texto));
    localStorage.setItem(`${LUGAR}.teste`, '1');
    localStorage.removeItem(`${LUGAR}.teste`);
  } catch {
    guardaFalhou = true;
  }
}

/* Arquivos maiores (desenhos, as figuras do disco) ficam no banco do
 * navegador; sem ele, só na memória. */
const Cofre = {
  memoria: new Map(),
  banco: null,
  abrir() {
    return this.banco ||= new Promise(pronto => {
      try {
        const pedido = indexedDB.open('fm-editor', 1);
        pedido.onupgradeneeded = () => pedido.result.createObjectStore('coisas');
        pedido.onsuccess = () => pronto(pedido.result);
        pedido.onerror = pedido.onblocked = () => pronto(null);
      } catch {
        pronto(null);
      }
    });
  },
  async fazer(modo, acao) {
    const banco = await this.abrir();
    if (!banco) return undefined;
    return new Promise(pronto => {
      try {
        const transacao = banco.transaction('coisas', modo), pedido = acao(transacao.objectStore('coisas'));
        transacao.oncomplete = () => pronto(pedido.result);
        transacao.onerror = transacao.onabort = () => pronto(undefined);
      } catch {
        pronto(undefined);
      }
    });
  },
  async por(chave, valor) {
    this.memoria.set(chave, valor);
    await this.fazer('readwrite', loja => loja.put(valor, chave));
  },
  async pegar(chave) {
    return this.memoria.get(chave) ?? await this.fazer('readonly', loja => loja.get(chave));
  },
  async tirar(chave) {
    this.memoria.delete(chave);
    await this.fazer('readwrite', loja => loja.delete(chave));
  },
  async chaves() {
    return (await this.fazer('readonly', loja => loja.getAllKeys())) || [...this.memoria.keys()];
  },
};

/* Os desenhos da pessoa: P guarda só a chave de cada um. */
const Desenhos = {
  urls: new Map(),
  async por(blob) {
    const bytes = new Uint8Array(await blob.arrayBuffer());
    const chave = `desenho-${crc32(bytes).toString(16)}-${bytes.length}`;
    await Cofre.por(chave, blob);
    this.urls.set(chave, URL.createObjectURL(blob));
    return chave;
  },
  url: chave => Desenhos.urls.get(chave) || '',
  async carregar() {
    const usados = new Set([...Object.values(P.cartas).map(c => c.arte), ...P.novos.map(n => n.retrato),
      ...Object.values(P.quem).map(q => q.retrato)].filter(Boolean));
    for (const chave of await Cofre.chaves()) {
      if (typeof chave !== 'string' || !chave.startsWith('desenho-')) continue;
      if (!usados.has(chave)) await Cofre.tirar(chave);
    }
    for (const chave of usados) {
      const blob = await Cofre.pegar(chave);
      if (blob) this.urls.set(chave, URL.createObjectURL(blob));
    }
  },
};
