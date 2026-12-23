/* Quem você enfrenta: a lista na ordem do jogo, a página de cada um (prêmios,
 * deck e quem é) e a criação de um novo. */

const QUANDO_VEM = {
  pow: 'Você ganha uma destas quando vence com nota S ou A na força (POW): duelo rápido, no ataque, com poucas magias.',
  tec: 'Você ganha uma destas quando vence com nota S ou A na técnica (TEC): duelo longo, com muitas fusões, magias, armadilhas e defesa.',
  bcd: 'Você ganha uma destas em qualquer vitória com nota B, C ou D.'};

const foiMudado = chave => !!(P.pools[chave] || P.quem[chave]);
/* Quem joga cada fase, com os adversários da pessoa no lugar deles. */
function porFase() {
  const noTorneio = P.novos.filter(n => n.torneio), soltos = P.novos.filter(n => !n.torneio);
  const fases = JOGO.fases.map(([chave, titulo]) => [chave, titulo, ADVERSARIOS.filter(a => a.fase === chave)
    .flatMap(a => [...noTorneio.filter(n => n.torneio.antes === a.chave).map(n => n.id), a.chave])]);
  return soltos.length ? [['seus', 'Seus adversários no Duelo Livre', soltos.map(n => n.id)], ...fases] : fases;
}

TELAS.adversarios = ([aba = 'premios'], mem) => {
  const lugar = h('div'), titulos = {premios: 'De quem você quer mudar os prêmios?', deck: 'De quem você quer mudar o deck?'};
  const mostrar = texto => {
    mem.texto = texto;
    const pedido = simples(texto);
    const fases = porFase().map(([, titulo, chaves]) => [titulo, chaves.map(adversario).filter(a => simples(`${a.nome} ${a.chave}`).includes(pedido))]).filter(f => f[1].length);
    lugar.replaceChildren(...fases.map(([titulo, lista]) => secao(titulo, h('ol.pessoas', lista.map(a => h('li',
      h('a.pessoa', {href: endereco('adversario', a.chave, aba === 'deck' && temDeck(a.chave) ? 'deck' : 'premios')}, retrato(a.chave),
        h('span.pessoa-texto', h('b', a.nome), temDeck(a.chave) ? barraDeForca(Math.round(forcaDe(a.chave))) : h('small', 'Joga com o seu próprio deck'),
          (a.meu || foiMudado(a.chave)) && h('span.selo', a.meu ? 'Criado por você' : 'Mudado')))))))),
      ...(fases.length ? [] : [h('p.nada', `Ninguém com "${texto}" no nome.`)]));
  };
  mostrar(mem.texto || '');
  return [cabeca({titulo: titulos[aba] || titulos.premios, texto: 'Na ordem em que aparecem no jogo. A barra é a força: o ataque do melhor monstro que cada um costuma ter na mão.',
    acoes: h('a.botao', {href: '#criar'}, ico('novo'), h('span', 'Criar adversário'))}),
  campoDeBusca('busca-de-adversario', 'Procurar adversário', mem.texto, mostrar), lugar];
};

