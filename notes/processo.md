# Como esta edição foi feita

Este é o relato do trabalho, do primeiro pedido à versão 1.1.0 e ao começo da versão
para iPhone, feito em 22 e 23 de dezembro de 2026. Os pedidos e as decisões são da
pessoa dona deste repositório, que joga e não programa. O código, os textos e os testes
foram escritos por uma inteligência artificial (o Claude Code), em conversa com ela. O
histórico do Git guarda cada passo; aqui está o porquê de cada um.

| | 1.0.0 | 1.1.0 |
| --- | --- | --- |
| Duelos no torneio | 18, com 9 rivais novos | 18 |
| História | a do disco | a do disco, com cenas novas e 15 encontros |
| Personagens novos | 9 | 27 |
| Cartas | as 722 do disco | 750 |
| Deck inicial | o do disco | um de 12 temas, sorteado |
| Idioma | português do Brasil, nos textos e nos menus | o mesmo, também nas cenas novas |

## O ponto de partida

O [projeto original](https://github.com/krystalgamer/Yu-Gi-Oh-Forbidden-Memories-Recompiled)
já fazia o mais difícil: o jogo de PlayStation refeito a partir do código decompilado,
rodando sem emulador no Windows, no Linux, no Mac e no Android, com mods e um editor.
Antes de mudar qualquer coisa, os testes dele foram rodados como estavam: 272 dos 274
passaram, e os 2 que falham aqui falham por causa da máquina usada, não do jogo.

Os números de outras versões do jogo foram estudados antes de fixar os desta:
[de onde vieram as ideias](torneio.md#de-onde-vieram-as-ideias).

## A versão 1.0.0

| O pedido | Como ficou |
| --- | --- |
| Português disponível | Todos os textos do jogo e mais de 1.500 frases dos menus ([o guia da tradução](../tools/pc/pt/README.md)). O compilador de textos do próprio jogo confere se tudo cabe. |
| O dobro de adversários no torneio, cada vez mais fortes | 18 duelos, com a força subindo em degraus pequenos ([a tabela](torneio.md#os-18-adversários)). |
| Adversários que jogam a carta mais forte das cinco e, às vezes, fundem | Um planejador novo ([a regra](dificuldade.md#a-regra-de-todos)). No disco, muitos jogam uma carta qualquer. |
| Vários níveis de dificuldade, com criatividade | 13, do Passeio no Cairo ao Pesadelo de Nitemare ([a lista](dificuldade.md#os-níveis)). |
| 1, 3 ou 5 cartas por vitória | Uma opção do launcher. |
| Quem tem a carta no deck dá a carta, conforme a raridade | Os decks e os prêmios dos adversários, refeitos por um [gerador](../tools/pc/torneio/) que confere as próprias regras. |
| O Meadow Mage dá carta boa demais | Agora ele vale o mesmo que os outros quatro magos ([os números](torneio.md#o-meadow-mage)). |
| Acelerar o jogo sem acelerar a música | De 0,5x a 4x, ou máxima, com a trilha no tempo dela. |
| Sem o editor de cartas do jogo, e com um FM Editor fácil | O editor de dentro do jogo saiu. O [FM Editor](../tools/pc/editor_facil/README.md) novo é uma página em português, para o celular e o computador. |
| Jogar no Android | Um aplicativo com nome, ícone e assinatura próprios. |

### Como testar um jogo sem ter o jogo

Nada do disco está neste repositório, e ele também não estava na máquina em que o
trabalho foi feito. A saída foi montar um **disco de mentira**
([`disco_de_mentira.py`](../tools/pc/torneio/testes/disco_de_mentira.py)): os dados
que o projeto publica, nos lugares em que o jogo os procura, sem figuras, sem sons e
sem as cenas de verdade. Com ele, o programa de verdade abre, duela e salva.

Foi assim que cada pedido pôde ser visto funcionando:

- os 18 adversários jogaram duelos inteiros; das 180 jogadas da última rodada de
  medições, todas seguiram a regra;
- 1, 3 e 5 cartas por vitória entraram no baú, sempre da lista de quem as deu;
- quem salva no meio do torneio, fecha e abre de novo encontra o adversário certo;
- os programas de Windows jogaram o torneio inteiro pelo Wine, e o aplicativo de
  Android jogou num celular virtual.

## O que a primeira partida mostrou

Com o disco de verdade, a primeira observação foi: **o jogo ia direto para o
torneio**. Nada do que tinha mudado causava isso. O original tem um atalho escondido:
certas respostas a Simon, no começo, fazem o príncipe dormir e perder o Egito inteiro
([a explicação](historia.md#por-que-o-jogo-ia-direto-para-o-torneio)). Hoje nenhuma
resposta pula nada.

Vieram junto outros pedidos, que são a 1.1.0: manter a história e enriquecê-la, trocar
os rivais genéricos por personagens com nome, rosto e deck do desenho, variar o deck
inicial e acrescentar algumas cartas.

## A versão 1.1.0

1. **O motor das cenas.** Um mod passou a poder contar cenas próprias antes, no lugar
   ou depois das do jogo, com escolhas, retratos e duelos (`src/pc/free_duel/story.c`).
   A primeira foi a que fecha o atalho.
2. **Os rostos.** Nenhuma arte do desenho foi copiada. Cada personagem usa um retrato
   ou uma carta do disco de quem joga, às vezes com outras cores, e dá para pôr a sua
   própria imagem ([os rostos](torneio.md#trocar-um-rosto)).
3. **As cartas e os decks iniciais.** [28 cartas](mais-cartas.md) da geração seguinte
   e [12 temas](decks-iniciais.md). A força de cada tema foi medida contra a dos decks
   originais, para o começo não ficar mais fácil.
4. **O roteiro.** 65 cenas em português e em inglês
   ([`roteiro.txt`](../tools/pc/torneio/roteiro.txt)), escritas depois de reler o
   texto original, para não contradizer nada.
5. **O editor**, que passou a conhecer as cartas e os personagens novos.

### Duas revisões independentes

Antes de empacotar, o código foi lido duas vezes por revisores que não tinham escrito
nada dele. As duas acharam defeitos que os testes ainda não mostravam, e cada correção
ganhou um teste. A segunda valeu o trabalho: na noite do golpe, o guarda do palácio
apareceria com o rosto do ladrão.

## Defeitos achados no caminho

| O defeito | Como apareceu |
| --- | --- |
| Com o campo cheio, o adversário escolhia ao acaso | num teste com 60 mil mesas sorteadas |
| As boas-vindas do Android saíam em inglês | no celular virtual |
| No celular estreito, um texto do editor ficava com uma letra por linha | olhando as fotos das telas; o teste aprendeu a ver |
| Nenhuma carta nova era achada pelo nome, então ninguém poderia ganhá-la | contando as cartas de 16 jogos novos |
| As cenas não abriam em pastas com acento, no Windows | na bateria de testes |
| Sem o mod das cartas novas, os temas de deck inicial sumiam | conferindo uma frase do guia |
| Um save da 1.0.0 repetia um rival já vencido | abrindo saves antigos na versão nova |
| Em francês, alemão, italiano e espanhol, uma conversa com Jono travava o jogo | na primeira revisão |
| Uma cena passava com a tela apagada | na primeira revisão |
| O aplicativo fechava no celular virtual ao desenhar o nome de uma carta nova | no teste de atualização |
| O guarda do palácio com o rosto do ladrão | na segunda revisão |

## O que foi conferido na 1.1.0

Com os programas de dentro dos pacotes, e não só com os da pasta de trabalho:

- a história inteira, do título aos créditos, pelos dois caminhos e nos dois idiomas, e
  as outras provas de [`jogar.py`](../tools/pc/torneio/testes/jogar.py), nos quatro
  pacotes de computador (os de Windows, pelo Wine);
- no celular virtual, a atualização por cima da 1.0.0, com o save continuando, e os
  retratos das falas;
- os 27 retratos novos nas falas do jogo, comparados ponto a ponto com o esperado;
- a página do FM Editor, com um mod feito nela lido pelo programa de verdade.

## O que falta

O disco de mentira não tem figuras, músicas nem as cenas do disco. Por isso ainda
faltam olhos de gente, com o disco de verdade, num Windows e num celular de verdade,
para as imagens, a música e o tamanho das falas novas na tela.

## A versão para iPhone

O pedido: levar o jogo ao iPhone, como o [Gen1Recomp](https://gen1re.com/) fez com os
Pokémon. Dá, do mesmo jeito que eles: um arquivo `.ipa`, instalado por fora da App
Store com a conta Apple de quem joga.

**O que ajudou.** O jogo do Android e o do Mac com chip da Apple já são traduzidos para o
processador do iPhone, e já não geram código enquanto rodam, o que o iOS proíbe. Faltava o
que é do sistema: escolher o disco pelo app Arquivos, compartilhar replays e saves,
sair para a tela de início e voltar, os lados da tela que o recorte come, e um jeito de
recomeçar o jogo, que o iOS também não deixa. Os mods com código foram ligados dentro do
programa.

**Como se testa sem ter um iPhone nem um Mac.** Só um Mac compila para iPhone. O GitHub
empresta um a repositórios públicos, e este o usa ([`ios.yml`](../.github/workflows/ios.yml)):
compila, abre o jogo num simulador de iPhone 16 Pro e joga por toque, com o disco de
mentira. Antes de usar o Mac, o próprio roteiro do teste foi depurado num simulador de
mentira: o jogo do Linux numa janela do tamanho da tela do iPhone, com o mouse no lugar do
dedo.

**Um defeito achado assim, que o Android também tinha.** Numa tela baixa, SELECT e START
caíam na área das setas e dos botões de ação, e o jogo lia o toque como um deles. O teste dos
botões agora passa por doze tamanhos de tela.

O que já foi visto e o que falta está em [No iPhone](iphone.md#testes).

## Os passos no Git

| Commit | O que entrou |
| --- | --- |
| `0b1d8a09` | A versão 1.0.0 inteira |
| `b81fc0b5` | O motor das cenas e as figuras emprestadas do disco |
| `e61ce956` | A história, os 27 personagens, as 28 cartas e os decks iniciais |
| `79dcd9d0` | Um mod pode mudar as cartas e os personagens de outro |
| `0734afcb` | O FM Editor com as cartas e os personagens novos |
| `438377e3` | Os guias, e cada mod se desliga sozinho |
| `61e5549f` | O interruptor das cenas novas |
| `2c3f0b7a` | As correções da primeira revisão |
| `84344a4d` | As correções da segunda revisão. **Os pacotes da 1.1.0 são deste** |
| `6d4c0a3f` | Uma prova com as cenas de um mod de fora |

O que vem antes deles é o histórico do projeto original, com os autores de cada parte.

## Refazer

```sh
python3 tools/pc/build_game32.py                 # o jogo, para Linux
python3 tools/pc/torneio/gerar.py --conferir     # as regras do torneio e dos prêmios
python3 tools/pc/torneio/testes/jogar.py         # as provas, sem disco e sem janela
python3 tools/pc/package.py windows-x64 --player # um pacote para jogar
```

## As regras que o trabalho seguiu

- **Nada do disco.** Quem joga traz a sua cópia. A exceção, que já era do projeto
  original, são os textos das versões europeias em `languages/`.
- **Nada de arte alheia.** Nem do desenho, nem das cartas de verdade.
- **As falas novas são novas**, escritas para esta edição.
- **O que não foi testado é dito**, aqui e nos guias.

Yu-Gi-Oh! e Forbidden Memories são da Konami. Esta edição é de fã, sem ligação com ela,
e se apoia no trabalho dos autores do projeto original e da
[decompilação](https://github.com/krystalgamer/memories-decomp).
