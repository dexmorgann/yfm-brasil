/* As cartas, do disco e desta edição: a lista com busca e a página de cada uma. */

const LINHAS_DO_TEXTO = 8, LETRAS_DA_LINHA = 20;
const FILTROS_DE_CARTAS = () => [
  ['novas', 'Só as novas desta edição', ids => ids.filter(id => CARTAS[id].ref)],
  ['mudadas', 'Só as que mudei', ids => ids.filter(id => P.cartas[id])],
  ['orfas', 'Só as que ninguém dá', ids => { const orfas = new Set(semDono()); return ids.filter(id => orfas.has(id)); }]];

TELAS.cartas = ([filtro], mem) => {
  if (filtro === 'sem-dono') mem.outro ??= 'orfas';
  const busca = buscaDeCartas(mem, {outros: FILTROS_DE_CARTAS(), fazer: id => linhaDeCarta(id, {href: endereco('carta', id), nota: P.cartas[id] ? 'mudada' : CARTAS[id].ref ? 'nova' : ''}),
    vazio: mem.outro === 'mudadas' ? 'Você ainda não mudou nenhuma carta.' : mem.outro === 'orfas' ? 'Toda carta tem alguém que dá. Está certo assim.' : undefined});
  return [cabeca({titulo: 'Que carta você quer mudar?', texto: `As ${DO_DISCO} cartas do jogo original e as ${IDS.length - DO_DISCO} que chegaram com esta edição, com o nome que aparece na tela.`}), busca.topo, busca.lista];
};

