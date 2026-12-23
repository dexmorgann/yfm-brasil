# O torneio de 18, os personagens novos e os prêmios

Esta edição traz quatro mods já ligados:

| Mod | O que faz |
| --- | --- |
| **Grande Torneio e História** (`mods/grande-torneio`) | 27 duelistas novos: 9 rivais no torneio (18 duelos em vez de 9), 15 no meio [da história](historia.md) e 3 que só o Duelo Livre abre. |
| **Prêmios equilibrados** (`mods/equilibrio`) | Decks e prêmios dos 39 adversários do disco, refeitos: cada um dá o que tem no deck, e a chance segue a raridade da carta. |
| **Cartas novas** (`mods/cartas-novas`) | [28 cartas](mais-cartas.md) da geração seguinte, além das 722 do disco. |
| **Decks iniciais variados** (`mods/decks-iniciais`) | [12 temas](decks-iniciais.md) de deck inicial, um sorteado a cada jogo novo. |

Cada um se liga e desliga sozinho em **Jogo > Mods** (vale depois de reiniciar o
jogo). As cenas novas têm um interruptor só delas nos ajustes do primeiro: sem elas,
fica [a história do disco](historia.md) com os 18 do torneio.

> **Não edite os arquivos `.json` desses mods.** Eles são gerados. Mexa nas
> tabelas de [`tools/pc/torneio/`](../tools/pc/torneio/) (`adversarios.py`,
> `cartas_novas.py`, `iniciais.py`, `falas.py`, `roteiro.txt`) e rode
> `python3 tools/pc/torneio/gerar.py`, que refaz tudo e confere as regras. Para
> mudar só uma coisinha sem Python, use o FM Editor: ele grava um mod seu, por cima
> destes.

## Os 18 adversários

A coluna **força** é a que importa: o ATK esperado do monstro mais forte numa mão
de cinco cartas, que é o que o adversário joga ([dificuldade](dificuldade.md)).
**Fusão** é a chance de a mão ter uma fusão que valha a pena; se ele a faz ou não
depende do nível de dificuldade.

| # | Adversário | Força | Mão com fusão | # | Adversário | Força | Mão com fusão |
| --: | --- | --: | --: | --: | --- | --: | --: |
| 1 | **Mokuba Kaiba** | 880 | 49% | 10 | Shadi | 1565 | 72% |
| 2 | Rex Raptor | 980 | 49% | 11 | **Panik** | 1625 | 48% |
| 3 | **Téa Gardner** | 1050 | 90% | 12 | Yami Bakura | 1690 | 42% |
| 4 | Weevil Underwood | 1135 | 37% | 13 | **Para & Dox** | 1740 | 68% |
| 5 | **Bonz** | 1205 | 57% | 14 | Pegasus | 1800 | 35% |
| 6 | Mai Valentine | 1305 | 68% | 15 | **Arkana** | 1850 | 38% |
| 7 | **Mako Tsunami** | 1360 | 40% | 16 | Isis | 1895 | 39% |
| 8 | Bandit Keith | 1445 | 47% | 17 | **Joey Wheeler** | 1955 | 56% |
| 9 | **Espa Roba** | 1500 | 46% | 18 | Kaiba | 2010 | 55% |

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
| **Mako Tsunami** `mako` | The Legendary Fisherman, Kairyu-shin, Fortress Whale | High Tide Gyojin |
| **Espa Roba** `espa-roba` | Jinzo, Cyber Commander, Machine King | Jinzo #7 |
| **Panik** `panik` | Castle of Dark Illusions, Reaper of the Cards, King of Yamimakai | King of Yamimakai |
| **Para & Dox** `para-e-dox` | Gate Guardian, Labyrinth Wall, Wall Shadow | Gate Guardian |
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
| **Kisara** `kisara` | Blue-eyes White Dragon, Luster Dragon, Maiden of the Moonlight | Maiden of the Moonlight, quase branca |
| **Rei dos Ladrões** `rei-dos-ladroes` | Dark Necrofear, Summoned Skull, Soul Hunter | Yami Bakura, de outra cor |
| **Mahad, Mago Negro** `mahad-mago` | Dark Magician, Dark Magician Girl, Magician of Black Chaos | Dark Magician, mais claro |
| **Yami Yugi** `yami-yugi` | Dark Magician, Buster Blader, Black Luster Soldier, os três cavaleiros | o do Yugi, mais escuro |
| **Aknadin** `aknadin` | B. Skull Dragon, Zera The Mant, Dark Necrofear | Ancient Sorcerer |

### Só no Duelo Livre

Os três da Batalha da Cidade aparecem quando o seu placar no Duelo Livre chega a estas
vitórias (a de Joey no torneio também conta):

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

Ao vencer, o jogo sorteia as cartas numa de três listas, conforme a nota:

| Nota | Lista | Raras |
| --- | --- | --- |
| **S/A POW** | a melhor | a fração inteira do adversário |
| **S/A TEC** | quase igual | 90% dela |
| **B, C e D** | a de consolo | 35% dela |

As regras, que `gerar.py --conferir` verifica (o ctest também a roda):

1. **Está no deck, cai.** Toda carta do deck de um adversário está nos prêmios
   dele, e ele não dá nenhuma que não tenha no deck.
