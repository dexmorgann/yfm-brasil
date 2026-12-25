# Como esta edição foi feita

Este é o relato do trabalho, do primeiro pedido à versão 1.2.0 e ao começo da versão
para iPhone, feito de 22 a 24 de dezembro de 2026. Os pedidos e as decisões são da
pessoa dona deste repositório, que joga e não programa. O código, os textos e os testes
foram escritos por uma inteligência artificial (o Claude Code), em conversa com ela. O
histórico do Git guarda cada passo; aqui está o porquê de cada um.

| | 1.0.0 | 1.1.0 | 1.2.0 |
| --- | --- | --- | --- |
| Duelos no torneio | 18, com 9 rivais novos | 18 | 18 |
| História | a do disco | com cenas novas e 15 encontros | com 20 encontros, e um fim que deixa voltar |
| Personagens novos | 9 | 27 | 32 |
| Cartas | as 722 do disco | 750 | 782, com rituais, equipamentos, magias e armadilhas |
| Deck inicial | o do disco | um de 12 temas, com 1 carta nova | os mesmos temas, com 6 |
| Níveis de dificuldade | 13 | 13 | 14: um tem as mesmas chances de quem joga |
| Prêmios | por raridade | por raridade | também pela força de quem os dá |
| Idioma | português do Brasil, nos textos e nos menus | também nas cenas novas | também nas cartas novas |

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
| Marik tinha um ritual que o terreno dele proibia | no simulador, contando os rituais de cada um |
| O adversário guardava a magia que venceria o duelo | na primeira revisão da 1.2.0 |
| As partes do Exodia enchiam o deck de Teana, Mana e Isis, e faltavam no do avô do Yugi | corrigindo os decks, depois da segunda |
| Decks iniciais com um equipamento que não servia em nenhum monstro deles | na mesma revisão, e depois em 3 mil decks sorteados de cada tema |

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

## A versão 1.2.0

Quem pediu esta edição joga Forbidden Memories há anos. Depois de umas partidas na
1.1.0, contou o que mais irrita no jogo, e a versão nova saiu dessa lista:

