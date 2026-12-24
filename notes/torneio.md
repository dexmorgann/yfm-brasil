# O torneio de 18, os personagens novos e os prêmios

Esta edição traz quatro mods já ligados:

| Mod | O que faz |
| --- | --- |
| **Grande Torneio e História** (`mods/grande-torneio`) | 32 duelistas novos: 9 rivais no torneio (18 duelos em vez de 9), 20 no meio [da história](historia.md) e 3 que só o Duelo Livre abre. |
| **Prêmios equilibrados** (`mods/equilibrio`) | Decks e prêmios dos 39 adversários do disco, refeitos: cada um dá o que tem no deck, e a chance segue a raridade da carta. |
| **Cartas novas** (`mods/cartas-novas`) | [60 cartas](mais-cartas.md) das gerações seguintes, além das 722 do disco, e [rituais](rituais.md) que aceitam os monstros da mão. |
| **Decks iniciais variados** (`mods/decks-iniciais`) | [12 temas](decks-iniciais.md) de deck inicial, um sorteado a cada jogo novo. |

Cada um se liga e desliga sozinho em **Jogo > Mods** (vale depois de reiniciar o
jogo). As cenas novas têm um interruptor só delas nos ajustes do primeiro: sem elas,
fica [a história do disco](historia.md) com os 18 do torneio.

> **Não edite os arquivos `.json` desses mods.** Eles são gerados. Mexa nas
> tabelas de [`tools/pc/torneio/`](../tools/pc/torneio/) (`adversarios.py`,
> `cartas_novas.py`, `iniciais.py`, `falas.py`, `roteiro.txt`) e rode
> `python3 tools/pc/torneio/gerar.py`, que refaz tudo, com as tabelas destes guias, e
> confere as regras. Para
> mudar só uma coisinha sem Python, use o FM Editor: ele grava um mod seu, por cima
> destes.

## Os 18 adversários

A coluna **força** é a que importa: o ATK esperado do monstro mais forte numa mão
de cinco cartas, que é o que o adversário joga ([dificuldade](dificuldade.md)).
**Fusão** é a chance de a mão ter uma fusão que valha a pena; se ele a faz ou não
depende do nível de dificuldade.

<!-- tabela: torneio -->
| # | Adversário | Força | Mão com fusão | # | Adversário | Força | Mão com fusão |
| --: | --- | --: | --: | --: | --- | --: | --: |
| 1 | **Mokuba Kaiba** | 881 | 49% | 10 | Shadi | 1567 | 71% |
| 2 | Rex Raptor | 974 | 49% | 11 | **Panik** | 1625 | 48% |
| 3 | **Téa Gardner** | 1049 | 88% | 12 | Yami Bakura | 1685 | 39% |
| 4 | Weevil Underwood | 1133 | 37% | 13 | **Para & Dox** | 1740 | 68% |
| 5 | **Bonz** | 1209 | 57% | 14 | Pegasus | 1793 | 36% |
| 6 | Mai Valentine | 1287 | 66% | 15 | **Arkana** | 1851 | 37% |
| 7 | **Mako Tsunami** | 1372 | 64% | 16 | Isis | 1900 | 39% |
| 8 | Bandit Keith | 1434 | 46% | 17 | **Joey Wheeler** | 1956 | 56% |
| 9 | **Espa Roba** | 1500 | 45% | 18 | Kaiba | 2013 | 54% |
<!-- fim da tabela -->

Em negrito, os novos. A força sobe em degraus de uns 50 a 100 pontos. No disco ela dá
saltos: Rex 844, Weevil 1407, Shadi 756, Kaiba 1957.

**Como o torneio passa de um para outro.** Ao sair da loja de cartas para o próximo
duelo, o jogo olha se o rival daquela rodada já foi vencido nesta partida. Se não foi,
é ele quem aparece; se foi, vem o adversário do disco. Perder é fim de jogo, como em
qualquer duelo do torneio. Um save que já passou de uma rodada não volta para trás: o
rival dela aparece direto no Duelo Livre.

