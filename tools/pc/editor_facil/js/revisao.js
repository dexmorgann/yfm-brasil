/* O que mudou, em frases, e o que ainda precisa de atenção antes de ir para o
 * jogo. */

const NOME_DO_CONJUNTO = {deck: 'Deck', pow: 'S/A POW', tec: 'S/A TEC', bcd: 'B, C ou D'};
const alguns = (ids, quantos = 3) => juntar(ids.slice(0, quantos).map(nomeDaCarta).concat(ids.length > quantos ? [`mais ${ids.length - quantos}`] : []));

/* As cartas que mudaram de lugar entre dois conjuntos. */
function diferenca(antes, depois) {
  const entrou = [], saiu = [], mudouPeso = [];
  for (const k of Object.keys(depois)) if (!(k in antes)) entrou.push(Number(k));
  for (const k of Object.keys(antes)) if (!(k in depois)) saiu.push(Number(k));
  for (const k of Object.keys(depois)) if (k in antes && Math.abs(antes[k] - depois[k]) > Math.max(3, antes[k] * .25)) mudouPeso.push(Number(k));
  return {entrou, saiu, mudou: mudouPeso};
}

/* [{icone, titulo, detalhe, rota, desfazer}] */
function mudancas() {
  const lista = [];
  const uma = (icone, titulo, detalhe, rota, tirar) => lista.push({icone, titulo, detalhe, rota, tirar});
  for (const n of P.novos) {
    uma('pessoa', `Novo adversário: ${n.nome}`, `Força ${num(Math.round(forcaDe(n.id)))}. ` + (n.torneio ? `Joga o torneio, antes de ${nomeDe(n.torneio.antes)}.` : n.depois ? `Aparece no Duelo Livre depois que você vence ${nomeDe(n.depois)}.` : 'Está no Duelo Livre desde o começo.'),
      `adversario/${encodeURIComponent(n.id)}`, p => { p.novos = p.novos.filter(x => x.id !== n.id); });
  }
  for (const [chave, quem] of Object.entries(P.quem)) {
    uma('pessoa', nomeDe(chave), juntar([quem.nome && `novo nome (era ${POR_CHAVE.get(chave).nome})`, quem.retrato && 'nova foto'].filter(Boolean)) || 'mudou',
      `adversario/${encodeURIComponent(chave)}/quem`, p => { delete p.quem[chave]; });
  }
  for (const [chave, tem] of Object.entries(P.pools)) {
    if (!POR_CHAVE.has(chave)) continue;   // o deck e os prêmios de um novo vão com ele
    if (tem.deck) {
      const d = diferenca(pesosBase(chave, 'deck'), pesosDe(chave, 'deck'));
      const partes = [tem.deck.fixo && 'deck fixo de 40 cartas', d.entrou.length && `entrou ${alguns(d.entrou)}`, d.saiu.length && `saiu ${alguns(d.saiu)}`,
        !d.entrou.length && !d.saiu.length && !tem.deck.fixo && 'outras quantidades'].filter(Boolean);
      uma('cartas', `Deck de ${nomeDe(chave)}`, `${partes.join('; ')}.`, `adversario/${encodeURIComponent(chave)}/deck`, p => { delete p.pools[chave].deck; });
    }
    const tres = CONJUNTOS.filter(qual => tem[qual]);
    if (tres.length) {
      const entrou = new Set(), saiu = new Set(), outros = new Set();
      for (const qual of tres) {
        const d = diferenca(pesosBase(chave, qual), pesosDe(chave, qual));
        d.entrou.forEach(id => entrou.add(id)), d.saiu.forEach(id => saiu.add(id)), d.mudou.forEach(id => outros.add(id));
      }
      const partes = [entrou.size && `agora dá ${alguns([...entrou])}`, saiu.size && `não dá mais ${alguns([...saiu])}`,
        outros.size && `outra chance para ${alguns([...outros].filter(id => !entrou.has(id)))}`].filter(Boolean);
      uma('premio', `Prêmios de ${nomeDe(chave)}`, partes.length ? `${partes.join('; ')}.` : 'Pequenos ajustes nas chances.', `adversario/${encodeURIComponent(chave)}/premios`,
        p => CONJUNTOS.forEach(qual => delete p.pools[chave][qual]));
    }
  }
  for (const [id, c] of Object.entries(P.cartas)) {
    const o = CARTAS[id], partes = [];
    if ('nome' in c) partes.push(`era ${o.nome}`);
    if ('atk' in c || 'def' in c) partes.push(`${num(o.atk)}/${num(o.def)} virou ${num(atkDe(id))}/${num(defDe(id))}`);
    if ('tipo' in c) partes.push(`tipo ${TIPOS[c.tipo]}`);
    if ('atributo' in c) partes.push(`atributo ${ATRIBUTOS[c.atributo]}`);
    if ('nivel' in c) partes.push(`nível ${c.nivel}`);
    if ('estrelas' in c) partes.push('outras Estrelas Guardiãs');
    if ('texto' in c) partes.push('novo texto');
    if (c.arte) partes.push('nova figura');
    if ('senha' in c) partes.push(c.senha ? `senha ${c.senha}` : 'sem senha');
    if ('preco' in c) partes.push(`custa ${plural(c.preco, 'starchip', 'starchips')}`);
    uma('carta', nomeDaCarta(id), `${partes.join('; ') || 'ajustes do mod aberto'}.`, `carta/${id}`, p => { delete p.cartas[id]; });
  }
  P.fusoes.forEach((f, i) => uma('fusao', `Fusão: ${alguns(f.a, 1)} + ${alguns(f.b, 1)}`, f.r ? `vira ${nomeDaCarta(f.r)}.` : 'não funde mais.', `fusoes/minhas`,
    p => { p.fusoes.splice(i, 1); }));
  for (const [id, e] of Object.entries(P.equips)) {
    const partes = [e.bonus != null && `dá ${e.bonus > 0 ? '+' : ''}${num(e.bonus)}`, (e.tipos || e.cartas) && 'serve em outros monstros'].filter(Boolean);
    uma('equipar', nomeDaCarta(id), `${juntar(partes) || 'mudou'}.`, `equipamento/${id}`, p => { delete p.equips[id]; });
  }
  for (const [id, r] of Object.entries(P.rituais)) {
    uma('t22', nomeDaCarta(id), r.resultado && r.tributos?.length ? `${juntar(r.tributos.map(nomeDaCarta))} invocam ${nomeDaCarta(r.resultado)}.` : 'receita incompleta.', `ritual/${id}`, p => { delete p.rituais[id]; });
  }
  P.inicial.forEach((d, i) => uma('cartas', `Deck inicial${P.inicial.length > 1 ? ` ${i + 1}` : ''}${d.nome ? `: ${d.nome}` : ''}`,
    `${plural(soma(d.cartas), 'carta', 'cartas')}${P.inicial.length > 1 ? '; o jogo sorteia um dos decks' : ''}.`, 'inicial', p => { p.inicial.splice(i, 1); }));
  const r = P.regras, regra = (campo, texto) => campo in r && uma('regra', texto, '', 'regras', p => { delete p.regras[campo]; });
  regra('vida', `Você começa com ${num(r.vida || 0)} de vida`);
  regra('vidaDele', `Os adversários começam com ${num(r.vidaDele || 0)} de vida`);
  if (r.vidas) uma('regra', 'Vida de alguns adversários', `${juntar(Object.entries(r.vidas).slice(0, 4).map(([c, n]) => `${nomeDe(c)} ${num(n)}`))}${Object.keys(r.vidas).length > 4 ? ' e outros' : ''}.`, 'regras', p => { delete p.regras.vidas; });
  regra('copias', `Até ${r.copias} cópias da mesma carta no seu deck`);
  regra('premio', 'Outros starchips por vitória');
  regra('starchips', `Jogo novo começa com ${num(r.starchips || 0)} starchips`);
  regra('equip', `Equipamento dá +${num(r.equip || 0)}`);
  regra('espadas', `Espadas da Luz duram ${r.espadas} turnos`);
  regra('campos', 'Outros bônus de campo');
  if (P.resto) uma('pacote', 'Partes do mod aberto', 'Guardadas como estavam; só o editor avançado as edita.', 'levar', p => { p.resto = null; });
  return lista;
}
function resumoDoMod() {
  const lista = mudancas();
  return lista.length ? `${lista.slice(0, 3).map(m => m.titulo).join('; ')}${lista.length > 3 ? ` e mais ${lista.length - 3}` : ''}.` : 'Sem mudanças ainda.';
}

