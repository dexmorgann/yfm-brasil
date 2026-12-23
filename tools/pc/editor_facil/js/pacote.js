/* O mod em arquivos: escreve e lê o mod.json que o jogo entende
 * (notes/modding.md, gameplay-tables.md, more-duelists.md) e o .zip que se
 * leva para o jogo. */

/* --- zip -------------------------------------------------------------------- */

const TABELA_CRC = Uint32Array.from({length: 256}, (_, n) => {
  for (let i = 0; i < 8; i++) n = n & 1 ? n >>> 1 ^ 0xEDB88320 : n >>> 1;
  return n;
});
function crc32(bytes) {
  let c = 0xFFFFFFFF;
  for (const b of bytes) c = TABELA_CRC[(c ^ b) & 255] ^ c >>> 8;
  return (c ^ 0xFFFFFFFF) >>> 0;
}
const emBytes = texto => new TextEncoder().encode(texto);
const emTexto = bytes => new TextDecoder().decode(bytes).replace(/^\uFEFF/, '');

/* Map caminho -> bytes num .zip sem compressão (os PNG já vêm comprimidos). */
function fazerZip(arquivos) {
  const agora = new Date(), partes = [], indice = [];
  const hora = agora.getHours() << 11 | agora.getMinutes() << 5 | agora.getSeconds() >> 1;
  const dia = (agora.getFullYear() - 1980) << 9 | (agora.getMonth() + 1) << 5 | agora.getDate();
  let onde = 0;
  const campos = (vista, inicio, valores) => {
    for (const [tamanho, valor] of valores) {
      if (tamanho === 2) vista.setUint16(inicio, valor, true);
      else vista.setUint32(inicio, valor, true);
      inicio += tamanho;
    }
  };
  for (const [caminho, dados] of arquivos) {
    const nome = emBytes(caminho), crc = crc32(dados);
    /* 0x0800: o nome está em UTF-8. */
    const comum = [[2, 20], [2, 0x0800], [2, 0], [2, hora], [2, dia], [4, crc], [4, dados.length], [4, dados.length],
      [2, nome.length], [2, 0]];
    const local = new Uint8Array(30 + nome.length), central = new Uint8Array(46 + nome.length);
    campos(new DataView(local.buffer), 0, [[4, 0x04034B50], ...comum]);
    local.set(nome, 30);
    campos(new DataView(central.buffer), 0, [[4, 0x02014B50], [2, 20], ...comum, [2, 0], [2, 0], [2, 0], [4, 0], [4, onde]]);
    central.set(nome, 46);
    partes.push(local, dados);
    indice.push(central);
    onde += local.length + dados.length;
  }
  const tamanho = indice.reduce((a, b) => a + b.length, 0), fim = new Uint8Array(22);
  campos(new DataView(fim.buffer), 0, [[4, 0x06054B50], [2, 0], [2, 0], [2, indice.length], [2, indice.length],
    [4, tamanho], [4, onde], [2, 0]]);
  return new Blob([...partes, ...indice, fim], {type: 'application/zip'});
}

