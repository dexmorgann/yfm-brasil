"""As cartas novas: algumas das gerações seguintes à do jogo.

`gerar.py` escreve daqui `mods/cartas-novas/mod.json`. Os nomes, o tipo, o
atributo, o nível, o ATK, a DEF e o que cada uma faz são os das cartas de
verdade, no que cabe nas regras deste jogo; os textos foram escritos para este
projeto. Nenhuma figura vem junto: cada carta pega emprestada a de uma carta
parecida do disco do jogador, em outras cores (notes/mais-cartas.md). Para pôr
outra, veja "Trocar a figura" nesse guia.

Campos de um monstro (`carta`):
  id       a chave dele nos jogos salvos: não mude depois de lançada
  base     a carta do disco com quem ele divide as fusões (mesmo tipo)
  figura   a carta do disco de quem é a figura e o modelo 3D, e as cores:
           giro do matiz em graus, saturação e luz em porcentagem
  efeitos  o que ele faz em campo (notes/more-cards.md, "Monster effects");
           quase nenhum tem

E de uma magia, armadilha, ritual ou equipamento (`feitico`):
  base       a carta do disco, do mesmo tipo, de que ela é cópia: a
             apresentação é a dela, e o que não se diz aqui também (as
             fusões, por exemplo: as bases daqui têm poucas ou nenhuma)
  raridade   a força não a dá, como nos monstros
  efeitos    o que ela faz (notes/more-cards.md, "Spell and trap effects")
  no_lugar   os efeitos entram no lugar do da base, e não depois dele
  equipa     os tipos, atributos ou cartas em que um equipamento serve, e
             quanto ele soma de ATK e de DEF
  ritual     o que ele oferece, da mão ou do campo, e quem ele invoca
"""
from pathlib import Path

VERSAO = "1.2"                              # a dos quatro mods desta edição, na tela Mods
EM_PORTUGUES = Path(__file__).resolve().parents[3] / "languages/pt.txt"
TEXTO_DA_CARTA = 0xD100                     # o número do texto de uma carta do disco, somado ao dela
RITUAL_PEQUENO = "ritual até o nível 6"     # em `equipa`: o que sai de um ritual, até esse nível


def carta(chave, nome, tipo, atributo, nivel, atk, defesa, base, figura, pt, en, efeitos=()):
    de, giro, saturacao, luz = figura
    return dict(id=chave, nome=nome, tipo=tipo, atributo=atributo, nivel=nivel, atk=atk, defesa=defesa, base=base,
                figura=dict(card=de, hue=giro, saturation=saturacao, light=luz), pt=pt, en=en, efeitos=list(efeitos))


def feitico(chave, nome, tipo, base, figura, raridade, pt, en, efeitos=(), no_lugar=False, equipa=None, ritual=None,
            ia=None):
    """`no_lugar`: os efeitos são os únicos dela, em vez de se somarem aos da base; `ia` é então a carta do disco como a
    qual os adversários que seguem o roteiro do disco a jogam (os outros leem os próprios efeitos)."""
    de, giro, saturacao, luz = figura
    return dict(id=chave, nome=nome, tipo=tipo, base=base, raridade=raridade, atk=0, defesa=0,
                figura=dict(card=de, hue=giro, saturation=saturacao, light=luz), pt=pt, en=en, efeitos=list(efeitos),
                no_lugar=no_lugar, equipa=equipa, ritual=ritual, ia=ia)


# Os tipos na ordem em que o jogo os numera, e como aparecem em português.
TIPOS = {"Dragon": "Dragão", "Spellcaster": "Mago", "Zombie": "Zumbi", "Warrior": "Guerreiro",
         "Beast-Warrior": "Besta-Guerreira", "Beast": "Besta", "Winged Beast": "Besta Alada", "Fiend": "Demônio",
         "Fairy": "Fada", "Insect": "Inseto", "Dinosaur": "Dinossauro", "Reptile": "Réptil", "Fish": "Peixe",
         "Sea Serpent": "Serpente Marinha", "Machine": "Máquina", "Thunder": "Trovão", "Aqua": "Aqua", "Pyro": "Piro",
         "Rock": "Rocha", "Plant": "Planta", "Magic": "Magia", "Trap": "Armadilha", "Ritual": "Ritual",
         "Equip": "Equipamento"}
MAGIAS = ("Magic", "Trap", "Ritual", "Equip")
# Quem caça dragões fica mais forte a cada um que o adversário tem à mostra. O
# Dark Paladin também derruba o maior deles ao chegar: é a resposta a quem joga
# com três de 3500 e todos os equipamentos em cima (notes/torneio.md).
CONTRA_DRAGOES = [{"when": "face_up", "do": "boost", "target": "self", "attack": 500, "defense": 0,
                   "for_each": {"whose": "opponent", "type": "Dragon"}}]
