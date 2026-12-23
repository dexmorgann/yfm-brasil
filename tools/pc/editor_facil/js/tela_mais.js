/* O resto do jogo: equipamentos, rituais, deck inicial, regras, as figuras do
 * disco, o arquivo do mod e a ajuda. */

const OUTRAS_TELAS = [
  ['equipar', 'Equipamentos', 'Quanto cada um dá e em que monstros serve', ['equipamentos']],
  ['t22', 'Rituais', 'O que cada ritual pede e o que invoca', ['rituais']],
  ['cartas', 'Deck inicial', 'As 40 cartas de quem começa um jogo novo', ['inicial']],
  ['regra', 'Regras do jogo', 'Vida, starchips, cópias e bônus', ['regras']],
  ['disco', 'Figuras do disco', 'Mostrar aqui as figuras das suas cartas', ['figuras']],
  ['ajuda', 'Ajuda', 'Raridade, POW e TEC, como instalar', ['ajuda']]];

TELAS.mais = () => [
  cabeca({titulo: 'Mais'}),
  h('nav.caminhos.largos', {'aria-label': 'Mais telas'}, OUTRAS_TELAS.map(([icone, nome, texto, destino]) =>
    h('a.caminho', {href: endereco(...destino)}, h('span.bolha', ico(icone)), h('span', h('b', nome), h('small', texto))))),
  secao('O arquivo do seu mod', h('div.botoes', botao('Abrir um mod', () => abrirArquivoDeMod(), {icone: 'abrir'}), botao('Começar outro mod', comecarOutro, {icone: 'folha'})),
    h('p.dica', 'Abre o .zip que você baixou daqui, ou o de outro mod do jogo, e continua de onde ele parou.'))];

async function abrirArquivoDeMod(arquivo) {
  arquivo ||= await escolherArquivo('.zip,.json,application/zip,application/json');
  if (!arquivo) return;
  if (mudancas().length && !await perguntar('Abrir outro mod?', 'Ele entra no lugar do que está aberto agora. Dá para desfazer.', [['Cancelar', false], ['Abrir', true, 'forte']])) return;
  try {
    const arquivos = /\.json$/i.test(arquivo.name) ? new Map([['mod.json', new Uint8Array(await arquivo.arrayBuffer())]]) : await lerZip(arquivo);
    const {projeto, avisos} = await abrirMod(arquivos);
    memorias.clear();
    mudar(`Mod aberto: ${projeto.info.nome}`, () => { P = projeto; });
    irPara('levar');
    if (avisos.length) perguntar(`${projeto.info.nome} está aberto`, avisos, [['Entendi', true, 'forte']]);
    else avisar(`${projeto.info.nome} está aberto.`, ['Desfazer', desfazer]);
  } catch (erro) {
    console.error(erro);
    perguntar('Este arquivo não abriu', erro.message || 'Ele não parece um mod do jogo.', [['Entendi', true, 'forte']]);
  }
}
async function comecarOutro() {
  if (mudancas().length && !await perguntar('Começar um mod vazio?', 'O que você fez sai da tela. Se ainda quer este mod, baixe-o antes em "Levar para o jogo".', [['Cancelar', false], ['Começar do zero', true, 'perigo']])) return;
  memorias.clear();
  mudar('Mod novo', () => { P = vazio(); });
  irPara('inicio');
  avisar('Pronto: um mod vazio.', ['Desfazer', desfazer]);
}

/* --- equipamentos ------------------------------------------------------------------ */

TELAS.equipamentos = () => [
  cabeca({pai: 'mais', textoDoPai: 'Mais', titulo: 'Equipamentos', texto: 'Quanto cada um aumenta e em quantos monstros serve.'}),
  h('ul.lista', Object.keys(EQUIPA).map(Number).sort((a, b) => nomeDaCarta(a).localeCompare(nomeDaCarta(b))).map(id => h('li.linha', h('a.linha-corpo', {href: endereco('equipamento', id)}, mini(id),
    h('span.linha-texto', h('b', nomeDaCarta(id)), h('span.linha-sub', plural(IDS.filter(m => !CARTAS[m].magia && equipaEm(id, m)).length, 'monstro', 'monstros'), P.equips[id] && h('span.nota', 'mudado')))),
  h('div.linha-lado', h('span.chance', emBonus(bonusDoEquip(id)))))))];