TELAS.carta = ([texto], mem) => {
  const id = Number(texto), o = CARTAS[id];
  if (!o) return [cabeca({pai: 'cartas', textoDoPai: 'Cartas', titulo: 'Esta carta não existe'})];
  const c = carta(id), muda = (campo, valor) => mudar(`${o.nome}: outra mudança`, p => { (p.cartas[id] ||= {})[campo] = valor; });
  const numero = (rotulo, campo, extra) => campoDeNumero(rotulo, c[campo], n => muda(campo, n), {id: `carta-${campo}`, dica: c[campo] !== o[campo] ? `Era ${num(o[campo])}.` : undefined, ...extra});
  const veio = c.nome !== o.nome ? ` Era ${o.nome}.` : '';
  return [
    cabeca({pai: 'cartas', textoDoPai: 'Cartas', titulo: c.nome, texto: h('span.sob-nome', `Carta ${id}${o.ref ? ' · nova' : ''} · ${resumoDaCarta(c)}`, seloDeRaridade(o.raridade)),
      acoes: P.cartas[id] && botao('Voltar à do jogo', () => aplicar(`${o.nome} voltou a ser como no jogo.`, p => { delete p.cartas[id]; }), {icone: 'recomecar'})}),
    h('div.carta-e-campos',
      h('div.carta-lado', cartaInteira(id),
        h('div.botoes', botao(c.arte ? 'Trocar a figura' : 'Pôr outra figura', async () => {
          const imagem = await escolherImagem('Enquadrar a figura', 408, 384);
          if (imagem) { const chave = await Desenhos.por(imagem); aplicar(`${c.nome} ganhou outra figura.`, p => { (p.cartas[id] ||= {}).arte = chave; }); }
        }, {icone: 'imagem'}), c.arte && botao('Tirar', () => aplicar(`${c.nome} voltou à figura do jogo.`, p => { delete p.cartas[id].arte; }))),
        o.ref && !c.arte && h('p.dica', `No jogo, ela usa a figura de ${CARTAS[o.figura.carta].nome}, tirada do seu disco e pintada de outras cores. Se você tiver a sua, ponha aqui.`)),
      h('div.painel', h('h2', 'O que ela diz'),
        campoDeTexto('Nome', c.nome, v => muda('nome', v.trim() || o.nome), {id: 'carta-nome', maxlength: 40, dica: veio.trim() || undefined}),
        campoDoTexto(id, c, o, muda)),
      h('div.painel', h('h2', c.magia ? 'O que ela é' : 'Força'),
        c.magia ? h('p.dica', `${TIPOS[c.tipo]}: o efeito dela é do jogo e não muda aqui.`, c.tipo === EQUIPAMENTO && [' ', h('a', {href: endereco('equipamento', id)}, 'Em quem ela serve e quanto dá')],
          c.tipo === RITUAL && [' ', h('a', {href: endereco('ritual', id)}, 'O que ela pede e o que ela invoca')])
          : [h('div.par', numero('Ataque', 'atk', {maior: 5110, passo: 100}), numero('Defesa', 'def', {maior: 5110, passo: 100})),
            h('div.par', campoDeEscolha('Tipo', TIPOS.slice(0, MAGIA).map((t, i) => [i, t]), c.tipo, v => muda('tipo', Number(v)), {id: 'carta-tipo', dica: c.tipo !== o.tipo ? `Era ${TIPOS[o.tipo]}.` : undefined}),
              campoDeEscolha('Atributo', ATRIBUTOS.map((t, i) => [i, t]), c.atributo, v => muda('atributo', Number(v)), {id: 'carta-atributo', dica: c.atributo !== o.atributo ? `Era ${ATRIBUTOS[o.atributo]}.` : undefined})),
            numero('Nível', 'nivel', {maior: 12}),
            h('div.par', [0, 1].map(i => campoDeEscolha(i ? 'Segunda Estrela Guardiã' : 'Estrela Guardiã', (i ? [[0, 'Nenhuma']] : []).concat(ESTRELAS.map((t, j) => [j, t]).slice(1)), c.estrelas[i],
              v => muda('estrelas', c.estrelas.map((e, j) => j === i ? Number(v) : e)), {id: `carta-estrela-${i}`})))]),
      h('div.painel', h('h2', 'Loja de senhas'),
        h('div.par', numero('Preço em starchips', 'preco', {maior: 999999, passo: 100, vazio: 'não se compra', dica: c.preco === o.preco ? (o.preco >= 999999 ? 'Quase impossível de comprar.' : undefined) : o.preco < 0 ? 'Não se comprava.' : `Era ${num(o.preco)}.`,
          ...(c.preco < 0 && {valorNaTela: ''})}),
        campoDeTexto('Senha', c.senha, v => muda('senha', v.replace(/\D/g, '').slice(0, 8)), {id: 'carta-senha', inputmode: 'numeric', maxlength: 8, placeholder: 'sem senha',
          dica: c.senha !== o.senha ? (o.senha ? `Era ${o.senha}.` : 'Não tinha senha.') : 'Até 8 números.'})))),
    secaoDeQuemDa(id, c, mem), secaoDeFusoes(id, c), !c.magia && secaoDeEquipamentos(id, c)];
};

/* O texto da carta, com a caixa como fica no jogo: 8 linhas de 20 letras. */
function campoDoTexto(id, c, o, muda) {
  const caixa = h('pre.texto-no-jogo'), conta = h('small');
  const mostrar = texto => {
    const linhas = texto.split('\n').flatMap(linha => quebrar(linha, LETRAS_DA_LINHA));
    caixa.replaceChildren(...linhas.map((linha, i) => h('span', {classe: i >= LINHAS_DO_TEXTO ? 'fora' : ''}, `${linha}\n`)));
    conta.textContent = linhas.length > LINHAS_DO_TEXTO ? `${linhas.length} linhas: na tela do jogo cabem ${LINHAS_DO_TEXTO}.` : `${linhas.length} de ${LINHAS_DO_TEXTO} linhas.`;
    conta.classList.toggle('atencao', linhas.length > LINHAS_DO_TEXTO);
  };
  mostrar(c.texto);
  return h('div.campo', h('label', {for: 'carta-texto'}, 'Texto'), h('div.texto-e-tela',
    h('textarea#carta-texto', {rows: 5, value: c.texto, oninput: e => mostrar(e.target.value), onchange: e => muda('texto', e.target.value.trim() || o.texto)}),
    h('div', h('span.rotulo', 'No jogo'), caixa)), conta);
}

