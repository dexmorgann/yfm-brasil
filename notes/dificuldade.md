# Os níveis de dificuldade

**Dificuldade** está no launcher e em **Jogo > Dificuldade**. A troca vale a partir
do próximo duelo: um duelo começado termina no nível em que começou. Fica guardada
em `settings.txt` como `difficulty`; `MEMORIES_DIFFICULTY=N` vale por uma vez.

Nenhum nível dá cartas melhores aos adversários: os decks são sempre os mesmos. O
que muda é o que eles **sabem fazer**, com que frequência **fundem** e o que podem
**ver**. E dentro de cada nível o jogo continua ficando mais difícil aos poucos: o
primeiro adversário começa num ponto, e Nitemare chega ao outro.

## A regra de todos

O adversário **joga o monstro mais forte das cinco cartas que tem na mão**. Se puder
fundir, e a fusão tiver pelo menos 100 de ATK a mais por carta gasta, pode preferir
a fusão, conforme o nível. (No disco, muitos jogam uma carta qualquer, e quase
nenhum funde no começo.)

"Mais forte" é o ATK já com o bônus do terreno; uma muralha conta como a DEF menos
1500, para que um 0/3000 saia antes de um 1400/1200, mas não antes de um 1800/1000.

As exceções, todas de propósito:

- quando o mais forte não venceria nada na mesa e ainda morreria no turno seguinte
  para um monstro que ele **vê**, ele põe o monstro que aguenta (a partir de
  habilidade 40) ou, sem um, arma a armadilha que pare o seu atacante (a partir de
  50). Uma carta sua virada não conta: ele não sabe o que é, e joga o mais forte;
- uma magia ou equipamento sai no lugar do monstro só quando faz bem mais que ele
  naquele turno (e só é guardada para a hora certa a partir de 30);