TELAS.equipamento = ([texto], mem) => {
  const id = Number(texto);
  if (!EQUIPA[id]) return [cabeca({pai: 'equipamentos', textoDoPai: 'Equipamentos', titulo: 'Este equipamento não existe'})];
  const nome = nomeDaCarta(id), muda = fazer => mudar(`${nome}: outra regra`, p => fazer(p.equips[id] ||= {}));
  const situacao = tipo => {
    const lista = IDS.filter(m => carta(m).tipo === tipo), n = lista.filter(m => equipaEm(id, m)).length;
    return [n === lista.length ? 'true' : n ? 'mixed' : 'false', n, lista.length];
  };
  const trocarCarta = (m, serve) => muda(e => { (e.cartas ||= {})[m] = serve; });
  const servem = IDS.filter(m => !CARTAS[m].magia && equipaEm(id, m)), [atk, def] = bonusDoEquip(id);
  const busca = buscaDeCartas(mem.busca ||= {}, {ids: IDS.filter(m => !CARTAS[m].magia), outros: [['servem', 'Só os que ele equipa', ids => ids.filter(m => equipaEm(id, m))], ['nao', 'Só os que ele não equipa', ids => ids.filter(m => !equipaEm(id, m))]],
    fazer: m => linhaDeCarta(m, {marcada: equipaEm(id, m), antes: h('span.caixinha', ico('certo')), ao: () => trocarCarta(m, !equipaEm(id, m))})});
  return [
    cabeca({pai: 'equipamentos', textoDoPai: 'Equipamentos', titulo: nome, figura: mini(id, 'grande'), texto: `Serve em ${plural(servem.length, 'monstro', 'monstros')} e dá ${emBonus([atk, def])}.`,
      acoes: P.equips[id] && botao('Voltar ao do jogo', () => aplicar(`${nome} voltou a ser como no jogo.`, p => { delete p.equips[id]; }), {icone: 'recomecar'})}),
    h('div.par', campoDeNumero('Quanto aumenta o ataque', atk, n => muda(e => { e.atk = n; }), {id: 'equip-atk', maior: 9999, passo: 100}),
      campoDeNumero('Quanto aumenta a defesa', def, n => muda(e => { e.def = n; }), {id: 'equip-def', maior: 9999, passo: 100})),
    h('fieldset.fichas', h('legend', 'Serve em'), TIPOS.slice(0, MAGIA).map((tipoNome, tipo) => {
      const [tem, n, todos] = situacao(tipo);
      return h('button.ficha', {type: 'button', id: `serve-${tipo}`, 'aria-pressed': tem, onclick: () => muda(e => {
        (e.tipos ||= {})[tipo] = tem !== 'true';
        for (const m of Object.keys(e.cartas || {})) if (carta(m).tipo === tipo) delete e.cartas[m];
      })}, ico(`t${tipo}`), tipoNome, tem === 'mixed' && h('small', `${n} de ${todos}`));
    })),
    secao('Monstro por monstro', busca.topo, busca.lista)];
};

/* --- rituais ------------------------------------------------------------------------- */

const RITUAIS = IDS.filter(id => CARTAS[id].tipo === RITUAL);
const miniDoTributo = t => typeof t === 'object' ? h('span.mini.q-monstro', {'aria-hidden': 'true'}, ico(`t${t.tipo}`)) : mini(t);

TELAS.rituais = () => [
  cabeca({pai: 'mais', textoDoPai: 'Mais', titulo: 'Rituais', texto: 'O que cada carta de ritual pede e o que ela invoca. Vale o que está em campo e o que está na mão; sem os monstros certos, a carta se perde.'}),
  h('ul.lista', RITUAIS.map(id => h('li.linha', h('a.linha-corpo', {href: endereco('ritual', id)}, mini(id), h('span.linha-texto', h('b', nomeDaCarta(id)),
    h('span.linha-sub.solta', fraseDaReceita(receitaDe(id)), P.rituais[id] && h('span.nota', ' mudado')))))))];