DERRUBA_DRAGAO = [{"when": "summon", "do": "destroy", "target": "opponent", "type": "Dragon", "which": "strongest"}]

CARTAS = [
    # --- uma para cada tema de deck inicial (iniciais.py) ---
    carta("masked-dragon", "Masked Dragon", "Dragon", "Fire", 3, 1400, 1100,
          "Winged Dragon #1", ("Blackland Fire Dragon", 330, 100, 110),
          "Esconde o rosto para que ninguém saiba quando vai soltar fogo.",
          "Hides its face so that no one can tell when the fire will come."),
    carta("mystic-tomato", "Mystic Tomato", "Plant", "Dark", 4, 1400, 1100,
          "Bean Soldier", ("Griggle", 340, 120, 95),
          "Nasceu numa horta sem lua. Quem tenta colher leva uma mordida.",
          "Grew in a garden with no moon. It bites the hand that picks it."),
    carta("shining-angel", "Shining Angel", "Fairy", "Light", 4, 1400, 800,
          "Winged Egg of New Life", ("Orion the Battle King", 0, 80, 125),
          "Um guarda do céu. Onde ele cai, outra luz se acende no lugar.",
          "A guard of the skies. Where one falls, another light comes on."),
    carta("marauding-captain", "Marauding Captain", "Warrior", "Earth", 3, 1200, 400,
          "Dimensional Warrior", ("Masaki the Legendary Swordsman", 20, 90, 100),
          "Veterano de mil batalhas. Nunca manda a tropa aonde não iria.",
          "Veteran of a thousand battles. Sends no one where he would not go."),
    carta("apprentice-magician", "Apprentice Magician", "Spellcaster", "Dark", 2, 400, 800,
          "Mystic Lamp", ("Eldeen", 260, 110, 100),
          "Ainda erra metade dos feitiços, mas a outra metade assusta.",
          "Still gets half of the spells wrong. The other half is scary."),
    carta("cure-mermaid", "Cure Mermaid", "Fish", "Water", 4, 1500, 800,
          "Rainbow Marine Mermaid", ("Enchanting Mermaid", 90, 100, 110),
          "O canto dela fecha feridas e acalma até a maré mais brava.",
          "Her song closes wounds and calms even the angriest tide."),
    carta("ufo-turtle", "UFO Turtle", "Machine", "Fire", 4, 1400, 1200,
          "Cyber Soldier of Darkworld", ("Giant Turtle Who Feeds on Flames", 180, 70, 105),
          "Ninguém sabe de que estrela veio. O casco ainda está quente.",
          "No one knows which star it came from. Its shell is still warm."),
    carta("pyramid-turtle", "Pyramid Turtle", "Zombie", "Earth", 4, 1200, 1400,
          "Dark Assailant", ("30,000-Year White Turtle", 20, 140, 90),
          "Carrega um túmulo nas costas e caminha há três mil anos.",
          "It bears a tomb on its back and has walked for three thousand years."),
    carta("giant-rat", "Giant Rat", "Beast", "Earth", 4, 1400, 1450,
          "The Wicked Worm Beast", ("Armored Rat", 330, 100, 85),
          "Roeu a muralha de três cidades e ainda procura a quarta.",
          "Gnawed through the walls of three cities and wants a fourth."),
    carta("giant-germ", "Giant Germ", "Fiend", "Dark", 2, 1000, 100,
          "Sangan", ("Ameba", 90, 110, 95),
          "Quem acerta um deles descobre tarde demais que havia dois.",
          "Strike one and you learn too late that there were two."),
    carta("sonic-bird", "Sonic Bird", "Winged Beast", "Wind", 4, 1400, 1000,
          "Takuhee", ("Faith Bird", 180, 90, 105),
          "Passa antes do próprio som. O estrondo só chega depois.",
          "It flies ahead of its own sound. The boom comes later."),
    carta("gilasaurus", "Gilasaurus", "Dinosaur", "Earth", 3, 1400, 400,
          "Trakadon", ("Uraby", 300, 100, 95),
          "Pequeno, faminto e rápido. No deserto, isso basta.",
          "Small, hungry and fast. In the desert, that is enough."),
    # --- as de assinatura, dos personagens que as usam (adversarios.py) ---
    carta("dark-magician-girl", "Dark Magician Girl", "Spellcaster", "Dark", 6, 2000, 1700,
          "Dark Elf", ("Witch's Apprentice", 0, 130, 115),
          "Aprendeu a magia negra com um grande mestre, e ri enquanto a usa.",
          "She learned dark magic from a great master, and laughs as she casts it."),
    carta("buster-blader", "Buster Blader", "Warrior", "Earth", 7, 2600, 2300,
          "Garma Sword", ("Swordstalker", 30, 100, 105),
          "Forjou a espada para derrubar dragões: +500 de ATK por Dragão à mostra do adversário.",
          "He forged his sword to fell dragons: +500 ATK for each face-up Dragon of the opponent.", CONTRA_DRAGOES),
    carta("queens-knight", "Queen's Knight", "Warrior", "Light", 4, 1500, 1600,
          "Karbonala Warrior", ("Empress Judge", 330, 120, 110),
          "É a primeira a lutar, e o rei nunca está longe dela.",
          "She is the first to fight, and the king is never far from her."),
    carta("kings-knight", "King's Knight", "Warrior", "Light", 4, 1600, 1400,
          "Karbonala Warrior", ("Zanki", 20, 120, 105),
          "Velho, calmo e teimoso. Junto da rainha, chama o valete.",
          "Old, calm and stubborn. Beside the queen, he calls the jack."),
    carta("jacks-knight", "Jack's Knight", "Warrior", "Light", 5, 1900, 1000,
          "Warrior of Tradition", ("Celtic Guardian", 200, 110, 110),
          "Chega quando o rei e a rainha lutam juntos, e decide a luta.",
          "He comes when king and queen fight as one, and settles it."),
    carta("panther-warrior", "Panther Warrior", "Beast-Warrior", "Earth", 4, 2000, 1600,
          "Rabid Horseman", ("Tiger Axe", 240, 60, 80),
          "Só luta por quem merece. O golpe dele ninguém vê chegar.",
          "He fights only for the worthy. No one sees his blow coming."),
    carta("gearfried", "Gearfried the Iron Knight", "Warrior", "Earth", 4, 1800, 1600,
          "Monster Tamer", ("Hard Armor", 0, 30, 95),
          "O corpo é de ferro. Dizem que espada nenhuma o arranhou até hoje.",
          "His body is iron. They say no sword has ever left a scratch on it."),
    carta("rocket-warrior", "Rocket Warrior", "Warrior", "Light", 4, 1500, 1300,
          "Kojikocy", ("Cyber Commander", 180, 120, 110),
          "Vira foguete, acerta o alvo e volta a pé, como se nada fosse.",
          "Turns into a rocket, hits the mark and walks back whistling."),
    carta("jinzo", "Jinzo", "Machine", "Dark", 6, 2400, 1500,
          "Labyrinth Tank", ("Jinzo #7", 0, 110, 85),
          "Meio homem, meio máquina. Ninguém sabe qual das metades sorri.",
          "Half man, half machine. No one knows which half is smiling."),
    carta("insect-queen", "Insect Queen", "Insect", "Earth", 7, 2200, 2400,
          "Javelin Beetle", ("Kwagar Hercules", 90, 110, 100),
          "Cada inseto do campo é seu súdito, e também o seu jantar.",
          "Every insect on the field is her subject, and her supper too."),
    carta("legendary-fisherman", "The Legendary Fisherman", "Warrior", "Water", 5, 1850, 1600,
          "Giltia the D. Knight", ("High Tide Gyojin", 340, 100, 105),
          "Cavalga um tubarão e conhece cada onda pelo nome.",
          "He rides a shark and knows every wave by name."),
    carta("dark-necrofear", "Dark Necrofear", "Fiend", "Dark", 8, 2200, 2800,
          "Soul Hunter", ("The Shadow Who Controls the Dark", 180, 90, 100),
          "A boneca nos braços dela pisca quando ninguém está olhando.",
          "The doll in her arms blinks when no one is looking."),
    carta("luster-dragon", "Luster Dragon", "Dragon", "Wind", 4, 1900, 1600,
          "Sky Dragon", ("Koumori Dragon", 200, 120, 120),
          "As escamas são safiras. Muitos o caçam; poucos voltam.",
          "Its scales are sapphires. Many hunt it; few come back."),
    carta("vorse-raider", "Vorse Raider", "Beast-Warrior", "Dark", 4, 1900, 1200,
          "Battle Steer", ("Garoozis", 320, 100, 90),
          "Guarda uma lembrança de cada luta que venceu. São muitas.",
          "He keeps a token of every fight he has won. There are many."),
    carta("barrel-dragon", "Barrel Dragon", "Machine", "Dark", 7, 2600, 2200,
          "Labyrinth Tank", ("Metal Dragon", 200, 70, 95),
          "Três canos giram antes de atirar. Reze para falharem.",
          "Three barrels spin before they fire. Pray that they miss."),
    carta("amazoness-swords-woman", "Amazoness Swords Woman", "Warrior", "Earth", 4, 1500, 1600,
          "Kojikocy", ("Kanan the Swordmistress", 15, 130, 100),
          "A floresta a criou. A espada foi ela mesma quem fez.",
          "The forest raised her. The sword she made herself."),
    # --- fracas, para os decks de quem começa e dos primeiros adversários ---
    carta("black-dragons-chick", "Black Dragon's Chick", "Dragon", "Dark", 1, 800, 500,
          "Petit Dragon", ("Baby Dragon", 220, 45, 65),
          "Acabou de sair do ovo e já solta faíscas. A mãe está logo atrás.",
          "Just out of the egg and already spitting sparks. Its mother is close behind."),
    carta("gigobyte", "Gigobyte", "Reptile", "Water", 1, 350, 300,
          "Sinister Serpent", ("Little D", 140, 100, 105),
          "Um lagartinho que adora água rasa e foge de qualquer barulho.",
          "A little lizard who loves shallow water and runs from any noise."),
    carta("babycerasaurus", "Babycerasaurus", "Dinosaur", "Earth", 2, 500, 500,
          "Tomozaurus", ("Tomozaurus", 320, 110, 110),
          "Nasceu ontem e já tentou morder um vulcão.",
          "Born yesterday, and it has already tried to bite a volcano."),
    carta("dandylion", "Dandylion", "Plant", "Earth", 3, 300, 300,
          "Abyss Flower", ("Laughing Flower", 40, 120, 115),
          "Quando ruge, solta sementes. Cada uma vira outro leãozinho.",
          "It roars out seeds, and each of them grows into another little lion."),
    carta("nimble-momonga", "Nimble Momonga", "Beast", "Earth", 2, 1000, 100,
          "Meotoko", ("Obese Marmot of Nefariousness", 15, 90, 120),
          "Plana de galho em galho. Nunca vem só: os irmãos vêm atrás.",
          "It glides from branch to branch. Never alone: its brothers follow."),
    carta("winged-kuriboh", "Winged Kuriboh", "Fairy", "Light", 1, 300, 200,
          "Hoshiningen", ("Kuriboh", 15, 90, 125),
          "Um Kuriboh que ganhou asas. Pequeno demais para ter medo.",
          "A Kuriboh that was given wings. Too small to know fear."),
    carta("silent-swordsman", "Silent Swordsman LV3", "Warrior", "Light", 3, 1000, 1000,
          "Swordsman from a Foreign Land", ("Swordsman from a Foreign Land", 200, 60, 125),
          "Treina calado, do nascer ao pôr do sol. A espada cresce com ele.",
          "He trains without a word from dawn to dusk. His sword grows with him."),
    carta("silent-magician", "Silent Magician LV4", "Spellcaster", "Light", 4, 1000, 1000,
          "Lucky Trinket", ("Lady of Faith", 0, 40, 125),
          "Não diz os feitiços: pensa neles. Por isso ninguém escapa.",
          "She does not say her spells, she thinks them. That is why they land."),
    carta("nimble-angler", "Nimble Angler", "Fish", "Water", 2, 600, 100,
          "White Dolphin", ("Tongyo", 120, 110, 95),
          "Pesca quem tenta pescá-lo. A luzinha é a isca.",
          "It fishes for those who fish for it. The little light is the bait."),
    carta("ancient-gear", "Ancient Gear", "Machine", "Earth", 2, 100, 800,
          "Steel Scorpion", ("Steel Ogre Grotto #1", 30, 90, 85),
          "Uma engrenagem que acordou sozinha e procura a máquina de onde caiu.",
          "A gear that woke up on its own and looks for the machine it fell from."),
    carta("spirit-reaper", "Spirit Reaper", "Zombie", "Dark", 3, 300, 200,
          "Shadow Specter", ("Reaper of the Cards", 250, 70, 80),
          "Paira sobre o campo e espera. Ele sabe que tem tempo.",
          "It hovers over the field and waits. It knows that it has time."),
    carta("newdoria", "Newdoria", "Fiend", "Dark", 4, 1200, 800,
          "Terra the Terrible", ("Ogre of the Black Shadow", 300, 70, 85),
          "Um demônio que não sabe perder. Ninguém se oferece para ensinar.",
          "A fiend who does not know how to lose. No one offers to teach him."),
    carta("harpie-girl", "Harpie Girl", "Winged Beast", "Wind", 2, 500, 500,
          "Droll Bird", ("Harpie Lady", 40, 100, 118),
          "A caçula do ninho. Já voa bem, mas ainda erra o pouso.",
          "The youngest in the nest. She flies well, but still lands badly."),
    carta("kaibaman", "Kaibaman", "Warrior", "Light", 3, 200, 700,
          "Kageningen", ("Wicked Dragon with the Ersatz Head", 200, 25, 130),
          "Um herói com máscara de dragão. A risada dele chega antes.",
          "A hero in a dragon mask. His laugh arrives before he does."),
    # --- fortes, as de assinatura de quem as usa (adversarios.py) ---
    carta("dark-paladin", "Dark Paladin", "Spellcaster", "Dark", 8, 2900, 2400,
          "Cosmo Queen", ("Magician of Black Chaos", 160, 120, 115),
          "Ao entrar virado para cima, destrói o Dragão mais forte do adversário. +500 de ATK por Dragão à mostra dele.",
          "Put down face up, he destroys the opponent's strongest Dragon. +500 ATK for each face-up Dragon they have.",
          DERRUBA_DRAGAO + CONTRA_DRAGOES),
    carta("guardian-eatos", "Guardian Eatos", "Fairy", "Wind", 8, 2500, 2000,
          "Orion the Battle King", ("Dark Witch", 180, 90, 120),
          "Guardiã dos ventos. Dizem que cada pena dela guarda uma espada.",
          "Guardian of the winds. They say each of her feathers holds a sword."),
    carta("levia-dragon", "Levia-Dragon - Daedalus", "Sea Serpent", "Water", 7, 2600, 1500,
          "Aqua Dragon", ("Kairyu-shin", 340, 110, 85),
          "O mar sobe quando ele acorda. Cidades inteiras já são dele.",
          "The sea rises when it wakes. Whole cities already belong to it."),
    carta("beast-of-serket", "Mystical Beast of Serket", "Fairy", "Earth", 6, 2500, 2000,
          "Orion the Battle King", ("Steel Scorpion", 40, 150, 110),
          "Vigia o templo dos reis e engole quem entra sem ser chamado.",
          "It watches the temple of kings and swallows those who come uncalled."),
    # --- rituais: o monstro e a carta que o invoca ---
    carta("masked-beast", "The Masked Beast", "Fiend", "Dark", 8, 3200, 1800,
          "Zoa", ("Mask of Darkness", 20, 120, 80),
          "Cada máscara guarda um grito. Juntas, elas formam a fera.",
          "Each mask holds a scream. Put together, they make the beast."),
    carta("shinato", "Shinato, King of a Higher Plane", "Fairy", "Light", 8, 3300, 3000,
          "Orion the Battle King", ("Gyakutenno Megami", 210, 100, 122),
          "Reina num céu acima do céu. Só desce quando a arca o chama.",
          "He rules a sky above the sky, and comes down only when the ark calls."),
    carta("dark-master-zorc", "Dark Master - Zorc", "Fiend", "Dark", 8, 2700, 1500,
          "Zoa", ("King of Yamimakai", 330, 130, 75),
          "O mestre das sombras. Quem assina o contrato nunca lê o fim.",
          "Master of the shadows. Those who sign the contract never read the end."),
    feitico("curse-of-the-masked-beast", "Curse of the Masked Beast", "Ritual", "Contruct of Mask",
            ("Contruct of Mask", 330, 120, 80), "ultra",
            "Oferte Mask of Darkness e 2 Demônios, da mão ou do campo: vem The Masked Beast (3200).",
            "Offer Mask of Darkness and 2 Fiends from your hand or field: The Masked Beast (3200) comes.",
            ritual=(["Mask of Darkness", {"type": "Fiend"}, {"type": "Fiend"}], "The Masked Beast")),
    feitico("shinatos-ark", "Shinato's Ark", "Ritual", "Commencement Dance",
            ("Commencement Dance", 200, 90, 120), "ultra",
            "Oferte Shining Angel e 2 Fadas, da mão ou do campo: vem Shinato (3300).",
            "Offer Shining Angel and 2 Fairies from your hand or field: Shinato (3300) comes.",
            ritual=(["Shining Angel", {"type": "Fairy"}, {"type": "Fairy"}], "Shinato, King of a Higher Plane")),
    feitico("contract-with-the-dark-master", "Contract with the Dark Master", "Ritual", "Dark Magic Ritual",
            ("Dark Magic Ritual", 320, 130, 80), "super",
            "Oferte 1 Zumbi e 1 Demônio, da mão ou do campo: vem Dark Master - Zorc (2700).",
            "Offer 1 Zombie and 1 Fiend from your hand or field: Dark Master - Zorc (2700) comes.",
            ritual=([{"type": "Zombie"}, {"type": "Fiend"}], "Dark Master - Zorc")),
    # --- equipamentos, que somam mais do que os 500 dos do disco, e só no ATK ---
    feitico("murasame-blade", "Fusion Sword Murasame Blade", "Equip", "Axe of Despair",
            ("Legendary Sword", 330, 130, 105), "super",
            "Uma espada que não aceita outra mão: só em Guerreiros, +800 de ATK.",
            "A sword that takes no other hand: Warriors only, +800 ATK.",
            equipa=(["Warrior"], 800, 0)),
    feitico("seven-completed", "7 Completed", "Equip", "Laser Cannon Armor",
            ("Machine Conversion Factory", 180, 120, 105), "super",
            "Três setes, e a sorte vira aço: só em Máquinas, +700 de ATK.",
            "Three sevens, and luck turns to steel: Machines only, +700 ATK.",
            equipa=(["Machine"], 700, 0)),
    feitico("shine-palace", "Shine Palace", "Equip", "Bright Castle",
            ("Bright Castle", 40, 110, 115), "super",
            "Um palácio feito de manhã: só em monstros de LUZ, +700 de ATK.",
            "A palace made of morning: LIGHT monsters only, +700 ATK.",
            equipa=(["Light"], 700, 0)),
    feitico("ritual-weapon", "Ritual Weapon", "Equip", "Invigoration",
            ("Silver Bow and Arrow", 40, 140, 100), "ultra",
            "Só em monstros de ritual, até o nível 6: +1500 de ATK e DEF.",
            "Only for ritual monsters, up to level 6: +1500 ATK and DEF.",
            equipa=([RITUAL_PEQUENO], 1500, 1500)),
    # --- magias e armadilhas ---
    feitico("enemy-controller", "Enemy Controller", "Magic", "Stop Defense",
            ("Stop Defense", 200, 100, 110), "super",
            "Esquerda, direita, A, B! O monstro em ataque mais forte do adversário vai para a defesa.",
            "Left, right, A, B! The opponent's strongest attacking monster goes to defense.",
            efeitos=[{"do": "defense", "which": "strongest"}], no_lugar=True, ia="Spellbinding Circle"),
    feitico("hammer-shot", "Hammer Shot", "Magic", "Warrior Elimination",
            ("Axe of Despair", 0, 40, 115), "ultra",
            "O martelo cai sobre o monstro mais forte do adversário e o destrói.",
            "The hammer falls on the opponent's strongest monster and destroys it.",
            efeitos=[{"do": "destroy", "which": "strongest"}], no_lugar=True, ia="Raigeki"),
    feitico("magic-cylinder", "Magic Cylinder", "Trap", "Fake Trap",
            ("Spellbinding Circle", 270, 120, 105), "lendaria",
            "Engole o ataque e o cospe de volta: quem atacou perde em LP o ATK do próprio monstro.",
            "Swallows the attack and spits it back: the attacker loses LP equal to that monster's ATK.",
            efeitos=[{"do": "damage", "amount": "attacker"}]),
    feitico("draining-shield", "Draining Shield", "Trap", "Fake Trap",
            ("Swords of Revealing Light", 100, 90, 110), "super",
            "Detém o ataque, e você ganha em LP o ATK do monstro que atacou.",
            "Stops the attack, and you gain LP equal to the attacking monster's ATK.",
            efeitos=[{"do": "heal", "amount": "attacker"}]),
]

