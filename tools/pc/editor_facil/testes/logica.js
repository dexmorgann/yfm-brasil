/* A lógica da página sem navegador: node logica.js dados.json casos.json pasta
 * (quem chama é o testar.py). Escreve na pasta os mods que gera, para o Python
 * e o jogo conferirem. */
const fs = require('fs'), path = require('path'), vm = require('vm'), zlib = require('zlib');
const [arquivoDeDados, arquivoDeCasos, saida] = process.argv.slice(2), JS = path.join(__dirname, '..', 'js');

const dados = fs.readFileSync(arquivoDeDados, 'utf8');
const mundo = {console, setTimeout, TextEncoder, TextDecoder, Blob, Response, DecompressionStream, URL, performance, Node: class {},
  atob: s => Buffer.from(s, 'base64').toString('binary'), document: {querySelector: () => ({textContent: dados}), documentElement: {}},
  localStorage: {m: new Map(), getItem(k) { return this.m.get(k) ?? null; }, setItem(k, v) { this.m.set(k, v); }, removeItem(k) { this.m.delete(k); }}};
mundo.__casos = JSON.parse(fs.readFileSync(arquivoDeCasos, 'utf8'));
mundo.__png = png;
mundo.__escrever = (nome, bytes) => fs.writeFileSync(path.join(saida, nome), Buffer.from(bytes));
mundo.__ler = nome => new Uint8Array(fs.readFileSync(path.join(saida, nome)));
mundo.__pasta = raiz => {
  const tudo = new Map(), andar = pasta => {
    for (const e of fs.readdirSync(pasta, {withFileTypes: true})) {
      const inteiro = path.join(pasta, e.name);
      if (e.isDirectory()) andar(inteiro);
      else tudo.set(path.relative(path.dirname(raiz), inteiro).split(path.sep).join('/'), new Uint8Array(fs.readFileSync(inteiro)));
    }
  };
  andar(raiz);
  return tudo;
};
vm.createContext(mundo);
const fontes = ['base', 'dados', 'contas', 'projeto', 'pacote', 'revisao'].map(n => fs.readFileSync(path.join(JS, `${n}.js`), 'utf8'));
vm.runInContext(`${fontes.join('\n')}\n;globalThis.__fim = (${testes})().catch(e => { console.log('ERRO', e.stack); return 1; });`, mundo, {filename: 'pagina.js'});
mundo.__fim.then(erros => { process.exitCode = erros ? 1 : 0; });

/* Uma figura PNG de verdade, larga por alta. */
function png(largura, altura, cor) {
  const linhas = Buffer.alloc(altura * (1 + largura * 3));
  for (let y = 0; y < altura; y++) for (let x = 0; x < largura; x++) for (let k = 0; k < 3; k++) linhas[y * (1 + largura * 3) + 1 + x * 3 + k] = (cor[k] + (x ^ y)) & 255;
  const bloco = (nome, corpo) => {
    const b = Buffer.concat([Buffer.from(nome), corpo]), tudo = Buffer.alloc(b.length + 8);
    tudo.writeUInt32BE(corpo.length), b.copy(tudo, 4), tudo.writeUInt32BE(zlib.crc32(b) >>> 0, b.length + 4);
    return tudo;
  };
  const topo = Buffer.alloc(13);
  topo.writeUInt32BE(largura), topo.writeUInt32BE(altura, 4), topo.set([8, 2, 0, 0, 0], 8);
  return new Uint8Array(Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), bloco('IHDR', topo), bloco('IDAT', zlib.deflateSync(linhas)), bloco('IEND', Buffer.alloc(0))]));
}