## Os personagens novos

São do desenho e do mangá, com os baralhos que cada um usa lá, até onde as cartas
deste jogo permitem. Quem muda de baralho no caminho aparece mais de uma vez: há três
Joeys novos, dois Yugis, dois Bakuras, dois Mahads, duas Manas, mais uma Mai e mais um
Kaiba.

### No torneio

| Quem | Cartas de assinatura | O rosto |
| --- | --- | --- |
| **Mokuba Kaiba** `mokuba` | Saggi the Dark Clown, Ryu-kishin, Battle Ox | Kaiba, desbotado |
| **Téa Gardner** `tea` | Shining Friendship, Magician of Faith, Petit Angel | Teana |
| **Bonz** `bonz` | Armored Zombie, Dragon Zombie, Pumpking the King of Ghosts | Pumpking the King of Ghosts |
| **Mako Tsunami** `mako` | The Legendary Fisherman, Kairyu-shin, Jellyfish | High Tide Gyojin |
| **Espa Roba** `espa-roba` | Jinzo, Cyber Commander, Machine King | Jinzo #7 |
| **Panik** `panik` | Castle of Dark Illusions, Reaper of the Cards, King of Yamimakai | King of Yamimakai |
| **Para & Dox** `para-e-dox` | Labyrinth Wall, Wall Shadow, Dungeon Worm; o Gate Guardian, raríssimo | Gate Guardian |
| **Arkana** `arkana` | Dark Magician, Magician of Black Chaos, Illusionist Faceless Mage | Dark Magician, de outra cor |
| **Joey Wheeler** `joey` | Red-eyes B. Dragon, Time Wizard, Flame Swordsman | o das falas do disco |

### Na história