TELAS.adversario = ([chave, aba = 'premios', qual = 'pow'], mem) => {
  const a = adversario(chave);
  if (!a) return [cabeca({pai: 'adversarios', textoDoPai: 'Adversários', titulo: 'Este adversário não está mais no seu mod'})];
  if (!temDeck(chave) && aba === 'deck') aba = 'premios';
  const partes = {premios: abaDePremios, deck: abaDeDeck, quem: abaDeQuem};
  return [
    cabeca({pai: 'adversarios', textoDoPai: 'Adversários', titulo: a.nome, figura: retrato(chave, 'grande'),
      texto: h('span.sob-nome', nomeDaFase(a), temDeck(chave) && barraDeForca(Math.round(forcaDe(chave)))),
      acoes: a.meu ? botaoIcone('lixo', `Excluir ${a.nome}`, () => excluirAdversario(a)) : foiMudado(chave) && botao('Voltar ao do jogo', () => {
        aplicar(`${POR_CHAVE.get(chave).nome} voltou a ser como no jogo.`, p => { delete p.pools[chave]; delete p.quem[chave]; });
      }, {icone: 'recomecar'})}),
    abas('Partes do adversário', [['premios', 'Prêmios'], temDeck(chave) && ['deck', 'Deck'], ['quem', 'Quem é']].filter(Boolean)
      .map(([valor, texto]) => [valor, texto, endereco('adversario', chave, valor)]), aba),
    (partes[aba] || abaDePremios)(a, mem, qual)];
};
async function excluirAdversario(a) {
  if (!await perguntar(`Excluir ${a.nome}?`, 'O deck e os prêmios dele vão junto. Dá para desfazer.', [['Cancelar', false], ['Excluir', true, 'perigo']])) return;
  irPara('adversarios');
  aplicar(`${a.nome} saiu do seu mod.`, p => { p.novos = p.novos.filter(n => n.id !== a.chave); delete p.pools[a.chave]; });
}

/* Ações que não cabem na tela, numa janela: [[ícone, texto, função]]. */
function menuDeAcoes(titulo, acoes) {
  const caixa = abrirJanela(titulo, h('ul.menu', acoes.filter(Boolean).map(([icone, texto, ao]) =>
    h('li', h('button', {type: 'button', onclick: () => { caixa.close(); ao(); }}, ico(icone), h('span', texto))))), {classe: 'pequena'});
}

/* --- prêmios ------------------------------------------------------------------------- */

const pesoEm = (chave, qual, id) => pesosDe(chave, qual)[id] || 0;
const fixada = (chave, qual, id) => !!P.pools[chave]?.[qual]?.f?.includes(Number(id));

