/* O fim do caminho: o nome do mod, o que falta acertar, o arquivo e como pôr
 * no jogo. */

const NO_CELULAR = /Android|iPhone|iPad/i.test(navigator.userAgent), NO_WINDOWS = /Windows/i.test(navigator.userAgent);
const PASSOS = {
  celular: ['Toque em Baixar o mod. O arquivo vai para a pasta Download do celular.', 'Abra o jogo e, na tela de abertura, toque em Mods.',
    'Toque em "Importar mod..." e escolha o arquivo que você baixou.', 'Toque em "Aplicar mudanças" e aceite reiniciar. Pronto: o seu mod está ligado.'],
  computador: ['Clique em Baixar o mod.', 'Abra o jogo e, na tela de abertura, clique em Mods e em "Abrir pasta de mods".', 'Abra o .zip e arraste a pasta que está dentro dele para a pasta de mods.',
    'Feche o jogo e abra de novo. Pronto: o seu mod já vem ligado.']};

function passosParaInstalar(mem = {}) {
  mem.onde ??= NO_CELULAR ? 'celular' : 'computador';
  const lista = h('ol.passos'), mostrar = () => lista.replaceChildren(...PASSOS[mem.onde].map(p => h('li', p)));
  mostrar();
  return [segmentos('Onde você joga', [['celular', 'No celular'], ['computador', 'No computador']], mem.onde, v => { mem.onde = v; mostrar(); }), lista];
}

TELAS.levar = (_, mem) => {
  const lista = mudancas(), pendencias = lista.length ? problemas() : [], graves = pendencias.filter(p => p.grave), i = P.info;
  const muda = (campo, padrao = '') => v => mudar('Dados do mod', p => { p.info[campo] = v.trim() || padrao; });
  return [
    cabeca({titulo: 'Levar para o jogo', texto: lista.length ? 'O seu mod vira um arquivo só. O jogo lê esse arquivo.' : 'O seu mod ainda está vazio. Mude alguma coisa e volte aqui.'}),
    pendencias.length > 0 && secao(graves.length ? 'Antes, acerte isto' : 'Vale a pena olhar', h('ul.lista', pendencias.map(p => h('li.linha.pendencia', {classe: p.grave ? 'grave' : ''},
      h('a.linha-corpo', {href: endereco(...p.rota.split('/').map(decodeURIComponent))}, h('span.bolha', ico('aviso')), h('span.linha-texto', h('span', p.texto))),
      p.resolver && h('div.linha-lado', botao(p.resolver[0], () => aplicar('Acertado.', p.resolver[1])))))),
    pendencias.length > 1 && botao('Acertar tudo', () => aplicar('Tudo acertado.', p => { for (let vez = 0; vez < 4; vez++) for (const x of problemas()) x.resolver?.[1](p); }), {icone: 'ideias'})),
    h('div.duas',
      h('section.painel', h('h2', 'O seu mod'),
        campoDeTexto('Nome', i.nome, v => mudar('Nome do mod', p => { const antes = apelido(p.info.nome); p.info.nome = v.trim() || 'Meu mod'; if (p.info.id === antes || p.info.id === 'meu-mod') p.info.id = apelido(p.info.nome); }), {id: 'mod-nome', maxlength: 60}),
        campoDeTexto('Quem fez', i.autor, muda('autor'), {id: 'mod-autor', maxlength: 60, placeholder: 'Se quiser assinar'}),
        campoDeTexto('Descrição', i.descricao, muda('descricao'), {id: 'mod-descricao', linhas: 2, maxlength: 300, placeholder: resumoDoMod()}),
        h('div.botoes', botao('Baixar o mod', baixarMod, {icone: 'baixar', classe: 'forte grande', id: 'baixar', disabled: !lista.length || graves.length > 0}),
          podeCompartilhar() && botao('Compartilhar', compartilharMod, {icone: 'compartilhar', disabled: !lista.length || graves.length > 0}),
          podeGravar() && botao('Gravar direto na pasta de mods', gravarNaPasta, {icone: 'abrir', disabled: !lista.length || graves.length > 0})),
        podeGravar() && h('p.dica', NO_WINDOWS ? 'A pasta fica em Documentos > My Games > YFM Re-Decomp > mods.' : 'No Linux ela fica em ~/.local/share/YFM Re-Decomp/mods.')),
      h('section.painel', h('h2', 'Como pôr no jogo'), passosParaInstalar(mem.passos ||= {}))),
    lista.length > 0 && secao(`O que muda (${lista.length})`, listaDeMudancas())];
};

const nomeDoArquivo = () => `${apelido(P.info.id)}.zip`;
async function arquivoDoMod() {
  const mod = await gerarMod();
  return new File([fazerZip(comPasta(mod))], nomeDoArquivo(), {type: 'application/zip'});
}
async function baixarMod() {
  avisar(await baixar(await arquivoDoMod(), nomeDoArquivo()) || `${nomeDoArquivo()} foi para os seus downloads.`);
}
const podeCompartilhar = () => {
  try { return NO_CELULAR && !peloLink() && !!navigator.canShare?.({files: [new File([''], 'mod.zip', {type: 'application/zip'})]}); } catch { return false; }
};
async function compartilharMod() {
  try {
    await navigator.share({files: [await arquivoDoMod()], title: P.info.nome});
  } catch (erro) {
    if (erro.name !== 'AbortError') avisar('Não deu para compartilhar. Use Baixar o mod.');
  }
}
/* No PC, o Chrome e o Edge gravam direto onde o jogo procura. */
const podeGravar = () => !!window.showDirectoryPicker && !NO_CELULAR && !peloLink();
async function gravarNaPasta() {
  let pasta;
  try {
    pasta = await showDirectoryPicker({id: 'pasta-de-mods', mode: 'readwrite', startIn: 'documents'});
  } catch {
    return;
  }
  try {
    const {id, arquivos} = await gerarMod();
    if (pasta.name === id) return avisar('Essa é a pasta de um mod. Escolha a de cima, chamada mods.');
    let daqui = pasta.name.toLowerCase() === 'mods';
    if (!daqui) for await (const nome of pasta.keys()) if (nome === 'mods') { pasta = await pasta.getDirectoryHandle('mods'); daqui = true; break; }
    if (!daqui && !await perguntar(`Gravar em "${pasta.name}"?`, 'A pasta do jogo costuma se chamar mods.', [['Cancelar', false], ['Gravar aqui', true, 'forte']])) return;
    const raiz = await pasta.getDirectoryHandle(id, {create: true});
    for (const [caminho, dados] of arquivos) {
      const partes = caminho.split('/'), nome = partes.pop();
      let onde = raiz;
      for (const parte of partes) onde = await onde.getDirectoryHandle(parte, {create: true});
      const saida = await (await onde.getFileHandle(nome, {create: true})).createWritable();
      await saida.write(dados);
      await saida.close();
    }
    avisar('Gravado. Se o jogo está aberto, feche e abra de novo para ele valer.', null, 8);
  } catch (erro) {
    console.error(erro);
    avisar('O navegador não deixou gravar nessa pasta. Use Baixar o mod.', null, 8);
  }
}
