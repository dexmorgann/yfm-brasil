"""Quem é quem: tema, força e cartas de assinatura de cada adversário.

Este é o arquivo para mexer quando quiser mudar um adversário; depois rode
`python3 tools/pc/torneio/gerar.py`, que refaz os mods e confere as regras
(notes/torneio.md). Os nomes de cartas são os do jogo
(notes/card-catalog.csv).

Campos de um adversário:
  forca    ATK esperado do monstro mais forte numa mão de cinco cartas, que é o
           que a IA joga: é a curva de dificuldade (no jogo original: Rex 844,
           Weevil 1407, Shadi 756, Kaiba 1957, Nitemare 3065). Dela sai também
           a etapa dos prêmios (gerar.py, ETAPAS): quanto mais fraco, mais
           difícil é ganhar as cartas boas
  teto     maior ATK fora da lista de ases
  tipos    tipos do deck, com peso (1 = normal)
  ases     cartas de assinatura e o peso delas no deck (de 2048)
  magias   magias, equipamentos, armadilhas e rituais, com peso
  fracao   fração do deck que são magias
  faz      os rituais que ele faz de verdade num duelo, com o peso no deck
           (90 são umas duas cópias); os que só estão em `magias` são prêmio.
           Sem os tributos no deck, a carta só ocupa a mão dele
           (notes/rituais.md)
  fixas    os ases que ficam com o peso escrito: os outros aparecem mais, ou
           menos, até o deck chegar à força pedida
  parceiras  as cartas simples que podem entrar para dar ao deck as suas
           fusões; sem isso, qualquer uma do jogo

E dos que não são do disco (RIVAIS e HISTORIA):
  copia    o adversário do disco que empresta o que falta: o modo de jogar e a
           etapa da dificuldade
  rosto    de onde sai o retrato, sempre do disco do jogador: um personagem que
           ele já tem ("dialog", "duelist") ou a carta de assinatura ("card"),
           com outras cores se for o caso. Um PNG na pasta `portraits` do
           jogador, com o nome da chave, entra no lugar (notes/torneio.md)
  libera   as condições para aparecer no Duelo Livre; sem isso, aparece depois
           de vencido na história
"""

# A marca do save que diz que o Mage Soldier, o primeiro da volta ao Egito, já
# está no Duelo Livre: quem é forte demais para antes disso espera por ela.
VOLTA_AO_EGITO = 0x6E0 + 18
TERRENOS = {"Forest": 330, "Wasteland": 331, "Mountain": 332, "Sogen": 333, "Umi": 334, "Yami": 335}
# As cinco vencem juntas qualquer duelo: só entram no deck de quem as tem entre os ases.
EXODIA = ("Exodia the Forbidden", "Right Leg of the Forbidden One", "Left Leg of the Forbidden One",
          "Right Arm of the Forbidden One", "Left Arm of the Forbidden One")

