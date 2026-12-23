# Guia da tradução para o português do Brasil

O texto-fonte é `languages/en-eu.txt`; `languages/es.txt` serve só de
referência de layout (como cabe texto latino em cada caixa). O formato está em
`notes/translation.md`, seções "The listing" e "Letters".

## Regras

- Português do Brasil natural, tom de anime/RPG dos anos 2000. Traduza o
  sentido, não palavra por palavra.
- Mantenha cada linha `[ID ...]`, `{:L...}`, `@bank` e `#` exatamente como está,
  na mesma ordem. Mantenha cada código `{...}` sem mudar os números, junto das
  palavras a que pertence. `{call L125A}` é o nome do jogador.
- Quebre as linhas onde cabem: diálogo com até 32 letras por linha e 3 linhas
  por caixa (depois `{page}`); texto de carta com até 20 letras por linha e no
  máximo 8 linhas. Menus: não passe da largura da linha original em inglês
  quando ela for curta (rótulos de tela), e nunca mude o número de linhas de um
  menu com `{choice}`.
- Pode acrescentar ou tirar um `{page}` se precisar, nunca outro código.
- Acentos funcionam (á â ã à é ê í ó ô õ ú ç). Use só esses e a pontuação
  comum. Aspas de opção de menu: `«Assim»`.
- Espaços no começo de linha dos menus são alinhamento: preserve.
- Sem travessão longo; use vírgula, ponto ou reticências.

## Glossário

| Inglês | Português |
|---|---|
| duel / duelist | duelo / duelista |
| deck | deck |
| card shop | loja de cartas |
| Millennium Item / Puzzle / Key / Scales / Ring / Eye / Necklace / Rod | Item / Enigma / Chave / Balança / Anel / Olho / Colar / Cetro do Milênio |
| High Mage / Low Mage | Sumo Mago / Mago |
| Ocean, Forest, Mountain, Desert, Meadow Mage | Mago do Oceano, da Floresta, da Montanha, do Deserto, da Campina |
| Labyrinth Mage / Mage Soldier | Mago do Labirinto / Mago Soldado |
| Guardian Sebek / Neku | Guardião Sebek / Neku |
| Guardian Star | Estrela Guardiã |
| Sun Moon Mercury Venus Mars Jupiter Saturn Uranus Neptune Pluto | Sol Lua Mercúrio Vênus Marte Júpiter Saturno Urano Netuno Plutão |
| Forbidden Ruins / Vast Shrine / Shrine of Glory | Ruínas Proibidas / Grande Santuário / Santuário da Glória |
| Pharaoh's Palace / Dueling Grounds | Palácio do Faraó / Arena de Duelos |
| Preliminary Match #1 / Match #1 of the Finals | Preliminar nº 1 / Final nº 1 |
| Quarterfinal / Semifinal / Final | Quartas de final / Semifinal / Final |
| trunk / library / password | baú / biblioteca / senha |
| Build Deck / Free Duel / Options / Save | Montar Deck / Duelo Livre / Opções / Salvar |
| starchips | starchips |
| ATK / DEF / LP | ATK / DEF / LP |
| fusion / equip / ritual / trap / magic | fusão / equipamento / ritual / armadilha / magia |

Nomes de personagens e de cartas ficam em inglês (Simon Muran, Heishin, Seto,
Teana, Jono, Kaiba, Bakura, Dark Magician...).

Tipos de monstro em texto corrido: Dragão, Mago, Zumbi, Guerreiro,
Besta-Guerreira, Besta, Besta Alada, Demônio, Fada, Inseto, Dinossauro, Réptil,
Peixe, Serpente Marinha, Máquina, Trovão, Aqua, Piro, Rocha, Planta.
