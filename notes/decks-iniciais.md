# Os decks iniciais

A cada novo jogo, um de **12 temas** é sorteado, e as 40 cartas saem dos conjuntos
dele: dois jogos novos quase nunca começam iguais.

| Tema | De que é feito | Carta nova | Melhor carta da mão | Com fusões |
| --- | --- | --- | --: | --: |
| **Dragões** | dragões, répteis, dinossauros, fogo | Masked Dragon | 975 | 1500 |
| **Floresta** | plantas, insetos, bichos do mato | Mystic Tomato | 932 | 1418 |
| **Anjos** | fadas, com alguns guerreiros e magos | Shining Angel | 923 | 1486 |
| **Guerreiros** | guerreiros e homens-fera | Marauding Captain | 962 | 1407 |
| **Magos** | magos, trovões, fadas | Apprentice Magician | 871 | 1429 |
| **Mar** | peixes, criaturas da água, sereias | Cure Mermaid | 971 | 1305 |
| **Máquinas** | máquinas, rochas, dragões | UFO Turtle | 984 | 1431 |
| **Mortos-vivos** | zumbis, demônios | Pyramid Turtle | 946 | 1314 |
| **Feras** | feras, homens-fera, aves | Giant Rat | 963 | 1350 |
| **Trevas** | demônios, dragões, sombras | Giant Germ | 949 | 1339 |
| **Tempestade** | trovões e aves | Sonic Bird | 978 | 1378 |
| **Deserto** | dinossauros e rochas | Gilasaurus | 976 | 1376 |
| *no disco* | *um só conjunto* | | *884* | *1433* |

Os números são o ATK médio do melhor monstro numa mão de cinco cartas, sozinho e
fundindo. Quando a história começa, uma cena diz qual tema saiu
([a história](historia.md#no-egito-antes-do-golpe)).

## O que mudou, e por quê

O jogo original tira quase metade do deck de um grupo de só 42 cartas. Por isso ele
sempre parece o mesmo, por mais que se comece de novo. Aqui cada deck leva:

- 36 monstros do tema (e uns convidados de fora), em quatro faixas de força, como no
  original: de 12 a 16 fracos, de 14 a 18 comuns, de 2 a 5 bons e um que é o melhor;
- **1 carta nova**, a do tema ([mais cartas](mais-cartas.md));
- 1 Dark Hole ou Raigeki;
- 1 terreno e 1 equipamento que servem para o tema.

Nenhuma carta passa de 3 cópias. **O começo não ficou mais fácil**: a força de cada
tema é medida contra a dos decks do disco, em 3.500 mãos, e `gerar.py` recusa o que
passar dela em 12% na melhor carta ou em 6% nas fusões, ou ficar 12% abaixo nelas.

Em 16 jogos novos seguidos, no programa de verdade, saíram 8 dos 12 temas, com 27 a
35 cartas diferentes em cada deck.

## Para jogar de outro jeito

- **Um deck seu:** no FM Editor, *Mais > Deck inicial*. Um deck escrito ali vale no
  lugar dos temas.
- **Os decks do disco:** desligue *Decks iniciais variados* em **Jogo > Mods** e
  reinicie.
- **Um jogo já começado** não muda: o deck só é sorteado no Novo Jogo.

## Mudar os temas

Cada tema é uma ficha em
[`tools/pc/torneio/iniciais.py`](../tools/pc/torneio/iniciais.py):

```python
dict(nome="Deserto", marca=0x10B, tipos={"Dinosaur": 4.5, "Rock": 3, "Zombie": .4},
     terreno={"Wasteland": 1}, equipamentos=["Raise Body Heat", "Invigoration", "Steel Shell"],
     novas=["Gilasaurus"], tiragem=(15, 15, 5, 1)),
```

`tipos` diz de que o deck é feito, com pesos; `tiragem`, quantas cartas saem de cada
faixa de força. Depois:

```sh
python3 tools/pc/torneio/gerar.py                      # refaz os mods e confere a força de cada tema
python3 tools/pc/torneio/gerar.py --relatorio          # a tabela lá de cima
python3 tools/pc/build_game32.py
python3 tools/pc/torneio/testes/jogar.py --so decks    # jogos novos de verdade: temas diferentes, uma carta nova em cada
```

Um tema novo precisa também de uma marca livre (`0x10C` a `0x11F`) e, se for falar
dele, de uma cena em `roteiro.txt`. Não edite `mods/decks-iniciais/mod.json`: ele é
gerado.

O formato, para quem quiser temas em outro mod, está em
[starter-deck.md](starter-deck.md), em inglês.