/* Roda dentro da página: aqui os nomes são os dos arquivos de js/. */
async function testes() {
  let feitas = 0, erradas = 0;
  const confere = (certo, que, detalhe = '') => {
    feitas++;
    if (!certo) erradas++, console.log(`ERRADO  ${que}`, detalhe);
  };
  const id = nome => { const n = cartaNomeada(nome); if (!n) throw new Error(`não há a carta ${nome}`); return n; };
  const nova = chave => id(`cartas-novas:${chave}`);
  /* Iguais, sem contar a ordem das chaves (o jogo não olha a ordem dos adversários). */
  const emOrdem = v => Array.isArray(v) ? v.map(emOrdem) : v && typeof v === 'object' ? Object.fromEntries(Object.keys(v).sort().map(k => [k, emOrdem(v[k])])) : v;
  const soma2048 = pesos => soma(pesos) === TOTAL && Object.values(pesos).every(n => Number.isInteger(n) && n > 0);

  /* As mesmas contas do gerador do torneio. */
  for (const c of __casos.casos) {
    confere(Math.abs(maoForte(copias(c.deck)) - c.forca) < .01, `força de ${c.nome}`, [maoForte(copias(c.deck)), c.forca]);
    confere(etapaPela(c.forca, c.noTorneio) === c.etapa, `etapa de ${c.nome}`, [etapaPela(c.forca, c.noTorneio), c.etapa]);
    const meus = montarPremios(c.etapa, c.deck);
    for (const qual of CONJUNTOS) {
      const a = meus[qual], b = c.premios[qual], chaves = new Set([...Object.keys(a), ...Object.keys(b)]);
      const longe = [...chaves].filter(k => Math.abs((a[k] || 0) - (b[k] || 0)) > 1);
      confere(!longe.length && soma(a) === TOTAL, `prêmios ${qual} de ${c.nome}`, longe.slice(0, 5).map(k => [CARTAS[k].nome, a[k], b[k]]));
    }
  }

  /* O que a página mostra do jogo. */
  confere(ADVERSARIOS.length === 71 && IDS.length === 782 && DO_DISCO === 722, 'todos os adversários e cartas', [ADVERSARIOS.length, IDS.length, DO_DISCO]);
  confere(new Set(ADVERSARIOS.map(a => a.quadro)).size === 71 && ADVERSARIOS.every(a => a.quadro > 0 && a.quadro < 40 + DESTA_EDICAO.length), 'cada adversário tem a sua cara na folha');
  for (const a of ADVERSARIOS) for (const qual of ['deck', ...CONJUNTOS]) if (a[qual]) confere(soma2048(a[qual]), `${qual} de ${a.chave} soma 2048`, soma(a[qual]));
  confere(!semDono().length, 'toda carta tem quem dê', semDono().length);
  /* As do disco são 25131; as cartas novas herdam as da base e trazem poucas só delas. */
  const doDisco = [...FUSOES.keys()].filter(par => Math.floor(par / 1024) <= DO_DISCO && par % 1024 <= DO_DISCO).length;
  confere(doDisco === 25131, 'as fusões do jogo', doDisco);
  const soDelas = [];
  for (const nova of IDS.slice(DO_DISCO)) {
    const {base, nome, magia} = CARTAS[nova], outras = IDS.filter(x => fusaoDe(nova, x).r !== fusaoDe(base, x).r);
    confere(outras.every(x => CARTAS[fusaoDe(nova, x).r]?.ref), `${nome} funde como ${CARTAS[base].nome}`, outras.map(x => CARTAS[x].nome));
    soDelas.push(...outras.map(x => [...[nova, x].map(k => CARTAS[k].nome).sort(), CARTAS[fusaoDe(nova, x).r].nome].join(' + ')));
    if (!magia) confere(Object.keys(EQUIPA).filter(e => !CARTAS[e].ref).every(e => equipaEm(e, nova) === equipaEm(e, base)), `${nome} se equipa como ${CARTAS[base].nome}`);
  }
  confere(igual([...new Set(soDelas)].sort(), __casos.fusoes), 'as fusões só das cartas novas', [soDelas, __casos.fusoes]);
  const servem = (equip, ...nomes) => nomes.map(nome => equipaEm(nova(equip), nome.includes('-') && !POR_LETRAS.has(letras(nome)) ? nova(nome) : id(nome)));
  confere(igual(servem('murasame-blade', 'Battle Ox', 'Gaia the Fierce Knight', 'marauding-captain', 'Dark Magician'), [false, true, true, false]), 'a espada nova, só em Guerreiros');
  confere(igual(servem('shine-palace', 'Mystical Elf', 'guardian-eatos', 'shining-angel', 'Summoned Skull'), [true, false, true, false]), 'o palácio novo, só em monstros de Luz');
  confere(igual([nova('murasame-blade'), nova('ritual-weapon'), MEGAMORPH, id('Legendary Sword')].map(e => emBonus(bonusDoEquip(e))), ['+800 de ataque', '+1.500', '+1.000', '+500']), 'quanto cada equipamento dá');
  confere(Object.keys(JOGO.rituais).length === 27 && IDS.every(x => (CARTAS[x].tipo === RITUAL) === (x in JOGO.rituais)), 'todo ritual tem a sua receita');
  confere(igual([id('Ultimate Dragon'), nova('curse-of-the-masked-beast')].map(r => fraseDaReceita(receitaDe(r))),
    ['3 Blue-eyes White Dragon invocam Blue-eyes Ultimate Dragon.', 'Mask of Darkness e 2 monstros do tipo Demônio invocam The Masked Beast.']), 'as receitas, em palavras');
  confere(cartaNomeada('cartas-novas:dark-magician-girl:1') === cartaNomeada('cartas-novas:dark-magician-girl') && CARTAS[cartaNomeada('cartas-novas:dark-magician-girl')].nome === 'Dark Magician Girl', 'uma carta nova, pelo nome que os mods lhe dão');
  confere(!cartaNomeada('Dark Magician Girl') && !cartaNomeada('735') && !cartaNomeada('cartas-novas:nada:1'), 'e só por ele, como no jogo');

  /* Decks automáticos: a força pedida, no máximo três cópias, quarenta cartas. */
  for (const forca of [450, 900, 1300, 1700, 2100, 2500, 3000]) {
    for (const tipos of [[0], [1, 7], [15, 14], []]) {
      const deck = montarDeck({forca, tipos}), n = contar(deck);
      confere(soma2048(deck), `deck ${forca} de ${tipos} soma 2048`);
      confere(Math.abs(maoForte(copias(deck)) / forca - 1) < .04, `deck ${forca} de ${tipos} tem a força pedida`, Math.round(maoForte(copias(deck))));
      confere(soma(n) === 40 && Object.values(n).every(x => x >= 1 && x <= 3), `deck contado ${forca} de ${tipos}`, soma(n));
    }
  }
  for (const [nome, tipos, minimo] of [['Guerreiros', [3, 4], 30], ['Zumbis', [2], 30], ['Dragões', [0], 10], ['Mar', [12, 13, 16], 30]]) {
    for (const forca of [800, 1000, 1300]) {
      const c = contarInicial({forca, tipos}), doTema = Object.entries(c).reduce((s, [k, n]) => s + (tipos.includes(CARTAS[k].tipo) ? n : 0), 0);
      confere(soma(c) === 40 && Object.values(c).every(x => x >= 1 && x <= 3), `deck inicial ${nome} ${forca}`);
      confere(doTema >= minimo && Math.abs(maoForte(c) / forca - 1) < .05, `deck inicial ${nome} ${forca} é do tema e tem a força`, [doTema, Math.round(maoForte(c))]);
    }
  }

  /* Pesos: prender um valor não muda os outros presos, e tudo soma 2048. */
  mudar('t', p => porPeso(p, 'Meadow Mage', 'pow', id('Meteor B. Dragon'), 20));
  confere(P.pools['Meadow Mage'].pow.p[id('Meteor B. Dragon')] === 20 && soma2048(P.pools['Meadow Mage'].pow.p), 'uma chance presa');
  mudar('t', p => porPeso(p, 'Meadow Mage', 'pow', id('Kuriboh'), 300));
  confere(P.pools['Meadow Mage'].pow.p[id('Meteor B. Dragon')] === 20 && P.pools['Meadow Mage'].pow.p[id('Kuriboh')] === 300 && soma2048(P.pools['Meadow Mage'].pow.p), 'duas chances presas');
  mudar('t', p => tirarCarta(p, 'Meadow Mage', 'pow', id('Kuriboh')));
  confere(!(id('Kuriboh') in P.pools['Meadow Mage'].pow.p) && soma2048(P.pools['Meadow Mage'].pow.p), 'tirar uma carta');
  desfazer(), desfazer(), desfazer();
  confere(!mudancas().length && igual(P.pools, {}), 'desfazer volta ao começo');
  refazer();
  confere(mudancas().length === 1, 'refazer');
  desfazer();
  mudar('t', p => porNoDeck(p, 'Kaiba', [id('Dark Magician')]));
  confere(id('Dark Magician') in pesosDe('Kaiba', 'deck') && caiDe('Kaiba', id('Dark Magician')), 'o que entra no deck também vira prêmio');
  mudar('t', p => { p.ligar = false; porNoDeck(p, 'Mokuba', []); porNoDeck(p, 'Rex Raptor', [id('Blue-eyes White Dragon')]); });
  confere(!caiDe('Rex Raptor', id('Blue-eyes White Dragon')), 'com a ligação desfeita, só no deck');
  P = vazio(), desfeitos.length = refeitos.length = 0;

  /* Um mod com um pouco de tudo, escrito, lido de volta e igual. */
  const figura = await Desenhos.por(new Blob([__png(408, 384, [90, 40, 160])])), foto = await Desenhos.por(new Blob([__png(192, 192, [200, 120, 30])]));
  mudar('mod cheio', p => {
    p.info = {id: 'mod-cheio', nome: 'Mod cheio de tudo', autor: 'Teste', versao: '1.2', descricao: 'Um pouco de cada coisa.'};
    p.cartas[1] = {nome: 'Dragão Branco', texto: 'Um dragão que não perdoa.', atk: 3100, def: 2600, atributo: 0, nivel: 9, estrelas: [1, 2], senha: '12345678', preco: 500, arte: figura};
    p.cartas[2] = {tipo: 3, atk: 900};
    p.cartas[721] = {preco: 1200, senha: '00000721'};
    p.cartas[nova('dark-magician-girl')] = {nome: 'Aprendiz', texto: 'Ela aprendeu depressa.', atk: 2100, arte: figura};
    p.cartas[nova('jinzo')] = {preco: 5000};
    porNoDeck(p, 'Kaiba', [id('Dark Magician')]);
    porPeso(p, 'Meadow Mage', 'tec', id('Raigeki'), 25);
    porPeso(p, 'grande-torneio:mokuba', 'pow', id('Time Wizard'), 60);
    porPeso(p, 'grande-torneio:mokuba', 'deck', id('Battle Ox'), 40);
    porNoDeck(p, 'Pegasus', [nova('barrel-dragon')]);
    porPeso(p, 'grande-torneio:yami-yugi', 'tec', nova('buster-blader'), 30);
    p.quem.Heishin = {nome: 'Heishin, o Traidor', retrato: foto};
    p.quem['grande-torneio:kisara'] = {nome: 'Kisara, a Branca', retrato: foto};
    p.quem['grande-torneio:solomon'] = {nome: 'Vovô Muto'};
    p.novos.push({id: 'zigfried', nome: 'Zigfried', copia: 'Kaiba', retrato: foto, depois: 'Kaiba', forca: 2100, tipos: [3],
      torneio: {antes: 'Kaiba', titulo: 'Campeão europeu', intro: ['Então é você quem chegou até aqui?\nQue decepção.'], venceu: ['Impossível! As minhas Valquírias!']}});
    p.novos.push({id: 'leon', nome: 'Leon', copia: 'Teana', retrato: null, depois: 'grande-torneio:mokuba', forca: 900, tipos: [8]});
    for (const [quem, forca, tipos] of [['zigfried', 2100, [3]], ['leon', 900, [8]]]) p.pools[quem] = {deck: {p: montarDeck({forca, tipos}), f: []}};
    p.pools['Simon Muran'] = {deck: {fixo: contar(montarDeck({forca: 500, tipos: [1]}))}};
    p.fusoes.push({a: [id('Kuriboh')], b: [id('Time Wizard'), id('Baby Dragon')], r: id('Thousand Dragon')}, {a: [id('Dark Magician')], b: [id('Mystical Elf')], r: 0},
      {a: [nova('giant-germ')], b: [id('Kuriboh')], r: nova('jinzo')});
    p.equips[id('Megamorph')] = {atk: 1200, def: 1200};
    p.equips[id('Legendary Sword')] = {tipos: {0: true}, cartas: {[id('Kuriboh')]: true, [nova('insect-queen')]: true}, atk: 700, def: 300};
    p.equips[nova('murasame-blade')] = {tipos: {5: true}, atk: 900};
    p.rituais[id('Black Luster Ritual')] = {tributos: [id('Kuriboh'), id('Battle Ox')], resultado: id('Black Luster Soldier'), de: 'both'};
    p.rituais[nova('shinatos-ark')] = {tributos: [{tipo: 8}, {tipo: 8}, nova('shining-angel')], resultado: nova('shinato'), de: 'hand'};
    p.inicial.push({nome: 'Guerreiros', cartas: contarInicial({forca: 1000, tipos: [3]})});
    p.inicial[0].cartas[nova('gilasaurus')] = 1;
    acertarQuarenta(p.inicial[0].cartas, null);
    p.regras = {vida: 9000, vidaDele: 8500, vidas: {Nitemare: 12000}, copias: 4, premio: {S: 10, A: 8, B: 6, C: 4, D: 2}, starchips: 300, equip: 600, espadas: 4, campos: {'5:0': 700, '0:1': -300}};
  });
  P = JSON.parse(JSON.stringify(P));
  for (const quem of ['zigfried', 'leon']) refazerPremios(P, quem);
  const graves = problemas().filter(p => p.grave);
  confere(!graves.length, 'o mod cheio não tem erro grave', graves.map(p => p.texto));
  const antes = JSON.stringify(P), feito = await gerarMod(), zip = fazerZip(comPasta(feito));
  __escrever('mod-cheio.zip', new Uint8Array(await zip.arrayBuffer()));
  const m = feito.manifesto;
  confere(m.enabled === true && m.restart === true && igual(m.after, ['equilibrio', 'cartas-novas', 'grande-torneio', 'decks-iniciais']), 'o mod vem ligado e por cima dos desta edição', m.after);
  confere(!Object.values(m.drops).some(d => Object.values(d).some(c => c.replace && soma({...c, replace: 0}) !== TOTAL)), 'todo prêmio escrito soma 2048');
  confere(m.duelists.length === 5 && m.duelists.find(d => d.id === 'zigfried').campaign.before === 'Kaiba', 'os adversários novos');
  const kisara = m.duelists.find(d => d.replace === 'grande-torneio:kisara'), aprendiz = m.cards.find(c => c.name === 'Aprendiz');
  confere(kisara?.name === 'Kisara, a Branca' && feito.arquivos.has(kisara.portrait), 'um personagem desta edição com outro nome e outra foto', kisara);
  confere(aprendiz.replace === 'cartas-novas:dark-magician-girl:1' && feito.arquivos.has(aprendiz.art), 'uma carta nova mudada', aprendiz);
  confere(m.passwords['cartas-novas:jinzo:1'].starchips === 5000 && 'cartas-novas:barrel-dragon:1' in m.decks.Pegasus && m.starter[0]['cartas-novas:gilasaurus:1'] === 1
    && m.fusions.some(f => f.result === 'cartas-novas:jinzo:1' && f.with[0] === 'Kuriboh' || f.with[0] === 'cartas-novas:giant-germ:1'), 'as cartas novas, em cada tabela, pelo nome que o jogo conhece');
  const doNome = (lista, card) => lista.find(e => e.card === card);
  confere(igual(doNome(m.equips, 'cartas-novas:murasame-blade:1'), {card: 'cartas-novas:murasame-blade:1', add: ['Beast'], bonus_attack: 900})
    && doNome(m.equips, 'Megamorph').bonus === 1200 && doNome(m.equips, 'Legendary Sword').bonus_defense === 300, 'os equipamentos, o novo também', m.equips);
  confere(igual(doNome(m.rituals, 'cartas-novas:shinatos-ark:1'), {card: 'cartas-novas:shinatos-ark:1', tributes: [{type: 'Fairy'}, {type: 'Fairy'}, 'cartas-novas:shining-angel:1'],
    result: 'cartas-novas:shinato:1', tributes_from: 'hand'}), 'um ritual que aceita um tipo', m.rituals);
  confere(igual(aberto({equips: {657: {bonus: 1200}, 301: {bonus: 700, bonusDef: 300}}}).equips, {657: {atk: 1200, def: 1200}, 301: {atk: 700, def: 300}}), 'um projeto guardado pela página antiga');
  confere(feito.arquivos.has('cartas/1.png') && feito.arquivos.has('retratos/zigfried.png'), 'as figuras vão junto', [...feito.arquivos.keys()]);

  const lido = await lerZip(new Blob([zip]));
  confere(lido.size === feito.arquivos.size && [...lido.keys()].every(c => c.startsWith('mod-cheio/')), 'o .zip volta inteiro');
  const volta = await abrirMod(lido);
  confere(JSON.stringify(volta.projeto) === antes && !volta.avisos.length, 'aberto de novo, o mod é o mesmo');

  /* Sem o arquivo da página (outra pessoa mexeu no mod.json), vale o mod.json. */
  const semMeu = new Map([...lido].filter(([c]) => !c.endsWith('fm-editor.json'))), outra = await abrirMod(semMeu);
  P = outra.projeto;
  const denovo = (await gerarMod()).manifesto;
  for (const chave of new Set([...Object.keys(m), ...Object.keys(denovo)])) confere(igual(emOrdem(m[chave]), emOrdem(denovo[chave])), `lido só do mod.json: ${chave}`, [JSON.stringify(m[chave])?.slice(0, 300), JSON.stringify(denovo[chave])?.slice(0, 300)]);

  /* Uma versão antiga ou um arquivo qualquer não derruba a página. */
  for (const [nome, arquivos] of [['vazio', new Map()], ['json quebrado', new Map([['x/mod.json', emBytes('{ "id": ')]])]]) {
    let disse = '';
    await abrirMod(arquivos).catch(e => { disse = e.message; });
    confere(/mod\.json/.test(disse), `${nome}: explica o que houve`, disse);
  }
  let disse = '';
  await lerZip(new Blob([new Uint8Array(200)])).catch(e => { disse = e.message; });
  confere(/\.zip/.test(disse), 'um arquivo que não é .zip', disse);

  /* Os mods do projeto abrem, e nada do que têm se perde. */
  for (const pasta of __casos.mods) {
    const arquivos = __pasta(pasta), {projeto, avisos} = await abrirMod(arquivos);
    const original = lerJson(emTexto([...arquivos].find(([c]) => /^[^/]+\/mod\.json$/.test(c))[1]));
    P = projeto;
    const novo = await gerarMod(), escrito = novo.manifesto;
    const nome = pasta.split(/[\\/]/).pop(), faltam = Object.keys(original).filter(k => !(k in escrito) && !['decks', 'drops', 'cards', 'duelists'].includes(k));
    confere(!faltam.length, `${nome}: aberto e escrito de novo`, faltam);
    if (MODS_DA_EDICAO.includes(original.id)) confere(igual(escrito.after, original.after), `${nome}: fica no lugar dele na fila`, escrito.after);
    const perdidos = [...arquivos.keys()].map(c => c.slice(c.indexOf('/') + 1)).filter(c => !novo.arquivos.has(c) && !/^(decks|drops|duelists)\/|^portraits\//.test(c) && c !== 'mod.json');
    confere(!perdidos.length, `${nome}: os arquivos do mod vão junto`, perdidos.slice(0, 5));
  }
  console.log(`${feitas} conferências, ${erradas} erradas`);
  return erradas;
}