2. **As 722 caem de alguém do disco**, mesmo com os outros mods desligados e sem
   precisar do Duel Master K. No disco, 82 cartas não caem de ninguém. As 28 novas
   também caem todas.
3. **A chance segue a raridade**, dentro dos limites da tabela abaixo.
4. **Adversários do mesmo degrau valem o mesmo.** Entre os cinco magos, e entre os
   cinco grão-magos, a diferença de valor dos prêmios é de no máximo 10%.
5. **A dificuldade só sobe**, em degraus de 35 a 110 pontos de força.

### Raridade

| Raridade | Monstros | Magias (exemplos) | Cartas | Vitórias para sair uma vez* |
| --- | --- | --- | --: | --- |
| comum | até 999 | terrenos, Sparks, Hinotama | 224 | 12 a 49 |
| incomum | 1000 a 1599 | equipamentos comuns, Stop Defense | 277 | 16 a 51 |
| rara | 1600 a 1999 | Spellbinding Circle, Elegant Egotist | 133 | 24 a 54 |
| super | 2000 a 2399 | Dark Hole, Metalmorph, rituais comuns | 68 | 41 a 93 |
| ultra | 2400 a 2899 | Raigeki, Megamorph, Widespread Ruin | 37 | 64 a 93 |
| lendária | 2900 ou mais | Ultimate Dragon, Gate Guardian Ritual | 11 | 98 a 120 |

A faixa de um monstro vem do maior entre o ATK e 62% da DEF.

\* Em média, com nota S/A, **uma carta por vitória** e no melhor adversário para
aquela carta. **Cartas por vitória** (o launcher ou Jogo > Cartas por vitória)
divide a conta: com 3, uma lendária de 108 vitórias sai em 36; com 5, em 22. Os
níveis de dificuldade mais altos também ajudam: ver [Sorte](dificuldade.md#sorte).

É média, não garantia: metade das vezes a carta chega antes de 70% desse número, e
uma vez em cada vinte demora mais que o triplo.

### Onde estão as lendárias

| Carta | O melhor lugar | 1 em | E também |
| --- | --- | --: | --- |
| Cosmo Queen | Guardian Neku | 98 | Mahad, Mago Negro · Aknadin |
| Gate Guardian (e o ritual) | Labyrinth Mage | 98 | Para & Dox |
| Metalzoa | Guardian Sebek | 98 | Nitemare · Bandit Keith |
| Ultimate Dragon (ritual) | Seto 2nd, Seto 3rd ou Kaiba (Batalha) | 98 | Kaiba · Kisara |
| Blue-eyes Ultimate Dragon | Kaiba ou Kisara | 108 | Kaiba (Batalha) |
| Meteor B. Dragon | Joey Wheeler | 108 | Jono 2nd |
| Black Luster Soldier | Yami Yugi | 114 | Karim |
| Blue-eyes White Dragon | Kaiba ou Kisara | 114 | Kaiba (Batalha) |
| Perfectly Ultimate Great Moth | High Mage Anubisius | 114 | Nitemare · Weevil Underwood |
| B. Skull Dragon | Aknadin | 120 | DarkNite · Nitemare |

### O Meadow Mage

No disco, uma vitória S/A POW contra o Meadow Mage dá uma super rara ou melhor em
**11,1%** das vezes; os outros quatro magos do mesmo degrau dão de 0,3% a 2,7%.
Era sempre melhor repetir o Meadow Mage do que seguir em frente.

Agora os cinco dão de 9% a 12%, cada um com as cartas do seu tema, e os prêmios
melhoram conforme o adversário fica mais difícil: 1% nos aldeões, 14% no Joey, 21%
no Kaiba, 45% no Nitemare. Desde o Rex Raptor já aparece alguma coisa boa (3% de
super raras; no disco, 0,3%).

## Mudar um adversário

Em `tools/pc/torneio/adversarios.py`, cada um é uma ficha:

```python
"Rex Raptor": dict(
    forca=965,        # o ATK do mais forte da mão: a dificuldade
    teto=1250,        # maior ATK fora das cartas de assinatura
    raras=0.06,       # fração dos prêmios S/A que são super raras ou melhores
    fracao=0.10,      # fração do deck que são magias e armadilhas
    tipos={"Dinosaur": 2.2, "Dragon": 1, "Reptile": 1, "Beast": .5},
    ases={"Two-headed King Rex": 26, "Uraby": 30},      # cartas de assinatura
    magias={"Raise Body Heat": 2, "Wasteland": 3}),
```

Os personagens novos têm ainda `nome`, `rosto` (de onde vem a foto) e, no torneio,
`antes` (diante de quem entram).

Depois:

```sh
python3 tools/pc/torneio/gerar.py              # refaz os quatro mods e confere
python3 tools/pc/torneio/gerar.py --relatorio  # mostra as tabelas deste arquivo
python3 tools/pc/torneio/gerar.py --conferir   # só confere
```

Se uma regra deixar de valer, `gerar.py` diz qual, e com que números. Os limites
estão no próprio arquivo (`PESO`, `MAXIMO`, `LIMITE_BATALHAS`).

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