# --- os 39 do jogo ---------------------------------------------------------
JOGO = {
    "Simon Muran": dict(
        forca=440, teto=480, fracao=0.07,
        tipos={"Spellcaster": 1, "Rock": .8, "Fairy": .6, "Fiend": .5, "Aqua": .5},
        ases={"Exodia the Forbidden": 2, "Right Leg of the Forbidden One": 10, "Left Leg of the Forbidden One": 10,
              "Right Arm of the Forbidden One": 10, "Left Arm of the Forbidden One": 10, "Mystic Lamp": 60,
              "Skull Servant": 60, "Kuriboh": 60},
        magias={"Red Medicine": 3, "Sparks": 3, "Cursebreaker": 1}),
    "Teana": dict(
        forca=560, teto=640, fracao=0.10,
        tipos={"Fairy": 1.4, "Spellcaster": 1, "Plant": .5, "Winged Beast": .4},
        ases={"Mystical Elf": 26, "Spirit of the Harp": 20, "Magician of Faith": 60, "Petit Angel": 60,
              "Dancing Elf": 60, "Wing Egg Elf": 50, "Fairy's Gift": 6, "Goddess of Whim": 20},
        magias={"Dian Keto the Cure Master": .3, "Red Medicine": 4, "Elf's Light": 1, "Sogen": 2, "Cursebreaker": 1}),
    "Jono": dict(
        forca=610, teto=740, fracao=0.09,
        tipos={"Warrior": 1.4, "Beast": .8, "Dragon": .6, "Beast-Warrior": .8},
        ases={"Time Wizard": 26, "Baby Dragon": 20, "Battle Warrior": 60, "Petit Dragon": 60, "Greenkappa": 40,
              "Mountain Warrior": 40, "Hungry Burger": 3},
        magias={"Kunai with Chain": 1, "Legendary Sword": 1, "Sparks": 3, "Hamburger Recipe": 1, "Sogen": 2}),
    "Villager 1": dict(
        forca=700, teto=800, fracao=0.09,
        tipos={"Plant": 1.4, "Insect": 1.2, "Beast": .5},
        ases={"Rose Spectre of Dunn": 3, "Hane-Hane": 50, "Muka Muka": 40, "Laughing Flower": 30, "Barrel Lily": 10, "Man-eater Bug": 40},
        magias={"Forest": 4, "Vile Germs": 1, "Red Medicine": 2, "Sparks": 2}),
    "Villager 2": dict(
        forca=775, teto=880, fracao=0.10,
        tipos={"Aqua": 1.4, "Fish": 1.2, "Reptile": .6, "Thunder": .5},
        ases={"Man-eating Black Shark": 3, "Penguin Soldier": 40, "White Dolphin": 40, "Enchanting Mermaid": 16, "Catapult Turtle": 16,
              "Star Boy": 40},
        magias={"Umi": 4, "Steel Shell": 1, "Hinotama": 2, "Red Medicine": 1}),
    "Villager 3": dict(
        forca=840, teto=1000, fracao=0.10,
        tipos={"Zombie": 1.4, "Rock": 1.2, "Machine": .5, "Fiend": .4},
        ases={"Stone D.": 3, "Armored Zombie": 14, "Dragon Zombie": 8, "The Wandering Doomed": 40, "Three-legged Zombies": 24,
              "Morphing Jar": 30},
        magias={"Wasteland": 4, "Violet Crystal": 1, "Hinotama": 2, "Stop Defense": 1}),
    "Seto": dict(
        forca=910, teto=1600, fracao=0.13,
        tipos={"Dragon": 1.2, "Fiend": 1.2, "Machine": .6, "Beast-Warrior": .8},
        ases={"Gaia the Fierce Knight": 8, "La Jinn the Mystical Genie": 14, "Battle Ox": 20,
              "Ryu-kishin Powered": 24, "Ryu-kishin": 60, "Hitotsu-me Giant": 50, "Saggi the Dark Clown": 30},
        magias={"Yami": 3, "Malevolent Nuzzler": 1, "Dark Energy": 1, "Dark-piercing Light": 1, "Hinotama": 2,
                "Dark Hole": .5}),
    "Heishin": dict(
        forca=2690, teto=2900, fracao=0.18,
        tipos={"Fiend": 1, "Dragon": 1, "Spellcaster": 1, "Machine": .7, "Warrior": .6, "Aqua": .5, "Thunder": .5},
        ases={"Meteor B. Dragon": 24, "Perfectly Ultimate Great Moth": 18, "B. Skull Dragon": 20,
              "Cosmo Queen": 26, "Skull Knight": 30, "Dark Magician": 30, "Summoned Skull": 34,
              "Twin-headed Thunder Dragon": 30, "Zera The Mant": 20},
        magias={"Raigeki": 1, "Dark Hole": 1.5, "Swords of Revealing Light": 1, "Yami": 1.5, "Megamorph": 1,
                "Widespread Ruin": 1, "Zera Ritual": .6, "Cosmo Queen's Prayer": .6, "Shadow Spell": 1}),
    # --- torneio KaibaCorp (os rivais entram entre eles) ---
    "Rex Raptor": dict(
        forca=965, teto=1250, fracao=0.10,
        tipos={"Dinosaur": 2.2, "Dragon": 1, "Reptile": 1, "Beast": .5},
        ases={"Bracchio-raidus": 4, "Two-headed King Rex": 26, "Uraby": 30, "Sword Arm of Dragon": 14, "Megazowler": 9,
              "Crawling Dragon #2": 26, "Trakadon": 36, "Mammoth Graveyard": 36, "Serpent Night Dragon": 3},
        magias={"Raise Body Heat": 2, "Wasteland": 3, "Dragon Treasure": 1, "Revived of Serpent Night Dragon": .6,
                "Hinotama": 1.5, "Invigoration": 1}),
    "Weevil Underwood": dict(
        forca=1130, teto=1650, fracao=0.13,
        tipos={"Insect": 2.4, "Plant": 1, "Beast": .4},
        ases={"Hercules Beetle": 30, "Kwagar Hercules": 14, "Larvae Moth": 24, "Petit Moth": 20, "Kattapillar": 20,
              "Cocoon of Evolution": 24, "Great Moth": 5, "Perfectly Ultimate Great Moth": 1, "Jirai Gumo": 8,
              "Javelin Beetle": 2, "Dungeon Worm": 14, "Kuwagata α": 36, "Basic Insect": 30},
        magias={"Insect Armor with Laser Cannon": 2, "Laser Cannon Armor": 1.5, "Forest": 3, "Vile Germs": 1,
                "Eradicating Aerosol": .6, "Javelin Beetle Pact": .6, "House of Adhesive Tape": 1}),
    "Mai Valentine": dict(
        forca=1285, teto=1700, fracao=0.17,
        tipos={"Winged Beast": 2.2, "Fairy": 1, "Warrior": .5},
        ases={"Crimson Sunbird": 3, "Punished Eagle": 4, "Monstrous Bird": 5, "Harpie Lady": 44, "Harpie Lady Sisters": 14, "Harpie's Pet Dragon": 8, "Beautiful Headhuntress": 14,
              "Dragoness the Wicked Knight": 24, "Sonic Maid": 24, "Succubus Knight": 12},
        magias={"Elegant Egotist": 1.5, "Mountain": 3, "Follow Wind": 2, "Electro-whip": 1.5, "Cyber Shield": 1.5,
                "Harpie's Feather Duster": .5, "House of Adhesive Tape": 1, "Silver Bow and Arrow": 1}),
    "Bandit Keith": dict(
        forca=1430, teto=1850, fracao=0.16,
        tipos={"Machine": 2.4, "Fiend": .5, "Rock": .4},
        ases={"Zoa": 6, "Metalzoa": 1.5, "Launcher Spider": 9, "Pendulum Machine": 20, "Mechanicalchacer": 22,
              "Machine King": 8, "Ground Attacker Bugroth": 30, "Metal Dragon": 16, "Giga-tech Wolf": 30},
        magias={"Machine Conversion Factory": 2, "Metalmorph": .7, "Wasteland": 1.5, "Laser Cannon Armor": 1,
                "Invisible Wire": 1, "Eatgaboon": 1, "Stop Defense": 1.5, "Stain Storm": .6}),
    "Shadi": dict(
        forca=1565, teto=1850, fracao=0.18,
        tipos={"Fairy": 1.6, "Rock": 1.4, "Spellcaster": 1, "Warrior": .4},
        ases={"Mystical Sand": 5, "Firewing Pegasus": 4, "Millennium Golem": 14, "Millennium Shield": 20, "Gyakutenno Megami": 18, "Orion the Battle King": 18,
              "Giant Soldier of Stone": 34, "The Statue of Easter Island": 24, "Sengenjin": 3, "Maha Vailo": 24},
        magias={"Curse of Millennium Shield": .8, "Revival of Sennen Genjin": .6, "Silver Bow and Arrow": 1.5,
                "Soul of the Pure": 1, "Sogen": 1.5, "Spellbinding Circle": 1, "Breath of Light": .6,
                "Bright Castle": 1, "Cursebreaker": 1}),
    "Yami Bakura": dict(
        forca=1685, teto=1950, fracao=0.18,
        tipos={"Fiend": 1.8, "Zombie": 1.8, "Spellcaster": .4},
        ases={"Chakra": 2, "Pumpking the King of Ghosts": 18, "Dokurorider": 12, "Dark Elf": 16, "Soul Hunter": 9, "Ushi Oni": 9,
              "Psycho-Puppet": 5, "Great Mammoth of Goldfine": 9, "Dark Chimera": 26},
        magias={"Yami": 2.5, "Sword of Dark Destruction": 1.5, "Dark Energy": 1.5, "Black Pendant": 1.5,
                "Revival of Skeleton Rider": .6, "Puppet Ritual": .6, "Eternal Rest": .6, "Goblin Fan": 1,
                "Bad Reaction to Simochi": 1, "Shadow Spell": .8}),
    "Pegasus": dict(
        forca=1795, teto=2000, fracao=0.22,
        tipos={"Spellcaster": 1.3, "Fiend": 1, "Dragon": .8, "Fairy": .8, "Reptile": .8, "Beast": .6, "Fish": .5},
        ases={"Dark Elf": 14, "Bickuribox": 14, "Parrot Dragon": 20, "Toon Alligator": 40, "Dark Rabbit": 40,
              "Illusionist Faceless Mage": 40, "Mask of Shine & Dark": 5, "Man-eating Black Shark": 12,
              "Gemini Elf": 18, "Ryu-kishin Powered": 24, "Musician King": 20},
        magias={"Contruct of Mask": .7, "Dragon Capture Jar": .8, "Black Pendant": 1.5, "Mystical Moon": 1.5,
                "Megamorph": .7, "Bear Trap": 1, "Reverse Trap": 1, "Yami": 1, "Goblin's Secret Remedy": 1,
                "Book of Secret Arts": 1.5}),
    "Isis": dict(
        forca=1900, teto=2000, fracao=0.21,
        tipos={"Aqua": 1.7, "Sea Serpent": 1.6, "Fairy": 1, "Thunder": .5},
        ases={"Aqua Dragon": 12, "Roaring Ocean Snake": 14, "Suijin": 6, "Fortress Whale": 4, "Turtle Bird": 18,
              "Sea King Dragon": 14, "Crab Turtle": 3, "Twin-headed Thunder Dragon": 4, "Kairyu-shin": 20,
              "Gyakutenno Megami": 20},
        magias={"Umi": 2.5, "Power of Kaishin": 1.5, "Steel Shell": 1.2, "Dian Keto the Cure Master": .8,
                "Turtle Oath": .6, "Fortress Whale's Oath": .6, "Swords of Revealing Light": .5,
                "Widespread Ruin": .5, "Horn of Light": 1.2}),
    "Kaiba": dict(
        forca=2010, teto=2100, fracao=0.20,
        tipos={"Dragon": 1.9, "Beast-Warrior": .9, "Machine": .9, "Fiend": .9, "Dinosaur": .4},
        ases={"Blue-eyes White Dragon": 12, "Kaiser Dragon": 14, "Seiyaryu": 6, "Battle Ox": 26,
              "La Jinn the Mystical Genie": 24, "Judge Man": 14, "Gaia the Fierce Knight": 9, "Rude Kaiser": 20,
              "Blue-eyes Ultimate Dragon": 1, "Swordstalker": 14},
        magias={"Crush Card": .6, "Dragon Treasure": 2, "Mountain": 1.5, "Malevolent Nuzzler": 1.2,
                "Ultimate Dragon": .4, "Acid Trap Hole": .8, "Goblin's Secret Remedy": .8, "Megamorph": .5,
                "Dark-piercing Light": 1}),
    # --- de volta ao Egito ---
    "Mage Soldier": dict(
        forca=1780, teto=1900, fracao=0.14,
        tipos={"Spellcaster": 1.6, "Warrior": 1.3, "Machine": .4},
        ases={"Swordstalker": 10, "Empress Judge": 5, "Dark Elf": 14, "Ancient Elf": 30, "Celtic Guardian": 30, "Judge Man": 6, "Zanki": 24,
              "Karbonala Warrior": 24},
        magias={"Book of Secret Arts": 2, "Legendary Sword": 1.5, "Yami": 1.5, "Winged Trumpeter": 1,
                "Fake Trap": 1, "Warrior Elimination": .6, "Final Flame": 1.2}),
    "Jono 2nd": dict(
        forca=1900, teto=2000, fracao=0.17,
        tipos={"Warrior": 1.8, "Dragon": 1, "Beast-Warrior": 1, "Beast": .5},
        ases={"Red-eyes B. Dragon": 9, "Flame Swordsman": 20, "Giltia the D. Knight": 20, "Swamp Battleguard": 20,
              "Lava Battleguard": 24, "Thousand Dragon": 6, "Axe Raider": 26, "Meteor Dragon": 12,
              "Meteor B. Dragon": 1.5, "Hungry Burger": 6},
        magias={"Salamandra": 2, "Axe of Despair": 1.5, "Kunai with Chain": 1.5, "Legendary Sword": 1,
                "Hamburger Recipe": 1, "Sogen": 1.5, "Fake Trap": 1, "Tremendous Fire": .5}),
    "Teana 2nd": dict(
        forca=1840, teto=2050, fracao=0.19,
        tipos={"Fairy": 2.2, "Spellcaster": 1.3, "Winged Beast": .5},
        ases={"Dark Elf": 16, "Firewing Pegasus": 12, "Mask of Shine & Dark": 8, "Gyakutenno Megami": 24, "Dark Witch": 24, "Orion the Battle King": 24, "Doma The Angel of Silence": 28,
              "Performance of Sword": 7, "Shining Friendship": 30, "Winged Egg of New Life": 24, "LaMoon": 24,
              "Mystical Elf": 16},
        magias={"Commencement Dance": .8, "Elf's Light": 2, "Silver Bow and Arrow": 1.5, "Horn of Light": 1.2,
                "Dian Keto the Cure Master": .7, "Mooyan Curry": 1.5, "Soul of the Pure": 1, "Sogen": 1}),
    # Os cinco Magos dos santuários valem o mesmo: nenhum é o "melhor farm".
    "Ocean Mage": dict(
        forca=1960, teto=2050, fracao=0.18,
        tipos={"Aqua": 1.5, "Fish": 1.8, "Sea Serpent": 1.5, "Thunder": .6},
        ases={"Sea King Dragon": 14, "Deepsea Shark": 18, "Man-eating Black Shark": 14, "Kairyu-shin": 20,
              "Fortress Whale": 4, "7 Colored Fish": 24, "Aqua Dragon": 6, "Roaring Ocean Snake": 10},
        magias={"Umi": 4, "Power of Kaishin": 2, "Steel Shell": 1.5, "Fortress Whale's Oath": .7,
                "Goblin Fan": 1, "Ookazi": .8, "Goblin's Secret Remedy": 1}),
    "Forest Mage": dict(
        forca=1960, teto=2050, fracao=0.18,
        tipos={"Insect": 1.3, "Plant": 1.6, "Beast": 1.3, "Beast-Warrior": 1.3},
        ases={"Rose Spectre of Dunn": 14, "Garvas": 14, "Rabid Horseman": 14, "Super War-lion": 4,
              "Queen of Autumn Leaves": 24, "Ancient One of the Deep Forest": 20, "Flower Wolf": 24,
              "Jirai Gumo": 10},
        magias={"Forest": 4, "Beast Fangs": 2, "Vile Germs": 1.5, "Horn of the Unicorn": 1.5, "War-lion Ritual": .7,
                "Bear Trap": 1, "Laser Cannon Armor": 1, "Stop Defense": 1}),
    "Mountain Mage": dict(
        forca=1960, teto=2050, fracao=0.18,
        tipos={"Dragon": 1.6, "Winged Beast": 1.6, "Thunder": 1.3},
        ases={"Curse of Dragon": 14, "Punished Eagle": 12, "B. Dragon Jungle King": 12, "Crimson Sunbird": 6,
              "Yamadron": 24, "Sky Dragon": 18, "Kaminari Attack": 18, "Monstrous Bird": 14, "Thunder Dragon": 30},
        magias={"Mountain": 4, "Dragon Treasure": 2, "Follow Wind": 1.5, "Yamadron Ritual": .8,
                "Invisible Wire": 1, "Cyber Shield": 1, "Ookazi": .8}),
    "Desert Mage": dict(
        forca=1960, teto=2050, fracao=0.18,
        tipos={"Rock": 1.6, "Zombie": 1.4, "Dinosaur": 1.6, "Pyro": .6},
        ases={"Flame Cerebrus": 9, "Bracchio-raidus": 10, "Great Mammoth of Goldfine": 10, "Mystical Sand": 14, "Stone D.": 14,
              "Millennium Golem": 14, "Pragtical": 18, "Megazowler": 20, "Skelgon": 24, "Vermillion Sparrow": 16},
        magias={"Wasteland": 4, "Violet Crystal": 2, "Raise Body Heat": 1.5, "Revival of Sennen Genjin": .7,
                "Acid Trap Hole": .8, "Invigoration": 1.5, "Eatgaboon": 1, "Eternal Draught": .8}),
    "Meadow Mage": dict(
        forca=1960, teto=2050, fracao=0.18,
        tipos={"Warrior": 1.8, "Beast-Warrior": 1.3, "Beast": .5},
        ases={"Judge Man": 10, "Empress Judge": 12, "Swordstalker": 14, "Rabid Horseman": 14,
              "Gaia the Fierce Knight": 6, "Warrior of Tradition": 18, "Performance of Sword": 8, "Garoozis": 22,
              "Beautiful Beast Trainer": 22, "Dark Magician": 3, "Meteor B. Dragon": 1},
        magias={"Sogen": 4, "Axe of Despair": 2, "Legendary Sword": 2, "Garma Sword Oath": .7, "Beast Fangs": 1,
                "Goblin Fan": 1, "Kunai with Chain": 1}),
    # Os cinco Sumos Magos também valem o mesmo entre si.
    "High Mage Secmeton": dict(
        forca=2200, teto=2350, fracao=0.20,
        tipos={"Aqua": 1.6, "Fish": 1.5, "Sea Serpent": 1.8, "Thunder": .7},
        ases={"Serpent Night Dragon": 9, "Suijin": 9, "Crab Turtle": 7, "Fortress Whale": 9, "Aqua Dragon": 16, "Roaring Ocean Snake": 20,
              "Sea King Dragon": 20, "Turtle Bird": 24, "Twin-headed Thunder Dragon": 6},
        magias={"Umi": 4, "Power of Kaishin": 2, "Turtle Oath": .7, "Widespread Ruin": .7, "Dark Hole": .8,
                "Dian Keto the Cure Master": .7, "Fortress Whale's Oath": .6, "Tremendous Fire": .5}),
    "High Mage Anubisius": dict(
        forca=2200, teto=2350, fracao=0.20,
        tipos={"Insect": 1.6, "Plant": 1.2, "Beast": 1.6, "Beast-Warrior": 1.4},
        ases={"Perfectly Ultimate Great Moth": 5, "Great Moth": 9, "Javelin Beetle": 9, "Super War-lion": 10,
              "Firewing Pegasus": 12, "Jirai Gumo": 14, "Nekogal #2": 24, "Rose Spectre of Dunn": 20,
              "Sengenjin": 4},
        magias={"Forest": 4, "Beast Fangs": 2, "Insect Armor with Laser Cannon": 1.5, "War-lion Ritual": .7,
                "Javelin Beetle Pact": .7, "Widespread Ruin": .6, "Horn of the Unicorn": 1, "Raigeki": .4,
                "Eradicating Aerosol": .4}),
    "High Mage Atenza": dict(
        forca=2200, teto=2350, fracao=0.20,
        tipos={"Dragon": 1.8, "Winged Beast": 1.4, "Thunder": 1.4},
        ases={"B. Skull Dragon": 4, "Twin-headed Thunder Dragon": 9, "Gaia the Dragon Champion": 8,
              "Tri-horned Dragon": 5, "Thousand Dragon": 10, "Sanga of the Thunder": 6, "Crimson Sunbird": 14,
              "Seiyaryu": 8, "Mikazukinoyaiba": 12, "Red-eyes B. Dragon": 7},
        magias={"Revived of Serpent Night Dragon": 1, "Mountain": 4, "Dragon Treasure": 2, "Curse of Tri-Horned Dragon": .7, "Swords of Revealing Light": .6,
                "Follow Wind": 1, "Widespread Ruin": .6, "Dragon Capture Jar": .5, "Tremendous Fire": .5}),
    "High Mage Martis": dict(
        forca=2200, teto=2350, fracao=0.20,
        tipos={"Rock": 1.4, "Zombie": 1.3, "Dinosaur": 1.5, "Fiend": .9, "Pyro": .6},
        ases={"Sengenjin": 7, "Summoned Skull": 9, "Skull Knight": 6, "Dokurorider": 24, "Bracchio-raidus": 16,
              "Great Mammoth of Goldfine": 16, "Chakra": 6, "Kazejin": 7, "Flame Cerebrus": 16},
        magias={"Wasteland": 4, "Violet Crystal": 1.5, "Revival of Sennen Genjin": .7, "Revival of Skeleton Rider": .7,
                "Crush Card": .5, "Acid Trap Hole": 1, "Megamorph": .5, "Resurrection of Chakra": .6,
                "Eternal Draught": .6}),
    "High Mage Kepura": dict(
        forca=2200, teto=2350, fracao=0.20,
        tipos={"Warrior": 1.9, "Beast-Warrior": 1.2, "Fairy": .6},
        ases={"Black Luster Soldier": 4, "Garma Sword": 7, "Skull Guardian": 12, "Gaia the Dragon Champion": 7,
              "Gate Guardian": 2, "Judge Man": 16, "Empress Judge": 16, "Gaia the Fierce Knight": 14,
              "Swordstalker": 20},
        magias={"Sogen": 4, "Axe of Despair": 2, "Black Luster Ritual": .6, "Garma Sword Oath": .7,
                "Novox's Prayer": .7, "Winged Trumpeter": 1, "Widespread Ruin": .5, "Metalmorph": .5}),
    "Labyrinth Mage": dict(
        forca=2330, teto=2400, fracao=0.20,
        tipos={"Warrior": 1, "Machine": 1.2, "Thunder": 1.2, "Rock": 1, "Insect": .5},
        ases={"Gate Guardian": 4, "Sanga of the Thunder": 9, "Kazejin": 10, "Suijin": 9, "Labyrinth Tank": 14,
              "Labyrinth Wall": 26, "Wall Shadow": 26, "Dungeon Worm": 24, "Jirai Gumo": 18, "Monster Tamer": 22,
              "Guardian of the Labyrinth": 16},
        magias={"Novox's Prayer": 1, "Magical Labyrinth": 2, "Gate Guardian Ritual": .6, "Shadow Spell": 1, "Spellbinding Circle": 1,
                "Acid Trap Hole": 1, "Widespread Ruin": .6, "Dark Hole": .8, "Stain Storm": .5, "Megamorph": .4}),
    "Seto 2nd": dict(
        forca=2530, teto=2650, fracao=0.22,
        tipos={"Dragon": 1.7, "Warrior": 1, "Machine": .9, "Fiend": .8, "Spellcaster": .5},
        ases={"Blue-eyes White Dragon": 14, "Gate Guardian": 5, "Gaia the Dragon Champion": 18, "Kaiser Dragon": 24,
              "Seiyaryu": 20, "Dark Magician": 14, "Gaia the Fierce Knight": 22, "Judge Man": 24,
              "Launcher Spider": 18},
        magias={"Dragon Treasure": 2, "Mountain": 1.5, "Raigeki": .5, "Crush Card": .5, "Megamorph": .8,
                "Widespread Ruin": .8, "Ultimate Dragon": .4, "Axe of Despair": 1.5, "Bright Castle": 1}),
    "Guardian Sebek": dict(
        forca=2480, teto=2600, fracao=0.21,
        tipos={"Machine": 1.8, "Reptile": 1.4, "Fiend": .8, "Dinosaur": .8},
        ases={"Metalzoa": 7, "Zoa": 16, "Labyrinth Tank": 18, "Super War-lion": 14, "Machine King": 22,
              "Launcher Spider": 20, "Emperor of the Land and Sea": 24, "Fiend's Mirror": 14},
        magias={"Metalmorph": .8, "Machine Conversion Factory": 1.5, "Beastry Mirror Ritual": .7, "Yami": 1,
                "Widespread Ruin": .8, "Dark Hole": .8, "Megamorph": .7, "Reverse Trap": 1.6}),
    "Guardian Neku": dict(
        forca=2520, teto=2600, fracao=0.22,
        tipos={"Spellcaster": 1.6, "Fiend": 1.4, "Zombie": .8},
        ases={"Skull Knight": 12, "Dark Magician": 14, "Summoned Skull": 16, "Chakra": 12, "Soul Hunter": 22,
              "Ushi Oni": 22, "Kazejin": 14, "Dragon Seeker": 22, "Cosmo Queen": 4},
        magias={"Yami": 1.5, "Book of Secret Arts": 1, "Resurrection of Chakra": .7, "Shadow Spell": 1,
                "Raigeki": .5, "Widespread Ruin": .7, "Sword of Dark Destruction": 1, "Swords of Revealing Light": .6,
                "Dragon Capture Jar": 2}),
    "Heishin 2nd": dict(
        forca=2700, teto=2800, fracao=0.25,
        tipos={"Spellcaster": 1.2, "Fiend": 1.3, "Dragon": 1, "Warrior": .7, "Machine": .6},
        ases={"Cosmo Queen": 12, "Skull Knight": 18, "Zera The Mant": 14, "Gate Guardian": 6, "Meteor B. Dragon": 8,
              "B. Skull Dragon": 8, "Dark Magician": 20, "Summoned Skull": 20, "Metalzoa": 8, "Bickuribox": 22},
        magias={"Zera Ritual": .7, "Cosmo Queen's Prayer": .7, "Raigeki": .7, "Dark Hole": 1, "Yami": .8,
                "Megamorph": 1, "Widespread Ruin": 1, "Crush Card": .5, "Harpie's Feather Duster": .5,
                "Dragon Capture Jar": 2.2}),
    "Seto 3rd": dict(
        forca=2860, teto=2900, fracao=0.24,
        tipos={"Dragon": 1.8, "Warrior": .8, "Machine": .8, "Fiend": .8, "Thunder": .6},
        ases={"Blue-eyes Ultimate Dragon": 9, "Blue-eyes White Dragon": 60, "Gate Guardian": 8,
              "Meteor B. Dragon": 16, "B. Skull Dragon": 24, "Tri-horned Dragon": 50, "Gaia the Dragon Champion": 60,
              "Twin-headed Thunder Dragon": 60, "Black Luster Soldier": 16},
        magias={"Ultimate Dragon": .8, "Raigeki": .7, "Dragon Treasure": 2, "Megamorph": 1, "Widespread Ruin": 1,
                "Crush Card": 1, "Gate Guardian Ritual": .4, "Curse of Tri-Horned Dragon": .5,
                "Harpie's Feather Duster": .5, "Dragon Capture Jar": 2}),
    "DarkNite": dict(
        forca=2900, teto=2900, fracao=0.30,
        tipos={"Spellcaster": 1.5, "Fiend": 1.6, "Warrior": .7, "Dragon": .7},
        ases={"Cosmo Queen": 70, "Magician of Black Chaos": 60, "Mask of Shine & Dark": 16, "Zera The Mant": 60,
              "Black Luster Soldier": 34, "Skull Knight": 60, "Meteor B. Dragon": 16, "B. Skull Dragon": 26,
              "Garma Sword": 40, "Gate Guardian": 10},
        magias={"Dark Magic Ritual": .7, "Raigeki": 1, "Dark Hole": 1.2, "Yami": .8, "Megamorph": 1,
                "Widespread Ruin": 1.2, "Swords of Revealing Light": .8, "Black Luster Ritual": .6,
                "Harpie's Feather Duster": .6, "Contruct of Mask": .5, "Shadow Spell": 1,
                "Dragon Capture Jar": 1.5}),
    "Nitemare": dict(
        forca=3020, teto=3000, fracao=0.16,
        tipos={"Fiend": 1.3, "Dragon": 1.3, "Spellcaster": 1, "Warrior": .9, "Machine": .8, "Insect": .5, "Aqua": .5,
               "Thunder": .5},
        ases={"Blue-eyes Ultimate Dragon": 9, "Gate Guardian": 16, "Perfectly Ultimate Great Moth": 20,
              "Meteor B. Dragon": 26, "B. Skull Dragon": 36, "Blue-eyes White Dragon": 40, "Black Luster Soldier": 40,
              "Metalzoa": 40, "Cosmo Queen": 50, "Tri-horned Dragon": 60, "Magician of Black Chaos": 60,
              "Zera The Mant": 60},
        magias={"Raigeki": 1, "Megamorph": 1, "Widespread Ruin": 1, "Dark Magic Ritual": .5,
                "Harpie's Feather Duster": .7, "Crush Card": .7, "Dragon Capture Jar": 2}),
}