function abaDePremios(a, mem, qual) {
  if (!CONJUNTOS.includes(qual)) qual = 'pow';
  const chave = a.chave, pesos = pesosDe(chave, qual), ids = Object.keys(pesos).map(Number);
  const linha = id => linhaDeCarta(id, {ao: () => janelaDaChance(a, qual, id), lado: [
    fixada(chave, qual, id) && h('span.fixada', {title: 'Chance escolhida por você'}, ico('pino')),
    h('span.chance', emPalavras(pesosDe(chave, qual)[id])),
    h('span.so-no-pc', botaoIcone('menos', `${nomeDaCarta(id)}: cair menos`, () => mexerNaChance(a, qual, id, .8), {id: `menos-${id}`}),
      botaoIcone('somar', `${nomeDaCarta(id)}: cair mais`, () => mexerNaChance(a, qual, id, 1.25), {id: `mais-${id}`}))]});
  const busca = buscaDeCartas(mem[qual] ||= {ordem: 'rara'}, {ids, fazer: linha, vazio: ids.length ? 'Ele não dá nenhuma carta assim nesta vitória.' : 'Sem prêmios nesta vitória.'});
  return [
    abas('Tipo de vitória', CONJUNTOS.map(q => [q, NOME_DO_CONJUNTO[q], endereco('adversario', chave, 'premios', q)]), qual),
    h('p.dica', QUANDO_VEM[qual]),
    composicao(pesos),
    h('div.acoes-da-lista', botao('Adicionar cartas', () => porPremios(a, qual), {icone: 'somar', classe: 'forte'}),
      botao('Mais ações', () => menuDeAcoes(`Prêmios de ${a.nome}`, acoesDePremios(a, qual)), {icone: 'menu'})),
    busca.topo, busca.lista];
}
const mexerNaChance = (a, qual, id, vezes) => {
  const antes = pesoEm(a.chave, qual, id), peso = vezes > 1 ? Math.max(antes + 1, antes * vezes) : Math.min(antes - 1, antes * vezes);
  if (peso >= 1) mudar(`Chance de ${nomeDaCarta(id)} com ${a.nome}`, p => porPeso(p, a.chave, qual, id, peso));
};
async function porPremios(a, qual) {
  const tem = pesosDe(a.chave, qual), deck = temDeck(a.chave) ? pesosDe(a.chave, 'deck') : {};
  const ids = await escolherCartas(`Novos prêmios de ${a.nome}`, {ids: IDS.filter(id => !(id in tem)), nota: id => id in deck ? 'está no deck dele' : '',
    dica: `Entram em ${NOME_DO_CONJUNTO[qual]} com a chance de costume da raridade. Depois você acerta cada uma.`});
  if (!ids?.length) return;
  const etapa = etapaDe(a.chave);
  aplicar(`${a.nome} agora dá ${alguns(ids)}.`, p => ids.forEach(id => porPeso(p, a.chave, qual, id, pesoDeCostume(id, etapa, qual) || 1)));
}
function acoesDePremios(a, qual) {
  const chave = a.chave, original = a.original || POR_CHAVE.get(a.copia)?.original;
  return [
    temDeck(chave) && ['ideias', 'Refazer os três a partir do deck, pela raridade', () => aplicar(`Os prêmios de ${a.nome} seguem o deck dele.`, p => refazerPremios(p, chave))],
    ['copiar', `Copiar ${NOME_DO_CONJUNTO[qual]} para as outras duas vitórias`, () => aplicar(`${a.nome} dá os mesmos prêmios em qualquer vitória.`, p => {
      const c = {p: {...pesosDe(chave, qual)}, f: [...(P.pools[chave]?.[qual]?.f || [])]};
      for (const outro of CONJUNTOS) (p.pools[chave] ||= {})[outro] = JSON.parse(JSON.stringify(c));
    })],
    ['pessoa', 'Copiar os prêmios de outro adversário...', async () => {
      const outro = await escolherAdversario('Copiar os prêmios de quem?', {lista: adversarios().filter(x => x.chave !== chave)});
      if (outro) aplicar(`${a.nome} dá os mesmos prêmios de ${nomeDe(outro)}.`, p => {
        for (const q of CONJUNTOS) (p.pools[chave] ||= {})[q] = {p: {...pesosDe(outro, q)}, f: []};
      });
    }],
    original && ['disco', 'Usar os prêmios do jogo original', () => aplicar(`${a.nome} dá os prêmios do jogo original.`, p => {
      for (const q of CONJUNTOS) (p.pools[chave] ||= {})[q] = {p: arredondar(original[q]), f: []};
    })],
    P.pools[chave] && !a.meu && ['recomecar', 'Voltar aos prêmios desta edição', () => aplicar(`Os prêmios de ${a.nome} voltaram ao que eram.`, p => {
      for (const q of CONJUNTOS) delete p.pools[chave]?.[q];
    })]];
}

/* A barra anda em escala: de 1 em 2048 até metade das vitórias. */
const DA_BARRA = 1000, pesoDaBarra = v => Math.round(Math.exp(v / DA_BARRA * Math.log(TOTAL / 2))), barraDoPeso = w => Math.log(Math.max(1, w)) / Math.log(TOTAL / 2) * DA_BARRA;