| O que incomodava | Como ficou |
| --- | --- |
| Os adversários fundem em toda primeira rodada, e depois de perder a fusão não fundem mais | [Minha Dificuldade](dificuldade.md#minha-dificuldade): cinco cartas sorteadas, como as suas, e fusão em qualquer turno em que a mão deixe |
| Sem monstro em campo, não usam magia nem armadilha | Na Minha Dificuldade, todos usam quando faz sentido: o Raigeki sai antes do monstro que não venceria o seu. No nível padrão, da Mai Valentine em diante |
| Deixam um monstro de 3000 em ataque diante de um de 4500 | Vai para a defesa, em todos os níveis menos no Original |
| Nunca tentam enganar | Às vezes escondem um monstro mais forte, ou deixam uma isca na frente de uma armadilha |
| O Kaiba do torneio dava o Dragão Branco em umas cem vitórias | [Quanto mais fraco o adversário](torneio.md#os-prêmios), mais raras são as melhores cartas dele: agora é uma em 2048 |
| Magias e armadilhas só caíam por técnica, que ninguém aguenta fazer | Caem também por força |
| No labirinto e no fim não se salva nem se volta | [Depois de cada vitória dá para voltar à cidade](historia.md#por-que-não-dava-mais-para-voltar) |
| O jogo se resume a três Meteor B. Dragon do Meadow Mage | [A resposta aos três dragões](torneio.md#a-resposta-aos-três-dragões) |
| O deck inicial era quase o mesmo do original | Seis cartas novas em cada um, cinco delas fracas de propósito |
| Os rituais não serviam para nada | [Os monstros podem sair da mão](rituais.md), há três rituais novos, e os adversários também os fazem |
| Pouca gente para enfrentar na volta ao Egito | Cinco personagens, um na porta de cada santuário |

O pedido também dizia o que **não** fazer: não encher o jogo de cartas novas e não o deixar
mais fácil. São 32 cartas a mais, e cada uma tem um motivo.

### Estudar antes de mexer

O que os outros fizeram contra os três dragões foi lido nas tabelas de cinco mods. Todos
tiram o Meteor B. Dragon do Meadow Mage. Alguns também enfraquecem os equipamentos dele ou
põem mais cartas que destroem nos últimos baralhos, e um pôs a resposta dentro de monstros:
o Buster Blader e o Dark Paladin, que esta edição também usa. Em nenhum se achou um guia de
rituais. O [desta](rituais.md) foi escrito a partir de contas: quantas mãos têm as peças de
cada um, e se quem vem é mais forte que uma fusão de três cartas comuns.

### Um simulador de duelos

Ajustar 70 adversários no olho não dava certo. A inteligência deles foi posta para jogar
sozinha, dos dois lados, sem o jogo em volta: [100 mil duelos em quatro
segundos](dificuldade.md#medir). Foi com ele que se viu que:

- o deck dos três dragões ganhava de todos os outros por muito, e que uma carta de
  resposta sozinha quase não mudava nada: foi preciso pôr mais de uma em cada um dos
  últimos;
- um deck de magos e demônios, sem dragão nenhum, passou a ganhar um pouco mais que ele;
- Marik tinha um ritual e quase nunca o fazia, porque o limite de força dos adversários
  contava também o bônus do terreno.

O simulador ficou no projeto, para afinar a dificuldade depois de jogar.

### Duas revisões, outra vez

Como na 1.1.0, quem não tinha escrito nada leu tudo antes dos pacotes: um revisor ficou com
a inteligência dos adversários e as cartas, o outro com a história, os textos e os guias.
Saíram seis achados de um e uns trinta do outro, nenhum que travasse o jogo. Os que mais
mudaram:

- O adversário às vezes tinha na mão a magia que acabava o duelo e jogava outra coisa. Agora
  ele procura primeiro a jogada que vence; em 60 mil mesas sorteadas, não deixa passar
  nenhuma.
- Várias falas só faziam sentido numa ordem. Quem vence Aknadin antes de falar com Karim, ou
  chega a Kisara depois de escolher Seto, ouve outra coisa.
- Personagens que quase nunca tiravam as cartas que os fazem ser quem são: o avô do Yugi sem
  o Exodia, Espa Roba sem o Jinzo. Agora elas têm lugar certo no deck deles.

### O que foi conferido na 1.2.0

De novo com os programas de dentro dos pacotes:

- as 50 provas de [`jogar.py`](../tools/pc/torneio/testes/jogar.py) em cada um dos quatro
  pacotes de computador (os de Windows, pelo Wine). Entre elas, a história inteira por três
  caminhos, com 51, 71 e 86 duelos até os créditos; cada parada do labirinto e do Santuário
  das Trevas, com a volta à cidade; os cinco dos santuários; e as cartas, os equipamentos e
  os rituais novos, em duelos dentro do jogo;
- um jogo salvo na 1.1.0 aberto na versão nova, com cada vitória no personagem certo, as
  cartas do baú e o deck, nos mesmos quatro;
- no celular virtual, com o aplicativo do pacote: a atualização por cima da 1.1.0, com o
  save continuando; um duelo em que cada efeito novo acontece uma vez, igual ao do
  computador passo a passo, até nos pontos de vida; as duas armadilhas novas; e a volta à
  cidade antes do Neku, com o save, o Duelo Livre e a história que segue;
- nele também, com o mesmo código: sair para a tela de início e voltar, e os menus abertos e
  fechados com o dedo por onze minutos;
- o equilíbrio, no simulador, com os decks que foram nos pacotes;
- a página do FM Editor, com um mod feito nela lido pelo programa de verdade;
- os mods feitos para as versões antigas do projeto original, que continuam encaixando.

**O que só apareceu ao abrir como quem instala.** Com as provas todas certas, faltava abrir
o aplicativo do Android pela primeira vez, como quem acabou de instalar. Na janela que pede
o disco, quem entrava na escolha e voltava sem escolher às vezes achava a mesma janela sem
botão nenhum, e só saía dela fechando o aplicativo: 2 vezes em 14. O Android mede essa
janela duas vezes, a primeira numa largura em que os botões em português não cabem lado a
lado, e no vaivém os deixava para fora. Ela ganhou uma largura própria, e em 30 voltas os
botões estavam lá em todas. Por isso o pacote do Android vem de um commit depois dos outros.
O jogo dentro dele é o mesmo, byte por byte, que passou nas provas.

O resto do caminho foi feito em seguida, no mesmo aplicativo: escolher o disco, a cópia, o
launcher em português, a dificuldade, JOGAR e, no primeiro toque, os botões na tela. O disco
de mentira não tem o filme de abertura nem os desenhos do jogo, de onde saem os botões no
estilo padrão. Por isso a abertura foi pulada, e os botões, vistos no estilo Simples.

### O que as máquinas do GitHub acharam

Com o repositório público, os testes que não precisam do disco passaram a rodar também em
máquinas que faltavam aqui: um Windows de verdade, um Mac com chip da Apple e um Linux que
acusa cada pedaço de memória esquecido. Todas terminam certas. No caminho apareceram oito
deslizes, sete deles nos testes e um numa ferramenta; no jogo, nenhum:

- o compilador do Windows recusou dois testes, por detalhes que o do Linux aceita;
- os testes da história e dos rivais largavam os textos que compilavam. O jogo os guarda e
  solta direito;
- três provas que rodam um pedaço do jogo sozinho não conheciam o que esta edição pôs nele: a
  caixa de texto que se fecha ao abrir o mapa, os adversários de cada nível e a espera do
  launcher;
- o simulador de duelos não funcionava quando a pasta temporária tinha um `%` no nome.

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

**A mentira também engana.** Naquela janela os botões da tela apareciam desde o começo. Num
celular eles só aparecem no primeiro toque, e o roteiro ficaria esperando por eles para
sempre. Quem mostrou foi o celular virtual com Android, onde o mesmo roteiro também joga.

**Um defeito achado assim, que o Android também tinha.** Numa tela baixa, SELECT e START
caíam na área das setas e dos botões de ação, e o jogo lia o toque como um deles. O teste dos
botões agora passa por doze tamanhos de tela.

**O que os Macs mostraram.** O jogo compilou com as ferramentas da Apple e abriu no simulador
sem mudar uma linha dele. O que falhou, uma vez depois da outra, foi o roteiro do teste, e
cada falha contou algo do iPhone:

- num simulador recém-criado, a primeira janela leva até dez minutos para abrir, e com os
  Ajustes da própria Apple é igual. O roteiro desistia antes; agora abre os Ajustes primeiro;
- com o iPhone deitado, o teclado cobre metade da tela. O dedo do teste ia num botão e batia
  numa letra;
- quando uma tela do sistema entra na frente, o iPhone tira o dedo do jogo: o toque é
  cancelado, e não termina. O roteiro esperava o fim dele;
- no iOS 27.2, o comando que muda o idioma do simulador passava de dois minutos. O idioma
  agora é escrito antes de o simulador ligar;
- também no 27.2, o app Arquivos leva uns 20 segundos para aparecer no simulador. O roteiro
  olhava depois de dois, e via uma tela vazia;
- os Macs são disputados. Sem um em 15 minutos, o GitHub desiste do pedido, e é preciso pedir
  de novo. O roteiro foi repartido em quatro, para caber em Macs diferentes.

**O que só o olho achou.** Com o roteiro inteiro certo, faltava olhar as fotos. Numa delas o
aviso do fim do replay estava em inglês. Quem nunca mexeu em nenhuma opção não tem idioma
guardado: o jogo escolhe o português toda vez que abre, e não escolhia quando abria para
assistir a um replay ou para gravar um desde o início. É igual no computador, e foi lá que a
correção se mostrou errada na primeira vez: passou no teste pequeno e, no jogo de verdade, o
aviso continuou em inglês. O replay usa para si uma variável que era só dos testes. O teste
agora faz como o jogo, e os pacotes da 1.2.0, feitos antes, ainda têm o deslize.

**O que o simulador não mostraria foi conferido no código:** a pilha do iPhone tem 1 MB, e a
maior função do jogo usa 96 KB dela; as contas de desenho pedem precisão alta, que a placa de
vídeo de verdade não dá sem pedir; e a memória do PS1 é reservada só no tamanho que ele usa.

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
| `7980ca54` | Este relato, e o repositório preparado para ser público |
| `426a215a` | Um estado salvo abre cem vezes mais depressa no Android, no Mac e no iPhone |
| `d64ab94a` | A versão para iPhone |
| `e2208155` | Minha Dificuldade |
| `3d74254b` | Os prêmios conforme a força do adversário |
| `66753297` | O fim da história com volta |
| `727d2edc` | Cartas que destroem só o mais forte ou o viram para a defesa |
| `4b155ba9` | As 32 cartas novas, os rituais e o guia deles |
| `ae4b1be1` | Os adversários aprendem os rituais e as cartas novas |
| `7f9a6e9a` | A resposta aos três dragões |
| `80dd7156` | Os cinco dos santuários |
| `240e1956` | O simulador de duelos |
| `1252280c` | As correções da primeira revisão da 1.2.0 |
| `00621703` | As correções da segunda |
| `af5da0f8` | O roteiro do iPhone toca na tela antes de procurar os botões. **Os pacotes de computador da 1.2.0 são deste** |
| `68a69411` | O que foi conferido na 1.2.0, e o duelo com cada efeito novo |
| `b93757cd` | A janela que pede o disco no Android não perde mais os botões. **O pacote do Android é deste** |
| `494dc241` | O que a primeira abertura do aplicativo do Android mostrou |
| `a070052f`, `887aa649`, `d0104d90`, `64e6c117` | O que o Windows, o Mac e a verificação de memória do GitHub acharam |
| `f5885014`, `7c5d4500` | A compilação para iPhone escolhe o Mac e o que fazer nele. **O `.ipa` da 1.2.0 é do segundo** |
| `30f3169d`, `1ef37780`, `38481763`, `a8575473` | O roteiro do simulador repartido entre Macs, e paciente com um simulador novo |
| `ddac24c3`, `fe37714c`, `3ff7d3aa`, `0df3e533` | O roteiro aprende o teclado, o iOS 27 e o dedo que o sistema leva |
| `38128c1b`, `c3de0a0c`, `5a945faf` | O roteiro assiste ao replay que gravou, instala o jogo por cima dele mesmo e espera o app Arquivos |
| `794f9fba` | O português de quem nunca escolheu idioma, no fim de um replay e na gravação desde o início. **Depois de todos os pacotes da 1.2.0** |
| `8a2546ea`, `cb288a38`, `f0fa94f9` | O teste dos replays conta a dificuldade entre os ajustes; o do iPhone exige ver o jogo na tela depois de sair e voltar, e o fim de um replay em português |

O que vem antes deles é o histórico do projeto original, com os autores de cada parte.

Este repositório nasceu em 24 de dezembro de 2026, com a 1.2.0 pronta, e recebeu os dois
históricos de uma vez. Até ali, os passos só existiam na máquina em que foram feitos.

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
