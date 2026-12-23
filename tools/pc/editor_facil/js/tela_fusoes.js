/* Fusões: A + B = C. A mesma tela procura (o que nasce destas cartas, de que
 * cartas nasce esta) e guarda as fusões novas. mem: {a: [cartas], b: [cartas],
 * r: carta, 0 para "não funde", null para "ainda não escolhi"}. */

TELAS.fusoes = (_, mem) => {
  mem.a ||= [], mem.b ||= [], mem.r ??= null;
  const {a, b, r} = mem, par = a.length === 1 && b.length === 1, hoje = par && fusaoDe(a[0], b[0]);
  const pronta = a.length > 0 && b.length > 0 && r !== null && !(hoje && hoje.r === r);
  const lado = (chave, titulo) => h('div.casa', h('span.rotulo', titulo),
    mem[chave].length ? h('ul.escolhidas', mem[chave].slice(0, 4).map(id => h('li', mini(id), h('b', nomeDaCarta(id)), botaoIcone('fechar', `Tirar ${nomeDaCarta(id)}`, () => { mem[chave] = mem[chave].filter(x => x !== id); desenhar(); }))),
      mem[chave].length > 4 && h('li.mais-delas', `e mais ${mem[chave].length - 4}`)) : null,
    botao(mem[chave].length ? 'Mais cartas' : 'Escolher', async () => {
      const ids = await escolherCartas(titulo, {ids: IDS.filter(id => !mem[chave].includes(id)), confirmar: 'Pôr', dica: 'Escolha uma, ou várias para que todas elas fundam do mesmo jeito.'});
      if (ids?.length) mem[chave] = [...mem[chave], ...ids], desenhar();
    }, {icone: 'somar', id: `casa-${chave}`}));
  const nasce = h('div.casa.resultado', h('span.rotulo', 'Resultado'),
    r ? h('ul.escolhidas', h('li', mini(r), h('b', nomeDaCarta(r)), botaoIcone('fechar', 'Tirar o resultado', () => { mem.r = null; desenhar(); })))
      : r === 0 ? h('p.nao-funde', 'Não fundem') : hoje && h('p.dica', hoje.r ? `Hoje nasce ${nomeDaCarta(hoje.r)}.` : 'Hoje não nasce nada.'),
    h('div.botoes', botao(r ? 'Trocar' : 'Escolher', async () => {
      const id = await escolherUma('O que nasce');
      if (id) mem.r = id, desenhar();
    }, {icone: 'somar', id: 'casa-r'}), a.length > 0 && b.length > 0 && r !== 0 && botao('Não funde', () => { mem.r = 0; desenhar(); })));
  return [
    cabeca({titulo: 'Fusões', texto: 'Escolha uma carta para ver com o que ela funde. Escolha as duas e o resultado para criar ou mudar uma fusão.'}),
    h('section.fusao', lado('a', 'Carta'), h('span.sinal', '+'), lado('b', 'Com'), h('span.sinal', '='), nasce,
      h('div.guardar', botao('Guardar a fusão', () => {
        const frase = r ? `${alguns(a, 1)} + ${alguns(b, 1)} agora vira ${nomeDaCarta(r)}.` : `${alguns(a, 1)} + ${alguns(b, 1)} não funde mais.`;
        memorias.set('#fusoes', {a: [], b: [], r: null});
        aplicar(frase, p => { p.fusoes.push({a, b, r}); });
      }, {classe: 'forte', disabled: !pronta}), (a.length || b.length || r !== null) && botao('Limpar', () => { memorias.set('#fusoes', {}); desenhar(); }))),
    P.fusoes.length > 0 && secao('Suas fusões', h('ul.lista', P.fusoes.map((f, i) => h('li.linha', h('button.linha-corpo.receita', {type: 'button', onclick: () => {
      memorias.set('#fusoes', {a: [...f.a], b: [...f.b], r: f.r});
      pelaPagina = true, scrollTo(0, 0), desenhar();
    }}, receita(f.a, f.b, f.r)), h('div.linha-lado', botaoIcone('lixo', 'Apagar esta fusão', () => aplicar('A fusão voltou a ser como no jogo.', p => { p.fusoes.splice(i, 1); }))))))),
    exploracao(mem)];
};
const receita = (a, b, r) => h('span.linha-texto', h('b', `${alguns(a, 2)} + ${alguns(b, 2)}`), h('span.linha-sub', r ? [ico('ir'), nomeDaCarta(r), !CARTAS[r].magia && ` ${num(atkDe(r))}/${num(defDe(r))}`] : 'não funde mais'));