# Duel Master K joga com o deck do próprio jogador; os prêmios dele são uma
# vitrine com um pouco de tudo que é raro.
VITRINE = "Duel Master K"

# --- os 9 rivais novos -----------------------------------------------------
# `antes` é o adversário do torneio que vem logo depois do rival; `copia` é
# de quem ele herda o que não diz (o jogo lê do disco a partir desse).
RIVAIS = {
    "mokuba": dict(
        nome="Mokuba Kaiba", antes="Rex Raptor", copia="Seto", forca=880, teto=1300, fracao=0.09,
        rosto={"duelist": "Kaiba", "saturation": 45, "light": 92},
        tipos={"Fiend": 1.2, "Machine": 1, "Beast": 1, "Beast-Warrior": 1},
        ases={"Kaiser Dragon": 2, "Saggi the Dark Clown": 50, "Ryu-kishin": 50, "Hitotsu-me Giant": 40, "Battle Ox": 9,
              "Kuriboh": 30, "Cyber-Stein": 24, "La Jinn the Mystical Genie": 4, "Giant Rat": 14,
              "Kaibaman": 40, "Nimble Momonga": 10},
        magias={"Crush Card": .3, "Sparks": 2, "Red Medicine": 2, "Stop Defense": 1, "Yami": 1.5}),
    "tea": dict(
        nome="Téa Gardner", antes="Weevil Underwood", copia="Teana", forca=1050, teto=1500, fracao=0.14,
        rosto={"duelist": "Teana"},
        tipos={"Fairy": 2, "Spellcaster": 1.2, "Winged Beast": .5},
        ases={"Firewing Pegasus": 3, "Shining Friendship": 40, "Dark Witch": 9, "Fairy's Gift": 30, "Maha Vailo": 16, "Petit Angel": 30,
              "Happy Lover": 36, "Water Omotics": 26, "Magician of Faith": 24, "Spirit of the Harp": 24,
              "Shining Angel": 24, "Dark Magician Girl": 2,
              "Winged Kuriboh": 30, "Silent Magician LV4": 16},
        magias={"Swords of Revealing Light": .3, "Dian Keto the Cure Master": .5, "Elf's Light": 2, "Red Medicine": 2, "Soul of the Pure": 1, "Mooyan Curry": 1.5, "Horn of Light": 1,
                "Sogen": 1.5}),
    "bonz": dict(
        nome="Bonz", antes="Mai Valentine", copia="Villager 3", forca=1210, teto=1650, fracao=0.14,
        rosto={"card": "Pumpking the King of Ghosts"},
        tipos={"Zombie": 2.4, "Fiend": .8},
        ases={"Ushi Oni": 3, "Soul Hunter": 2, "Armored Zombie": 40, "Dragon Zombie": 36, "Clown Zombie": 40, "Pumpking the King of Ghosts": 10,
              "The Snake Hair": 30, "Crass Clown": 26, "Great Mammoth of Goldfine": 3, "Dokurorider": 5, "Pyramid Turtle": 30,
              "Spirit Reaper": 34},
        magias={"Violet Crystal": 2, "Yami": 2, "Eatgaboon": 1, "Hinotama": 1.5, "Goblin Fan": .8,
                "Black Pendant": 1}),
    "mako": dict(
        nome="Mako Tsunami", antes="Bandit Keith", copia="Ocean Mage", forca=1360, teto=1800, fracao=0.16,
        rosto={"card": "High Tide Gyojin"},
        tipos={"Fish": 2, "Aqua": 1.3, "Sea Serpent": 1.8},
        ases={"Sea King Dragon": 5, "Aqua Dragon": 3, "Great White": 30, "7 Colored Fish": 18, "Kairyu-shin": 18, "Jellyfish": 36, "Fortress Whale": 4,
              "Deepsea Shark": 12, "Man-eating Black Shark": 8, "Amphibious Bugroth": 18, "Spike Seadra": 26, "The Legendary Fisherman": 10, "Cure Mermaid": 22,
              "Nimble Angler": 26, "Gigobyte": 22},
        fixas=("The Legendary Fisherman", "Kairyu-shin", "Jellyfish", "Nimble Angler", "Gigobyte"),
        magias={"Umi": 4, "Power of Kaishin": 1.5, "Steel Shell": 1.5, "Fortress Whale's Oath": .7,
                "Goblin's Secret Remedy": 1, "Bear Trap": .8}),
    "espa-roba": dict(
        nome="Espa Roba", antes="Shadi", copia="Bandit Keith", forca=1500, teto=1850, fracao=0.17,
        rosto={"card": "Jinzo #7"},
        tipos={"Machine": 2, "Thunder": 1.2, "Warrior": .5},
        ases={"Launcher Spider": 5, "Cyber Soldier": 30, "Giant Mech-soldier": 22, "Mechanicalchacer": 18, "Machine King": 10,
              "Royal Guard": 14, "Oscillo Hero": 30, "Labyrinth Tank": 4, "Cyber Commander": 30,
              "Holograh": 24, "Jinzo": 10, "UFO Turtle": 24,
              "Ancient Gear": 26},
        fixas=("Jinzo", "Cyber Commander", "Machine King", "Ancient Gear"),
        magias={"Megamorph": .5, "Machine Conversion Factory": 1.5, "Electro-whip": 1.5, "Reverse Trap": 1.2,
                "Fake Trap": 1.2, "Invisible Wire": 1, "Cyber Shield": 1, "Dark-piercing Light": 1.2,
                "7 Completed": .8}),
    "panik": dict(
        nome="Panik", antes="Yami Bakura", copia="Mage Soldier", forca=1625, teto=1900, fracao=0.20,
        rosto={"card": "King of Yamimakai"},
        tipos={"Fiend": 2.2, "Zombie": .7, "Spellcaster": .5},
        ases={"Fiend's Mirror": 4, "Castle of Dark Illusions": 40, "King of Yamimakai": 14, "Reaper of the Cards": 36, "Barox": 36,
              "Metal Guardian": 36, "Dark Chimera": 24, "Air Eater": 8, "Dragon Seeker": 7, "Giant Germ": 24,
              "Newdoria": 26},
        magias={"Yami": 4, "Swords of Revealing Light": .6, "Sword of Dark Destruction": 1.5, "Dark Energy": 1.2,
                "Invisible Wire": 1, "Shadow Spell": .8, "Stop Defense": 1.2, "Beastry Mirror Ritual": .5}),
    "para-e-dox": dict(
        nome="Para & Dox", antes="Pegasus", copia="Labyrinth Mage", forca=1740, teto=1950, fracao=0.18,
        rosto={"card": "Gate Guardian"},
        tipos={"Warrior": 1.2, "Insect": 1, "Thunder": 1.2, "Rock": 1, "Machine": .7},
        ases={"Labyrinth Wall": 30, "Wall Shadow": 24, "Jirai Gumo": 12, "Dungeon Worm": 22, "Monster Tamer": 20,
              "Guardian of the Labyrinth": 20, "Labyrinth Tank": 7, "Sanga of the Thunder": 3, "Kazejin": 3,
              "Suijin": 3, "Gate Guardian": 1},
        magias={"Magical Labyrinth": 2.5, "Gate Guardian Ritual": .5, "Acid Trap Hole": .8, "Spellbinding Circle": 1,
                "House of Adhesive Tape": 1, "Laser Cannon Armor": 1, "Umi": 1}),
    "arkana": dict(
        nome="Arkana", antes="Isis", copia="High Mage Martis", forca=1850, teto=2000, fracao=0.22,
        rosto={"card": "Dark Magician", "hue": 80},
        tipos={"Spellcaster": 2.4, "Fiend": .7, "Warrior": .4},
        ases={"Dark Magician": 8, "Illusionist Faceless Mage": 36, "Dark Elf": 18, "Gemini Elf": 20,
              "Skull Knight": 3, "Musician King": 24, "Mask of Shine & Dark": 5, "Rogue Doll": 30,
              "Magician of Black Chaos": 1, "Apprentice Magician": 20},
        magias={"Dark Magic Ritual": .5, "Spellbinding Circle": 1.2, "Shadow Spell": 1, "Book of Secret Arts": 2,
                "Yami": 2, "Bear Trap": 1, "Bad Reaction to Simochi": 1, "Dark Hole": .6, "Contruct of Mask": .5}),
    "joey": dict(
        nome="Joey Wheeler", antes="Kaiba", copia="Jono", forca=1955, teto=2050, fracao=0.18,
        rosto={"dialog": "0x4B"},
        tipos={"Warrior": 2, "Beast-Warrior": 1.2, "Dragon": 1},
        ases={"Red-eyes B. Dragon": 8, "Flame Swordsman": 24, "Axe Raider": 26, "Baby Dragon": 18, "Time Wizard": 16,
              "Thousand Dragon": 7, "Garoozis": 24, "Rude Kaiser": 24, "Swordstalker": 14, "Hungry Burger": 8,
              "Judge Man": 10, "Meteor B. Dragon": 1, "Gearfried the Iron Knight": 14,
              "Panther Warrior": 8, "Rocket Warrior": 20,
              "Black Dragon's Chick": 20},
        magias={"Salamandra": 2, "Kunai with Chain": 1.5, "Legendary Sword": 1.5, "Hamburger Recipe": 1,
                "Fake Trap": 1.2, "Sogen": 2, "Bright Castle": .7, "Tremendous Fire": .5,
                "Fusion Sword Murasame Blade": .8}),
}