Onde e quando cada um aparece está em [A história](historia.md#os-encontros).

| Quem | Cartas de assinatura | O rosto |
| --- | --- | --- |
| **Sacerdotisa Isis** `isis-sacerdotisa` | Mystical Elf, Hourglass of Life, Weather Control | Isis |
| **Mana** `mana` | Apprentice Magician, Witch's Apprentice, Mystic Lamp | Witch's Apprentice |
| **Mahad** `mahad` | Masked Sorcerer, Illusionist Faceless Mage, Eldeen | Dark Magician |
| **Bakura, o Ladrão** `bakura-ladrao` | The Bewitching Phantom Thief, Burglar, Armed Ninja | Yami Bakura, mais escuro |
| **Solomon Muto** `solomon` | as cinco partes do Exodia, Ancient Elf, Time Wizard | Simon Muran |
| **Joey (Reino)** `joey-reino` | Masaki the Legendary Swordsman, Axe Raider, Baby Dragon | o das falas do disco |
| **Yugi Muto** `yugi` | Dark Magician, Summoned Skull, Gaia the Fierce Knight | o das falas do disco |
| **Shada** `shada` | Millennium Shield, Guardian of the Throne Room, Mystical Sand | Shadi |
| **Mana, a Maga** `mana-maga` | Dark Magician Girl, Maha Vailo, Gemini Elf | Witch's Apprentice, de outra cor |
| **Karim** `karim` | The Judgement Hand, Judge Man, Millennium Golem | Judge Man |
| **Dartz** `dartz` | Levia-Dragon - Daedalus, Kairyu-shin, Soul Hunter | Aqua Madoor, mais claro |
| **Odion** `odion` | Mystical Beast of Serket, Trap Master, e uma armadilha em quase todo duelo | Guardian of the Labyrinth |
| **Noah Kaiba** `noah` | Shinato, King of a Higher Plane (por ritual), Shining Angel, Bracchio-raidus | Kaiba, de outra cor |
| **Marik** `marik` | The Masked Beast (por ritual), Mask of Darkness, Dark Necrofear | Sectarian of Secrets |
| **Rafael** `rafael` | Guardian Eatos, Celtic Guardian, e um equipamento para cada um | Celtic Guardian |
| **Kisara** `kisara` | Blue-eyes White Dragon, Luster Dragon, Maiden of the Moonlight | Maiden of the Moonlight, quase branca |
| **Rei dos Ladrões** `rei-dos-ladroes` | Dark Necrofear, Summoned Skull, Soul Hunter | Yami Bakura, de outra cor |
| **Mahad, Mago Negro** `mahad-mago` | Dark Magician, Dark Magician Girl, Magician of Black Chaos | Dark Magician, mais claro |
| **Yami Yugi** `yami-yugi` | Dark Magician, Buster Blader, Black Luster Soldier, os três cavaleiros | o do Yugi, mais escuro |
| **Aknadin** `aknadin` | B. Skull Dragon, Zera The Mant, Dark Necrofear | Ancient Sorcerer |

### Só no Duelo Livre

Os três da Batalha da Cidade são fortes demais para o torneio: aparecem depois da volta ao
Egito (vencido o Mage Soldier), quando o seu placar no Duelo Livre chega a estas vitórias
(a de Joey no torneio também conta):

| Quem | Abre com | Força | Cartas de assinatura |
| --- | --- | --: | --- |
| **Mai (Batalha)** `mai-batalha` | 5 vitórias sobre Mai Valentine | 1980 | Harpie Lady Sisters, Harpie's Pet Dragon, Amazoness Swords Woman |
| **Joey (Batalha)** `joey-batalha` | 3 vitórias sobre Joey Wheeler | 2140 | Jinzo, Gearfried the Iron Knight, The Legendary Fisherman |
| **Kaiba (Batalha)** `kaiba-batalha` | 5 vitórias sobre Kaiba | 2370 | Blue-eyes White Dragon, Vorse Raider, Blue-eyes Ultimate Dragon |

### Trocar um rosto

O projeto não traz a foto de ninguém: cada rosto é um retrato ou uma carta **do seu
próprio disco**, às vezes com outras cores. Se você tiver uma imagem melhor:

- **No FM Editor** (`FM-Editor.html`): *Adversários*, escolha o personagem, *Quem é*,
  *Escolher uma foto* e *Levar para o jogo*. Serve qualquer imagem do computador ou do
  celular.
- **À mão**, no computador: um PNG com o nome que está ao lado do personagem nas
  tabelas acima (`mokuba.png`, `yami-yugi.png`), na pasta `portraits` dentro de
  `Documentos\My Games\YFM Re-Decomp`. O jogo a acha sozinho.

A foto trocada vale no Duelo Livre, no torneio e nas cenas novas.

## Os prêmios

Ao vencer, o jogo sorteia as cartas numa de três listas, conforme a nota: **S/A POW**
(vencer pela força), **S/A TEC** (vencer com magias, armadilhas e poucos ataques) e
**B, C e D**, a de consolo.

As regras, que `gerar.py --conferir` verifica (o ctest também a roda):

1. **Está no deck, cai.** Toda carta do deck de um adversário cai com S ou A, por força
   ou por técnica: monstros, magias, equipamentos, armadilhas e rituais. E ele não dá
   nenhuma que não tenha no deck.
2. **Quanto mais fraco o adversário, mais difícil é ganhar as melhores cartas dele.** A
   chance de uma carta boa depende só da raridade dela e da etapa do jogo em que ele
   está, na tabela abaixo. O Kaiba do torneio tem o Dragão Branco, mas quem quer o
   Dragão Branco vai buscá-lo mais adiante.
3. **As 722 caem de alguém do disco**, mesmo com os outros mods desligados e sem
   precisar do Duel Master K. No disco, 82 cartas não caem de ninguém. As novas também
   caem todas.
4. **Nenhum é o "melhor farm" da sua etapa.** Entre os cinco magos, e entre os cinco
   grão-magos, a diferença de valor dos prêmios é de no máximo 30%.
5. **A dificuldade só sobe**, em degraus de 35 a 110 pontos de força.

### Raridade

| Raridade | Monstros | Magias (exemplos) |
| --- | --- | --- |
| comum | até 999 | terrenos, Sparks, Hinotama |
| incomum | 1000 a 1599 | Stop Defense, Goblin's Secret Remedy |
| rara | 1600 a 1999 | os equipamentos, Spellbinding Circle, Reverse Trap |
| super | 2000 a 2399 | Bright Castle, Dark Hole, Metalmorph, rituais comuns |
| ultra | 2400 a 2899 | Raigeki, Megamorph, Widespread Ruin |
| lendária | 2900 ou mais | Ultimate Dragon, Gate Guardian Ritual |

A faixa de um monstro vem do maior entre o ATK e 62% da DEF.

### De quantas em quantas vitórias

Uma carta **certa** de cada raridade sai, em média, uma vez a cada tantas vitórias S/A
POW, com **uma carta por vitória** (entre parênteses, com cinco):

<!-- tabela: chances -->
| Etapa | Quem | rara | super | ultra | lendária |
| --- | --- | --: | --: | --: | --: |
| começo | até Rex Raptor | 256 (52) | 1024 (205) | 2048 (410) | 2048 (410) |
| torneio | de Téa a Espa Roba | 205 (41) | 683 (137) | 2048 (410) | 2048 (410) |
| fim do torneio | de Shadi a Kaiba | 146 (30) | 512 (103) | 1024 (205) | 2048 (410) |
| magos | da volta ao Egito aos cinco magos, Odion, Noah e Mai (Batalha) | 79 (16) | 205 (41) | 410 (82) | 512 (103) |
| grão-magos | os cinco Sumos Magos, Rafael, Marik, Dartz, Kisara, Rei dos Ladrões, Mahad e Joey (Batalha) | 68 (14) | 146 (30) | 256 (52) | 341 (69) |
| labirinto | do Labyrinth Mage aos Guardiões, Yami Yugi, Aknadin e Kaiba (Batalha) | 64 (13) | 102 (21) | 158 (32) | 205 (41) |
| últimos | de Heishin 2nd a Nitemare, e o primeiro Heishin | 64 (13) | 85 (17) | 114 (23) | 146 (30) |
<!-- fim da tabela -->

- As mais fortes de todas, de 3400 para cima (Meteor B. Dragon, Perfectly Ultimate Great
  Moth, Gate Guardian e o Blue-eyes Ultimate Dragon), têm **metade** dessas chances.
- **Magias, armadilhas e rituais** caem também por força: com 60% da chance de um monstro
  da mesma raridade, e 120% por técnica. **Equipamentos**, com 40% e 80%.
- Por técnica, os monstros têm 60% dessas chances. Com nota B, C ou D, um terço, e
  nenhuma ultra ou lendária.
- As comuns e incomuns dividem o que sobra.

É média, não garantia: metade das vezes a carta chega antes de 70% desse número, e uma vez
em cada vinte demora mais que o triplo. **Cartas por vitória** se escolhe no launcher ou em
Jogo > Cartas por vitória, e os níveis de dificuldade mais altos também ajudam: ver
[Sorte](dificuldade.md#sorte).

### Onde estão as lendárias

Uma vez a cada tantas vitórias S/A POW, com uma carta por vitória:

<!-- tabela: lendarias -->
| Carta | Nos últimos | Antes deles | No torneio |
| --- | --- | --- | --- |
| Cosmo Queen | 146: Heishin, Heishin 2nd, DarkNite, Nitemare | 205: Guardian Neku, Aknadin · 341: Mahad, Mago Negro |  |
| Dark Paladin | 146: DarkNite, Nitemare | 205: Guardian Neku, Yami Yugi |  |
| Black Luster Soldier | 146: Seto 3rd, DarkNite, Nitemare | 205: Yami Yugi · 341: High Mage Kepura · 512: Karim |  |
| Blue-eyes White Dragon | 146: Seto 3rd, Nitemare | 205: Seto 2nd, Kaiba (Batalha) · 341: Kisara | 2048: Kaiba |
| Metalzoa | 146: Heishin 2nd, Nitemare | 205: Guardian Sebek | 2048: Bandit Keith |
| B. Skull Dragon | 146: todos | 205: Aknadin · 341: High Mage Atenza |  |
| The Masked Beast | 146: Heishin 2nd | 205: Aknadin · 341: Marik |  |
| Shinato, King of a Higher Plane | 146: Seto 3rd | 341: Kisara · 512: Noah Kaiba |  |
| Meteor B. Dragon | 293: todos | 1024: Jono 2nd, Meadow Mage | 2048: Joey Wheeler |
| Perfectly Ultimate Great Moth | 293: Heishin, Nitemare | 683: High Mage Anubisius | 2048: Weevil Underwood |
| Gate Guardian | 293: Heishin 2nd, Seto 3rd, DarkNite, Nitemare | 410: Labyrinth Mage, Seto 2nd · 683: High Mage Kepura | 2048: Para & Dox |
| Blue-eyes Ultimate Dragon | 293: Seto 3rd, Nitemare | 410: Kaiba (Batalha) · 683: Kisara | 2048: Kaiba |
| Gate Guardian Ritual | 256: Seto 3rd | 341: Labyrinth Mage | 2048: Para & Dox |
| Magic Cylinder | 256: Seto 3rd, Nitemare | 341: Guardian Sebek, Yami Yugi · 512: Mahad, Mago Negro · 1024: Odion |  |
| Ultimate Dragon | 256: Seto 3rd | 341: Seto 2nd, Kaiba (Batalha) · 512: Kisara | 2048: Kaiba |
<!-- fim da tabela -->

### O Meadow Mage

No disco, uma vitória S/A POW contra o Meadow Mage dá uma carta de 2000 para cima em
**10,6%** das vezes, e o Meteor B. Dragon uma vez em 102; os outros quatro magos do mesmo
degrau dão de 0% a 2,4%. Era sempre melhor repetir o Meadow Mage até ter três Meteor B.
Dragon do que seguir em frente.

Agora os cinco dão de 3% a 4%, cada um com as cartas do seu tema. O Meadow Mage continua
tendo o Dark Magician (1 em 410) e o Meteor B. Dragon (1 em 1024), só que quem quer três
deles gasta menos vitórias com os últimos adversários.

### A resposta aos três dragões

Quase todo mundo fecha o jogo original do mesmo jeito: três Meteor B. Dragon do Meadow
Mage, os equipamentos que servem neles (Dragon Treasure, Bright Castle, Megamorph) e o
Twin-headed Thunder Dragon no primeiro turno. Aqui esse deck continua bom, mas não é mais
barato, nem o melhor:

- **Custa mais.** No disco, os três Meteor saem em umas 300 vitórias contra o Meadow Mage.
  Agora são umas 880 com os últimos adversários, ou 180 com cinco cartas por vitória, e
  outras cartas fortes caem mais depressa.
- **Cada um dos últimos tem a sua resposta**, com cartas que os outros mods também usam
  para isso:

| Adversário | O que ele faz com quem depende de um dragão enorme |
| --- | --- |
| Seto 2nd | vira o mais forte para a defesa (Enemy Controller) e o vence |
| Guardian Sebek | devolve o golpe: Magic Cylinder tira de você o ATK de quem atacou, e Reverse Trap faz os equipamentos diminuírem o monstro |
| Guardian Neku | caça dragões: Buster Blader, Dark Paladin e Dragon Capture Jar, que destrói todos |
| Heishin 2nd | destrói o que vê: Raigeki, Dark Hole, Hammer Shot, Dragon Capture Jar |
| Seto 3rd | Enemy Controller, Crush Card, Magic Cylinder e Dragon Capture Jar |
| DarkNite e Nitemare | trazem o Dark Paladin, que ao chegar destrói o seu Dragão mais forte |
| Yami Yugi, no Duelo Livre | Buster Blader e Dark Paladin |

- **A resposta é quase só para ele.** O Twin-headed Thunder Dragon é do tipo Trovão: Buster
  Blader, Dark Paladin e Dragon Capture Jar não o alcançam (as outras respostas, sim). E quem
  joga com um pouco de cada coisa enfrenta os mesmos adversários de antes.

Em duelos [simulados](dificuldade.md#medir), com a IA do jogo dos dois lados e no nível
padrão, o deck dos três Meteor caiu de 61% para 57% de vitórias contra DarkNite e de 69%
para 59% contra Nitemare, e um deck de magos e demônios passou à frente dele:

| Deck de fim de jogo | Vitórias para juntar, com 1 ou 5 cartas cada | Vence DarkNite | Vence Nitemare |
| --- | --: | --: | --: |
| Três Meteor, os equipamentos deles e o Twin-headed | 2070 ou 415 | 57% | 59% |
| Magos e demônios, nenhum dragão | 1800 ou 365 | 61% | 61% |
| Twin-headed, dois Blue-eyes e cartas que destroem | 1420 ou 290 | 44% | 43% |
| Uma ou duas de cada carta forte que caiu | 980 ou 195 | 35% | 35% |

As vitórias são as que juntam as 40 cartas, sempre com nota S ou A por força, indo a cada
vez a quem mais adianta o que falta. Os decks estão em
[`simulador/decks`](../tools/pc/torneio/simulador/decks).

## Mudar um adversário

Em `tools/pc/torneio/adversarios.py`, cada um é uma ficha:

```python
"Rex Raptor": dict(
    forca=965,        # o ATK do mais forte da mão: a dificuldade, e a etapa dos prêmios
    teto=1250,        # maior ATK fora das cartas de assinatura
    fracao=0.10,      # fração do deck que são magias e armadilhas
    tipos={"Dinosaur": 2.2, "Dragon": 1, "Reptile": 1, "Beast": .5},
    ases={"Two-headed King Rex": 26, "Uraby": 30},      # cartas de assinatura
    magias={"Raise Body Heat": 2, "Wasteland": 3}),
```

Os personagens novos têm ainda `nome`, `rosto` (de onde vem a foto) e, no torneio,
`antes` (diante de quem entram).

Depois:

```sh
python3 tools/pc/torneio/gerar.py              # refaz os quatro mods e as tabelas dos guias, e confere
python3 tools/pc/torneio/gerar.py --relatorio  # todos os adversários e todas as chances
python3 tools/pc/torneio/gerar.py --conferir   # só confere
python3 tools/pc/torneio/simulador/simular.py --contra "Rex Raptor" --deck inicial    # em quantos duelos você o vence
```

Se uma regra deixar de valer, `gerar.py` diz qual, e com que números. Os limites
estão no próprio arquivo (`ETAPAS`, `PESO`, `LISTAS`, `LIMITE_BATALHAS`).

## Pôr outro rival no torneio

Qualquer mod pode: é um adversário novo, como em [mais
adversários](more-duelists.md), com um bloco `campaign`.

```json
{
    "copy": "Seto",
    "name": "Mokuba Kaiba",
    "campaign": {
        "before": "Rex Raptor",
        "title": {"en": "Challenge Match #1", "pt": "Desafio nº 1"},
        "intro": {"en": ["So you're the famous Yugi?"], "pt": ["Então você é o famoso Yugi?"]},
        "won": {"en": ["You beat Mokuba!"], "pt": ["Você ganhou do Mokuba!"]}
    }
}
```

| Chave | O que é |
| --- | --- |
| `before` | Diante de qual dos nove do torneio ele entra: Rex Raptor, Weevil Underwood, Mai Valentine, Bandit Keith, Shadi, Yami Bakura, Pegasus, Isis ou Kaiba. Vários podem entrar diante do mesmo; vão na ordem em que os mods são lidos. |
| `title` | O nome da rodada, dito pelo locutor. |
| `intro` | O que ele fala antes do duelo: um texto por página, no máximo 3 linhas de umas 32 letras. |
| `won` | O que o dono da loja diz depois da vitória. |
| `character` | Um personagem da história (1 a 64) no lugar do retrato. |
| `flag` | A marca da história que diz que ele já foi vencido nesta partida (os créditos a apagam). As livres e as nossas estão em [As marcas](historia.md#as-marcas). Sem ela, vale o placar do save. |

Os textos podem ser uma lista para todos os idiomas ou um objeto por idioma; falta
um, vale o inglês. Para pôr alguém fora do torneio, veja [Cenas em outro
mod](historia.md#cenas-em-outro-mod). O código está em `src/pc/free_duel/rivals.c`, e o teste, em
`tests/pc/rivals_test.c`.

## De onde vieram as ideias

Os números saíram do estudo de outras versões do jogo: a [base de dados do Mod
13](https://github.com/Gabmelom/forbidden-memories-mod13-db), o Mod 15, o FM
Arrange (5 cartas por duelo) e o Rebalanced Mod. Delas vieram a ideia de escadas de
raridade, a de tornar todas as cartas acessíveis e a de rivais do anime no
torneio.

Os baralhos dos personagens partem das cartas que cada um usa no desenho e no mangá,
como as listas de [Yugi](https://yugipedia.com/wiki/Yugi_Muto%27s_Decks) e do Joey [no
Reino dos Duelistas](https://ygoprodeck.com/joey-wheelers-character-deck-duelist-kingdom-version/)
e [na Batalha da
Cidade](https://ygoprodeck.com/joey-wheelers-character-deck-battle-city-version/). O
resto de cada deck, os prêmios, as falas e as cenas foram feitos para esta edição.

## O que já foi visto e o que falta

As somas, as chances e a curva são conferidas por programa. O resto foi **jogado no
programa de verdade**, com um disco de mentira
(`tools/pc/torneio/testes/disco_de_mentira.py`): os dados que o projeto publica, sem
as figuras, os sons e as cenas do disco.

- **O torneio:** os 18 duelos vêm na ordem, com as visitas das cenas novas entre eles,
  e perder um encerra o jogo.
- **Os saves:** quem salva na loja, fecha, abre e carrega cai no adversário certo
  (depois de 1, 2, 5 e 12 vitórias). Um save da versão 1.0.0, com 1, 4 ou 7 vitórias,
  continua de onde parou, com o mesmo deck, as mesmas cartas e o mesmo placar.
- **O Duelo Livre:** os rivais e os personagens da história aparecem na segunda página
  (R1) depois de vencidos, e os da história entram todos depois dos créditos. Os três
  da Batalha da Cidade aparecem com as vitórias que pedem, nem uma antes.
- **Os prêmios:** em 160 vitórias sobre oito adversários, com 1, 3 ou 5 cartas cada,
  vieram 592 cartas: nenhuma fora da lista de quem as deu, e 21 das novas.
- **Os mods:** cada um dos quatro pode ser desligado sozinho, e um jogo novo começa do
  mesmo jeito.
- **A história**, do título aos créditos: [o que foi visto
  dela](historia.md#o-que-já-foi-visto-e-o-que-falta).

Menos os prêmios e o save da 1.0.0, tudo é repetido com os programas de dentro dos
quatro pacotes de computador. O aplicativo do Android foi instalado por cima da 1.0.0
num celular virtual e continuou o save dela.

Para repetir, depois de mexer no torneio ou na história (de um a três minutos; é o
teste `pc_torneio_jogado` do ctest):

```sh
python3 tools/pc/build_game32.py
python3 tools/pc/torneio/testes/jogar.py
```

**Falta jogar com o disco**: as cenas do disco entre um duelo e outro, os retratos, as
figuras das cartas novas, a música e o tamanho das falas na tela.