/* O que o jogo já tem com as cartas escolhidas. */
function exploracao(mem) {
  const {a, b, r} = mem, uma = a.length === 1 && !b.length ? a[0] : b.length === 1 && !a.length ? b[0] : 0, lembra = mem.exploracao ||= {};
  /* Os pares de cada carta, numa lista: [[carta, [as outras]]]. */
  const agrupar = pares => {
    const grupos = new Map();
    for (const [chave, outra] of pares) grupos.set(chave, [...(grupos.get(chave) || []), outra]);
    return [...grupos];
  };
  const linha = (id, sub, ao) => h('li.linha', h('button.linha-corpo', {type: 'button', onclick: ao}, mini(id), h('span.linha-texto', h('b', nomeDaCarta(id)), h('span.linha-sub', sub))));
  if (uma) {
    const nascem = agrupar(IDS.map(outra => [fusaoDe(uma, outra).r, outra]).filter(par => par[0])).sort((x, y) => atkDe(y[0]) - atkDe(x[0]));
    return secao(`O que nasce de ${nomeDaCarta(uma)}`, nascem.length
      ? aosPoucos(nascem, ([nasce, outras]) => linha(nasce, [resumoDaCarta(carta(nasce)), h('span.nota', `com ${alguns(outras, 2)}`)], () => verParceiras(uma, nasce, outras, mem)), lembra)
      : h('p.nada', 'Esta carta não funde com nenhuma outra.'));
  }
  if (r && !a.length && !b.length) {
    const valem = [...FUSOES].filter(par => par[1] === r).map(([par]) => [Math.floor(par / 1024), par % 1024]).filter(([x, y]) => fusaoDe(x, y).r === r);
    const lista = agrupar(valem.flatMap(([x, y]) => [[x, y], [y, x]])).sort((x, y) => y[1].length - x[1].length || x[0] - y[0]);
    return secao(`De que nasce ${nomeDaCarta(r)}`, lista.length
      ? [h('p.dica', plural(valem.length, 'fusão do jogo', 'fusões do jogo')), aosPoucos(lista, ([k, outras]) => linha(k, `com ${alguns(outras)}`, () => verParceiras(k, r, outras, mem)), lembra)]
      : h('p.nada', 'Nenhuma fusão do jogo faz esta carta.'));
  }
  return !a.length && !b.length && !P.fusoes.length && h('p.vazio', `O jogo tem ${num(FUSOES.size)} fusões. As que você criar aparecem aqui.`);
}
/* Todas as parceiras que dão o mesmo resultado; o toque leva o par para cima. */
function verParceiras(uma, nasce, outras, mem) {
  const caixa = abrirJanela(`${nomeDaCarta(uma)} vira ${nomeDaCarta(nasce)} com`, h('ul.lista', outras.map(id => linhaDeCarta(id, {ao: () => {
    Object.assign(mem, {a: [uma], b: [id], r: null, exploracao: null});
    caixa.close();
    scrollTo(0, 0);
    desenhar();
  }}))), {classe: 'grande', pe: botao('Mudar todas estas', () => {
    Object.assign(mem, {a: [uma], b: outras.slice(), r: null, exploracao: null});
    caixa.close();
    scrollTo(0, 0);
    desenhar();
  })});
}