/* A chance de uma carta nos prêmios, ou quantas cópias no deck. */
function janelaDaChance(a, qual, id) {
  const chave = a.chave, noDeck = qual === 'deck', faixa = CARTAS[id].raridade, etapa = etapaDe(chave);
  const costume = noDeck ? 1 : pesoDeCostume(id, etapa, qual) || 1;
  const daFaixa = i => REGRA.boas[i] ? Math.max(1, Math.round(REGRA.boas[i][etapa] * parteDe(CARTAS[id], qual))) : PESO_DAS_SIMPLES[i];
  let todas = false;
  const corpo = h('div'), por = peso => mudar(`Chance de ${nomeDaCarta(id)} com ${a.nome}`, p => (todas ? CONJUNTOS : [qual]).forEach(q => porPeso(p, chave, q, id, peso)));
  const frase = h('p.grande'), conselho = h('p.dica');
  const dizer = peso => {
    if (noDeck) {
      const n = Math.min(3, peso * 40 / TOTAL);
      frase.replaceChildren(...n < .1 ? [h('b', 'Quase nunca'), ' entra no deck'] : [h('b', num(n, 1)), ` ${n < 2 ? 'cópia' : 'cópias'} no deck, em média`]);
      conselho.textContent = 'O jogo sorteia 40 cartas a cada duelo e nunca põe mais de 3 iguais.';
      return;
    }
    const n = vitoriasPara(peso);
    frase.replaceChildren(h('b', emPalavras(peso)), ` ${n < 1.5 ? 'nesta vitória' : 'vitórias'}`);
    const facil = peso > costume * FOLGA_DE_COSTUME, dificil = peso * FOLGA_DE_COSTUME < costume;
    conselho.className = `dica ${facil || dificil ? 'atencao' : ''}`;
    conselho.textContent = `${facil ? 'Fácil demais' : dificil ? 'Difícil demais' : 'Boa medida'}: uma carta ${RARIDADES[faixa].toLowerCase()} cai de ${a.nome} em ${emPalavras(costume)} vitórias.`;
  };
  const mostrar = () => {
    const peso = pesoEm(chave, qual, id);
    const barra = noDeck
      ? h('input', {type: 'range', id: 'barra', min: 5, max: 154, value: Math.min(154, peso), 'aria-label': 'Cópias no deck', oninput: e => dizer(Number(e.target.value)), onchange: e => { por(Number(e.target.value)); mostrar(); }})
      : h('input', {type: 'range', id: 'barra', min: 0, max: DA_BARRA, value: barraDoPeso(peso), 'aria-label': 'Chance', oninput: e => dizer(pesoDaBarra(Number(e.target.value))), onchange: e => { por(pesoDaBarra(Number(e.target.value))); mostrar(); }});
    dizer(peso);
    corpo.replaceChildren(...[frase, barra, h('div.pontas', h('span', noDeck ? 'quase nunca' : 'quase nunca cai'), h('span', noDeck ? '3 cópias' : 'cai sempre')), conselho,
      !noDeck && h('fieldset.escolhas', h('legend', 'Chance de costume de cada raridade'), RARIDADES.map((nome, i) => h('button.escolha', {type: 'button',
        classe: i === faixa ? 'dela' : '', onclick: () => { por(daFaixa(i)); mostrar(); }}, h('i', {classe: `r${i}`}), nome, h('small', emPalavras(daFaixa(i)))))),
      !noDeck && interruptor('Usar nas três vitórias', todas, sim => { todas = sim; if (sim) por(pesoEm(chave, qual, id)); mostrar(); }),
      fixada(chave, qual, id) && h('p.dica', 'Esta chance é sua; as outras cartas dividem o que sobra. ', h('button.solto', {type: 'button', onclick: () => {
        mudar(`Chance de ${nomeDaCarta(id)} com ${a.nome}`, p => { const c = p.pools[chave][qual]; c.f = c.f.filter(f => f !== id); });
        mostrar();
      }}, 'Soltar'))].filter(Boolean));
  };
  mostrar();
  const caixa = abrirJanela(nomeDaCarta(id), [h('div.dono', mini(id), h('span.linha-texto', h('span.linha-sub', resumoDaCarta(carta(id)), seloDeRaridade(faixa)),
    h('a', {href: endereco('carta', id)}, 'Abrir a carta'))), corpo], {pe: [
    botao(noDeck ? 'Tirar do deck' : 'Tirar dos prêmios', () => { caixa.close(); tirarDaLista(a, qual, id); }, {icone: 'lixo'}),
    botao('Pronto', () => caixa.close(), {classe: 'forte'})]});
}
function tirarDaLista(a, qual, id) {
  const quantas = Object.keys(pesosDe(a.chave, qual)).length;
  if (quantas < 2) return avisar('É a última carta desta lista: ponha outra antes de tirar esta.');
  aplicar(qual === 'deck' ? `${nomeDaCarta(id)} saiu do deck de ${a.nome}.` : `${a.nome} não dá mais ${nomeDaCarta(id)} em ${NOME_DO_CONJUNTO[qual]}.`, p => tirarCarta(p, a.chave, qual, id));
}

