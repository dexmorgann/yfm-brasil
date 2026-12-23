"""As cartas novas: algumas da geração seguinte à do jogo.

`gerar.py` escreve daqui `mods/cartas-novas/mod.json`. Os nomes, o tipo, o
atributo, o nível, o ATK e a DEF são os das cartas de verdade; os textos foram
escritos para este projeto. Nenhuma figura vem junto: cada carta pega
emprestada a de uma carta parecida do disco do jogador, em outras cores
(notes/mais-cartas.md). Para pôr outra, veja "Trocar a figura" nesse guia.

Campos de uma carta:
  id       a chave dela nos jogos salvos: não mude depois de lançada
  base     a carta do disco com quem ela divide as fusões (mesmo tipo)
  figura   a carta do disco de quem é a figura e o modelo 3D, e as cores:
           giro do matiz em graus, saturação e luz em porcentagem
"""


def carta(chave, nome, tipo, atributo, nivel, atk, defesa, base, figura, pt, en):
    de, giro, saturacao, luz = figura
    return dict(id=chave, nome=nome, tipo=tipo, atributo=atributo, nivel=nivel, atk=atk, defesa=defesa, base=base,
                figura=dict(card=de, hue=giro, saturation=saturacao, light=luz), pt=pt, en=en)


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
          "A espada dele foi forjada para um só fim: derrubar dragões.",
          "His sword was forged for a single end: to bring down dragons."),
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
          "O corpo é de ferro: nenhuma arma serve nele, nem faz falta.",
          "His body is iron: no weapon fits him, and none is missed."),
    carta("rocket-warrior", "Rocket Warrior", "Warrior", "Light", 4, 1500, 1300,
          "Kojikocy", ("Cyber Commander", 180, 120, 110),
          "Vira foguete, acerta o alvo e volta a pé, como se nada fosse.",
          "Turns into a rocket, hits the mark and walks back whistling."),
    carta("jinzo", "Jinzo", "Machine", "Dark", 6, 2400, 1500,
          "Labyrinth Tank", ("Jinzo #7", 0, 110, 85),
          "Meio homem, meio máquina. Os olhos dele desarmam armadilhas.",
          "Half man, half machine. His eyes take traps apart."),
    carta("insect-queen", "Insect Queen", "Insect", "Earth", 7, 2200, 2400,
          "Javelin Beetle", ("Kwagar Hercules", 90, 110, 100),
          "Cada inseto do campo é seu súdito, e também o seu jantar.",
          "Every insect on the field is her subject, and her supper too."),
    carta("legendary-fisherman", "The Legendary Fisherman", "Warrior", "Water", 5, 1850, 1600,
          "Giltia the D. Knight", ("High Tide Gyojin", 340, 100, 105),
          "Cavalga um tubarão e some no mar antes que alguém revide.",
          "He rides a shark, and is gone before anyone strikes back."),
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
          "A floresta a criou. Quem a ataca é quem sente primeiro.",
          "The forest raised her. Whoever strikes her feels it first."),
]

# Fusões só delas, além das que cada uma herda da carta base.
FUSOES = [("Queen's Knight", "King's Knight", "Jack's Knight")]

LINHAS, LETRAS = 8, 20


def referencia(nome):
    """Como os arquivos dos mods chamam uma carta: as do disco, pelo nome; uma daqui, por "mod:chave:cópia", que é a
    única maneira de o jogo achar as de um mod (Cards_Named, src/pc/cards/cards.c)."""
    return next((f"cartas-novas:{nova['id']}:1" for nova in CARTAS if nova["nome"] == nome), nome)


def linhas(texto):
    """O texto quebrado como o jogo o quebra: nos espaços, 20 letras a linha."""
    saida = [""]
    for palavra in texto.split():
        if len(saida[-1]) + bool(saida[-1]) + len(palavra) <= LETRAS:
            saida[-1] += (" " if saida[-1] else "") + palavra
        else:
            saida.append(palavra)
    return saida


def conferir(do_disco):
    """O que não vale: `do_disco` são as 722, por nome."""
    erros, vistos = [], set()
    for nova in CARTAS:
        nome = nova["nome"]
        if nome in do_disco or nome in vistos or nova["id"] in vistos:
            erros.append(f"carta nova repetida: {nome}")
        vistos |= {nome, nova["id"]}
        for qual, de in (("base", nova["base"]), ("figura", nova["figura"]["card"])):
            if de not in do_disco or do_disco[de]["magia"]:
                erros.append(f"{nome}: a {qual} {de!r} não é um monstro do disco")
        if do_disco.get(nova["base"], {}).get("tipo") != nova["tipo"]:
            erros.append(f"{nome}: a base {nova['base']!r} é de outro tipo, e as fusões seriam as dele")
        for idioma in ("pt", "en"):
            partes = linhas(nova[idioma])
            if len(partes) > LINHAS or max(map(len, partes)) > LETRAS:
                erros.append(f"{nome}: o texto em {idioma} não cabe na carta")
        if nova["atk"] % 10 or nova["defesa"] % 10:
            erros.append(f"{nome}: ATK e DEF vão de dez em dez")
    return erros


def mod():
    """O mod.json de mods/cartas-novas."""
    return {
        "id": "cartas-novas", "name": "Cartas novas", "version": "1.0", "author": "recomp-br",
        "description": f"{len(CARTAS)} cartas da geração seguinte, com a figura de uma carta parecida do seu disco em "
                       "outras cores (notes/mais-cartas.md).",
        # Depois dele: os decks do equilíbrio substituem os do disco, e estas
        # cartas entram nos que ficarem.
        "enabled": True, "after": ["equilibrio"],
        "cards": [{
            "id": nova["id"], "copy": nova["base"], "name": nova["nome"],
            "description": {"en": nova["en"], "pt": nova["pt"]},
            "picture": nova["figura"], "model": nova["figura"]["card"],
            "type": nova["tipo"], "attribute": nova["atributo"], "level": nova["nivel"],
            "attack": nova["atk"], "defense": nova["defesa"], "drops": False} for nova in CARTAS],
        "fusions": [{"with": [referencia(a), referencia(b)], "result": referencia(c)} for a, b, c in FUSOES],
    }