TELAS.ritual = ([texto]) => {
  const id = Number(texto);
  if (!RITUAIS.includes(id)) return [cabeca({pai: 'rituais', textoDoPai: 'Rituais', titulo: 'Este ritual não existe'})];
  const nome = nomeDaCarta(id), r = receitaDe(id);
  const muda = fazer => mudar(`${nome}: outra receita`, p => fazer(p.rituais[id] ||= JSON.parse(JSON.stringify(r))));
  return [
    cabeca({pai: 'rituais', textoDoPai: 'Rituais', titulo: nome, figura: mini(id, 'grande'), texto: fraseDaReceita(r),
      acoes: P.rituais[id] && botao('Voltar ao do jogo', () => aplicar(`${nome} voltou à receita do jogo.`, p => { delete p.rituais[id]; }), {icone: 'recomecar'})}),
    h('section.fusao', h('div.casa.larga', h('span.rotulo', 'Monstros oferecidos'),
      h('ul.escolhidas', r.tributos.map((t, i) => h('li', miniDoTributo(t), h('b', nomeDoTributo(t)), botaoIcone('fechar', `Tirar ${nomeDoTributo(t)}`, () => muda(x => { x.tributos.splice(i, 1); }))))),
      r.tributos.length < 5 && h('div.botoes', botao('Pôr um monstro', async () => {
        const novo = await escolherUma('Que monstro o ritual pede', {ids: IDS.filter(x => !CARTAS[x].magia)});
        if (novo) muda(x => { x.tributos.push(novo); });
      }, {icone: 'somar'}), botao('Qualquer um de um tipo', async () => {
        const tipo = await escolherTipo('Que tipo o ritual pede');
        if (tipo >= 0) muda(x => { x.tributos.push({tipo}); });
      }, {icone: 'somar'}))), h('span.sinal', '='),
    h('div.casa.resultado', h('span.rotulo', 'O que ele invoca'), r.resultado ? h('ul.escolhidas', h('li', mini(r.resultado), h('b', nomeDaCarta(r.resultado)))) : null,
      botao(r.resultado ? 'Trocar' : 'Escolher', async () => {
        const novo = await escolherUma('O que o ritual invoca', {ids: IDS.filter(x => !CARTAS[x].magia)});
        if (novo) muda(x => { x.resultado = novo; });
      }, {icone: 'somar'}))),
    segmentos('Onde os monstros precisam estar', [['field', 'No campo'], ['hand', 'Na mão'], ['both', 'Em qualquer um']], r.de || 'field', v => muda(x => { x.de = v; }))];
};
/* Um dos tipos de monstro, numa janela; -1 se a pessoa desiste. */
function escolherTipo(titulo) {
  return new Promise(pronto => {
    let resposta = -1;
    const caixa = abrirJanela(titulo, h('div.fichas', TIPOS.slice(0, MAGIA).map((nome, tipo) =>
      h('button.ficha', {type: 'button', onclick: () => { resposta = tipo; caixa.close(); }}, ico(`t${tipo}`), nome))), {aoFechar: () => pronto(resposta)});
  });
}

/* --- deck inicial ----------------------------------------------------------------------- */