/* [{grave, texto, rota, resolver: [rótulo, função]}]: o que é grave o jogo
 * recusaria, e o mod não sai enquanto houver. */
function problemas() {
  const lista = [];
  const um = (grave, texto, rota, rotulo, fazer) => lista.push({grave, texto, rota, resolver: rotulo && [rotulo, fazer]});
  const nomes = new Map();
  for (const n of P.novos) {
    const rota = `adversario/${encodeURIComponent(n.id)}/quem`, chave = letras(n.nome);
    if (!n.nome.trim()) um(true, 'Um adversário novo está sem nome.', rota);
    else if (emBytes(n.nome).length > 31) um(true, `O nome "${n.nome}" é comprido demais para o jogo (até 31 letras).`, rota, 'Encurtar', p => { p.novos.find(x => x.id === n.id).nome = cortarNome(n.nome); });
    if (nomes.has(chave)) um(false, `Há dois adversários chamados ${n.nome}.`, rota);
    nomes.set(chave, n);
  }
  for (const [chave, tem] of Object.entries(P.pools)) {
    const nome = nomeDe(chave), rota = `adversario/${encodeURIComponent(chave)}/deck`;
    if (tem.deck?.fixo) {
      const n = soma(tem.deck.fixo);
      if (n !== 40) um(true, `O deck fixo de ${nome} tem ${plural(n, 'carta', 'cartas')}; o jogo pede 40.`, rota, n > 40 ? 'Cortar para 40' : 'Completar', p => acertarQuarenta(p.pools[chave].deck.fixo, pesosBase(chave, 'deck')));
    } else if (tem.deck && Object.keys(tem.deck.p).length < 14) {
      um(true, `O deck de ${nome} tem só ${Object.keys(tem.deck.p).length} cartas diferentes; o jogo precisa de 14, porque não dá mais de 3 iguais.`, rota, 'Completar', p => completarDeck(p, chave));
    }
  }
  for (const a of adversarios()) {
    if (!P.pools[a.chave] || !temDeck(a.chave)) continue;
    const faltam = Object.keys(pesosDe(a.chave, 'deck')).map(Number).filter(id => !caiDe(a.chave, id)), rota = `adversario/${encodeURIComponent(a.chave)}/premios`;
    if (faltam.length) um(false, `${a.nome} joga com ${alguns(faltam, 2)}, mas não dá ${faltam.length === 1 ? 'essa carta' : 'essas cartas'} de prêmio.`, rota, 'Pôr nos prêmios', p => porNosPremios(p, a.chave, faltam));
    const faceis = facilDemais(a.chave);
    if (faceis.length) {
      const {id, qual, peso} = faceis[0], [menor, maior] = LIMITE_DE_VITORIAS[CARTAS[id].raridade];
      um(false, `${nomeDaCarta(id)} (${RARIDADES[CARTAS[id].raridade].toLowerCase()}) cai de ${a.nome} ${peso >= TOTAL * .67 ? 'quase sempre' : `em ${emPalavras(peso)} vitórias`}${faceis.length > 1 ? `, e mais ${plural(faceis.length - 1, 'carta cai', 'cartas caem')} fácil assim` : ''}. O equilíbrio desta edição é 1 em ${menor} a ${maior}.`,
        `${rota}/${qual}`, 'Equilibrar', p => faceis.forEach(f => porPeso(p, a.chave, f.qual, f.id, PESO_DE_COSTUME[CARTAS[f.id].raridade])));
    }
  }
  const orfas = semDono();
  if (orfas.length) {
    um(false, `${plural(orfas.length, 'carta não cai', 'cartas não caem')} mais de ninguém: ${alguns(orfas)}.`, 'cartas/sem-dono', 'Dar a quem combina', p => distribuir(p, orfas));
  }
  for (const [id, c] of Object.entries(P.cartas)) {
    const linhas = c.texto ? quebrar(c.texto, 20).length : 0;
    if (linhas > 8) um(false, `O texto de ${nomeDaCarta(id)} ocupa ${linhas} linhas, e na tela cabem 8.`, `carta/${id}`);
    if (c.senha && !/^\d{1,8}$/.test(c.senha)) um(true, `A senha de ${nomeDaCarta(id)} tem de ter só números, até 8.`, `carta/${id}`, 'Tirar a senha', p => { delete p.cartas[id].senha; });
  }
  for (const [id, r] of Object.entries(P.rituais)) {
    if (!r.resultado || !r.tributos?.length) um(false, `A receita de ${nomeDaCarta(id)} está incompleta e fica de fora.`, `ritual/${id}`, 'Voltar à do jogo', p => { delete p.rituais[id]; });
  }
  P.inicial.forEach((d, i) => {
    const n = soma(d.cartas);
    if (n !== 40) um(true, `O deck inicial${P.inicial.length > 1 ? ` ${i + 1}` : ''} tem ${plural(n, 'carta', 'cartas')}; o jogo pede 40.`, 'inicial', n > 40 ? 'Cortar para 40' : 'Completar', p => acertarQuarenta(p.inicial[i].cartas, null));
    const repetidas = Object.keys(d.cartas).filter(k => d.cartas[k] > (P.regras.copias || 3));
    if (repetidas.length) um(false, `O deck inicial tem mais de ${P.regras.copias || 3} cópias de ${alguns(repetidas)}. O jogo aceita, mas não deixa montar outro deck assim.`, 'inicial');
  });
  return lista.sort((a, b) => b.grave - a.grave);
}

