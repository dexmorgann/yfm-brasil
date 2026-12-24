# FM Editor (a página)

Um editor de mods do jogo em português, feito para quem nunca fez um mod: uma
página só, que abre no navegador do computador ou do celular, sem instalar nada
e sem internet. A pessoa toca no que quer mudar, vê o que muda em palavras
("1 em 24 vitórias", "força 1450") e baixa um `.zip` que o jogo importa.

```sh
python3 tools/pc/editor_facil/montar.py     # escreve tmp/pc/FM-Editor.html
```

Os pacotes do jogo levam essa página pronta (`FM-Editor.html`, ao lado do
programa). O [FM Editor avançado](../fm_editor/README.md), em inglês, continua
sendo a ferramenta para o que esta página não faz: cartas novas, molduras,
mapa, pacotes de cartas, tela de título e patches.

A mesma página também funciona publicada no claude.ai e aberta por um link. Lá
nenhuma página baixa arquivos por conta própria: `baixar`, em `js/pecas.js`, pede
a permissão `downloads`, que se declara ao publicar, e a pessoa confirma.

## O que dá para mudar

| Parte | O quê |
|---|---|
| Início | busca por tudo e seis ideias prontas, cada uma com um toque |
| Adversários | deck (por chance, ou fixo com 40 cartas), prêmios das três notas, nome e foto dos 71 da edição, na ordem da história; adversários novos, no torneio ou só no Duelo Livre |
| Cartas | nome, texto, ataque, defesa, tipo, atributo, nível, estrelas, senha, preço e figura das 782: as 722 do disco e as [60 novas](../../../notes/mais-cartas.md). Não cria carta |
| Fusões | descobrir o que duas cartas fazem, criar uma fusão, trocar o resultado ou desligar |
| Mais | equipamentos, rituais, deck inicial, vida, cópias por deck, starchips, bônus de campo |
| Levar | o que mudou, em frases, o que falta acertar, e o `.zip` |

Tudo se desfaz e refaz, fica salvo no aparelho a cada mudança, e um mod já
feito (por esta página ou não) abre pelo `.zip` ou pelo `mod.json`, em Mais.

## O que ela garante

- **O mod é só a diferença.** O `mod.json` leva o que a pessoa mudou e mais
  nada, no formato de [modding](../../../notes/modding.md) e das
  [tabelas](../../../notes/gameplay-tables.md).
- **O que o mod aberto tinha e a página não conhece volta igual** ao salvar.
- **As contas são as do gerador do torneio** (`../torneio/gerar.py`): a força
  de um deck é a média da carta mais forte de cinco, e um prêmio segue a
  raridade. A página não tem uma tabela própria de raridade.
- **Quem joga com uma carta dá essa carta**, sem a pessoa pensar nisso. Dá para
  desligar no deck de qualquer adversário ("O que entra no deck também vira
  prêmio").
- **Nada sai do aparelho.** As figuras das cartas e os rostos vêm do disco da
  própria pessoa, lido pela página ali mesmo (`js/disco.js`); a página não traz
  nenhum. Sem o disco, ela funciona com desenhos simples.
- **O que se vê é o que o jogo mostra.** As cartas novas e os personagens
  acrescentados usam figuras do próprio disco, algumas com outras cores: a página
  as pinta com a mesma conta do jogo (`disc_picture.c`), cor por cor.

## As cartas e os personagens dos nossos mods

As 60 cartas novas e os 32 personagens acrescentados não estão no disco: são dos
mods `cartas-novas` e `grande-torneio`. Num mod feito aqui eles aparecem pela
identidade (`cartas-novas:jinzo:1`, `grande-torneio:yugi`), e o mod ganha um
`"after"` com os quatro da edição, para ser lido depois deles. Se um deles estiver
desligado, o jogo deixa de fora o que dependia dele, e avisa em Jogo > Mods.

Nos personagens acrescentados dá para mudar tudo, também o nome e a foto, e a foto
nova aparece no Duelo Livre e nas cenas deles. Nos do disco a foto vale para o
Duelo Livre: o rosto deles nas conversas da história vem do disco.

## Os arquivos

`montar.py` junta `pagina.html`, `estilo.css`, `icones.svg` e `js/`, nesta
ordem, com as tabelas do projeto (o catálogo de cartas, as fusões e os
equipamentos, `languages/pt.txt`, e as cartas novas, os decks e os prêmios de
[`../torneio`](../torneio)). Não há biblioteca nem passo de compilação.

| `js/` | |
|---|---|
| `base` | criar elementos, números, busca sem acento |
| `dados` | as tabelas, prontas para usar |
| `contas` | força, chances, prêmio por raridade, fusões, ideias |
| `projeto` | o mod em andamento (`P`), desfazer e refazer, guardar no aparelho |
| `pacote` | escrever e ler o `mod.json` e o `.zip` |
| `revisao` | o que mudou e o que falta acertar |
| `disco` | as figuras, de um `.bin` da pessoa |
| `pecas` | botões, janelas, listas, recorte de foto |
| `tela_*` | uma por parte do menu |
| `partida` | endereços, teclado, a primeira tela |

Toda mudança passa por `mudar(titulo, fazer)`, em `projeto.js`: é o que dá o
Desfazer, o salvamento e o redesenho. Para uma tabela nova do jogo, o caminho é
`vazio()` em `projeto.js`, escrever e ler em `pacote.js`, a frase em
`revisao.js`, a tela, e um caso em `testes/logica.js`.

O mod leva também `fm-editor.json`, o projeto como a página o guarda, para
reabrir exatamente de onde parou. O jogo não o lê, e a página só confia nele se
o `mod.json` ao lado ainda for o que ela escreveu.

## Testes

```sh
python3 tools/pc/editor_facil/testes/testar.py                                  # ctest: pc_editor_facil
python3 tools/pc/editor_facil/testes/testar.py --jogo tmp/pc/game32/memories-pc # e o programa lendo o mod
```

Precisa do Node; as telas, também do Playwright (sem ele, essa parte é
pulada). Nada precisa do disco do jogo: `jogo_falso.py` faz um disco de mentira.

- `logica.js`: as contas batem com as do gerador, um mod com um pouco de tudo é
  escrito e lido de volta igual, e os mods do projeto abrem sem perder nada.
- o mod passa na conferência do FM Editor avançado (`fm_editor check`).
- `telas.js`: três pessoas usando a página, do começo ao download; a página aberta
  por um link do claude.ai; as cores das figuras e dos rostos, lidas de um disco de
  mentira; e 33 telas e 8 janelas em celular e computador, claro e escuro: erro no programa,
  rolagem para o lado, letra miúda, pouco contraste, alvo pequeno para o dedo,
  texto cortado.
- com `--jogo`, o programa de verdade abre com os quatro mods da edição e este,
  aplica as mudanças e não reclama de nada.