TELAS.inicial = (_, mem) => {
  const novo = (nome, cartas) => aplicar('O jogo novo começa com este deck.', p => { p.inicial.push({nome, cartas}); });
  return [
    cabeca({pai: 'mais', textoDoPai: 'Mais', titulo: 'Deck inicial', texto: P.inicial.length > 1 ? 'O jogo sorteia um destes decks para cada jogo novo.' : P.inicial.length ? 'Todo jogo novo começa com estas cartas.' : 'Hoje o jogo sorteia um de doze temas (Dragões, Floresta, Anjos, Magos...) e embaralha as cartas dele para cada jogo novo. Um deck seu entra no lugar dos doze.'}),
    P.inicial.map((d, i) => {
      const total = soma(d.cartas), ids = ordenar(Object.keys(d.cartas).map(Number), 'forte');
      const muda = fazer => mudar('Deck inicial', p => fazer(p.inicial[i]));
      const copiasDeUma = (id, quanto) => muda(x => { x.cartas[id] = (x.cartas[id] || 0) + quanto; if (x.cartas[id] <= 0) delete x.cartas[id]; });
      return h('section.painel', h('div.cabeca-linha', campoDeTexto('Nome do deck', d.nome, v => muda(x => { x.nome = v.trim(); }), {id: `deck-${i}`, maxlength: 30, placeholder: `Deck ${i + 1}`}),
        botaoIcone('lixo', 'Apagar este deck', () => aplicar('O deck inicial saiu.', p => { p.inicial.splice(i, 1); }))),
      h('p.dica', {classe: total === 40 ? '' : 'atencao'}, `${total} de 40 cartas${total < 40 ? `: faltam ${40 - total}` : total > 40 ? `: tire ${total - 40}` : ''}. Força ${num(Math.round(total ? maoForte(d.cartas) : 0))}.`),
      h('div.botoes', botao('Adicionar cartas', async () => {
        const novas = await escolherCartas('Deck inicial', {nota: id => d.cartas[id] ? `já tem ${d.cartas[id]}` : ''});
        if (novas?.length) muda(x => novas.forEach(id => { x.cartas[id] = (x.cartas[id] || 0) + 1; }));
      }, {icone: 'somar', classe: 'forte'}), total !== 40 && botao(total > 40 ? 'Cortar para 40' : 'Completar', () => muda(x => acertarQuarenta(x.cartas, null)), {icone: 'ideias'})),
      h('ul.lista', ids.map(id => linhaDeCarta(id, {href: endereco('carta', id), lado: h('div.contador', botaoIcone('menos', `Menos ${nomeDaCarta(id)}`, () => copiasDeUma(id, -1), {id: `d${i}-menos-${id}`}),
        h('b', d.cartas[id]), botaoIcone('somar', `Mais ${nomeDaCarta(id)}`, () => copiasDeUma(id, 1), {id: `d${i}-mais-${id}`}))}))));
    }),
    h('div.botoes', botao(P.inicial.length ? 'Outro deck com tema' : 'Deck com tema', () => janelaDeDeckInicial(novo), {icone: 'ideias', classe: P.inicial.length ? '' : 'forte'}),
      botao(P.inicial.length ? 'Outro deck, do zero' : 'Montar do zero', async () => {
        const ids = await escolherCartas('Deck inicial', {maximo: 40});
        if (ids?.length) novo('', Object.fromEntries(ids.map(id => [id, 1])));
      }, {icone: 'cartas'})),
    P.inicial.length === 1 && h('p.dica', 'Com dois decks ou mais, o jogo sorteia um para cada jogo novo.')];
};
function janelaDeDeckInicial(novo) {
  const f = {forca: 800, tipos: [], ases: []}, corpo = h('div'), mostrar = () => corpo.replaceChildren(...camposDeDeck(f, mostrar));
  mostrar();
  const caixa = abrirJanela('Deck inicial com tema', corpo, {pe: botao('Montar o deck', () => {
    caixa.close();
    novo(f.tipos.length ? juntar(f.tipos.map(t => TIPOS[t])) : 'Deck inicial', contarInicial(f));
  }, {classe: 'forte'})});
}

/* --- regras --------------------------------------------------------------------------------- */