/* As cartas que a pessoa deixou caindo mais do que a raridade pede. */
function facilDemais(chave) {
  const lista = [];
  for (const qual of CONJUNTOS) {
    const c = P.pools[chave]?.[qual];
    for (const [k, peso] of Object.entries(c?.p || {})) {
      const id = Number(k), faixa = CARTAS[id].raridade;
      if (faixa >= FAIXA.rara && vitoriasPara(peso) < LIMITE_DE_VITORIAS[faixa][0] * .8) lista.push({id, qual, peso});
    }
  }
  return lista.sort((a, b) => CARTAS[b.id].raridade - CARTAS[a.id].raridade || b.peso - a.peso);
}
function cortarNome(nome) {
  let curto = nome;
  while (emBytes(curto).length > 31) curto = curto.slice(0, -1);
  return curto.trim();
}

/* Leva um deck contado a 40 cartas: corta das repetidas ou completa com o que
 * combina com ele. */
function acertarQuarenta(cartas, base) {
  let n = soma(cartas);
  while (n > 40) {
    const k = Object.keys(cartas).sort((a, b) => cartas[b] - cartas[a] || atkDe(a) - atkDe(b))[0];
    if (--cartas[k] <= 0) delete cartas[k];
    n--;
  }
  if (n === 40) return;
  const monstros = Object.keys(cartas).filter(k => !CARTAS[k].magia);
  const media = monstros.length ? monstros.reduce((s, k) => s + atkDe(k), 0) / monstros.length : 700;
  const tipos = new Set(monstros.map(k => CARTAS[k].tipo));
  const nota = id => Math.abs(atkDe(id) - media) + (tipos.has(CARTAS[id].tipo) ? 0 : 150) + (base && id in base ? 0 : 60) + (cartas[id] || 0) * 40;
  const candidatas = IDS.filter(id => !CARTAS[id].magia && !ehRara(id));
  while (n < 40) {
    const id = candidatas.filter(k => (cartas[k] || 0) < 3).sort((a, b) => nota(a) - nota(b) || a - b)[0];
    cartas[id] = (cartas[id] || 0) + 1;
    n++;
  }
}
function completarDeck(p, chave) {
  const tem = pesosDe(chave, 'deck'), cartas = {};
  for (const k of Object.keys(tem)) cartas[k] = 1;
  while (Object.keys(cartas).length < 20) {
    const antes = Object.keys(cartas).length, meta = {...cartas};
    acertarQuarenta(meta, pesosBase(chave, 'deck'));
    for (const k of Object.keys(meta)) if (Object.keys(cartas).length < 20) cartas[k] = 1;
    if (Object.keys(cartas).length === antes) break;
  }
  porNoDeck(p, chave, Object.keys(cartas).map(Number));
}
/* Cada carta sem dono vai para o adversário que joga na força e no tipo dela. */
function distribuir(p, ids) {
  const quem = ADVERSARIOS.filter(a => a.deck), porDono = new Map();
  for (const id of ids) {
    const c = CARTAS[id];
    const nota = a => {
      const deck = pesosDe(a.chave, 'deck'), mesmoTipo = Object.keys(deck).filter(k => CARTAS[k].tipo === c.tipo).length;
      return Math.min(6, mesmoTipo) * 60 - (c.magia ? 0 : Math.abs(c.atk - a.forca * .9)) - (porDono.get(a.chave)?.length || 0) * 80;
    };
    const melhor = quem.slice().sort((a, b) => nota(b) - nota(a))[0].chave;
    porDono.set(melhor, [...(porDono.get(melhor) || []), id]);
  }
  for (const [chave, cartas] of porDono) porNosPremios(p, chave, cartas);
}