# Fusões só delas, além das que cada uma herda da carta base.
FUSOES = [("Queen's Knight", "King's Knight", "Jack's Knight"),
          ("Dark Magician", "Buster Blader", "Dark Paladin")]

# Os rituais do disco: três monstros que, lá, têm de estar os três em campo.
# Aqui também valem os da mão, como nas cartas novas (a opção RITUAIS_DA_MAO).
RITUAIS = {
    "Curse of Millennium Shield": (["Prevent Rat", "One-eyed Shield Dragon", "Armored Rat"], "Millennium Shield"),
    "Yamadron Ritual": (["Mountain Warrior", "Koumori Dragon", "Wings of Wicked Flame"], "Yamadron"),
    "Gate Guardian Ritual": (["Sanga of the Thunder", "Kazejin", "Suijin"], "Gate Guardian"),
    "Black Luster Ritual": (["Beaver Warrior", "Gaia the Fierce Knight", "Kuriboh"], "Black Luster Soldier"),
    "Zera Ritual": (["King of Yamimakai", "Wicked Dragon with the Ersatz Head", "Ryu-kishin Powered"], "Zera The Mant"),
    "War-lion Ritual": (["Frenzied Panda", "Leogun", "Garvas"], "Super War-lion"),
    "Beastry Mirror Ritual": (["Fiend Refrection #2", "Wicked Mirror", "Fiend Refrection #1"], "Fiend's Mirror"),
    "Ultimate Dragon": (["Blue-eyes White Dragon"] * 3, "Blue-eyes Ultimate Dragon"),
    "Commencement Dance": (["Water Omotics", "Dancing Elf", "Bean Soldier"], "Performance of Sword"),
    "Hamburger Recipe": (["Battle Steer", "Bio Plant", "Griggle"], "Hungry Burger"),
    "Revival of Sennen Genjin": (["Hitotsu-me Giant", "Tiger Axe", "Millennium Golem"], "Sengenjin"),
    "Novox's Prayer": (["M-warrior #1", "M-warrior #2", "Kamakiriman"], "Skull Guardian"),
    "Curse of Tri-Horned Dragon": (["Feral Imp", "Torike", "B. Dragon Jungle King"], "Tri-horned Dragon"),
    "Revived of Serpent Night Dragon": (
        ["Darkfire Dragon", "Dragoness the Wicked Knight", "Obese Marmot of Nefariousness"], "Serpent Night Dragon"),
    "Turtle Oath": (["Catapult Turtle", "30,000-Year White Turtle", "Kanikabuto"], "Crab Turtle"),
    "Contruct of Mask": (["Mask of Darkness", "Masked Clown", "Masked Sorcerer"], "Mask of Shine & Dark"),
    "Resurrection of Chakra": (["Claw Reacher", "Versago the Destroyer", "Dark Artist"], "Chakra"),
    "Puppet Ritual": (["Mysterious Puppeteer", "Saber Slasher", "Blocker"], "Psycho-Puppet"),
    "Javelin Beetle Pact": (["Hercules Beetle", "Kuwagata α", "Kwagar Hercules"], "Javelin Beetle"),
    "Garma Sword Oath": (["Vishwar Randi", "Swordstalker", "Succubus Knight"], "Garma Sword"),
    "Cosmo Queen's Prayer": (["Princess of Tsurugi", "Queen's Double", "Queen of Autumn Leaves"], "Cosmo Queen"),
    "Revival of Skeleton Rider": (["Temple of Skulls", "Cockroach Knight", "Korogashi"], "Dokurorider"),
    "Fortress Whale's Oath": (["White Dolphin", "Mech Bass", "Misairuzame"], "Fortress Whale"),
    "Dark Magic Ritual": (["Winged Dragon #1", "Dark Magician", "Blast Juggler"], "Magician of Black Chaos"),
}
RITUAIS_DA_MAO = {"key": "rituais_da_mao", "label": "Rituais com monstros da mão", "type": "bool", "default": 1,
                  "restart": True,
                  "description": "Desligado, os rituais do disco pedem os três monstros em campo, como no original."}