const PREMIO_DO_JOGO = {S: 5, A: 4, B: 3, C: 2, D: 1};
TELAS.regras = (_, mem) => {
  const r = P.regras, muda = (campo, valor, doJogo) => mudar('Regras do jogo', p => { if (valor === doJogo) delete p.regras[campo]; else p.regras[campo] = valor; });
  const numero = (rotulo, campo, doJogo, extra) => campoDeNumero(rotulo, r[campo] ?? doJogo, n => muda(campo, n, doJogo), {id: `regra-${campo}`, dica: campo in r ? `No jogo é ${num(doJogo)}.` : undefined, ...extra});
  mem.campo ??= 0;
  const campo = mem.campo, bonus = tipo => r.campos?.[`${campo}:${tipo}`] ?? JOGO.bonusDeCampo[tipo][campo];
  return [
    cabeca({pai: 'mais', textoDoPai: 'Mais', titulo: 'Regras do jogo', texto: 'O que não mudar continua como no jogo.', acoes: Object.keys(r).length > 0 && botao('Voltar às do jogo', () => aplicar('As regras voltaram a ser as do jogo.', p => { p.regras = {}; }), {icone: 'recomecar'})}),
    h('div.duas',
      h('section.painel', h('h2', 'Pontos de vida'), h('div.par', numero('Os seus', 'vida', 8000, {menor: 100, maior: 60000, passo: 1000}), numero('Os do adversário', 'vidaDele', 8000, {menor: 100, maior: 60000, passo: 1000})),
        h('h3', 'De alguém em especial'), r.vidas && h('ul.lista', Object.entries(r.vidas).map(([chave, n]) => h('li.linha', h('a.linha-corpo', {href: endereco('adversario', chave)}, retrato(chave), h('span.linha-texto', h('b', nomeDe(chave)))),
          h('div.linha-lado', campoDeNumero(`Vida de ${nomeDe(chave)}`, n, v => mudar('Vida do adversário', p => { p.regras.vidas[chave] = v; }), {id: `vida-${letras(chave)}`, menor: 100, maior: 60000, passo: 1000}),
            botaoIcone('fechar', `${nomeDe(chave)} volta ao normal`, () => mudar('Vida do adversário', p => { delete p.regras.vidas[chave]; })))))),
        botao('Escolher adversário', async () => {
          const chave = await escolherAdversario('Quem vai ter outra vida?');
          if (chave) mudar('Vida do adversário', p => { p.regras.vidas = {...(p.regras.vidas || {}), [chave]: p.regras.vidas?.[chave] || 10000}; });
        }, {icone: 'somar'})),
      h('section.painel', h('h2', 'Starchips e deck'), h('fieldset.notas', h('legend', 'Quantos starchips cada nota dá'), Object.keys(PREMIO_DO_JOGO).map(nota =>
        campoDeNumero(`Nota ${nota}`, r.premio?.[nota] ?? PREMIO_DO_JOGO[nota], n => mudar('Starchips por vitória', p => {
          const novo = {...PREMIO_DO_JOGO, ...(p.regras.premio || {}), [nota]: n};
          if (igual(novo, PREMIO_DO_JOGO)) delete p.regras.premio;
          else p.regras.premio = novo;
        }), {id: `nota-${nota}`, maior: 1000}))),
      numero('Starchips de quem começa um jogo novo', 'starchips', 0, {maior: 999999, passo: 100}), numero('Cópias da mesma carta no seu deck', 'copias', 3, {menor: 1, maior: 40}),
      numero('Quanto dá um equipamento', 'equip', 500, {maior: 9999, passo: 100, dica: 'Vale para todos; o Megamorph continua em 1.000.'}), numero('Turnos das Espadas da Luz Reveladora', 'espadas', 3, {menor: 1, maior: 9}))),
    h('section.painel', h('h2', 'Bônus de cada campo'), segmentos('Campo', JOGO.campos.map((c, i) => [i, c[1]]), campo, v => { mem.campo = Number(v); desenhar(); }),
      h('div.bonus', TIPOS.slice(0, MAGIA).map((nome, tipo) => {
        const atual = bonus(tipo), doJogo = JOGO.bonusDeCampo[tipo][campo];
        return h('div.bonus-de', {classe: atual > 0 ? 'sobe' : atual < 0 ? 'desce' : ''}, ico(`t${tipo}`), campoDeNumero(nome, atual, n => mudar('Bônus de campo', p => {
          const chave = `${campo}:${tipo}`, tem = {...(p.regras.campos || {})};
          if (n === doJogo) delete tem[chave];
          else tem[chave] = n;
          p.regras.campos = tem;
        }), {id: `bonus-${tipo}`, menor: -3000, maior: 3000, passo: 100}));
      })))];
};