async function lerZip(arquivo) {
  const bytes = new Uint8Array(await arquivo.arrayBuffer()), v = new DataView(bytes.buffer), saida = new Map();
  let fim = bytes.length - 22;
  while (fim >= 0 && v.getUint32(fim, true) !== 0x06054B50) fim--;
  if (fim < 0) throw new Error('Este arquivo não é um .zip que dê para abrir.');
  let em = v.getUint32(fim + 16, true);
  for (let n = v.getUint16(fim + 10, true); n > 0; n--) {
    if (v.getUint32(em, true) !== 0x02014B50) throw new Error('O .zip está incompleto. Baixe-o de novo.');
    const metodo = v.getUint16(em + 10, true), cheio = v.getUint32(em + 20, true), onde = v.getUint32(em + 42, true);
    const nome = v.getUint16(em + 28, true), extra = v.getUint16(em + 30, true), nota = v.getUint16(em + 32, true);
    const caminho = emTexto(bytes.subarray(em + 46, em + 46 + nome)).replace(/\\/g, '/');
    em += 46 + nome + extra + nota;
    if (caminho.endsWith('/') || caminho.startsWith('__MACOSX/')) continue;
    const inicio = onde + 30 + v.getUint16(onde + 26, true) + v.getUint16(onde + 28, true);
    const dados = bytes.subarray(inicio, inicio + cheio);
    if (metodo === 0) saida.set(caminho, dados.slice());
    else if (metodo === 8) {
      if (typeof DecompressionStream === 'undefined') throw new Error('Este navegador é antigo demais para abrir .zip. Extraia o .zip e abra o mod.json de dentro dele.');
      const fluxo = new Blob([dados]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
      saida.set(caminho, new Uint8Array(await new Response(fluxo).arrayBuffer()));
    } else throw new Error(`O arquivo ${caminho} do .zip usa uma compressão que esta página não lê.`);
  }
  return saida;
}

/* --- escrever o mod ------------------------------------------------------------ */

const tipoDoJogo = i => JOGO.tipos[i][0], atributoDoJogo = i => JOGO.atributos[i][0], estrelaDoJogo = i => i ? JOGO.estrelas[i][0] : 0;
const porNumero = lista => Object.entries(lista).sort((a, b) => a[0] - b[0]);
const comNomes = lista => Object.fromEntries(porNumero(lista).map(([id, n]) => [nomeNoMod(id), n]));

/* Um texto do mod pode vir numa língua só ou em várias ({"pt": ..., "en": ...}).
 * A página mostra e muda o português; os outros voltam como vieram enquanto
 * ninguém mexe no texto. */
const emPortugues = v => v && typeof v === 'object' && !Array.isArray(v) ? v.pt ?? v.en ?? Object.values(v)[0] : v;
const temLinguas = v => v !== emPortugues(v);
const comLinguas = (novo, antes) => temLinguas(antes) && igual(emPortugues(antes), novo) ? antes : novo;

/* O id do adversário do jogo dentro do mod (o arquivo do retrato usa). */
const idDoTrocado = chave => apelido(chave, 'adversario');

function escreverConjunto(c) {
  return c.fixo ? {fixed: true, ...comNomes(c.fixo)} : {replace: true, ...comNomes(c.p)};
}

function escreverCartas(m, arquivos, falta) {
  const lista = [...(P.resto?.cards || [])], senhas = {...(P.resto?.passwords || {})};
  for (const [id, c] of porNumero(P.cartas)) {
    const e = {...(c.extra || {}), replace: CARTAS[id].ref || Number(id)};
    if ('nome' in c) e.name = c.nome;
    if ('texto' in c) e.description = temLinguas(e.description) && limpo(emPortugues(e.description)) === c.texto ? e.description : c.texto;
    if ('atk' in c) e.attack = c.atk;
    if ('def' in c) e.defense = c.def;
    if ('tipo' in c) e.type = tipoDoJogo(c.tipo);
    if ('atributo' in c) e.attribute = atributoDoJogo(c.atributo);
    if ('nivel' in c) e.level = c.nivel;
    if ('estrelas' in c) e.stars = c.estrelas.map(estrelaDoJogo);
    if ('senha' in c) e.password = c.senha;
    if (c.arte) {
      e.art = `cartas/${id}.png`;
      arquivos.set(e.art, falta(c.arte));
    }
    if ('preco' in c) senhas[nomeNoMod(id)] = {starchips: c.preco};
    if (Object.keys(e).length > 1) lista.push(e);
  }
  if (lista.length) m.cards = lista;
  if (Object.keys(senhas).length) m.passwords = senhas;
}

function escreverAdversarios(m, arquivos, falta) {
  const lista = [...(P.resto?.duelists || [])], decks = {...(P.resto?.decks || {})}, premios = {...(P.resto?.drops || {})};
  const comRetrato = (e, chave) => {
    if (!chave) return;
    e.portrait = `retratos/${e.id}.png`;
    arquivos.set(e.portrait, falta(chave));
  };
  for (const [chave, quem] of Object.entries(P.quem)) {
    const e = {...(quem.extra || {}), id: idDoTrocado(chave), replace: chave};
    if (quem.nome) e.name = comLinguas(quem.nome, e.name);
    comRetrato(e, quem.retrato);
    lista.push(e);
  }
  for (const n of P.novos) {
    const e = {...(n.extra || {}), id: n.id, copy: n.copia, name: comLinguas(n.nome, n.extra?.name)};
    if (!n.torneio && e.campaign?.before) delete e.campaign;
    comRetrato(e, n.retrato);
    if (n.depois) e.unlock = {beat: n.depois};
    if (n.torneio) {
      const t = n.torneio, antes = n.extra?.campaign || {}, texto = (campo, meu, novo) => temLinguas(antes[campo]) && igual(meu, telasDe(antes[campo])) ? antes[campo] : novo;
      e.campaign = {...antes, before: t.antes, title: texto('title', [t.titulo], t.titulo || 'Desafio extra'),
        intro: texto('intro', t.intro, paginas(t.intro, '...')), won: texto('won', t.venceu, paginas(t.venceu, 'Você venceu!\nO que você quer fazer?'))};
      if (t.personagem) e.campaign.character = t.personagem;
    }
    lista.push(e);
  }
  for (const [chave, tem] of Object.entries(P.pools)) {
    if (tem.deck) decks[chave] = escreverConjunto(tem.deck);
    const caem = {...(premios[chave] || {})};
    for (const qual of CONJUNTOS) if (tem[qual]) caem[qual] = escreverConjunto(tem[qual]);
    if (Object.keys(caem).length) premios[chave] = caem;
  }
  if (lista.length) m.duelists = lista;
  if (Object.keys(decks).length) m.decks = decks;
  if (Object.keys(premios).length) m.drops = premios;
}
const limpo = texto => String(texto).replace(/\s+/g, ' ').trim();
const telasDe = v => [emPortugues(v) || []].flat().map(String);
/* As telas de fala de um texto: até três linhas de até 32 letras em cada. */
function paginas(lista, padrao) {
  const telas = [];
  for (const texto of lista || []) {
    const linhas = String(texto).split('\n').flatMap(linha => quebrar(linha, 32));
    for (let i = 0; i < linhas.length; i += 3) telas.push(linhas.slice(i, i + 3).join('\n'));
  }
  return telas.length ? telas : [padrao];
}
function quebrar(texto, tamanho) {
  const linhas = [];
  let linha = '';
  for (const palavra of texto.split(/\s+/).filter(Boolean)) {
    if (linha && linha.length + 1 + palavra.length > tamanho) linhas.push(linha), linha = '';
    linha += (linha ? ' ' : '') + palavra;
    while (linha.length > tamanho) linhas.push(linha.slice(0, tamanho)), linha = linha.slice(tamanho);
  }
  if (linha) linhas.push(linha);
  return linhas;
}

function escreverTabelas(m) {
  const fusoes = [...(P.resto?.fusions || [])], feitas = new Map();
  for (const f of P.fusoes) for (const a of f.a) for (const b of f.b) feitas.set(chaveDoPar(a, b), [a, b, f.r]);
  for (const [a, b, r] of feitas.values()) fusoes.push({with: [nomeNoMod(a), nomeNoMod(b)], result: r ? nomeNoMod(r) : null});
  if (fusoes.length) m.fusions = fusoes;

  const equips = [...(P.resto?.equips || [])];
  /* O bônus de todos vale também para o Megamorph; a entrada dele o mantém. */
  if (P.regras.equip != null && !['atk', 'def'].every(qual => P.equips[MEGAMORPH]?.[qual] != null)) equips.push({card: CARTAS[MEGAMORPH].nome, bonus: 1000});
  for (const [id, e] of porNumero(P.equips)) {
    const regra = {...(e.extra || {}), card: nomeNoMod(id)}, entra = [], sai = [];
    for (const [tipo, serve] of Object.entries(e.tipos || {})) (serve ? entra : sai).push(tipoDoJogo(tipo));
    for (const [m2, serve] of porNumero(e.cartas || {})) (serve ? entra : sai).push(nomeNoMod(m2));
    if (entra.length) regra.add = entra;
    if (sai.length) regra.remove = sai;
    if (e.atk != null && e.atk === e.def) regra.bonus = e.atk;
    else Object.assign(regra, {...(e.atk != null && {bonus_attack: e.atk}), ...(e.def != null && {bonus_defense: e.def})});
    equips.push(regra);
  }
  if (equips.length) m.equips = equips;

  const rituais = [...(P.resto?.rituals || [])];
  for (const [id, r] of porNumero(P.rituais)) {
    if (!r.resultado || !r.tributos?.length) continue;
    const regra = {...(r.extra || {}), card: nomeNoMod(id), tributes: r.tributos.map(t => typeof t === 'object' ? {type: tipoDoJogo(t.tipo)} : nomeNoMod(t)), result: nomeNoMod(r.resultado)};
    if (r.de && r.de !== 'field') regra.tributes_from = r.de;
    rituais.push(regra);
  }
  if (rituais.length) m.rituals = rituais;

  const inicial = P.inicial.map(d => ({name: d.nome || 'Deck inicial', ...comNomes(d.cartas)}));
  if (inicial.length) m.starter = inicial;
}

function escreverRegras(m) {
  const r = P.regras, limites = {...(P.resto?.limits || {})}, vida = typeof limites.life_points === 'object' ? {...limites.life_points} : {};
  if (r.vida) vida.player = r.vida;
  if (r.vidaDele) vida.opponent = r.vidaDele;
  if (r.vidas) vida.duelists = {...(vida.duelists || {}), ...Object.fromEntries(Object.entries(r.vidas).map(([c, n]) => [c, {opponent: n}]))};
  if (Object.keys(vida).length) limites.life_points = vida;
  if (r.copias) limites.deck_copies = r.copias;
  if (r.espadas) limites.swords_turns = r.espadas;
  if (r.premio) limites.starchip_prize = {...(limites.starchip_prize || {}), ...r.premio};
  if (r.starchips) limites.new_game_starchips = r.starchips;
  if (Object.keys(limites).length) m.limits = limites;
  if (r.equip != null) m.equip_bonus_default = r.equip;
  if (r.campos) {
    m.terrain_bonus = {...(P.resto?.terrain_bonus || {})};
    for (const [par, pontos] of Object.entries(r.campos)) {
      const [campo, tipo] = par.split(':').map(Number), nome = JOGO.campos[campo][0];
      m.terrain_bonus[nome] = {...(m.terrain_bonus[nome] || {}), [tipoDoJogo(tipo)]: pontos};
    }
  } else if (P.resto?.terrain_bonus) m.terrain_bonus = P.resto.terrain_bonus;
}

const MODS_DA_EDICAO = ['equilibrio', 'cartas-novas', 'grande-torneio', 'decks-iniciais'];
/* {id, arquivos: Map caminho -> bytes}. O jogo lê o mod.json; fm-editor.json é
 * só desta página, para abrir o mod de novo com tudo no lugar. */
async function gerarMod() {
  const i = P.info, id = apelido(i.id), arquivos = new Map(), pedidos = [];
  const m = {id, name: i.nome.trim() || 'Meu mod', version: i.versao || '1.0'};
  if (i.autor) m.author = i.autor;
  m.description = i.descricao || resumoDoMod();
  Object.assign(m, P.resto?.manifesto || {}, {id, name: m.name, version: m.version, enabled: true, restart: true});
  /* Por cima dos mods desta edição, que são a base do que a página mostra; um
   * deles, aberto aqui, fica onde estava: um esperaria o outro. */
  const depoisDe = P.resto?.manifesto?.after || [];
  if (!MODS_DA_EDICAO.includes(id)) m.after = [...new Set([...depoisDe, ...MODS_DA_EDICAO])];
  for (const [caminho, texto] of Object.entries(P.resto?.arquivos || {})) pedidos.push([caminho, texto]);
  const falta = chave => chave;
  escreverCartas(m, arquivos, falta);
  escreverAdversarios(m, arquivos, falta);
  escreverTabelas(m);
  escreverRegras(m);
  for (const [caminho, chave] of [...pedidos, ...arquivos]) {
    const blob = await Cofre.pegar(chave);
    if (blob) arquivos.set(caminho, new Uint8Array(await blob.arrayBuffer()));
    else arquivos.delete(caminho);
  }
  for (const e of [...(m.cards || []), ...(m.duelists || [])]) {
    if (e.art && !arquivos.has(e.art) && !Object.keys(P.resto?.arquivos || {}).includes(e.art)) delete e.art;
    if (e.portrait && !arquivos.has(e.portrait)) delete e.portrait;
  }
  const manifesto = emBytes(JSON.stringify(m, null, 1) + '\n');
  const saida = new Map([['mod.json', manifesto], ...arquivos]);
  saida.set('fm-editor.json', emBytes(JSON.stringify({confere: crc32(manifesto), projeto: P})));
  return {id, manifesto: m, arquivos: saida};
}
const comPasta = ({id, arquivos}) => new Map([...arquivos].map(([caminho, dados]) => [`${id}/${caminho}`, dados]));

/* --- ler um mod ------------------------------------------------------------------- */

/* mod.json aceita comentários, vírgula sobrando e números 0x. */
function lerJson(texto) {
  try {
    return JSON.parse(texto);
  } catch {
    const limpo = texto.replace(/"(?:[^"\\]|\\.)*"|\/\/[^\n]*|\/\*[\s\S]*?\*\/|,(?=\s*(?:\/\/[^\n]*\s*|\/\*[\s\S]*?\*\/\s*)*[\]}])|\b0x[0-9a-f]+\b/gi,
      p => p[0] === '"' ? p : /^0x/i.test(p) ? String(Number(p)) : '');
    return JSON.parse(limpo);
  }
}