# --- a história e o Duelo Livre ----------------------------------------------
# Quem as cenas novas (cenas.py, roteiro.txt) põem no caminho, na ordem em
# que aparecem, e as versões que só o Duelo Livre tem. Os que se repetem são
# versões do mesmo personagem, cada uma com o baralho da época.
MANA = {"card": "Witch's Apprentice", "saturation": 130, "light": 115}
HISTORIA = {
    # O Egito, antes do golpe
    "mana": dict(
        nome="Mana", rosto=MANA, copia="Jono", forca=765, teto=900, fracao=0.10,
        tipos={"Spellcaster": 2, "Fairy": .7, "Beast": .4},
        ases={"Apprentice Magician": 60, "Witch's Apprentice": 50, "Magician of Faith": 40, "Angelwitch": 30,
              "Mystic Lamp": 30, "Lady of Faith": 14, "White Magical Hat": 14, "Kuriboh": 20,
              "Dark Magician Girl": 1.5,
              "Silent Magician LV4": 6, "Winged Kuriboh": 34},
        fixas=("Apprentice Magician", "Witch's Apprentice", "Mystic Lamp", "Winged Kuriboh"),
        magias={"Book of Secret Arts": 2, "Yami": 1.5, "Red Medicine": 2, "Sparks": 2, "Goblin's Secret Remedy": .6}),
    "isis-sacerdotisa": dict(
        nome={"en": "Priestess Isis", "pt": "Sacerdotisa Isis"}, rosto={"duelist": "Isis"}, copia="Teana",
        forca=740, teto=900, fracao=0.11,
        tipos={"Fairy": 1.8, "Spellcaster": .7, "Aqua": .6},
        ases={"Hourglass of Life": 40, "Hourglass of Courage": 24, "Weather Control": 40, "Tenderness": 40,
              "Mystical Elf": 26, "Goddess with the Third Eye": 12, "Shining Angel": 6, "Wing Egg Elf": 30,
              "Winged Kuriboh": 34, "Gigobyte": 34},
        fixas=("Mystical Elf", "Hourglass of Life", "Weather Control", "Winged Kuriboh", "Gigobyte"),
        magias={"Elf's Light": 2, "Soul of the Pure": .6, "Red Medicine": 3, "Sogen": 2, "Mooyan Curry": 2}),
    "mahad": dict(
        nome="Mahad", rosto={"card": "Dark Magician"}, copia="Villager 3", forca=870, teto=1250, 
        fracao=0.13,
        tipos={"Spellcaster": 2.2, "Rock": .4, "Fiend": .4},
        ases={"Masked Sorcerer": 40, "Ancient Sorcerer": 30, "Djinn the Watcher of the Wind": 30, "Akakieisu": 30,
              "Illusionist Faceless Mage": 14, "Aqua Madoor": 14, "Eldeen": 30, "Dryad": 12, "Rogue Doll": 5,
              "Silent Magician LV4": 16, "Dandylion": 20},
        fixas=("Masked Sorcerer", "Illusionist Faceless Mage", "Eldeen", "Silent Magician LV4", "Dandylion"),
        magias={"Book of Secret Arts": 2, "Spellbinding Circle": .8, "Yami": 2, "Shadow Spell": .5,
                "Eternal Rest": .6, "Cursebreaker": 1}),
    "bakura-ladrao": dict(
        nome={"en": "Bakura the Thief", "pt": "Bakura, o Ladrão"},
        rosto={"duelist": "Yami Bakura", "saturation": 120, "light": 85}, copia="Seto", forca=935, teto=1350,
        fracao=0.13,
        tipos={"Zombie": 1.6, "Fiend": 1.4, "Warrior": .4},
        ases={"The Bewitching Phantom Thief": 40, "Burglar": 40, "Pyramid Turtle": 14, "Giant Germ": 18,
              "Armed Ninja": 20, "Doron": 30, "Dark Assailant": 16, "Vishwar Randi": 24, "Skull Stalker": 24,
              "Spirit Reaper": 40, "Newdoria": 16},
        magias={"Dark Energy": 1.5, "Yami": 2, "Violet Crystal": 1.5, "Stop Defense": 1, "Wasteland": 1.5,
                "Black Pendant": 1}),
    # O torneio da KaibaCorp
    "solomon": dict(
        nome="Solomon Muto", rosto={"duelist": "Simon Muran"}, copia="Simon Muran", forca=845, teto=1150, 
        fracao=0.10,
        tipos={"Spellcaster": 1, "Rock": 1, "Fairy": .6, "Machine": .5, "Zombie": .3},
        ases={"Exodia the Forbidden": 30, "Right Leg of the Forbidden One": 30, "Left Leg of the Forbidden One": 30,
              "Right Arm of the Forbidden One": 30, "Left Arm of the Forbidden One": 30, "Mystical Elf": 20,
              "Ancient Elf": 8, "Giant Soldier of Stone": 8, "Ancient Jar": 30, "Ancient Brain": 20,
              "Ancient Sorcerer": 16, "Mystic Lamp": 24, "Ancient Tree of Enlightenment": 30, "Time Wizard": 10,
              "Dandylion": 26, "Ancient Gear": 34},
        fixas=(*EXODIA, "Dandylion", "Ancient Gear"),
        magias={"Red Medicine": 2, "Dian Keto the Cure Master": .3, "Cursebreaker": 1, "Hinotama": 1.5, "Sogen": 1.5}),
    "joey-reino": dict(
        nome={"en": "Joey (Kingdom)", "pt": "Joey (Reino)"}, rosto={"dialog": "0x4B"}, copia="Bandit Keith",
        forca=1395, teto=1750, fracao=0.14,
        tipos={"Warrior": 2, "Beast-Warrior": 1.2, "Dragon": .6, "Rock": .3},
        ases={"Masaki the Legendary Swordsman": 40, "Kojikocy": 30, "Axe Raider": 24, "Garoozis": 10, "Tiger Axe": 30,
              "Karbonala Warrior": 24, "Battle Warrior": 20, "Baby Dragon": 26, "Time Wizard": 20,
              "Flame Swordsman": 8, "Swamp Battleguard": 8, "Lava Battleguard": 14, "Rock Ogre Grotto #1": 14,
              "Rocket Warrior": 14, "Red-eyes B. Dragon": 2, "Thousand Dragon": 2,
              "Black Dragon's Chick": 26, "Nimble Momonga": 22},
        magias={"Kunai with Chain": 1.5, "Salamandra": 1.2, "Legendary Sword": 1.5, "Sogen": 2, "Sparks": 1,
                "Reverse Trap": .8, "Fake Trap": 1}),
    "yugi": dict(
        nome="Yugi Muto", rosto={"dialog": "0x49"}, copia="Shadi", forca=1655, teto=1850, fracao=0.17,
        tipos={"Spellcaster": 1.2, "Fiend": 1, "Dragon": 1, "Beast": .6, "Beast-Warrior": .6, "Warrior": .8},
        ases={"Dark Magician": 16, "Summoned Skull": 14, "Celtic Guardian": 30, "Gaia the Fierce Knight": 14,
              "Curse of Dragon": 10, "Feral Imp": 30, "Beaver Warrior": 24, "Winged Dragon #1": 26, "Silver Fang": 20,
              "Mystical Elf": 20, "Mammoth Graveyard": 20, "Giant Soldier of Stone": 24, "Kuriboh": 20,
              "Gaia the Dragon Champion": 1.5, "Magician of Black Chaos": .7,
              "Winged Kuriboh": 20, "Silent Swordsman LV3": 24, "Silent Magician LV4": 22},
        fixas=("Dark Magician", "Summoned Skull", "Gaia the Fierce Knight", "Kuriboh"),
        magias={"Horn of the Unicorn": 1.5, "Book of Secret Arts": 1.5, "Swords of Revealing Light": .7,
                "Spellbinding Circle": 1, "Dark Hole": .5, "Black Luster Ritual": .4, "Dark Magic Ritual": .4,
                "Mystical Moon": 1, "Yami": 1.5}),
    # De volta ao Egito
    "shada": dict(
        nome="Shada", rosto={"duelist": "Shadi", "light": 88}, copia="Mage Soldier", forca=1830, teto=1950, 
        fracao=0.17,
        tipos={"Fairy": 1.6, "Rock": 1.4, "Fiend": .5, "Warrior": .5},
        ases={"Millennium Golem": 14, "Millennium Shield": 16, "Mystical Sand": 7, "Guardian of the Throne Room": 18,
              "Protector of the Throne": 16, "Gyakutenno Megami": 18, "Orion the Battle King": 20,
              "Firewing Pegasus": 5, "Stone D.": 8, "Shining Angel": 20, "Chakra": 3,
              "Mystical Beast of Serket": 3},
        magias={"Curse of Millennium Shield": .8, "Bright Castle": 1, "Silver Bow and Arrow": 1.5,
                "Winged Trumpeter": .8, "Sogen": 1.5, "Soul of the Pure": 1, "Eternal Rest": .6,
                "Spellbinding Circle": 1, "Horn of Light": 1}),
    "mana-maga": dict(
        nome={"en": "Mana the Magician", "pt": "Mana, a Maga"}, rosto={**MANA, "hue": 340, "light": 100},
        copia="Teana 2nd", forca=1885, teto=2050, fracao=0.18,
        tipos={"Spellcaster": 2.2, "Fairy": 1, "Fiend": .3},
        ases={"Dark Magician Girl": 14, "Dark Elf": 16, "Gemini Elf": 20, "Maha Vailo": 24,
              "Maiden of the Moonlight": 24, "Musician King": 18, "Dark Magician": 4, "Apprentice Magician": 16,
              "Spirit of the Winds": 18, "Ill Witch": 24, "Firewing Pegasus": 4,
              "Silent Magician LV4": 24},
        magias={"Book of Secret Arts": 2, "Elf's Light": 1, "Swords of Revealing Light": .5, "Yami": 1.5,
                "Dian Keto the Cure Master": .7, "Bright Castle": .8, "Mooyan Curry": 1, "Spellbinding Circle": 1,
                "Draining Shield": .8}),
    "karim": dict(
        nome="Karim", rosto={"card": "Judge Man"}, copia="Jono 2nd", forca=1935, teto=2050, fracao=0.17,
        tipos={"Warrior": 2, "Rock": 1.2, "Beast-Warrior": .8},
        ases={"Judge Man": 14, "Empress Judge": 12, "The Judgement Hand": 30, "Performance of Sword": 14,
              "Swordstalker": 12, "Warrior of Tradition": 18, "Millennium Golem": 10, "Mystical Sand": 6,
              "Rabid Horseman": 10, "Skull Guardian": 7, "Marauding Captain": 16, "Black Luster Soldier": .8,
              "Garma Sword": 4},
        magias={"Legendary Sword": 1.5, "Axe of Despair": 1.2, "Invigoration": 1, "Sogen": 1.5,
                "Black Luster Ritual": .4, "Garma Sword Oath": .6, "Warrior Elimination": .5, "Reverse Trap": .8,
                "Cyber Shield": .8,
                "Fusion Sword Murasame Blade": 1}),
    # Os cinco que passaram pela porta que o príncipe deixou aberta: um à entrada de cada santuário, e cada um com o seu
    # jeito de jogar (as armadilhas, o mundo antigo, as máscaras, os equipamentos e o mar).
    "odion": dict(
        nome="Odion", rosto={"card": "Guardian of the Labyrinth"}, copia="High Mage Anubisius",
        forca=2090, teto=2200, fracao=0.28,
        tipos={"Rock": 1.5, "Reptile": 1.4, "Insect": 1, "Machine": .4},
        ases={"Mystical Beast of Serket": 16, "Launcher Spider": 14, "Javelin Beetle": 10, "Insect Queen": 12,
              "Jirai Gumo": 24, "Millennium Golem": 24, "Mystical Sand": 24, "Stone D.": 24,
              "Emperor of the Land and Sea": 14, "Dungeon Worm": 10, "Kwagar Hercules": 14, "Trap Master": 20,
              "Guardian of the Labyrinth": 16, "Giant Scorpion of the Tundra": 20, "Nightmare Scorpion": 14},
        fixas=("Trap Master", "Guardian of the Labyrinth", "Giant Scorpion of the Tundra", "Nightmare Scorpion"),
        parceiras=("Protector of the Throne", "Invader of the Throne", "Kuwagata α"),
        magias={"Acid Trap Hole": 2.4, "Widespread Ruin": 1.8, "Magic Cylinder": 1.4, "Reverse Trap": 1,
                "Invisible Wire": .8, "Draining Shield": .6, "Fake Trap": .5, "Bear Trap": .5,
                "Spellbinding Circle": .6, "Swords of Revealing Light": .6, "Wasteland": .8}),
    "noah": dict(
        nome="Noah Kaiba", rosto={"duelist": "Kaiba", "hue": 150, "light": 118}, copia="High Mage Atenza",
        forca=2090, teto=2200, fracao=0.18,
        tipos={"Fairy": 2.2, "Dinosaur": 1.1, "Spellcaster": .5, "Beast": .5},
        ases={"Shinato, King of a Higher Plane": 2, "Shining Angel": 120, "Sengenjin": 12, "Kaiser Dragon": 18,
              "Bracchio-raidus": 24, "Firewing Pegasus": 18, "Rabid Horseman": 16, "Garvas": 18,
              "Gyakutenno Megami": 26, "Dark Witch": 26, "Orion the Battle King": 24, "Megazowler": 18,
              "Doma The Angel of Silence": 20, "Gilasaurus": 24, "Ocubeam": 14},
        fixas=("Shinato, King of a Higher Plane", "Shining Angel", "Gilasaurus"),
        parceiras=("Fusionist", "Mystical Sheep #2"), faz={"Shinato's Ark": 130},
        magias={"Elf's Light": 1.5, "Horn of Light": 1.2, "Shine Palace": 1, "Silver Bow and Arrow": 1,
                "Soul of the Pure": 1, "Dian Keto the Cure Master": .7, "Breath of Light": .6,
                "Swords of Revealing Light": .5, "Enemy Controller": .5, "Ritual Weapon": .4, "Raigeki": .3}),
    "rafael": dict(
        nome="Rafael", rosto={"card": "Celtic Guardian"}, copia="High Mage Kepura",
        forca=2150, teto=2150, fracao=0.28,
        tipos={"Warrior": 1.6, "Fairy": 1.2, "Winged Beast": 1, "Rock": .4},
        ases={"Guardian Eatos": 14, "Skull Guardian": 16, "Judge Man": 18, "Punished Eagle": 18,
              "Gyakutenno Megami": 22, "Orion the Battle King": 24, "Gaia the Fierce Knight": 12, "Swordstalker": 14,
              "Firewing Pegasus": 8, "Guardian of the Throne Room": 14, "Celtic Guardian": 50, "Millennium Shield": 24},
        fixas=("Celtic Guardian", "Millennium Shield"), parceiras=("The Judgement Hand", "Mavelus"),
        magias={"Fusion Sword Murasame Blade": 1.2, "Shine Palace": 1.2, "Legendary Sword": 1.6,
                "Silver Bow and Arrow": 1.6, "Horn of Light": 1.2, "Winged Trumpeter": 1.2, "Axe of Despair": 1.2,
                "Cyber Shield": 1, "Bright Castle": .8, "Swords of Revealing Light": .5, "Draining Shield": .6,
                "Dian Keto the Cure Master": .5, "Curse of Millennium Shield": .5}),
    "marik": dict(
        nome="Marik", rosto={"card": "Sectarian of Secrets", "saturation": 115}, copia="High Mage Martis",
        forca=2180, teto=2200, fracao=0.20,
        tipos={"Fiend": 2, "Zombie": 1.2, "Spellcaster": .4},
        ases={"The Masked Beast": 2, "Mask of Darkness": 130, "Dark Necrofear": 10, "Summoned Skull": 14,
              "Ushi Oni": 24, "Soul Hunter": 20, "King of Yamimakai": 22, "Air Eater": 20, "Mask of Shine & Dark": 20,
              "Fiend's Mirror": 16, "Newdoria": 40, "Masked Sorcerer": 24, "Giant Germ": 24, "Spirit Reaper": 16},
        fixas=("The Masked Beast", "Mask of Darkness", "Newdoria", "Masked Sorcerer", "Giant Germ", "Spirit Reaper"),
        parceiras=("Job-change Mirror",), faz={"Curse of the Masked Beast": 130},
        magias={"Yami": 2, "Dark Energy": 1.2, "Contruct of Mask": .8, "Malevolent Nuzzler": 1, "Shadow Spell": 1,
                "Dark Hole": .8, "Hammer Shot": .5, "Ritual Weapon": .4, "Crush Card": .4,
                "Bad Reaction to Simochi": .6}),
    "dartz": dict(
        nome="Dartz", rosto={"card": "Aqua Madoor", "light": 112}, copia="High Mage Secmeton",
        forca=2290, teto=2200, fracao=0.16,
        tipos={"Sea Serpent": 1.8, "Reptile": 1.4, "Aqua": 1.2, "Fiend": .4},
        ases={"Levia-Dragon - Daedalus": 20, "Suijin": 16, "Crab Turtle": 16, "Fortress Whale": 14,
              "Serpent Night Dragon": 8, "Aqua Dragon": 24, "Sea King Dragon": 24, "Roaring Ocean Snake": 26,
              "Man-eating Black Shark": 14, "Emperor of the Land and Sea": 16, "Kairyu-shin": 20, "Soul Hunter": 16,
              "Yormungarde": 30, "Aqua Madoor": 20},
        fixas=("Yormungarde", "Aqua Madoor"), parceiras=("Crass Clown",),
        magias={"Umi": 3, "Power of Kaishin": 2, "Steel Shell": 1, "Malevolent Nuzzler": 1, "Dark Hole": .8,
                "Shadow Spell": 1, "Revived of Serpent Night Dragon": .8, "Fortress Whale's Oath": .6,
                "Widespread Ruin": .6, "Crush Card": .4, "Draining Shield": .6}),
    "kisara": dict(
        nome="Kisara", rosto={"card": "Maiden of the Moonlight", "saturation": 35, "light": 125},
        copia="High Mage Secmeton", forca=2130, teto=2150, fracao=0.18,
        tipos={"Dragon": 2, "Fairy": 1.4, "Spellcaster": .4},
        ases={"Blue-eyes White Dragon": 10, "Luster Dragon": 26, "Seiyaryu": 8, "Kaiser Dragon": 12,
              "Fairy Dragon": 24, "LaMoon": 20, "Maiden of the Moonlight": 24, "Shining Friendship": 20,
              "Masked Dragon": 24, "Curse of Dragon": 12, "Serpent Night Dragon": 7, "Sky Dragon": 20,
              "Blue-eyes Ultimate Dragon": .7,
              "Shinato, King of a Higher Plane": 1.5, "Shining Angel": 20},
        magias={"Dragon Treasure": 2, "Mountain": 2, "Elf's Light": 1, "Breath of Light": .6,
                "Swords of Revealing Light": .6, "Ultimate Dragon": .4, "Dian Keto the Cure Master": .7,
                "Horn of Light": 1,
                "Shine Palace": 1, "Shinato's Ark": .6}),
    "rei-dos-ladroes": dict(
        nome={"en": "Thief King Bakura", "pt": "Rei dos Ladrões"},
        rosto={"duelist": "Yami Bakura", "hue": 330, "saturation": 130, "light": 78}, copia="High Mage Anubisius",
        forca=2230, teto=2250, fracao=0.18,
        tipos={"Fiend": 2, "Zombie": 1.6},
        ases={"Dark Necrofear": 10, "Summoned Skull": 12, "Chakra": 10, "Great Mammoth of Goldfine": 18,
              "Soul Hunter": 18, "Ushi Oni": 18, "Zoa": 5, "Bickuribox": 12, "Dokurorider": 18, "Pyramid Turtle": 16,
              "Giant Germ": 16, "Psycho-Puppet": 16, "Dragon Seeker": 14,
              "Dark Master - Zorc": 12, "Newdoria": 16},
        faz={"Contract with the Dark Master": 90},
        magias={"Yami": 2.5, "Dark Energy": 1.5, "Sword of Dark Destruction": 1.5, "Dark Hole": .8, "Black Pendant": 1,
                "Resurrection of Chakra": .6, "Bad Reaction to Simochi": .8, "Crush Card": .4, "Shadow Spell": .8,
                "Contract with the Dark Master": .7}),
    "mahad-mago": dict(
        nome={"en": "Mahad, Dark Mage", "pt": "Mahad, Mago Negro"}, rosto={"card": "Dark Magician", "light": 115},
        copia="High Mage Martis", forca=2290, teto=2200, fracao=0.18,
        tipos={"Spellcaster": 2.6, "Fiend": .6, "Warrior": .3},
        ases={"Dark Magician": 28, "Magician of Black Chaos": 3, "Skull Knight": 10, "Mask of Shine & Dark": 18,
              "Dark Elf": 20, "Dark Magician Girl": 9, "Kazejin": 8, "Cosmo Queen": 4, "Gemini Elf": 20,
              "Illusionist Faceless Mage": 20},
        magias={"Book of Secret Arts": 2, "Dark Magic Ritual": .5, "Yami": 1.5, "Spellbinding Circle": 1,
                "Shadow Spell": 1, "Swords of Revealing Light": .5, "Malevolent Nuzzler": 1.2, "Dark Hole": .7,
                "Ritual Weapon": .4, "Magic Cylinder": .3}),
    "yami-yugi": dict(
        nome="Yami Yugi", rosto={"dialog": "0x49", "saturation": 125, "light": 85}, copia="Labyrinth Mage", forca=2420,
        teto=2300, fracao=0.18,
        tipos={"Spellcaster": 1.5, "Warrior": 1.5, "Fiend": 1, "Dragon": .6},
        ases={"Dark Magician": 24, "Dark Magician Girl": 12, "Buster Blader": 12, "Black Luster Soldier": 5,
              "Magician of Black Chaos": 5, "Summoned Skull": 18, "Gaia the Fierce Knight": 16,
              "Gaia the Dragon Champion": 8, "Queen's Knight": 24, "King's Knight": 24, "Jack's Knight": 18,
              "Kuriboh": 16, "Curse of Dragon": 14, "Celtic Guardian": 14,
              "Dark Paladin": 24, "Silent Swordsman LV3": 14},
        magias={"Swords of Revealing Light": .8, "Black Luster Ritual": .6, "Dark Magic Ritual": .6,
                "Book of Secret Arts": 1.5, "Legendary Sword": 1.5, "Spellbinding Circle": 1, "Dark Hole": .8,
                "Horn of the Unicorn": 1.2, "Raigeki": .3,
                "Magic Cylinder": .4}),
    "aknadin": dict(
        nome="Aknadin", rosto={"card": "Ancient Sorcerer"}, copia="Guardian Sebek", forca=2440, teto=2350, 
        fracao=0.18,
        tipos={"Fiend": 1.6, "Spellcaster": 1.6, "Zombie": .6},
        ases={"Zera The Mant": 8, "Skull Knight": 14, "Cosmo Queen": 8, "Zoa": 14, "Chakra": 16, "Fiend's Mirror": 20,
              "Air Eater": 16, "Summoned Skull": 14, "Dark Necrofear": 8, "Necrolancer the Timelord": 10,
              "King of Yamimakai": 20, "B. Skull Dragon": 3,
              "The Masked Beast": 5, "Dark Master - Zorc": 10, "Mask of Darkness": 90},
        faz={"Curse of the Masked Beast": 90},
        magias={"Zera Ritual": .6, "Cosmo Queen's Prayer": .5, "Beastry Mirror Ritual": .6, "Yami": 2,
                "Dark Energy": 1.2, "Dark Hole": .8, "Crush Card": .4, "Malevolent Nuzzler": 1.2, "Shadow Spell": 1,
                "Contruct of Mask": .5,
                "Contract with the Dark Master": .6, "Ritual Weapon": .4, "Hammer Shot": .4}),
    # Só no Duelo Livre: quem treina bastante contra um deles os encontra
    "mai-batalha": dict(
        nome={"en": "Mai (Battle City)", "pt": "Mai (Batalha)"}, rosto={"duelist": "Mai Valentine", "saturation": 115},
        copia="Isis", forca=1980, teto=2050, fracao=0.18,
        libera={"beat": "Mai Valentine", "wins": 5, "story": VOLTA_AO_EGITO},
        tipos={"Winged Beast": 2, "Warrior": 1, "Fairy": .4},
        ases={"Harpie Lady": 24, "Harpie Lady Sisters": 30, "Harpie's Pet Dragon": 24, "Amazoness Swords Woman": 30,
              "Punished Eagle": 14, "Crimson Sunbird": 12, "Monstrous Bird": 18, "Sonic Bird": 20,
              "Beautiful Headhuntress": 18, "Empress Judge": 10, "Dragoness the Wicked Knight": 16,
              "Harpie Girl": 18},
        magias={"Elegant Egotist": 1.5, "Mountain": 2.5, "Follow Wind": 1.5, "Electro-whip": 1.2, "Cyber Shield": 1.5,
                "Harpie's Feather Duster": .6, "Shadow Spell": 1, "Mooyan Curry": .8}),
    "joey-batalha": dict(
        nome={"en": "Joey (Battle City)", "pt": "Joey (Batalha)"}, rosto={"dialog": "0x4B", "saturation": 120},
        copia="Kaiba", forca=2140, teto=2100, fracao=0.17,
        libera={"beat": "joey", "wins": 3, "story": VOLTA_AO_EGITO},
        tipos={"Warrior": 2, "Beast-Warrior": 1, "Dragon": .6},
        ases={"Jinzo": 14, "Panther Warrior": 24, "Gearfried the Iron Knight": 26, "Rocket Warrior": 22,
              "The Legendary Fisherman": 20, "Insect Queen": 6, "Red-eyes B. Dragon": 16, "Time Wizard": 14,
              "Baby Dragon": 12, "Thousand Dragon": 10, "Flame Swordsman": 18, "Giltia the D. Knight": 16,
              "Axe Raider": 14, "Marauding Captain": 14},
        magias={"Salamandra": 1.5, "Kunai with Chain": 1.2, "Legendary Sword": 1.5, "Axe of Despair": 1, "Sogen": 1.5,
                "Fake Trap": 1, "Metalmorph": .6, "Megamorph": .4,
                "Fusion Sword Murasame Blade": 1}),
    "kaiba-batalha": dict(
        nome={"en": "Kaiba (Battle City)", "pt": "Kaiba (Batalha)"}, rosto={"duelist": "Kaiba", "saturation": 115},
        copia="Seto 2nd", forca=2370, teto=2200, fracao=0.18,
        libera={"beat": "Kaiba", "wins": 5, "story": VOLTA_AO_EGITO},
        tipos={"Dragon": 1.8, "Beast-Warrior": 1, "Fiend": .8, "Machine": .8},
        ases={"Blue-eyes White Dragon": 24, "Blue-eyes Ultimate Dragon": 1.5, "Vorse Raider": 24, "Luster Dragon": 22,
              "Kaiser Dragon": 16, "Judge Man": 14, "La Jinn the Mystical Genie": 14, "Battle Ox": 12, "Seiyaryu": 10,
              "Swordstalker": 12, "Rude Kaiser": 14, "Saggi the Dark Clown": 8,
              "Kaibaman": 16},
        magias={"Crush Card": .8, "Dragon Treasure": 2, "Mountain": 1.5, "Ultimate Dragon": .5, "Megamorph": .5,
                "Malevolent Nuzzler": 1, "Raigeki": .3, "Shadow Spell": 1,
                "Enemy Controller": .8, "Shine Palace": .8}),
}

