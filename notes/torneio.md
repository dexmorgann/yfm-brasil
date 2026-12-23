# O torneio de 18 e os prêmios equilibrados

Esta edição traz dois mods já ligados:

| Mod | O que faz |
| --- | --- |
| **Grande Torneio KaibaCorp** (`mods/grande-torneio`) | 9 rivais novos, um antes de cada adversário do torneio: 18 duelos em vez de 9. Os rivais também entram no Duelo Livre. |
| **Prêmios equilibrados** (`mods/equilibrio`) | Decks e prêmios dos 39 adversários do disco, refeitos: cada um dá o que tem no deck, e a chance segue a raridade da carta. |

Os dois se ligam e desligam em **Jogo > Mods** (vale depois de reiniciar o
jogo). Nenhuma carta nova: são as mesmas 722 do disco.

> **Não edite os arquivos `.json` desses dois mods.** Eles são gerados. Mexa nas
> tabelas de [`tools/pc/torneio/adversarios.py`](../tools/pc/torneio/adversarios.py)
> (e nas falas, em `falas.py`) e rode `python3 tools/pc/torneio/gerar.py`, que
> refaz tudo e confere as regras. Para mudar só uma coisinha sem Python, copie o
> mod com outro nome no FM Editor e edite a cópia.

## Os 18 adversários

A coluna **força** é a que importa: o ATK esperado do monstro mais forte numa mão
de cinco cartas, que é o que o adversário joga ([dificuldade](dificuldade.md)).
**Fusão** é a chance de a mão ter uma fusão que valha a pena; se ele a faz ou não
depende do nível de dificuldade.

| # | Adversário | Força | Mão com fusão | # | Adversário | Força | Mão com fusão |
| --: | --- | --: | --: | --: | --- | --: | --: |
| 1 | **Mokuba Kaiba** | 880 | 50% | 10 | Shadi | 1565 | 72% |
| 2 | Rex Raptor | 965 | 49% | 11 | **Panik** | 1625 | 48% |
| 3 | **Téa Gardner** | 1051 | 90% | 12 | Yami Bakura | 1684 | 41% |
| 4 | Weevil Underwood | 1129 | 38% | 13 | **Para & Dox** | 1740 | 68% |
| 5 | **Bonz** | 1209 | 56% | 14 | Pegasus | 1796 | 35% |
| 6 | Mai Valentine | 1284 | 69% | 15 | **Arkana** | 1851 | 34% |
| 7 | **Mako Tsunami** | 1362 | 66% | 16 | Isis | 1900 | 40% |
| 8 | Bandit Keith | 1430 | 47% | 17 | **Joey Wheeler** | 1956 | 57% |
| 9 | **Espa Roba** | 1500 | 46% | 18 | Kaiba | 2010 | 56% |

Em negrito, os novos. A força sobe em degraus de 50 a 90 pontos. No disco ela dá
saltos: Rex 844, Weevil 1407, Shadi 756, Kaiba 1957.

**Como o torneio passa de um para outro.** Ao sair da loja de cartas para o
próximo duelo, o jogo olha se o rival daquela rodada já foi vencido neste save. Se
não foi, é ele quem aparece; se foi, vem o adversário do disco. Perder é fim de
jogo, como em qualquer duelo do torneio. Um save que já passou de uma rodada não
volta para trás: o rival dela aparece direto no Duelo Livre.

**Retratos.** São emblemas desenhados para esta edição (Mokuba, Bonz, Mako, Espa,
Panik, Para & Dox e Arkana); Téa e Joey usam os retratos de Teana e Jono, que são
do disco. Para trocar um, ponha um PNG com o mesmo nome em
`mods/grande-torneio/portraits/`. `retratos.py` refaz os originais.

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
2. **As 722 caem de alguém do disco**, mesmo com o mod dos rivais desligado e sem
   precisar do Duel Master K. No disco, 82 cartas não caem de ninguém.
3. **A chance segue a raridade**, dentro dos limites da tabela abaixo.
4. **Adversários do mesmo degrau valem o mesmo.** Entre os cinco magos, e entre os
   cinco grão-magos, a diferença de valor dos prêmios é de no máximo 10%.
5. **A dificuldade só sobe**, em degraus de 35 a 110 pontos de força.

### Raridade