const dono = (objeto, chave) => Object.prototype.hasOwnProperty.call(objeto, chave);
const LIDOS = ['id', 'name', 'version', 'author', 'description', 'enabled', 'restart', 'cards', 'passwords', 'duelists', 'decks',
  'drops', 'fusions', 'equips', 'rituals', 'starter', 'limits', 'equip_bonus_default', 'terrain_bonus'];

/* Um conjunto do mod por cima do que o jogo tem (notes/gameplay-tables.md):
 * null quando nomeia uma carta que não é desta edição. */
function lerConjunto(edicao, base) {
  const pesos = {}, fora = [];
  for (const [nome, n] of Object.entries(edicao)) {
    if (['replace', 'fixed', 'setting', 'value'].includes(nome)) continue;
    const id = cartaNomeada(nome);
    if (!id || typeof n !== 'number') return null;
    if (n > 0) pesos[id] = n;
    else fora.push(id);
  }
  if (edicao.fixed) return {fixo: pesos};
  const resto = {};
  if (!edicao.replace) for (const [k, w] of Object.entries(base)) if (!(k in pesos) && !fora.includes(Number(k))) resto[k] = w;
  const listados = soma(pesos);
  if (listados >= TOTAL || !Object.keys(resto).length) return Object.keys(pesos).length ? {p: arredondar(pesos), f: []} : null;
  return {p: {...pesos, ...arredondar(resto, Math.max(TOTAL - listados, Object.keys(resto).length))}, f: Object.keys(pesos).map(Number)};
}