/* --- deck ------------------------------------------------------------------------------ */

function abaDeDeck(a, mem) {
  const chave = a.chave, fixo = deckFixo(chave), pesos = pesosDe(chave, 'deck'), numeros = copiasDe(chave), ids = Object.keys(pesos).map(Number);
  const forca = Math.round(forcaDe(chave)), antes = Math.round(maoForte(copias(pesosBase(chave, 'deck')))), parecido = adversarioDeForca(forca), total = fixo ? soma(fixo) : 40;
  const linha = id => fixo
    ? linhaDeCarta(id, {href: endereco('carta', id), lado: h('div.contador', botaoIcone('menos', `Menos ${nomeDaCarta(id)}`, () => mudarCopias(-1, id), {id: `menos-${id}`}),
      h('b', fixo[id]), botaoIcone('somar', `Mais ${nomeDaCarta(id)}`, () => mudarCopias(1, id), {id: `mais-${id}`}))})
    : linhaDeCarta(id, {ao: () => janelaDaChance(a, 'deck', id), lado: [fixada(chave, 'deck', id) && h('span.fixada', {title: 'Quantidade escolhida por você'}, ico('pino')),
      h('span.chance', numeros[id] >= .1 ? `${num(numeros[id], 1)} no deck` : 'quase nunca')]});
  const mudarCopias = (quanto, id) => mudar(`Deck de ${a.nome}`, p => { const d = p.pools[chave].deck.fixo; d[id] = (d[id] || 0) + quanto; });
  const busca = buscaDeCartas(mem.deck ||= {ordem: 'forte'}, {ids, fazer: linha, vazio: 'Nenhuma carta assim no deck dele.'});
  return [
    h('div.placar', h('span', h('small', 'Força'), h('b', num(forca))), h('p', 'É o ataque que o melhor monstro da mão dele costuma ter.',
      a.meu ? ` Parecido com ${parecido.nome}.` : Math.abs(forca - antes) > 15 && ` Era ${num(antes)}${parecido.chave === chave ? '' : `; agora parece ${parecido.nome}`}.`)),
    segmentos('Como o jogo monta o deck', [[false, 'Sorteia a cada duelo'], [true, 'Sempre as mesmas 40']], !!fixo, sim => mudar(`Deck de ${a.nome}`, p => {
      const novo = sim ? {fixo: contar(pesosDe(chave, 'deck'))} : {p: arredondar(p.pools[chave].deck.fixo), f: []};
      (p.pools[chave] ||= {}).deck = novo;
    })),
    fixo && h('p.dica', {classe: total === 40 ? '' : 'atencao'}, total === 40 ? '40 de 40 cartas.' : `${total} de 40 cartas: ${total < 40 ? `faltam ${40 - total}` : `tire ${total - 40}`}.`),
    composicao(pesos, {de: 'cartas do deck'}),
    h('div.acoes-da-lista', botao('Adicionar cartas', async () => {
      const novas = await escolherCartas(`Deck de ${a.nome}`, {ids: fixo ? IDS : IDS.filter(id => !(id in pesos)), nota: id => caiDe(chave, id) ? 'já é prêmio dele' : ''});
      if (novas?.length) aplicar(`${a.nome} joga com ${alguns(novas)}.`, p => porNoDeck(p, chave, novas));
    }, {icone: 'somar', classe: 'forte'}), botao('Mais ações', () => menuDeAcoes(`Deck de ${a.nome}`, acoesDeDeck(a)), {icone: 'menu'})),
    interruptor('O que entra no deck também vira prêmio', P.ligar, sim => mudar(sim ? 'O deck e os prêmios andam juntos' : 'O deck e os prêmios andam separados', p => { p.ligar = sim; }),
      'Assim vale a regra: se ele joga com a carta, ele dá a carta.'),
    busca.topo, busca.lista];
}
function acoesDeDeck(a) {
  const chave = a.chave, original = a.original || POR_CHAVE.get(a.copia)?.original;
  const trocar = (frase, deck) => aplicar(frase, p => {
    (p.pools[chave] ||= {}).deck = deck;
    if (p.ligar) refazerPremios(p, chave);
  });
  return [
    ['ideias', 'Montar um deck automático...', () => janelaDeDeck(a, trocar)],
    ['pessoa', 'Copiar o deck de outro adversário...', async () => {
      const outro = await escolherAdversario('Copiar o deck de quem?', {lista: adversarios().filter(x => x.chave !== chave && temDeck(x.chave)), nota: x => `força ${num(Math.round(forcaDe(x.chave)))}`});
      if (outro) trocar(`${a.nome} joga com o deck de ${nomeDe(outro)}.`, {p: {...pesosDe(outro, 'deck')}, f: []});
    }],
    original?.deck && ['disco', 'Usar o deck do jogo original', () => trocar(`${a.nome} joga com o deck do jogo original.`, {p: arredondar(original.deck), f: []})],
    ['premio', 'Refazer os prêmios a partir deste deck', () => aplicar(`Os prêmios de ${a.nome} seguem o deck dele.`, p => refazerPremios(p, chave))],
    P.pools[chave]?.deck && !a.meu && ['recomecar', 'Voltar ao deck desta edição', () => aplicar(`O deck de ${a.nome} voltou ao que era.`, p => { delete p.pools[chave].deck; })]];
}
function janelaDeDeck(a, trocar) {
  const f = {forca: Math.round(forcaDe(a.chave) / 10) * 10, tipos: tiposDoDeck(a.chave, 2), ases: []}, corpo = h('div');
  const mostrar = () => corpo.replaceChildren(...camposDeDeck(f, mostrar));
  mostrar();
  const caixa = abrirJanela(`Deck automático de ${a.nome}`, corpo, {pe: botao('Montar o deck', () => {
    caixa.close();
    trocar(`${a.nome} ganhou outro deck, de força ${num(f.forca)}.`, {p: montarDeck(f), f: []});
  }, {classe: 'forte'})});
}
/* Força, tipos e cartas de destaque: o que basta para montar um deck. */
function camposDeDeck(f, mudou) {
  const parecido = h('small'), dizer = forca => {
    parecido.textContent = `${num(forca)}: parecido com ${adversarioDeForca(forca).nome}.`;
  };
  dizer(f.forca);
  return [
    h('label.campo', h('span', 'Força'), h('input#forca-do-deck', {type: 'range', min: 450, max: 3000, step: 10, value: f.forca,
      oninput: e => dizer(Number(e.target.value)), onchange: e => { f.forca = Number(e.target.value); mudou(); }}), parecido),
    h('fieldset.fichas', h('legend', 'Tipos preferidos (até 3)'), TIPOS.slice(0, MAGIA).map((nome, i) => h('button.ficha', {type: 'button', id: `tipo-${i}`, 'aria-pressed': String(f.tipos.includes(i)), onclick: () => {
      if (f.tipos.includes(i)) f.tipos = f.tipos.filter(t => t !== i);
      else if (f.tipos.length < 3) f.tipos.push(i);
      else return avisar('Dá para escolher até três tipos.');
      mudou();
    }}, ico(`t${i}`), nome))),
    h('div.campo', h('span', 'Cartas que não podem faltar'), h('div.fichas', f.ases.map(id => h('button.ficha', {type: 'button', 'aria-label': `Tirar ${nomeDaCarta(id)}`, onclick: () => { f.ases = f.ases.filter(x => x !== id); mudou(); }},
      nomeDaCarta(id), ico('fechar'))), botao(f.ases.length ? 'Mais cartas' : 'Escolher', async () => {
      const ids = await escolherCartas('Cartas que não podem faltar', {ids: IDS.filter(id => !f.ases.includes(id)), maximo: 8 - f.ases.length, confirmar: 'Pôr'});
      if (ids?.length) f.ases.push(...ids), mudou();
    }, {icone: 'somar'})), h('small', 'Sem nenhuma, o editor escolhe as de destaque.'))];
}