# As cartas novas que entram nos baralhos do disco: {adversário: {carta: peso,
# de 2048}}. Vão no mod das cartas, que assim pode ser desligado sozinho.
NOVAS_NO_JOGO = {
    "Simon Muran": {"Winged Kuriboh": 44, "Dandylion": 40, "Gigobyte": 30},
    "Teana": {"Apprentice Magician": 40, "Winged Kuriboh": 44, "Harpie Girl": 40},
    "Jono": {"Marauding Captain": 6, "Kaibaman": 44, "Black Dragon's Chick": 10},
    "Villager 1": {"Mystic Tomato": 4, "Dandylion": 50, "Nimble Momonga": 8},
    "Villager 2": {"Cure Mermaid": 4, "Nimble Angler": 50, "Gigobyte": 44},
    "Villager 3": {"Pyramid Turtle": 8, "Giant Germ": 24, "Spirit Reaper": 50, "Ancient Gear": 30},
    "Seto": {"Black Dragon's Chick": 44, "Kaibaman": 40, "Newdoria": 14},
    "Rex Raptor": {"Gilasaurus": 10, "Masked Dragon": 3, "Babycerasaurus": 44, "Black Dragon's Chick": 24},
    "Weevil Underwood": {"Insect Queen": 3, "Dandylion": 34},
    "Mai Valentine": {"Amazoness Swords Woman": 14, "Sonic Bird": 24, "Harpie Girl": 40},
    "Bandit Keith": {"Barrel Dragon": 3, "UFO Turtle": 24, "Ancient Gear": 40, "7 Completed": 12},
    "Shadi": {"Shining Angel": 22, "Silent Swordsman LV3": 20},
    "Yami Bakura": {"Dark Necrofear": 4, "Mystic Tomato": 24, "Giant Germ": 14, "Spirit Reaper": 24, "Newdoria": 24,
                    "Contract with the Dark Master": 90},
    "Pegasus": {"Dark Magician Girl": 4, "Silent Magician LV4": 24},
    "Isis": {"Cure Mermaid": 24, "Draining Shield": 6},
    "Kaiba": {"Vorse Raider": 14, "Luster Dragon": 12, "Kaibaman": 24, "Enemy Controller": 8},
    "Mage Soldier": {"Marauding Captain": 20, "Silent Swordsman LV3": 24},
    "Jono 2nd": {"Rocket Warrior": 18, "Gearfried the Iron Knight": 12, "Panther Warrior": 6, "Black Dragon's Chick": 16,
                 "Fusion Sword Murasame Blade": 12},
    "Teana 2nd": {"Dark Magician Girl": 6, "Shining Angel": 18, "Winged Kuriboh": 20, "Shine Palace": 12},
    "Ocean Mage": {"The Legendary Fisherman": 14, "Nimble Angler": 20, "Draining Shield": 8},
    "Forest Mage": {"Insect Queen": 8, "Mystic Tomato": 16, "Dandylion": 14, "Nimble Momonga": 14},
    "Mountain Mage": {"Luster Dragon": 14, "Sonic Bird": 14, "Harpie Girl": 20},
    "Desert Mage": {"Giant Rat": 16, "Gilasaurus": 16, "Babycerasaurus": 20},
    "Meadow Mage": {"Queen's Knight": 14, "King's Knight": 14, "Jack's Knight": 8, "Silent Swordsman LV3": 14,
                    "Fusion Sword Murasame Blade": 12},
    "High Mage Secmeton": {"Levia-Dragon - Daedalus": 12, "Draining Shield": 10},
    "High Mage Atenza": {"Guardian Eatos": 10},
    "High Mage Martis": {"Mystical Beast of Serket": 10, "Ritual Weapon": 6},
    "High Mage Kepura": {"Fusion Sword Murasame Blade": 14},
    "Labyrinth Mage": {"Levia-Dragon - Daedalus": 6, "Ritual Weapon": 8},
    # Cada um dos últimos tem a sua resposta a quem chega com três dragões de 3500 e todos os equipamentos em
    # cima de um (notes/torneio.md): Seto vira o mais forte para a defesa, Sebek devolve o golpe, Neku caça
    # dragões, Heishin destrói, DarkNite e Nitemare trazem o Dark Paladin.
    "Seto 2nd": {"Vorse Raider": 14, "Enemy Controller": 50, "Shine Palace": 12},
    "Guardian Sebek": {"Barrel Dragon": 40, "Mystical Beast of Serket": 12, "7 Completed": 16, "Magic Cylinder": 90},
    "Guardian Neku": {"Buster Blader": 60, "Dark Paladin": 26, "Guardian Eatos": 10},
    "Heishin 2nd": {"The Masked Beast": 8, "Curse of the Masked Beast": 6, "Hammer Shot": 60},
    "Seto 3rd": {"Shinato, King of a Higher Plane": 8, "Shinato's Ark": 6, "Enemy Controller": 60, "Magic Cylinder": 50},
    "DarkNite": {"Dark Paladin": 130, "Dark Master - Zorc": 20, "Contract with the Dark Master": 8, "Hammer Shot": 12},
    "Nitemare": {"Dark Paladin": 110, "Magic Cylinder": 40},
}

