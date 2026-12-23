/* As figuras das cartas e os retratos, lidos do disco da pessoa (o mesmo .bin
 * que o jogo usa). Nada sai do aparelho: o navegador lê o arquivo ali mesmo e
 * guarda as figuras no banco dele, para a próxima vez.
 *
 * Em DATA/WA_MRG.MRG (tools/pc/fm_editor/art.py e portrait.py): a miniatura da
 * carta n está no setor n-1 (40x32, paleta de 64 cores em +0x500), a figura
 * grande nos sete setores a partir de 722 + 7(n-1) (102x96, paleta de 256 em
 * +0x2640), os retratos em 0xF55000, de 0x980 em 0x980 (48x48, 64 cores), e as
 * receitas dos rituais em 0xB63000 + 0x34800 (ritual, três tributos e o que
 * nasce, em 16 bits, até um zero). */

const SETOR = 2048, FIGURA = 102 * 96, FIGURA_COM_CORES = FIGURA + 512, MINI = 40 * 32, RETRATO = 48 * 48, REGISTRO = 0x980;
const COLUNAS = 27;     // da folha de miniaturas

class Disco {
  constructor(arquivo) { this.arquivo = arquivo; }

  async abrir() {
    for (const [setor, pular] of [[2352, 24], [2352, 16], [2048, 0]]) {
      if (this.arquivo.size % setor || this.arquivo.size < 17 * setor) continue;
      Object.assign(this, {setor, pular});
      const cabeca = await this.ler(16, SETOR);
      if (emTexto(cabeca.subarray(1, 6)) === 'CD001') return this.raiz = cabeca.subarray(156, 190);
    }
    throw new Error('Este arquivo não é uma imagem de disco que dê para ler. Escolha o .bin do jogo.');
  }
  /* `tamanho` bytes do conteúdo a partir do setor `lba`. */
  async ler(lba, tamanho) {
    const setores = Math.ceil(tamanho / SETOR), saida = new Uint8Array(setores * SETOR);
    for (let feito = 0; feito < setores;) {
      const vez = Math.min(1024, setores - feito);
      const inicio = (lba + feito) * this.setor;
      const cru = new Uint8Array(await this.arquivo.slice(inicio, inicio + vez * this.setor).arrayBuffer());
      if (cru.length < vez * this.setor) throw new Error('O arquivo do disco está cortado.');
      for (let i = 0; i < vez; i++) saida.set(cru.subarray(i * this.setor + this.pular, i * this.setor + this.pular + SETOR), (feito + i) * SETOR);
      feito += vez;
    }
    return saida.subarray(0, tamanho);
  }
  async achar(...caminho) {
    const num32 = (b, em) => new DataView(b.buffer, b.byteOffset).getUint32(em, true);
    let [lba, tamanho] = [num32(this.raiz, 2), num32(this.raiz, 10)];
    for (const parte of caminho) {
      const pasta = await this.ler(lba, tamanho);
      let achou = false;
      for (let em = 0; em < pasta.length && !achou;) {
        const registro = pasta[em];
        if (!registro) { em = (Math.floor(em / SETOR) + 1) * SETOR; continue; }
        const nome = emTexto(pasta.subarray(em + 33, em + 33 + pasta[em + 32])).split(';')[0].toUpperCase();
        if (nome === parte) lba = num32(pasta, em + 2), tamanho = num32(pasta, em + 10), achou = true;
        em += registro;
      }
      if (!achou) return null;
    }
    return {lba, tamanho};
  }
}

function pintar(quadro, x, y, largura, altura, pontos, cores) {
  const imagem = quadro.createImageData(largura, altura), vista = new DataView(cores.buffer, cores.byteOffset, cores.byteLength);
  for (let i = 0; i < largura * altura; i++) {
    const indice = pontos[i] * 2, cor = indice + 1 < cores.byteLength ? vista.getUint16(indice, true) : 0;
    const [r, g, b] = [cor & 31, cor >> 5 & 31, cor >> 10 & 31];
    imagem.data.set([r << 3 | r >> 2, g << 3 | g >> 2, b << 3 | b >> 2, 255], i * 4);
  }
  quadro.putImageData(imagem, x, y);
}
const tela = (largura, altura) => Object.assign(document.createElement('canvas'), {width: largura, height: altura});
const emImagem = (quadro, tipo = 'image/png', qualidade) => new Promise(pronto => quadro.toBlob(pronto, tipo, qualidade));