async function abrirMod(arquivos) {
  const manifestos = [...arquivos.keys()].filter(c => /(^|\/)mod\.json$/.test(c)).sort((a, b) => a.length - b.length);
  if (!manifestos.length) throw new Error('Não achei um mod.json aí dentro. Escolha o .zip de um mod do jogo.');
  const pasta = manifestos[0].slice(0, -'mod.json'.length), meus = new Map();
  for (const [caminho, dados] of arquivos) if (caminho.startsWith(pasta)) meus.set(caminho.slice(pasta.length), dados);
  let m;
  try {
    m = lerJson(emTexto(meus.get('mod.json')));
  } catch {
    throw new Error('O mod.json deste mod tem um erro de escrita, e o jogo também não o leria.');
  }
  const novo = vazio(), avisos = [];
  const guardarImagem = async caminho => {
    const dados = meus.get(caminho);
    return dados ? Desenhos.por(new Blob([dados], {type: 'image/png'})) : null;
  };
  const meuArquivo = meus.get('fm-editor.json');
  if (meuArquivo) {
    try {
      const {confere, projeto} = JSON.parse(emTexto(meuArquivo));
      if (confere === crc32(meus.get('mod.json'))) {
        const p = aberto(projeto);
        for (const c of Object.entries(p.cartas)) if (c[1].arte) c[1].arte = await guardarImagem(`cartas/${c[0]}.png`);
        for (const n of p.novos) if (n.retrato) n.retrato = await guardarImagem(`retratos/${n.id}.png`);
        for (const [chave, q] of Object.entries(p.quem)) if (q.retrato) q.retrato = await guardarImagem(`retratos/${idDoTrocado(chave)}.png`);
        for (const [caminho, chave] of Object.entries(p.resto?.arquivos || {})) if (meus.has(caminho)) await Cofre.por(chave, new Blob([meus.get(caminho)]));
        return {projeto: p, avisos};
      }
    } catch { /* o arquivo da página não serve: vale o mod.json */ }
  }
  Object.assign(novo.info, {id: apelido(m.id || pasta.split('/').filter(Boolean).pop() || m.name || ''), nome: String(m.name || m.id || 'Mod'),
    autor: String(m.author || ''), versao: String(m.version || '1.0'), descricao: String(m.description || '')});
  const resto = {manifesto: {}, arquivos: {}};
  for (const [chave, valor] of Object.entries(m)) if (!LIDOS.includes(chave)) resto.manifesto[chave] = valor;
  if (Object.keys(resto.manifesto).some(k => ['library', 'libraries', 'data', 'textures', 'audio', 'text', 'packs', 'title', 'settings'].includes(k))) {
    avisos.push('Este mod tem partes que esta página não edita (código, músicas, telas...). Elas ficam guardadas como estavam.');
  }
  /* Uma tabela pode estar no mod.json, num arquivo que ele nomeia ou numa pasta. */
  const tabela = (chave, emLista) => {
    let valor = m[chave];
    if (typeof valor === 'string') usados.add(valor), valor = meus.has(valor) ? lerJson(emTexto(meus.get(valor))) : null;
    const tudo = emLista ? [...(Array.isArray(valor) ? valor : [])] : {...(valor || {})};
    for (const [caminho, dados] of meus) {
      const nome = new RegExp(`^${chave}/([^/]+)\\.json$`).exec(caminho);
      if (!nome) continue;
      usados.add(caminho);
      if (emLista) tudo.push({...lerJson(emTexto(dados)), id: nome[1]});
      else tudo[nome[1]] = lerJson(emTexto(dados));
    }
    return tudo;
  };
  const usados = new Set(['mod.json', 'fm-editor.json']);
  const sobra = (chave, item) => (resto[chave] ||= []).push(item);

  for (const e of Array.isArray(m.cards) ? m.cards : []) {
    const id = dono(e, 'replace') ? cartaNomeada(String(e.replace)) : 0;
    if (!id) { sobra('cards', e); continue; }
    const c = novo.cartas[id] ||= {}, extra = {};
    for (const [k, v] of Object.entries(e)) {
      if (k === 'replace') continue;
      else if (k === 'name') c.nome = String(v);
      else if (k === 'description') {
        c.texto = limpo(emPortugues(v));
        if (temLinguas(v)) extra[k] = v;
      }
      else if (k === 'attack') c.atk = Number(v);
      else if (k === 'defense') c.def = Number(v);
      else if (k === 'level') c.nivel = Number(v);
      else if (k === 'type' && tipoNomeado(v) >= 0 && tipoNomeado(v) < MAGIA && !CARTAS[id].magia) c.tipo = tipoNomeado(v);
      else if (k === 'attribute' && indiceDe(JOGO.atributos, v) >= 0) c.atributo = indiceDe(JOGO.atributos, v);
      else if (k === 'stars' && Array.isArray(v)) c.estrelas = [0, 1].map(i => Math.max(0, v[i] ? indiceDe(JOGO.estrelas, v[i]) : 0));
      else if (k === 'password') c.senha = v == null ? '' : String(v);
      else if (k === 'art' && typeof v === 'string' && meus.has(v)) usados.add(v), c.arte = await guardarImagem(v);
      else extra[k] = v;
    }
    if (Object.keys(extra).length) c.extra = {...(c.extra || {}), ...extra};
  }
  for (const [nome, e] of Object.entries(m.passwords || {})) {
    const id = cartaNomeada(nome);
    if (id && e && typeof e === 'object' && Object.keys(e).every(k => ['password', 'starchips'].includes(k))) {
      const c = novo.cartas[id] ||= {};
      if ('password' in e) c.senha = e.password == null ? '' : String(e.password);
      if ('starchips' in e) c.preco = Number(e.starchips);
    } else (resto.passwords ||= {})[nome] = e;
  }

  const apelidos = {};
  for (const e of tabela('duelists', true)) {
    const retrato = typeof e.portrait === 'string' ? e.portrait : `portraits/${e.id}.png`;
    const imagem = meus.has(retrato) ? (usados.add(retrato), await guardarImagem(retrato)) : null;
    const extra = {...e}, nome = emPortugues(e.name);
    for (const k of ['id', 'copy', 'replace', 'portrait', ...(temLinguas(e.name) ? [] : ['name'])]) delete extra[k];
    const troca = e.replace != null && POR_LETRAS_DE_ADVERSARIO.get(letras(e.replace));
    const copia = e.copy != null && POR_LETRAS_DE_ADVERSARIO.get(letras(e.copy));
    if (troca) {
      if (e.id) apelidos[letras(e.id)] = troca;
      novo.quem[troca] = {nome, retrato: imagem, ...(Object.keys(extra).length && {extra})};
    } else if (copia && !copia.includes(':')) {
      const id = apelido(e.id || nome || copia, 'rival'), n = {id, nome: String(nome || copia), copia, retrato: imagem};
      delete extra.unlock;
      if (e.id) apelidos[letras(e.id)] = id;
      if (nome) apelidos[letras(nome)] ||= id;
      if (e.unlock?.beat && Object.keys(e.unlock).length === 1) n.depois = POR_LETRAS_DE_ADVERSARIO.get(letras(e.unlock.beat)) || e.unlock.beat;
      else if (e.unlock) extra.unlock = e.unlock;
      if (e.campaign?.before) {
        const t = e.campaign, daPagina = ['before', 'title', 'intro', 'won', 'character'];
        n.torneio = {antes: POR_LETRAS_DE_ADVERSARIO.get(letras(t.before)) || t.before, titulo: telasDe(t.title)[0] || '',
          intro: telasDe(t.intro), venceu: telasDe(t.won), ...(t.character && {personagem: t.character})};
        if (Object.entries(t).every(([k, v]) => daPagina.includes(k) && !temLinguas(v))) delete extra.campaign;
      }
      if (Object.keys(extra).length) n.extra = extra;
      novo.novos.push(n);
    } else sobra('duelists', e);
  }
  const antigo = P;
  P = novo;   // pesosBase olha os adversários novos deste mod
  try {
    const quem = nome => apelidos[letras(nome)] || POR_LETRAS_DE_ADVERSARIO.get(letras(nome));
    const aplicar = (chave, qual, edicao) => {
      const atual = novo.pools[chave]?.[qual], c = edicao && lerConjunto(edicao, atual?.p || pesosBase(chave, qual));
      if (c) (novo.pools[chave] ||= {})[qual] = c;
      return !!c;
    };
    for (const [nome, e] of Object.entries(tabela('decks', false))) {
      const alvos = letras(nome) === 'all' ? ADVERSARIOS.filter(a => a.id && a.deck).map(a => a.chave) : [quem(nome)].filter(Boolean);
      if (!alvos.length || !alvos.every(chave => aplicar(chave, 'deck', e))) (resto.decks ||= {})[nome] = e;
    }
    for (const [nome, tres] of Object.entries(tabela('drops', false))) {
      const alvos = letras(nome) === 'all' ? ADVERSARIOS.filter(a => a.id).map(a => a.chave) : [quem(nome)].filter(Boolean);
      for (const [q, e] of Object.entries(tres || {})) {
        const qual = {pow: 'pow', sapow: 'pow', bcd: 'bcd', tec: 'tec', satec: 'tec'}[letras(q)];
        if (!qual || !alvos.length || !alvos.every(chave => aplicar(chave, qual, e))) ((resto.drops ||= {})[nome] ||= {})[q] = e;
      }
    }
  } finally {
    P = antigo;
  }
  for (const f of Array.isArray(m.fusions) ? m.fusions : []) {
    const par = Array.isArray(f.with) && f.with.length === 2 && Object.keys(f).every(k => ['with', 'result'].includes(k))
      ? f.with.map(x => cartaNomeada(String(x))) : [];
    const r = f.result == null ? 0 : cartaNomeada(String(f.result));
    if (par.length === 2 && par[0] && par[1] && (f.result == null || r)) novo.fusoes.push({a: [par[0]], b: [par[1]], r});
    else sobra('fusions', f);
  }
  novo.fusoes = juntarFusoes(novo.fusoes);
  for (const e of Array.isArray(m.equips) ? m.equips : []) {
    const id = cartaNomeada(String(e.card)), regra = {}, extra = {};
    if (!id || !EQUIPA[id] || novo.equips[id] || e.replace || e.setting) { sobra('equips', e); continue; }
    let serve = true;
    for (const [k, valor] of [['add', true], ['remove', false]]) {
      for (const nome of [e[k] || []].flat()) {
        const tipo = tipoNomeado(nome), c = cartaNomeada(String(nome));
        if (tipo >= 0 && tipo < MAGIA) (regra.tipos ||= {})[tipo] = valor;
        else if (c) (regra.cartas ||= {})[c] = valor;
        else serve = false;
      }
    }
    for (const [k, v] of Object.entries(e)) {
      if (['card', 'add', 'remove'].includes(k)) continue;
      if (k === 'bonus') regra.atk ??= v, regra.def ??= v;
      else if (k === 'bonus_attack') regra.atk = v;
      else if (k === 'bonus_defense') regra.def = v;
      else extra[k] = v;
    }
    if (Object.keys(extra).length) regra.extra = extra;
    if (serve) novo.equips[id] = regra;
    else sobra('equips', e);
  }
  for (const e of Array.isArray(m.rituals) ? m.rituals : []) {
    const id = cartaNomeada(String(e.card)), r = e.result != null && cartaNomeada(String(e.result));
    const tributos = [e.tributes || []].flat().map(t => {
      const tipo = t && typeof t === 'object' && Object.keys(t).join() === 'type' ? tipoNomeado(t.type) : -1;
      return typeof t !== 'object' ? cartaNomeada(String(t)) : tipo >= 0 && tipo < MAGIA ? {tipo} : 0;
    });
    if (id && r && CARTAS[id].tipo === RITUAL && tributos.length && tributos.every(Boolean) && !e.setting) {
      novo.rituais[id] = {tributos, resultado: r, ...(e.tributes_from && {de: e.tributes_from})};
    } else sobra('rituals', e);
  }
  for (const d of [m.starter || []].flat()) {
    const c = lerConjunto({...Object.fromEntries(Object.entries(d).filter(([k]) => !['name', 'weight'].includes(k))), fixed: true}, {});
    if (c) novo.inicial.push({nome: String(d.name || ''), cartas: c.fixo});
    else avisos.push('Um deck inicial deste mod usa cartas que não são desta edição e ficou de fora.');
  }
  lerRegras(m, novo, resto);
  for (const [caminho, dados] of meus) {
    if (usados.has(caminho)) continue;
    const chave = `arquivo-${crc32(dados).toString(16)}-${dados.length}`;
    await Cofre.por(chave, new Blob([dados]));
    resto.arquivos[caminho] = chave;
  }
  if (resto.cards || resto.duelists || resto.decks || resto.drops) avisos.push('Uma parte deste mod (cartas novas, por exemplo) só o editor avançado edita. Ela fica guardada como estava.');
  if (Object.entries(resto).some(([, v]) => Object.keys(v).length)) novo.resto = resto;
  return {projeto: novo, avisos};
}