/* --- quem é ------------------------------------------------------------------------------- */

function abaDeQuem(a) {
  if (a.meu) {
    const muda = (frase, fazer) => mudar(frase, p => fazer(p.novos.find(n => n.id === a.chave)));
    return camposDeQuem(meuAdversario(a.chave), muda, false);
  }
  const quem = P.quem[a.chave] || {}, muda = (frase, fazer) => mudar(frase, p => fazer(p.quem[a.chave] ||= {}));
  return [
    campoDeTexto('Nome', a.nome, v => muda('Nome do adversário', q => { q.nome = cortarNome(v.trim()); }), {id: 'nome-dele', maxlength: 31, dica: 'Até 31 letras.'}),
    campoDeFoto(a, quem.retrato, chaveDaFoto => muda('Foto do adversário', q => { q.retrato = chaveDaFoto; }),
      a.rosto ? 'Qualquer imagem do seu aparelho serve. Ela aparece no Duelo Livre e nas cenas dele na história; nas falas, o nome continua o de antes.'
        : 'Qualquer imagem do seu aparelho serve. Ela aparece no Duelo Livre; nas conversas da história, a cara e o nome continuam os do jogo.')];
}
function campoDeFoto(a, temFoto, ao, dica = 'Qualquer imagem do seu aparelho serve.') {
  return h('div.campo', h('span', 'Foto'), h('div.foto', a.chave ? retrato(a.chave, 'grande') : h('span.retrato.grande', temFoto ? h('img', {src: Desenhos.url(temFoto), alt: ''}) : ico('pessoa')),
    h('div', botao(temFoto ? 'Trocar a foto' : 'Escolher uma foto', async () => {
      const imagem = await escolherImagem('Enquadrar a foto', 256, 256);
      if (imagem) ao(await Desenhos.por(imagem));
    }, {icone: 'imagem'}), temFoto && botao('Tirar', () => ao(null)))), h('small', dica));
}