function secaoDeQuemDa(id, c, mem) {
  const lista = quemDa(id), tem = quemTem(id), quantos = mem.todosQueDao ? lista.length : 6;
  return secao('De quem se ganha', !lista.length && h('p.dica.atencao', 'Ninguém dá esta carta.'),
    h('ul.lista', lista.slice(0, quantos).map(({chave, qual, peso}) => h('li.linha', h('a.linha-corpo', {href: endereco('adversario', chave, 'premios', qual)}, retrato(chave),
      h('span.linha-texto', h('b', nomeDe(chave)), h('span.linha-sub', NOME_DO_CONJUNTO[qual], tem.includes(chave) && h('span.nota', 'joga com ela')))), h('div.linha-lado', h('span.chance', emPalavras(peso)))))),
    lista.length > quantos && botao(`Ver os ${lista.length}`, () => { mem.todosQueDao = true; desenhar(); }),
    h('div.acoes-da-lista', botao('Dar a mais alguém', async () => {
      const chave = await escolherAdversario(`Quem vai dar ${c.nome}?`, {nota: a => caiDe(a.chave, id) ? 'já dá' : temDeck(a.chave) ? `força ${num(Math.round(forcaDe(a.chave)))}` : ''});
      if (!chave) return;
      if (caiDe(chave, id)) return avisar(`${nomeDe(chave)} já dá ${c.nome}.`);
      aplicar(`${nomeDe(chave)} agora dá ${c.nome}, ${emPalavras(pesoDeCostume(id, etapaDe(chave), 'pow'))}.`, p => porNosPremios(p, chave, [id]));
    }, {icone: 'somar'}), botao('Pôr no deck de alguém', async () => {
      const chave = await escolherAdversario(`Quem vai jogar com ${c.nome}?`, {lista: adversarios().filter(a => temDeck(a.chave)), nota: a => tem.includes(a.chave) ? 'já joga' : `força ${num(Math.round(forcaDe(a.chave)))}`});
      if (!chave) return;
      if (tem.includes(chave)) return avisar(`${nomeDe(chave)} já joga com ${c.nome}.`);
      aplicar(`${nomeDe(chave)} joga com ${c.nome}.`, p => porNoDeck(p, chave, [id]));
    }, {icone: 'cartas'})));
}
function secaoDeFusoes(id, c) {
  const nasce = P.fusoes.filter(f => f.r === id).length + [...FUSOES.values()].filter(r => r === id).length, com = parceirasDe(id).size;
  const como = CARTAS[id].ref ? ` É uma carta nova: funde como ${CARTAS[CARTAS[id].base].nome}.` : '';
  const quando = c.magia ? '' : `Funde com ${plural(com, 'carta', 'cartas')} do jogo${nasce ? ` e nasce de ${plural(nasce, 'fusão', 'fusões')}` : ''}.${como}`;
  return !c.magia && secao('Fusões', h('p.dica', quando), h('div.acoes-da-lista',
    h('a.botao', {href: '#fusoes', onclick: () => { memorias.set('#fusoes', {a: [id], b: [], r: null}); }}, ico('fusao'), h('span', 'O que funde com ela')),
    nasce > 0 && h('a.botao', {href: '#fusoes', onclick: () => { memorias.set('#fusoes', {a: [], b: [], r: id}); }}, ico('fusao'), h('span', 'De que ela nasce'))));
}
function secaoDeEquipamentos(id, c) {
  const servem = Object.keys(EQUIPA).map(Number).filter(equip => equipaEm(equip, id));
  return secao('Equipamentos que servem nela', servem.length ? h('div.fichas', servem.map(equip => h('a.ficha', {href: endereco('equipamento', equip)}, ico('equipar'), nomeDaCarta(equip))))
    : h('p.dica', `Nenhum equipamento serve em ${c.nome}.`));
}