const Figuras = {
  folha: '', retratos: '', grandes: null, rituais: null, urls: new Map(),
  get tem() { return !!this.folha; },

  async carregar() {
    const [folha, retratos] = await Promise.all([Cofre.pegar('disco.miniaturas'), Cofre.pegar('disco.retratos')]);
    if (!folha || !retratos) return false;
    this.folha = URL.createObjectURL(folha), this.retratos = URL.createObjectURL(retratos);
    this.grandes = await Cofre.pegar('disco.figuras'), this.rituais = await Cofre.pegar('disco.rituais');
    this.aplicar();
    return true;
  },
  aplicar() {
    const raiz = document.documentElement;
    raiz.classList.toggle('com-figuras', this.tem);
    raiz.style.setProperty('--miniaturas', this.tem ? `url("${this.folha}")` : 'none');
    raiz.style.setProperty('--retratos', this.tem ? `url("${this.retratos}")` : 'none');
  },
  /* `passo(0..1)` a cada parte lida. */
  async lerDisco(arquivo, passo) {
    const disco = new Disco(arquivo);
    await disco.abrir();
    const wa = await disco.achar('DATA', 'WA_MRG.MRG');
    if (!await disco.achar('SLUS_014.11') || !wa) throw new Error('Este não é o disco americano do Forbidden Memories (SLUS-01411), que é o que o jogo usa.');
    if (wa.tamanho < 0xF55000 + 40 * REGISTRO) throw new Error('O arquivo do disco está incompleto.');
    const folha = tela(COLUNAS * 40, Math.ceil(722 / COLUNAS) * 32), quadro = folha.getContext('2d');
    const minis = await disco.ler(wa.lba, 722 * SETOR);
    for (let n = 0; n < 722; n++) {
      const em = n * SETOR;
      pintar(quadro, n % COLUNAS * 40, Math.floor(n / COLUNAS) * 32, 40, 32, minis.subarray(em, em + MINI), minis.slice(em + 0x500, em + 0x500 + 128));
    }
    passo(.15);
    const grandes = new Uint8Array(722 * FIGURA_COM_CORES);
    for (let n = 0; n < 722; n += 38) {
      const vez = Math.min(38, 722 - n), bloco = await disco.ler(wa.lba + 722 + n * 7, vez * 7 * SETOR);
      for (let i = 0; i < vez; i++) {
        const em = i * 7 * SETOR, para = (n + i) * FIGURA_COM_CORES;
        grandes.set(bloco.subarray(em, em + FIGURA), para);
        grandes.set(bloco.subarray(em + 0x2640, em + 0x2640 + 512), para + FIGURA);
      }
      passo(.15 + .8 * (n + vez) / 722);
    }
    const base = 0xF55000 / SETOR, bloco = await disco.ler(wa.lba + Math.floor(base), 40 * REGISTRO + SETOR), sobra = 0xF55000 % SETOR;
    const caras = tela(40 * 48, 48), quadroDeCaras = caras.getContext('2d');
    for (let d = 0; d < 40; d++) {
      const em = sobra + d * REGISTRO;
      pintar(quadroDeCaras, d * 48, 0, 48, 48, bloco.subarray(em, em + RETRATO), bloco.slice(em + RETRATO, em + RETRATO + 128));
    }
    const tabela = 0xB63000 + 0x34800, receitas = await disco.ler(wa.lba + Math.floor(tabela / SETOR), SETOR), vista = new DataView(receitas.buffer, receitas.byteOffset);
    this.rituais = {};
    for (let em = tabela % SETOR; em + 10 <= SETOR; em += 10) {
      const [ritual, a, b, c, resultado] = [0, 2, 4, 6, 8].map(mais => vista.getUint16(em + mais, true));
      if (!ritual) break;
      if (CARTAS[ritual]?.tipo === RITUAL && CARTAS[resultado]) this.rituais[ritual] = {tributos: [a, b, c].filter(t => CARTAS[t]), resultado};
    }
    const [a, b] = await Promise.all([emImagem(folha), emImagem(caras)]);
    this.grandes = new Blob([grandes]);
    this.urls.clear();
    await Promise.all([Cofre.por('disco.miniaturas', a), Cofre.por('disco.retratos', b), Cofre.por('disco.figuras', this.grandes), Cofre.por('disco.rituais', this.rituais)]);
    this.folha = URL.createObjectURL(a), this.retratos = URL.createObjectURL(b);
    this.aplicar();
    passo(1);
  },
  async esquecer() {
    await Promise.all(['disco.miniaturas', 'disco.retratos', 'disco.figuras', 'disco.rituais'].map(chave => Cofre.tirar(chave)));
    this.folha = this.retratos = '', this.grandes = this.rituais = null;
    this.urls.clear();
    this.aplicar();
  },
  /* A figura grande de uma carta, pintada quando alguém a pede. */
  async grande(id) {
    if (!this.grandes) return '';
    if (!this.urls.has(id)) {
      const em = (id - 1) * FIGURA_COM_CORES;
      const dados = new Uint8Array(await this.grandes.slice(em, em + FIGURA_COM_CORES).arrayBuffer()), quadro = tela(102, 96);
      pintar(quadro.getContext('2d'), 0, 0, 102, 96, dados.subarray(0, FIGURA), dados.slice(FIGURA));
      this.urls.set(id, quadro.toDataURL());
    }
    return this.urls.get(id);
  },
};