LINHAS, LETRAS = 8, 20
POR_NOME = {nova["nome"]: nova for nova in CARTAS}


def referencia(nome):
    """Como os arquivos dos mods chamam uma carta: as do disco, pelo nome; uma daqui, por "mod:chave:cópia", que é a
    única maneira de o jogo achar as de um mod (Cards_Named, src/pc/cards/cards.c)."""
    return f"cartas-novas:{POR_NOME[nome]['id']}:1" if nome in POR_NOME else nome


def linhas(texto):
    """O texto quebrado como o jogo o quebra: nos espaços, 20 letras a linha."""
    saida = [""]
    for palavra in texto.split():
        if len(saida[-1]) + bool(saida[-1]) + len(palavra) <= LETRAS:
            saida[-1] += (" " if saida[-1] else "") + palavra
        else:
            saida.append(palavra)
    return saida


def monstro(nova):
    return nova["tipo"] not in MAGIAS


def equipados(do_disco, serve):
    """As cartas em que um equipamento serve, pelo nome: `serve` diz tipos, atributos ou RITUAL_PEQUENO."""
    saida = []
    for nome, uma in list(do_disco.items()) + [(n["nome"], n) for n in CARTAS if monstro(n)]:
        if uma.get("magia") or nome in saida:
            continue
        de_ritual = uma["nivel"] <= 6 and nome in {feito for _, feito in RITUAIS.values()}
        if uma["tipo"] in serve or uma["atributo"] in serve or (RITUAL_PEQUENO in serve and de_ritual):
            saida.append(nome)
    return saida