const NA_FILA = JOGO.torneio;
/* Os campos de um adversário da pessoa, na criação e depois. */
function camposDeQuem(n, muda, criando) {
  const t = n.torneio, quando = t ? 'torneio' : n.depois ? 'depois' : 'livre';
  const paginasDe = texto => texto.split(/\n\s*\n/).map(p => p.trim()).filter(Boolean);
  const fala = (rotulo, campo, id) => {
    const ver = h('div.falas'), mostrar = texto => ver.replaceChildren(...paginas(paginasDe(texto), '...').slice(0, 6).map(p => h('pre.fala', p)));
    mostrar((t[campo] || []).join('\n\n'));
    return [campoDeTexto(rotulo, (t[campo] || []).join('\n\n'), v => muda('Fala do adversário', x => { x.torneio[campo] = paginasDe(v); }),
      {id, linhas: 4, aoDigitar: mostrar, dica: 'Uma linha vazia começa outra tela. É assim que sai no jogo:'}), ver];
  };
  return [
    campoDeTexto('Nome', n.nome, v => muda('Nome do adversário', x => { x.nome = cortarNome(v.trim()); }), {id: 'nome-dele', maxlength: 31, placeholder: 'Por exemplo: Rei das Trevas', dica: 'Até 31 letras.'}),
    campoDeFoto({...n, chave: criando ? '' : n.id}, n.retrato, chave => muda('Foto do adversário', x => { x.retrato = chave; })),
    campoDeEscolha('Joga do jeito de', ADVERSARIOS.filter(a => a.id && a.deck).map(a => [a.chave, a.nome]), n.copia, v => muda('Jeito de jogar', x => { x.copia = v; }),
      {id: 'copia-de', dica: 'A inteligência dele e, sem foto, também a cara.'}),
    segmentos('Quando ele aparece', [['livre', 'Duelo Livre'], ['depois', 'Depois de alguém'], ['torneio', 'No torneio']], quando, v => muda('Quando o adversário aparece', x => {
      delete x.depois, delete x.torneio;
      if (v === 'depois') x.depois = 'Kaiba';
      if (v === 'torneio') x.torneio = {antes: 'Kaiba', titulo: 'Desafio extra', intro: [`Eu sou ${x.nome || 'o próximo'}!\nQuero ver do que você é capaz.`], venceu: ['Você venceu!\nO que você quer fazer?']};
    })),
    quando === 'livre' && h('p.dica', 'Está no Duelo Livre desde o começo do jogo.'),
    quando === 'depois' && campoDeEscolha('Aparece no Duelo Livre depois que você vence', ADVERSARIOS.filter(a => a.deck).map(a => [a.chave, a.nome]), n.depois, v => muda('Quando o adversário aparece', x => { x.depois = v; }), {id: 'depois-de'}),
    ...(t ? [
      campoDeEscolha('Joga logo antes de', NA_FILA.map(chave => [chave, nomeDe(chave)]), t.antes, v => muda('Lugar no torneio', x => { x.torneio.antes = v; }), {id: 'antes-de', dica: 'No torneio da KaibaCorp. Depois de vencido, ele entra no Duelo Livre.'}),
      campoDeTexto('Título da luta', t.titulo, v => muda('Título da luta', x => { x.torneio.titulo = v.trim(); }), {id: 'titulo-da-luta', maxlength: 24}),
      ...fala('O que ele diz antes do duelo', 'intro', 'fala-antes'), ...fala('O que aparece quando você vence', 'venceu', 'fala-depois')] : [])];
}

