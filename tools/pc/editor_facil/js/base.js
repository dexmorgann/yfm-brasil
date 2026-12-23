'use strict';
/* O básico que todas as telas usam: criar elementos, ícones, números e busca. */

const $ = (seletor, onde = document) => onde.querySelector(seletor);

/* h('button.forte#salvar', {onclick: f}, 'Salvar', outroElemento). Texto entra
 * sempre como texto, nunca como HTML. */
function h(qual, ...resto) {
  const [, tag, classes, id] = /^([\w-]*)((?:\.[\w-]+)*)(?:#([\w-]+))?$/.exec(qual);
  const el = document.createElement(tag || 'div');
  if (classes) el.className = classes.slice(1).replace(/\./g, ' ');
  if (id) el.id = id;
  for (const parte of resto.flat(Infinity)) {
    if (parte == null || parte === false || parte === true) continue;
    if (parte instanceof Node) el.append(parte);
    else if (typeof parte === 'object') propriedades(el, parte);
    else el.append(String(parte));
  }
  return el;
}

function propriedades(el, lista) {
  for (const [nome, valor] of Object.entries(lista)) {
    if (valor == null || valor === false) continue;
    if (nome.startsWith('on')) el.addEventListener(nome.slice(2), valor);
    else if (nome === 'classe') el.classList.add(...String(valor).split(' ').filter(Boolean));
    else if (nome === 'estilo') for (const [k, v] of Object.entries(valor)) el.style.setProperty(k, v);
    else if (nome === 'dados') Object.assign(el.dataset, valor);
    else if (['value', 'checked', 'disabled', 'selected', 'indeterminate', 'htmlFor'].includes(nome)) el[nome] = valor;
    else el.setAttribute(nome, valor === true ? '' : valor);
  }
}

const SVG = 'http://www.w3.org/2000/svg';
function ico(nome, classe = '') {
  const svg = document.createElementNS(SVG, 'svg');
  svg.setAttribute('class', `ico ${classe}`);
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('aria-hidden', 'true');
  const use = document.createElementNS(SVG, 'use');
  use.setAttribute('href', `#i-${nome}`);
  svg.append(use);
  return svg;
}

const num = (n, casas = 0) => Number(n).toLocaleString('pt-BR', {maximumFractionDigits: casas});
const plural = (n, um, varios) => `${num(n)} ${n === 1 ? um : varios}`;
const limitar = (n, menor, maior) => Math.min(maior, Math.max(menor, n));
const juntar = itens => itens.length < 2 ? itens.join('') : `${itens.slice(0, -1).join(', ')} e ${itens[itens.length - 1]}`;

/* "Blue-eyes B. Dragon" e "blue eyes b dragon" são a mesma busca. */
const simples = texto => String(texto).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
  .replace(/[^a-z0-9#]+/g, ' ').trim();
/* Como o jogo compara nomes: só letras e números. */
const letras = texto => String(texto).toLowerCase().replace(/[^a-z0-9]/g, '');

function apelido(texto, padrao = 'meu-mod') {
  const limpo = simples(texto).replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40).replace(/-+$/, '');
  return limpo || padrao;
}

const esperar = ms => new Promise(pronto => setTimeout(pronto, ms));