def equipamento(do_disco, nova):
    """A entrada de um equipamento em "equips" (notes/gameplay-tables.md). Ela aceita tipos e cartas, e não atributos; e
    quem vale para uma carta do disco vale para as novas feitas dela, que saem quando não são do que ele pede."""
    serve, ataque, defesa = nova["equipa"]
    servem = equipados(do_disco, serve)
    fora = [n["nome"] for n in CARTAS if monstro(n) and n["base"] in servem and n["nome"] not in servem]
    so_tipos = all(any(uma["tipo"] == um for uma in do_disco.values()) for um in serve)
    return {"card": referencia(nova["nome"]), "replace": True, "add": serve if so_tipos else [referencia(n) for n in servem],
            **({"remove": [referencia(n) for n in fora]} if fora and not so_tipos else {}),
            "bonus_attack": ataque, "bonus_defense": defesa}


def conferir(do_disco):
    """O que não vale: `do_disco` são as 722, por nome."""
    erros, vistos = [], set()
    for nova in CARTAS:
        nome = nova["nome"]
        if nome in do_disco or nome in vistos or nova["id"] in vistos:
            erros.append(f"carta nova repetida: {nome}")
        vistos |= {nome, nova["id"]}
        for qual, de in (("base", nova["base"]), ("figura", nova["figura"]["card"])):
            if de not in do_disco or do_disco[de]["magia"] == monstro(nova):
                erros.append(f"{nome}: a {qual} {de!r} não é {'um monstro' if monstro(nova) else 'uma magia'} do disco")
        if do_disco.get(nova["base"], {}).get("tipo") != nova["tipo"]:
            erros.append(f"{nome}: a base {nova['base']!r} é de outro tipo, e as fusões (ou o efeito) seriam as dele")
        for idioma in ("pt", "en"):
            partes = linhas(nova[idioma])
            if len(partes) > LINHAS or max(map(len, partes)) > LETRAS:
                erros.append(f"{nome}: o texto em {idioma} não cabe na carta")
        if nova["atk"] % 10 or nova["defesa"] % 10:
            erros.append(f"{nome}: ATK e DEF vão de dez em dez")
        if not monstro(nova) and nova["ia"] and do_disco.get(nova["ia"], {}).get("tipo") != nova["tipo"]:
            erros.append(f"{nome}: o roteiro do disco só a joga como outra carta do mesmo tipo, e não como {nova['ia']!r}")
        if not monstro(nova) and (nova["tipo"] == "Ritual") != bool(nova["ritual"]):
            erros.append(f"{nome}: um ritual diz o que oferece e quem invoca, e só ele")
        if not monstro(nova) and (nova["tipo"] == "Equip") != bool(nova["equipa"]):
            erros.append(f"{nome}: um equipamento diz onde serve e quanto soma, e só ele")
    existem = set(do_disco) | {nova["nome"] for nova in CARTAS}
    receitas = {**RITUAIS, **{nova["nome"]: nova["ritual"] for nova in CARTAS if nova.get("ritual")}}
    for ritual, (oferta, feito) in receitas.items():
        for nome in [ritual, feito] + [um for um in oferta if isinstance(um, str)]:
            if nome not in existem:
                erros.append(f"ritual {ritual}: não existe a carta {nome!r}")
    faltam = {nome for nome, uma in do_disco.items() if uma["tipo"] == "Ritual"} ^ set(RITUAIS)
    if faltam:
        erros.append(f"rituais do disco: {', '.join(sorted(faltam))}")
    textos = EM_PORTUGUES.read_text(encoding="utf-8")
    for ritual, (oferta, feito) in RITUAIS.items():
        texto = textos.split(f"\n[{TEXTO_DA_CARTA + do_disco[ritual]['id']:04X}]\n", 1)[1].split("{end}", 1)[0]
        for nome in {*oferta, feito} - {nome for nome in (*oferta, feito) if nome in " ".join(texto.split())}:
            erros.append(f"{ritual}: o texto em português não diz {nome!r}")
    return erros