TELAS.criar = (_, mem) => {
  const f = mem.f ||= {nome: '', copia: 'Kaiba', retrato: null, forca: 1500, tipos: [], ases: []};
  const muda = (_frase, fazer) => { fazer(f); desenhar(); };
  const deck = montarDeck(f), destaques = ordenar(Object.keys(deck).map(Number).filter(id => !CARTAS[id].magia), 'forte').slice(0, 6);
  return [
    cabeca({pai: 'adversarios', textoDoPai: 'Adversários', titulo: 'Criar adversário', texto: 'Diga quem ele é e que força tem. O deck e os prêmios saem prontos, e você muda o que quiser depois.'}),
    h('div.duas', h('div.painel', h('h2', 'Quem é'), camposDeQuem(f, muda, true)),
      h('div.painel', h('h2', 'Como joga'), camposDeDeck(f, () => desenhar()),
        h('div.campo', h('span', 'O deck que sai'), composicao(deck, {de: 'cartas do deck'}), h('ul.lista', destaques.map(id => linhaDeCarta(id, {href: endereco('carta', id)}))),
          h('small', `As mais fortes de ${Object.keys(deck).length} cartas possíveis.`)))),
    h('div.pe-da-tela', botao('Criar o adversário', () => criarAdversario(f, deck), {classe: 'forte grande'}))];
};
function criarAdversario(f, deck) {
  if (!f.nome.trim()) {
    avisar('Falta o nome dele.');
    return $('#nome-dele').focus();
  }
  let id = apelido(f.nome, 'rival');
  while (P.novos.some(n => n.id === id) || POR_LETRAS_DE_ADVERSARIO.has(letras(id))) id = `${id.slice(0, 34)}-x`;
  const premios = montarPremios(etapaPela(f.forca, !!f.torneio), deck);
  const {nome, copia, retrato: foto, depois, torneio} = f;
  memorias.delete('#criar');
  aplicar(`${nome} entrou no jogo.`, p => {
    p.novos.push(JSON.parse(JSON.stringify({id, nome, copia, retrato: foto, depois, torneio})));
    p.pools[id] = {deck: {p: deck, f: []}};
    for (const qual of CONJUNTOS) p.pools[id][qual] = {p: premios[qual], f: []};
  });
  irPara('adversario', id, 'deck');
}