# A ordem em que o torneio é disputado: cada rival antes do seu adversário.
TORNEIO = ["Rex Raptor", "Weevil Underwood", "Mai Valentine", "Bandit Keith", "Shadi", "Yami Bakura", "Pegasus",
           "Isis", "Kaiba"]

# --- raridade ----------------------------------------------------------------
# Monstros: pela força (o maior entre ATK e 0,62 x DEF). Magias: pelo efeito.
FAIXAS = [("comum", 0), ("incomum", 1000), ("rara", 1600), ("super", 2000), ("ultra", 2400), ("lendaria", 2900)]
RARIDADE_MAGIA = {
    "comum": ["Forest", "Wasteland", "Mountain", "Sogen", "Umi", "Yami", "Sparks", "Hinotama", "Red Medicine",
              "Cursebreaker", "Mooyan Curry", "Magical Labyrinth"],
    "rara": ["Ookazi", "Soul of the Pure", "Spellbinding Circle", "Shadow Spell", "Warrior Elimination",
             "Eternal Rest", "Stain Storm", "Eradicating Aerosol", "Breath of Light", "Eternal Draught",
             "Dragon Capture Jar", "Bear Trap", "Invisible Wire", "Goblin Fan", "Bad Reaction to Simochi",
             "Reverse Trap",
             "Hamburger Recipe", "Commencement Dance", "Curse of Millennium Shield", "Yamadron Ritual",
             "Revival of Skeleton Rider", "Contruct of Mask", "Puppet Ritual"],
    "super": ["Bright Castle", "Dian Keto the Cure Master", "Tremendous Fire", "Acid Trap Hole", "Dark Hole", "War-lion Ritual",
              "Beastry Mirror Ritual", "Novox's Prayer", "Revived of Serpent Night Dragon", "Turtle Oath",
              "Resurrection of Chakra", "Javelin Beetle Pact", "Garma Sword Oath", "Fortress Whale's Oath",
              "Revival of Sennen Genjin", "Metalmorph"],
    "ultra": ["Raigeki", "Swords of Revealing Light", "Widespread Ruin", "Crush Card", "Megamorph",
              "Harpie's Feather Duster", "Zera Ritual", "Curse of Tri-Horned Dragon", "Cosmo Queen's Prayer",
              "Dark Magic Ritual", "Black Luster Ritual"],
    "lendaria": ["Ultimate Dragon", "Gate Guardian Ritual"],
}   # os outros equipamentos são raros, e o resto das magias (Stop Defense...), incomum
RARIDADE_FIXA = {"Exodia the Forbidden": "ultra", "Right Leg of the Forbidden One": "super",
                 "Left Leg of the Forbidden One": "super", "Right Arm of the Forbidden One": "super",
                 "Left Arm of the Forbidden One": "super", "Time Wizard": "incomum", "Magician of Faith": "incomum"}
