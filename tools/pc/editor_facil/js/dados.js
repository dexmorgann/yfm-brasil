/* O jogo, como esta edição o deixa: cartas, fusões, equipamentos e quem joga
 * com o quê. Nada daqui muda; o que a pessoa muda fica em projeto.js. */

const JOGO = JSON.parse($('#dados').textContent);
const TOTAL = 2048;                       // a soma dos pesos de um conjunto
const MAGIA = 20, ARMADILHA = 21, RITUAL = 22, EQUIPAMENTO = 23;
const CONJUNTOS = ['pow', 'tec', 'bcd'];

const TIPOS = JOGO.tipos.map(t => t[1]), ATRIBUTOS = JOGO.atributos.map(a => a[1]);
const ESTRELAS = JOGO.estrelas.map(e => e[1]), RARIDADES = JOGO.raridades.map(r => r[1]);
const FAIXA = Object.fromEntries(JOGO.raridades.map((r, i) => [r[0], i]));

/* As do disco e, depois delas, as novas desta edição. Uma nova tem `ref`, o
 * nome com que um mod a chama; `base`, a carta do disco de quem ela herda as
 * fusões e (se é um monstro) os equipamentos; e `figura`, a do disco que ela toma emprestada, em
 * outras cores: {carta, cores: [giro em graus, saturação, luz]}. */
const CARTAS = [null];
JOGO.cartas.forEach((c, i) => CARTAS.push({
  id: i + 1, nome: c[0], tipo: c[1], atributo: c[2], nivel: c[3], estrelas: [c[4], c[5]], atk: c[6] * 10, def: c[7] * 10,
  senha: c[8], preco: c[9], raridade: c[10], magia: c[1] >= MAGIA, texto: JOGO.textos[i], busca: simples(c[0]),
  ...(c[11] && {ref: c[11], base: c[12], figura: {carta: c[13][0], cores: c[13].slice(1)}})}));
const IDS = CARTAS.slice(1).map(c => c.id), DO_DISCO = IDS.filter(id => !CARTAS[id].ref).length;
const POR_LETRAS = new Map(IDS.slice(0, DO_DISCO).map(id => [letras(CARTAS[id].nome), id]));
const POR_REF = new Map(IDS.slice(DO_DISCO).flatMap(id => [CARTAS[id].ref, CARTAS[id].ref.replace(/:1$/, '')].map(ref => [ref, id])));

/* A carta que um mod nomeia: pelo nome do disco, pelo número, ou, se é uma das
 * novas, por "cartas-novas:chave:1". */
function cartaNomeada(texto) {
  const id = POR_REF.get(String(texto).trim()) || POR_LETRAS.get(letras(texto));
  if (id) return id;
  const numero = /^\s*\d+\s*$/.test(texto) ? Number(texto) : 0;
  return numero >= 1 && numero <= DO_DISCO ? numero : 0;
}
/* E como o mod daqui a chama. */
const nomeNoMod = id => CARTAS[id].ref || CARTAS[id].nome;

/* Fusões: a menor carta x 1024 + a maior -> o que nasce. */
const chaveDoPar = (a, b) => Math.min(a, b) * 1024 + Math.max(a, b);
const FUSOES = new Map();
{
  const bytes = Uint8Array.from(atob(JOGO.fusoes), c => c.charCodeAt(0));
  const n = new Uint16Array(bytes.buffer);
  for (let i = 0; i < n.length;) {
    const a = n[i++];
    for (let quantas = n[i++]; quantas > 0; quantas--, i += 2) FUSOES.set(chaveDoPar(a, n[i]), n[i + 1]);
  }
}
const MEGAMORPH = cartaNomeada('Megamorph');
const EQUIPA = Object.fromEntries(Object.entries(JOGO.equipamentos).map(([id, monstros]) => [id, new Set(monstros)]));

/* [carta, peso, carta, peso...] -> {carta: peso} */
const emPesos = lista => {
  const pesos = {};
  for (let i = 0; i < lista.length; i += 2) pesos[lista[i]] = lista[i + 1];
  return pesos;
};
/* `id` é o número de quem é do disco. Quem chegou com esta edição tem no lugar
 * dele "grande-torneio:chave", `copia` (de quem é o jeito de jogar) e `rosto`,
 * que diz de onde no disco vem a cara. `quadro` é a cara na folha (disco.js). */
const RETRATOS_DO_DISCO = 40;
const DESTA_EDICAO = JOGO.adversarios.filter(a => !a.id).map(a => a.chave);
const ADVERSARIOS = JOGO.adversarios.map((a, ordem) => {
  const pronto = {...a, ordem, quadro: a.id || RETRATOS_DO_DISCO + DESTA_EDICAO.indexOf(a.chave), busca: simples(`${a.nome} ${a.chave}`)};
  for (const qual of ['deck', ...CONJUNTOS]) if (a[qual]) pronto[qual] = emPesos(a[qual]);
  if (a.original) pronto.original = Object.fromEntries(Object.entries(a.original).map(([q, lista]) => [q, emPesos(lista)]));
  return pronto;
});
const POR_CHAVE = new Map(ADVERSARIOS.map(a => [a.chave, a]));
const POR_LETRAS_DE_ADVERSARIO = new Map(ADVERSARIOS.flatMap(a => {
  const nomes = [a.chave, a.nome];
  if (a.id) nomes.push(String(a.id));
  if (a.chave.includes(':')) nomes.push(a.chave.split(':')[1]);
  return nomes.map(nome => [letras(nome), a.chave]);
}));

/* As cartas que respondem a uma busca, as mais parecidas primeiro. */
function procurar(texto, ids = IDS, nome = id => CARTAS[id].nome) {
  const pedido = simples(texto);
  if (!pedido) return ids.slice();
  const numero = /^#?\d+$/.test(pedido) ? Number(pedido.replace('#', '')) : 0;
  const palavras = pedido.split(' '), notas = [];
  for (const id of ids) {
    const alvo = simples(nome(id)), original = CARTAS[id].busca;
    let nota = 99;
    for (const n of alvo === original ? [alvo] : [alvo, original]) {
      if (n === pedido || id === numero) nota = 0;
      else if (n.startsWith(pedido)) nota = Math.min(nota, 1);
      else if (palavras.every(p => n.split(' ').some(q => q.startsWith(p)))) nota = Math.min(nota, 2);
      else if (n.replace(/ /g, '').includes(pedido.replace(/ /g, ''))) nota = Math.min(nota, 3);
    }
    if (nota < 99) notas.push([nota, id]);
  }
  return notas.sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(par => par[1]);
}