- com a carta ritual e tudo o que ela pede, na mão ou em campo, ele faz o ritual (a
  partir de 30), se quem vem é 100 de ATK mais forte por carta gasta do que o que ele
  jogaria e não cairia à toa ([quem faz](rituais.md#os-adversários-também-fazem));
- com menos de 10 cartas no deck ele para de fundir, porque quem fica sem cartas
  perde;
- em dois níveis fáceis ele se distrai de vez em quando.

Um monstro que perderia para o que ele vê na sua mesa, e que não vence nada nela, vai
para a **defesa**, seja qual for o ATK. No disco não é assim: oito deles (Blue-eyes
White Dragon, Blue-eyes Ultimate Dragon, Gate Guardian, Perfectly Ultimate Great Moth,
Meteor B. Dragon, B. Skull Dragon, Black Luster Soldier e Metalzoa) ficam em ataque
até diante de um 4500. Só o nível Original (PS1) conserva esse costume.

## Os níveis

| Nº | Nível | Em inglês | Como é |
| --: | --- | --- | --- |
| 0 | **Torneio KaibaCorp** (padrão) | KaibaCorp Tournament | Feito para esta edição. Fusões raras no começo; melhora a cada rodada. |
| 13 | **Minha Dificuldade** | My Difficulty | As mesmas chances que você: cinco cartas, sem espiar, fusão em qualquer turno, magia na hora certa e, às vezes, um truque. [Como é](#minha-dificuldade). |
| 1 | **Passeio no Cairo** | Stroll in Cairo | Para aprender ou relaxar: adversário com 6000 pontos de vida, distraído, quase não funde. |
| 2 | **Aprendiz de Mago** | Magician's Apprentice | Um pouco mais fácil que o torneio. |
| 3 | **Sacerdote do Faraó** | Pharaoh's Priest | Planeja os ataques desde o início e funde muito. Sorte +25%. |
| 4 | **Reino das Sombras** | Shadow Realm | Escolhe entre 8 cartas e funde sem limite de ATK. Sorte +50%. |
| 5 | **Pesadelo de Nitemare** | Nitemare's Nightmare | Escolhe entre 20 cartas, vê as suas viradas e nunca perde uma fusão. Sorte +100%. |
| 6 | **Duelo do Anime** | Anime Duel | 4000 pontos de vida para cada um. |
| 7 | **Fusão em Cadeia** | Fusion Chain | Todo adversário funde sempre que pode, desde o primeiro. Sorte +25%. |
| 8 | **Olho do Milênio** | Millennium Eye | Vê as suas cartas viradas. Sorte +25%. |
| 9 | **Coração das Cartas** | Heart of the Cards | Escolhe entre as próximas 12 cartas do deck. Sorte +25%. |
| 10 | **Escada do Faraó** | Pharaoh's Ladder | Segue o seu placar contra cada adversário. |
| 11 | **Roleta do Milênio** | Millennium Roulette | Sorteia um nível (1 a 9 ou o padrão) a cada duelo. |
| 12 | **Original (PS1)** | Original (PS1) | As regras do disco, sem mudança. |

O nº é o que se escreve em `settings.txt`; a ordem na tela é a da tabela.

### Os números

"40 → 95" é do primeiro adversário ao último.

| Nível | Habilidade | Chance de fundir | Distração | Escolhe entre | Vê viradas | Limite da fusão | Vida (você/ele) |
| --- | --- | --- | --: | --: | --- | --- | --- |
| Torneio KaibaCorp | 10 → 90 | 6 → 88% | – | 5 | os do disco* | sim | 8000/8000 |
| Minha Dificuldade | 35 → 95 | 50 → 100% | – | 5 | não | não | 8000/8000 |
| Passeio no Cairo | 0 → 35 | 3 → 25% | 25% | 5 | não | sim | 8000/6000 |
| Aprendiz de Mago | 5 → 60 | 5 → 50% | 10% | 5 | não | sim | 8000/8000 |
| Sacerdote do Faraó | 40 → 95 | 25 → 95% | – | 5 | os do disco* | sim | 8000/8000 |
| Reino das Sombras | 60 → 100 | 45 → 100% | – | 8 | os do disco* | não | 8000/8000 |
| Pesadelo de Nitemare | 100 | 100% | – | 20 | todos | não | 8000/8000 |
| Duelo do Anime | 25 → 95 | 20 → 95% | – | 5 | os do disco* | sim | 4000/4000 |
| Fusão em Cadeia | 30 → 95 | 100% | – | 5 | os do disco* | não | 8000/8000 |
| Olho do Milênio | 50 → 95 | 15 → 90% | – | 5 | todos | sim | 8000/8000 |
| Coração das Cartas | 30 → 95 | 10 → 90% | – | 12 | os do disco* | sim | 8000/8000 |

\* No disco, Heishin, Pegasus e os quatro últimos veem as cartas viradas.

- **Habilidade**: a partir de 20 escolhe a melhor das duas estrelas guardiãs; de
  30, guarda magias para quando ajudam; de 40, planeja ataque e defesa (antes, quem
  decide a mesa é o roteiro do disco); de 50, arma armadilhas contra o seu mais
  forte.
- **Chance de fundir** é por turno em que há na mão uma fusão que vale a pena.
  No torneio, contra quem ainda joga com um deck inicial, isso dá uma fusão a cada
  dois duelos no nível padrão e uma por duelo em Minha Dificuldade.
- **Limite da fusão**: `1600 + 25 × posição do adversário` de ATK, para que uma mão
  de sorte na primeira rodada não traga um monstro da última. A posição vai de 0
  (Simon) a 100 (Nitemare); de 3500 em diante não há limite. Vale também para um
  ritual, e conta o ATK do monstro, sem o bônus do terreno.
- **Os personagens novos** entram na mesma escada: os rivais do torneio, logo abaixo do
  adversário que vem depois deles; os outros, na posição do adversário do disco que têm
  por base. Mana joga como Jono, Kisara como um Sumo Mago, Aknadin como Sebek.
- **Distração**: chance de, naquele turno, jogar outro monstro que não o mais
  forte.

### Minha Dificuldade

Feita a partir do que incomoda em quem joga há anos. No PS1 os adversários procuram a
fusão em até vinte cartas do deck, e por isso fundem em quase toda primeira rodada.
Quando perdem o monstro, preferem uma carta sozinha que iguale a sua, e depois das
primeiras rodadas a fusão é o fim da lista
([o roteiro do disco](ai-scripts.md#4-what-the-hand-script-does)). E quem joga quase nunca
os vê usar uma magia sem ter monstro em campo. Aqui:

- **As chances são as suas.** Deck embaralhado, cinco cartas na mão, nenhuma espiada,
  nem no deck, nem nas suas cartas viradas, nem para os chefes que no disco espiam.
- **Fundem em qualquer turno**, também depois de perder a primeira fusão, e sem limite
  de ATK. Se a mão não tem fusão, não há fusão. Com os decks desta edição isso dá uma
  fusão no primeiro turno em quase um de cada cinco duelos, na média: de 2% (High Mage
  Anubisius) a 43% (Jono). A sua primeira mão, com um deck inicial, tem uma que vale a
  pena em 61% das vezes; a deles, em 31%, porque trocam peças fracas por monstros que já
  vêm fortes.
- **Com menos de 10 cartas no deck**, em vez de parar, fundem duas cartas quando nada
  do que têm segura o seu monstro.
- **Magia na hora certa, com ou sem monstro em campo**: se o seu melhor monstro está
  400 de ATK ou mais acima de tudo o que ele tem ou pode baixar, uma carta que o
  destrua (Raigeki, Dark Hole, Crush Card, Hammer Shot, a que destrói o tipo dele) sai
  antes de qualquer monstro. Contra um monstro só, que ele consegue vencer, ela é
  guardada.
- **Às vezes tentam enganar você**, em até 4% dos turnos com o primeiro adversário e
  30% com o último, quando a mesa deixa:
  - *emboscada*: um monstro até 1000 de ATK mais forte que o seu desce virado, em
    ataque, e **não ataca**. Quem o ataca perde o monstro e fica aberto no turno
    seguinte;
  - *isca*: um monstro que perderia fica em ataque na frente de uma armadilha que
    para o seu;
  - *armadilha falsa*: uma magia que ainda não serve desce virada, como se fosse uma.

  Medido em duelos inteiros, dá uma emboscada a cada cinco duelos contra Nitemare,
  uma a cada dez contra o Kaiba do torneio e quase nenhuma no começo.

Contra os primeiros adversários é bem mais dura que o nível padrão (um deck inicial
vence Simon em 67% dos duelos, e não em quase todos). Do Kaiba em diante as duas se
igualam, menos contra os últimos: Heishin, Seto, DarkNite e Nitemare veem as suas cartas
viradas no nível padrão, e aqui não. Contra eles ela é um pouco mais fácil (um deck variado
vence DarkNite em 45% dos duelos, e não em 35%).
Todos os números estão na linha dela em `ai_levels.c` e no alto de `ai_planner.c`
(`WORTH_CLEARING`, `AMBUSH_MARGIN`).

### Escada do Faraó

Olha o seu placar no Duelo Livre contra **aquele** adversário. Começa no degrau 40;
cada vitória sobe 6 e cada derrota desce 10, de 0 a 100. O degrau é a habilidade e
a chance de fundir dele, em %.

- Abaixo do 20, ele começa com 7000 pontos de vida.
- A partir do 41, a sorte dos prêmios sobe com o degrau (até +60%).
- A partir do 80, funde sem limite e passa a escolher entre 6 e 10 cartas.

O degrau aparece no começo do duelo.

### Roleta do Milênio

Sorteia um dos dez níveis de regras fixas e avisa no começo do duelo qual saiu. O
sorteio sai da semente do duelo: carregar um save state de dentro do duelo não
troca o nível.

## Sorte

**Sorte +N%**: ao ganhar uma carta, há N% de chance de o jogo sortear duas vezes e
ficar com a mais rara das duas. Com +100%, a chance de cada carta rara quase dobra.
Não cria carta nenhuma que o adversário não dê ([os prêmios](torneio.md#os-prêmios)).

## Com outros mods e replays

- **AI Hard Mode** (vem com o jogo, desligado) troca a IA dos 39 do disco e vem
  antes desta: com ele ligado, a dificuldade só vale para os personagens novos e
  para os pontos de vida.
- Um andar da torre, um cheat ou um mod que dite os pontos de vida vence o nível.
- Um **replay** guarda o nível em que foi gravado e o repete.

## Medir

Para afinar um nível, um deck ou uma carta sem abrir o jogo, `simular.py` joga duelos
inteiros, com a IA do jogo dos dois lados, e diz em quantos quem joga vence. São uns
100 mil duelos em 4 segundos; só precisa de Python e de um compilador de C.

```sh
cd tools/pc/torneio/simulador
python3 simular.py --nivel 13                     # Minha Dificuldade: seis decks prontos contra os últimos
python3 simular.py --nivel 13 --contra torneio --deck inicial --detalhes
python3 simular.py --nivel 13 --com funde=30,truques=0    # e se eles fundissem menos?
python3 simular.py --narrar --contra Nitemare     # um duelo, turno a turno
python3 simular.py --maos                         # em quantas primeiras mãos há uma fusão
python3 simular.py --custo                        # quantas vitórias custa juntar cada deck
```

`--deck` aceita um dos [prontos](../tools/pc/torneio/simulador/decks), os iniciais
(`inicial`, `inicial:Dragões`) ou um arquivo seu, com uma carta por linha: `3 Meteor B.
Dragon`. `--contra` aceita nomes, etapas do jogo ou `todos`. Mudou uma ficha, uma carta ou
um nível, é só rodar de novo.

O que os números dizem e o que não dizem:

- quem joga é a mesma IA, sempre atenta. Um número daqui serve para **comparar** dois
  decks ou dois níveis, não para prever quanto você vai ganhar;
- com 4000 duelos por adversário, a margem é de 1,5 ponto para cada lado;
- cada duelo é no campo em que acontece na história; `--campo 0` é o Duelo Livre;
- o nível Original não entra: os roteiros do disco não vêm com o projeto;
- uma carta nova que faça algo que nenhuma outra faz precisa ser ensinada ao
  simulador, e ele avisa.

O teste `pc_torneio_simulado` (`simular.py --conferir`) guarda o equilíbrio a cada mudança:
o começo não pode ficar impossível nem fácil demais, os três dragões não podem voltar a ser
a melhor escolha contra os dois últimos, os primeiros turnos de Minha Dificuldade não podem
virar uma fusão atrás da outra, e cada nível tem de ser mais difícil que o anterior.

## No código

| Arquivo | O que tem |
| --- | --- |
| `src/pc/cards/ai_levels.c` | A tabela dos níveis. Para mudar um, mude a linha dele: nada mais repete esses números. |
| `src/pc/cards/ai_planner.c` | O que jogar da mão. A mesa é o planejador do mod `ai-hard-mode`, compilado daqui. |
| `src/pc/cards/ai_brain.c` | A ligação com o duelo: lê a mesa, entrega a jogada, guarda o nível no save state. |
| `src/pc/cards/level_note.c` | O aviso da Escada e da Roleta no começo do duelo. |
| `tools/pc/torneio/simulador/` | O [simulador](#medir): `duelo.c` compila a IA daqui e joga; `simular.py` mostra. |

Um nível novo entra **no fim** da lista em `ai_levels.h` (o número é o que fica
guardado) e em `listed`, na ordem em que deve aparecer; o nome em português vai em
`src/pc/text/ui_pt.c`. Testes: `tests/pc/ai_levels_test.c` (todo nível contra todo
adversário), `ai_brain_test.c` (a ligação com o duelo) e `level_note_test.c`.

## O que já foi visto e o que falta

Os testes conferem as regras em duelos montados por eles. A IA também foi vista
jogando no programa de verdade, com o [disco de mentira](torneio.md#o-que-já-foi-visto-e-o-que-falta):
os 18 do torneio por 12 turnos cada no nível Torneio KaibaCorp (180 jogadas), 18 dos
outros 23 personagens novos por até 9 (131 jogadas) e cada nível por 8 turnos.
Todas as jogadas foram a carta mais forte ou uma das exceções daqui.
O mesmo duelo dá as mesmas jogadas, carta por carta, no Windows, no Linux e no
Android.

As regras mais novas foram provadas uma a uma, em mesas montadas para elas, nos níveis
Torneio KaibaCorp e Minha Dificuldade (`jogar.py --so cartas`). Sem nenhum monstro em
campo, diante de um forte seu, o adversário usa Raigeki, Dark Hole, Dragon Capture Jar
ou Hammer Shot; faz um ritual com as peças da mão e ataca com quem veio no mesmo turno;
arma a Magic Cylinder, que devolve o seu ataque; e põe um monstro de 3000 em defesa
diante de um de 4500. No padrão, também vira o seu mais forte para a defesa com o Enemy
Controller e o vence. A conta das fusões foi conferida do mesmo jeito: em 135 duelos na
Minha Dificuldade, Rex fundiu no primeiro turno em 27 (20%; o simulador dá 25%).

No nível **Original (PS1)** quem joga é o roteiro do disco, que não vem com o projeto.
Os testes usam um roteiro mínimo no lugar dele: provam que o nível funciona, não como o
PS1 joga. O que se diz aqui sobre o PS1 vem do [estudo dos roteiros](ai-scripts.md).

**Falta jogar com o disco** para sentir se cada nível tem o peso que o nome promete;
se algum ficar fora, é uma linha em `ai_levels.c`.
