# Os decks iniciais

A cada novo jogo, um de **12 temas** é sorteado, e as 40 cartas saem dos conjuntos
dele: dois jogos novos quase nunca começam iguais.

<!-- tabela: temas -->
| Tema | De que é feito | A carta dele | As mais fracas | Melhor carta da mão | Com fusões |
| --- | --- | --- | --- | --: | --: |
| **Dragões** | dragões, répteis, dinossauros, fogo | Masked Dragon | Black Dragon's Chick, Gigobyte, Babycerasaurus | 958 | 1430 |
| **Floresta** | plantas, insetos, bichos do mato | Mystic Tomato | Dandylion, Nimble Momonga, Winged Kuriboh, Gigobyte | 952 | 1407 |
| **Anjos** | fadas, com alguns guerreiros e magos | Shining Angel | Winged Kuriboh, Silent Magician LV4, Silent Swordsman LV3, Apprentice Magician | 958 | 1450 |
| **Guerreiros** | guerreiros | Marauding Captain | Kaibaman, Silent Swordsman LV3, Babycerasaurus, Nimble Momonga | 943 | 1364 |
| **Magos** | magos, com fadas e demônios | Apprentice Magician | Silent Magician LV4, Winged Kuriboh, Spirit Reaper, Newdoria | 915 | 1435 |
| **Mar** | peixes, criaturas da água, sereias | Cure Mermaid | Nimble Angler, Gigobyte, Winged Kuriboh | 958 | 1304 |
| **Máquinas** | máquinas, com guerreiros e rochas | UFO Turtle | Ancient Gear, Kaibaman, Silent Swordsman LV3, Gigobyte | 942 | 1406 |
| **Mortos-vivos** | zumbis, demônios | Pyramid Turtle | Spirit Reaper, Giant Germ, Newdoria, Kaibaman | 949 | 1298 |
| **Feras** | feras e algumas aves | Giant Rat | Nimble Momonga, Harpie Girl, Dandylion, Babycerasaurus | 955 | 1336 |
| **Trevas** | demônios, dragões, sombras | Giant Germ | Newdoria, Black Dragon's Chick, Spirit Reaper, Kaibaman | 947 | 1386 |
| **Tempestade** | trovões, aves, água e máquinas | Sonic Bird | Harpie Girl, Ancient Gear, Nimble Angler, Nimble Momonga | 956 | 1330 |
| **Deserto** | rochas, dinossauros, ossos antigos | Gilasaurus | Babycerasaurus, Ancient Gear, Spirit Reaper, Gigobyte | 945 | 1368 |
| *no disco* | *um só conjunto* |  |  | *884* | *1433* |
<!-- fim da tabela -->

Os números são o ATK médio do melhor monstro numa mão de cinco cartas, sozinho e
fundindo. Quando a história começa, uma cena diz qual tema saiu
([a história](historia.md#no-egito-antes-do-golpe)).

## O que mudou, e por quê

O jogo original tira quase metade do deck de um grupo de só 42 cartas. Por isso ele
sempre parece o mesmo, por mais que se comece de novo. Aqui cada deck leva:

- 31 monstros do tema (e uns convidados de fora), em quatro faixas de força, como no
  original: de 10 a 16 fracos, de 11 a 18 comuns, de 1 a 4 bons e um que é o melhor;
- **6 cartas novas**: a do tema e mais cinco das fracas dele
  ([as cartas novas](mais-cartas.md#as-dos-decks-iniciais));
- 1 Dark Hole ou Raigeki;
- 1 terreno e 1 equipamento que servem para o tema.

Nenhuma carta passa de 3 cópias. **O começo não ficou mais fácil**: a força de cada
tema é medida contra a dos decks do disco, em 3.500 mãos, e `gerar.py` recusa o que
passar dela em 12% na melhor carta ou em 6% nas fusões, ou ficar 12% abaixo nelas. As
cartas novas do começo são fracas de propósito, e cada tema perdeu fusões para que elas
coubessem: uma mão com algo de 2000 para cima sai em 4% a 17% das vezes, e no disco em 17%.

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
     terreno={"Wasteland": 1}, equipamentos=["Raise Body Heat", "Invigoration", "Beast Fangs"],
     nova="Gilasaurus",
     mais_novas={"Babycerasaurus": 2, "Ancient Gear": 1, "Spirit Reaper": 1, "Gigobyte": 1},
     tiragem=(15, 11, 4, 1)),
```

`tipos` diz de que o deck é feito, com pesos; `nova` está em todo deck do tema, e de
`mais_novas` saem outras cinco; `tiragem`, quantas cartas saem de cada faixa de força. Depois:

```sh
python3 tools/pc/torneio/gerar.py                      # refaz os mods e confere a força de cada tema
python3 tools/pc/torneio/gerar.py --relatorio          # as medidas de cada tema, com as mãos de 2000 e de 2500
python3 tools/pc/build_game32.py
python3 tools/pc/torneio/testes/jogar.py --so decks    # jogos novos de verdade: temas diferentes, as cartas novas em cada
```

Um tema novo precisa também de uma marca livre (`0x10C` a `0x11F`) e, se for falar
dele, de uma cena em `roteiro.txt`. Não edite `mods/decks-iniciais/mod.json`: ele é
gerado.

O formato, para quem quiser temas em outro mod, está em
[starter-deck.md](starter-deck.md), em inglês.