| Raridade | Monstros | Magias (exemplos) | Cartas | Vitórias para sair uma vez* |
| --- | --- | --- | --: | --- |
| comum | até 999 | terrenos, Sparks, Hinotama | 223 | 12 a 48 |
| incomum | 1000 a 1599 | equipamentos comuns, Stop Defense | 263 | 16 a 50 |
| rara | 1600 a 1999 | Spellbinding Circle, Elegant Egotist | 127 | 24 a 54 |
| super | 2000 a 2399 | Dark Hole, Metalmorph, rituais comuns | 64 | 41 a 93 |
| ultra | 2400 a 2899 | Raigeki, Megamorph, Widespread Ruin | 34 | 64 a 93 |
| lendária | 2900 ou mais | Ultimate Dragon, Gate Guardian Ritual | 11 | 98 a 137 |

A faixa de um monstro vem do maior entre o ATK e 62% da DEF.

\* Em média, com nota S/A, **uma carta por vitória** e no melhor adversário para
aquela carta. **Cartas por vitória** (o launcher ou Jogo > Cartas por vitória)
divide a conta: com 3, uma lendária de 108 vitórias sai em 36; com 5, em 22. Os
níveis de dificuldade mais altos também ajudam: ver [Sorte](dificuldade.md#sorte).

É média, não garantia: metade das vezes a carta chega antes de 70% desse número, e
uma vez em cada vinte demora mais que o triplo.

### Onde estão as lendárias

| Carta | Quem dá | 1 em |
| --- | --- | --: |
| Cosmo Queen | Guardian Neku | 98 |
| Gate Guardian (e o ritual) | Labyrinth Mage | 98 |
| Metalzoa | Guardian Sebek | 98 |
| Ultimate Dragon (ritual) | Seto 2nd | 98 |
| Blue-eyes Ultimate Dragon | Kaiba | 108 |
| Meteor B. Dragon | Joey Wheeler | 108 |
| Blue-eyes White Dragon | Kaiba | 114 |
| Perfectly Ultimate Great Moth | High Mage Anubisius | 114 |
| B. Skull Dragon | DarkNite | 137 |
| Black Luster Soldier | DarkNite | 137 |

### O Meadow Mage

No disco, uma vitória S/A POW contra o Meadow Mage dá uma super rara ou melhor em
**11,1%** das vezes; os outros quatro magos do mesmo degrau dão de 0,3% a 2,7%.
Era sempre melhor repetir o Meadow Mage do que seguir em frente.

Agora os cinco dão de 9% a 11%, cada um com as cartas do seu tema, e os prêmios
melhoram conforme o adversário fica mais difícil: 1% nos aldeões, 12% no Joey, 22%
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

Depois:

```sh
python3 tools/pc/torneio/gerar.py              # refaz os dois mods e confere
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

Os textos podem ser uma lista para todos os idiomas ou um objeto por idioma; falta
um, vale o inglês. O código está em `src/pc/free_duel/rivals.c`, e o teste, em
`tests/pc/rivals_test.c`.

## De onde vieram as ideias

Os números saíram do estudo de outras versões do jogo: a [base de dados do Mod
13](https://github.com/Gabmelom/forbidden-memories-mod13-db), o Mod 15, o FM
Arrange (5 cartas por duelo) e o Rebalanced Mod. Delas vieram a ideia de escadas de
raridade, a de tornar todas as cartas acessíveis e a de rivais do anime no
torneio. Decks, prêmios, falas e retratos daqui foram feitos para esta edição.

## O que já foi visto e o que falta

As somas, as chances e a curva foram conferidas por programa. O torneio também foi
**jogado inteiro no programa de verdade**, com um disco de mentira
(`tools/pc/torneio/testes/disco_de_mentira.py`): os dados que o projeto publica, sem
as figuras, os sons e as cenas da história. Nele:

- os 18 duelos vieram na ordem certa, e perder um encerra o jogo;
- salvar na loja, fechar, abrir e carregar cai no adversário certo (visto depois
  de 1, 2, 5 e 12 vitórias), e um jogo novo começa do primeiro;
- os rivais novos aparecem na segunda página do Duelo Livre (R1) depois de
  enfrentados, e antes disso ficam trancados;
- em 863 vitórias seguidas, com 1, 3 ou 5 cartas cada, não veio nenhuma carta fora
  da lista do adversário.

As três primeiras foram repetidas com os programas de dentro dos quatro pacotes de
computador, e o aplicativo do Android jogou os 18 duelos num celular virtual, com os
mesmos 34.642 quadros do computador. Salvar o estado no meio de um duelo e tocar um
replay dão a mesma partida, quadro a quadro.

Para repetir, depois de mexer no torneio (uns 20 segundos; é o teste
`pc_torneio_jogado` do ctest):

```sh
python3 tools/pc/build_game32.py
python3 tools/pc/torneio/testes/jogar.py
```

**Falta jogar com o disco**: as cenas da história entre um duelo e outro, o tamanho
das falas na caixa de texto e os retratos na tela.