def no_mod(nova):
    """A entrada de uma carta em "cards" (notes/more-cards.md)."""
    entrada = {"id": nova["id"], "copy": nova["base"], "name": nova["nome"],
               "description": {"en": nova["en"], "pt": nova["pt"]}, "picture": nova["figura"]}
    if monstro(nova):
        entrada.update(model=nova["figura"]["card"], type=nova["tipo"], attribute=nova["atributo"],
                       level=nova["nivel"], attack=nova["atk"], defense=nova["defesa"])
        if nova["efeitos"]:
            entrada["monster_effects"] = nova["efeitos"]
    elif nova["efeitos"]:
        entrada["card_effects"] = nova["efeitos"]
        if nova["no_lugar"]:
            entrada.update(card_effects_mode="replace", ai_effect=nova["ia"] or nova["base"])
    return {**entrada, "drops": False}


def receita(ritual, oferta, feito):
    return {"card": referencia(ritual), "tributes": [referencia(um) if isinstance(um, str) else um for um in oferta],
            "tributes_from": "both", "result": referencia(feito)}


def mod(do_disco):
    """O mod.json de mods/cartas-novas; `do_disco` são as 722, por nome."""
    return {
        "id": "cartas-novas", "name": "Cartas novas", "version": VERSAO, "author": "recomp-br",
        "description": f"{len(CARTAS)} cartas das gerações seguintes, com a figura de uma carta parecida do seu disco "
                       "em outras cores, e rituais que também aceitam os monstros da mão.",
        # Depois dele: os decks do equilíbrio substituem os do disco, e estas
        # cartas entram nos que ficarem.
        "enabled": True, "after": ["equilibrio"],
        "settings": [RITUAIS_DA_MAO],
        "cards": [no_mod(nova) for nova in CARTAS],
        "fusions": [{"with": [referencia(a), referencia(b)], "result": referencia(c)} for a, b, c in FUSOES],
        "equips": [equipamento(do_disco, nova) for nova in CARTAS if nova.get("equipa")],
        "rituals": [receita(nova["nome"], *nova["ritual"]) for nova in CARTAS if nova.get("ritual")] +
                   [{**receita(nome, *como), "setting": RITUAIS_DA_MAO["key"]} for nome, como in RITUAIS.items()],
    }