/* --- figuras e ajuda ---------------------------------------------------------------------------- */

TELAS.figuras = () => [
  cabeca({pai: 'mais', textoDoPai: 'Mais', titulo: 'Figuras do disco', texto: 'Elas saem do mesmo .bin que o jogo usa. A página lê o arquivo aqui no aparelho e não manda nada para lugar nenhum.'}),
  Figuras.tem ? [h('ul.amostra', ['Blue-eyes White Dragon', 'Dark Magician', 'Red-eyes B. Dragon', 'Summoned Skull', 'Exodia the Forbidden', 'Kuriboh'].map(cartaNomeada).filter(Boolean).map(id => h('li', mini(id, 'grande')))),
    h('div.botoes', botao('Ler outro disco', abrirDisco, {icone: 'disco'}), botao('Tirar as figuras', async () => { await Figuras.esquecer(); desenhar(); avisar('As figuras saíram.'); }))]
    : convidarParaODisco()];

const PERGUNTAS = [
  ['Preciso saber programar?', 'Não. Tudo aqui é por toque. Quando terminar, vá em "Levar para o jogo" e baixe o arquivo.'],
  ['Posso estragar o jogo?', 'Não. O seu mod fica num arquivo à parte. Desligue-o no menu Mods do jogo e tudo volta a ser como era.'],
  ['O que é POW e TEC?', 'São os dois jeitos de vencer. POW é na força: duelo rápido, no ataque. TEC é na técnica: duelo longo, com fusões, magias, armadilhas e defesa. A nota vai de S (a melhor) até D, e cada tipo de vitória tem os seus prêmios.'],
  ['O que quer dizer "1 em 48"?', 'Que, em média, a carta vem uma vez a cada 48 cartas ganhas naquela vitória. Se no menu do jogo você escolheu 3 ou 5 cartas por vitória, cada uma é um sorteio novo, e ela aparece mais cedo.'],
  ['De onde vem a raridade?', 'Desta edição do jogo: ela olha a força da carta, o efeito, quem a tinha no jogo original e o quanto ela era difícil. Serve para sugerir chances equilibradas; você pode pôr a que quiser.'],
  ['Mudei a chance de uma carta e as outras mudaram um pouco. Por quê?', 'As chances somam 100%. A carta que você acerta fica presa no valor escolhido, e as outras dividem o que sobra.'],
  ['Já pus no jogo e depois mudei mais coisas. E agora?', 'Baixe de novo e ponha do mesmo jeito. No celular, o jogo pergunta se troca o antigo pelo novo e reinicia sozinho. No computador, arraste a pasta por cima da antiga e abra o jogo outra vez.'],
  ['Dá para criar cartas novas?', `Aqui não. Mas esta edição já traz ${IDS.length - DO_DISCO} cartas novas, e você pode mudar o nome, a figura e a força de qualquer uma das ${IDS.length}.`],
  ['Onde fica guardado?', 'Neste navegador, neste aparelho. Para levar a outro, baixe o mod e abra-o lá em Mais > Abrir um mod.'],
  ['Quero mexer em mais coisas', 'O projeto traz também o editor avançado (tools/pc/fm_editor), em inglês, que alcança efeitos, textos, músicas e a torre. Um mod feito aqui abre lá, e um feito lá abre aqui.']];
TELAS.ajuda = () => [cabeca({pai: 'mais', textoDoPai: 'Mais', titulo: 'Ajuda'}),
  h('div.perguntas', PERGUNTAS.map(([pergunta, resposta]) => h('details', h('summary', pergunta), h('p', resposta)))),
  secao('Como pôr o mod no jogo', passosParaInstalar())];