function lerRegras(m, novo, resto) {
  const l = {...(m.limits || {})}, r = novo.regras;
  const tirar = (chave, para, serve = v => typeof v === 'number') => {
    if (serve(l[chave])) r[para] = l[chave], delete l[chave];
  };
  const v = l.life_points;
  if (typeof v === 'number') r.vida = r.vidaDele = v, delete l.life_points;
  else if (v && typeof v === 'object') {
    const {start, player, opponent, duelists, ...outros} = v, vidas = {};
    if (player ?? start) r.vida = player ?? start;
    if (opponent ?? start) r.vidaDele = opponent ?? start;
    let todas = true;
    for (const [nome, n] of Object.entries(duelists || {})) {
      const chave = POR_LETRAS_DE_ADVERSARIO.get(letras(nome)), vida = typeof n === 'number' ? 0 : n?.opponent;
      if (chave && vida && Object.keys(n).length === 1) vidas[chave] = vida;
      else todas = false;
    }
    if (todas) {
      if (Object.keys(vidas).length) r.vidas = vidas;
      if (Object.keys(outros).length) l.life_points = outros;
      else delete l.life_points;
    } else l.life_points = {...outros, duelists};
  }
  tirar('deck_copies', 'copias');
  tirar('swords_turns', 'espadas');
  tirar('new_game_starchips', 'starchips');
  tirar('starchip_prize', 'premio', x => x && typeof x === 'object');
  if (Object.keys(l).length) resto.limits = l;
  if (typeof m.equip_bonus_default === 'number') r.equip = m.equip_bonus_default;
  for (const [nome, tipos] of Object.entries(m.terrain_bonus || {})) {
    const campo = JOGO.campos.findIndex(c => letras(c[0]) === letras(nome));
    for (const [t, pontos] of Object.entries(typeof tipos === 'object' ? tipos : {})) {
      const tipo = tipoNomeado(t);
      if (campo >= 0 && tipo >= 0) (r.campos ||= {})[`${campo}:${tipo}`] = pontos;
    }
    if (campo < 0) (resto.terrain_bonus ||= {})[nome] = tipos;
  }
}

const indiceDe = (lista, valor) => typeof valor === 'number' ? (lista[valor] ? valor : -1) : lista.findIndex(par => par[0] && letras(par[0]) === letras(valor));
const tipoNomeado = valor => indiceDe(JOGO.tipos, valor);

/* As regras de uma mesma carta com o mesmo resultado viram uma linha só. */
function juntarFusoes(lista) {
  const grupos = new Map();
  for (const f of lista) {
    const chave = `${f.a[0]}:${f.r}`;
    if (grupos.has(chave)) grupos.get(chave).b.push(...f.b.filter(b => !grupos.get(chave).b.includes(b)));
    else grupos.set(chave, {a: [...f.a], b: [...f.b], r: f.r});
  }
  return [...grupos.values()];
}
