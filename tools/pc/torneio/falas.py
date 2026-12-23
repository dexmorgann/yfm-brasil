"""As falas dos rivais, por idioma. `intro` é o que o rival diz antes do
duelo e `won` o que a Téa diz na loja depois que você o vence. Cada texto da
lista é uma página da caixa: até 3 linhas de até 32 letras (gerar.py confere).
`character` é um personagem que o jogo já tem (13 Joey, 22 Téa); os outros
aparecem com o retrato deles.
"""


def falas(numero, intro_en, intro_pt, won_en, won_pt, proximo_en, proximo_pt, **resto):
    return {"title": {"en": f"Challenge Match #{numero}", "pt": f"Desafio nº {numero}"},
            "intro": {"en": intro_en, "pt": intro_pt},
            "won": {"en": won_en + [f"{proximo_en}\nWhat do you want to do?"],
                    "pt": won_pt + [f"{proximo_pt}\nO que você quer fazer?"]},
            **resto}


FALAS = {
    "mokuba": falas(
        1, ["So you're the famous Yugi?", "My brother put this whole\nthing together! To get to him,\nyou go through me first!"],
        ["Então você é o famoso Yugi?", "Meu irmão organizou tudo isto!\nPra chegar até ele, primeiro\nvai ter que passar por mim!"],
        ["You beat Mokuba! He ran off\nto tell his big brother..."],
        ["Você ganhou do Mokuba! Ele saiu\ncorrendo pra contar pro irmão..."],
        "Rex Raptor is up next.", "O próximo é o Rex Raptor."),
    "tea": falas(
        2, ["Surprise, Yugi! My shift is\nover, so I signed up too!", "We're friends, but don't think\nI'm going easy on you!"],
        ["Surpresa, Yugi! Meu turno na\nloja acabou e eu me inscrevi!", "Somos amigos, mas não pense\nque vou pegar leve com você!"],
        ["Phew! You got me, Yugi.\nI'll be cheering for you\nfrom here!"],
        ["Ufa! Você me pegou, Yugi.\nAgora vou torcer por você\ndaqui da loja!"],
        "Now it's Weevil Underwood.", "Agora é o Weevil Underwood.", character=22),
    "bonz": falas(
        3, ["Heheheh... The graveyard\nis hungry today...", "My zombies never stay\nburied for long!"],
        ["Hihihi... O cemitério está\nfaminto hoje...", "Meus zumbis nunca ficam\nenterrados por muito tempo!"],
        ["Bonz left looking pale! Well,\npaler than usual..."],
        ["O Bonz saiu pálido! Bom,\nmais pálido do que já era..."],
        "Mai Valentine is waiting.", "A Mai Valentine é a próxima."),
    "mako": falas(
        4, ["Can you smell the sea, Yugi?\nThe tide is coming in!", "The ocean is my duel field,\nand I'll drag you down\nto the bottom of it!"],
        ["Sente o cheiro do mar, Yugi?\nÉ a maré subindo!", "O oceano é o meu campo de\nduelo, e eu vou te levar\npro fundo!"],
        ["Mako says you duel\nlike a storm at sea!"],
        ["O Mako disse que você duela\ncomo uma tempestade!"],
        "Bandit Keith comes next.", "Agora vem o Bandit Keith."),
    "espa-roba": falas(
        5, ["My powers have already shown\nme every card you hold...", "And how this duel ends, too:\nwith your defeat!"],
        ["Meus poderes já me mostraram\ntodas as suas cartas...", "E também como isto termina:\ncom a sua derrota!"],
        ["I guess Espa Roba's powers\ndidn't see that one coming!"],
        ["Acho que os poderes do Espa\nRoba não previram essa, hein?"],
        "The finals are about to start!", "As finais já vão começar!"),
    "panik": falas(
        6, ["Look around you... It's\ngetting dark, isn't it?", "In my castle of shadows,\nno one ever sees the\nfinal blow coming."],
        ["Olhe em volta... Está ficando\nescuro, não está?", "No meu castelo de sombras,\nninguém vê o golpe final\nchegando."],
        ["You lit up Panik's castle!\nThat was amazing!"],
        ["Você acendeu a luz no castelo\ndo Panik! Foi incrível!"],
        "Bakura is the next one.", "O Bakura é o próximo."),
    "para-e-dox": falas(
        7, ["Two doors, but a single path!\nOnly one leads to victory!", "Choose well, little duelist...\n...because we already chose!"],
        ["Duas portas, um só caminho!\nE só uma leva à vitória!", "Escolha bem, duelista...\n...porque nós já escolhemos!"],
        ["The brothers got lost in\ntheir own labyrinth! Haha!"],
        ["Os irmãos se perderam no\npróprio labirinto! Haha!"],
        "Pegasus is next. Be careful!", "Agora é o Pegasus. Cuidado!"),
    "arkana": falas(
        8, ["Ladies and gentlemen! The\ngreatest magician in all\nof dueling: me!", "Your Dark Magician is just\na cheap copy of mine!"],
        ["Senhoras e senhores! O maior\nmágico de todos os duelos:\neu mesmo!", "O seu Dark Magician é só uma\ncópia barata do meu!"],
        ["Arkana's trick failed... The\nreal magician here is you!"],
        ["O truque do Arkana falhou...\nO verdadeiro mago é você!"],
        "The semifinal is against Isis.", "A semifinal é contra a Isis."),
    "joey": falas(
        9, ["Yugi! We said we'd meet\nin the finals, remember?", "So don't you go easy on me!\nI'm on fire today!"],
        ["Yugi! A gente prometeu se\nenfrentar nas finais, lembra?", "Então nada de pegar leve, cara!\nHoje eu tô com tudo!"],
        ["Joey can't stop smiling! He\nsays it was the best duel\nof his life."],
        ["O Joey não para de sorrir!\nDisse que foi o melhor duelo\nda vida dele."],
        "Only Kaiba is left now!", "Agora só falta o Kaiba!", character=13),
}

LINHAS, LETRAS = 3, 32


def conferir():
    """As páginas que não cabem na caixa de diálogo."""
    erros = []
    for quem, textos in FALAS.items():
        for qual in ("intro", "won"):
            for idioma, paginas in textos[qual].items():
                for pagina in paginas:
                    linhas = pagina.split("\n")
                    if len(linhas) > LINHAS or max(map(len, linhas)) > LETRAS:
                        erros.append(f"{quem} {qual} {idioma}: não cabe na caixa: {pagina!r}")
        for idioma, titulo in textos["title"].items():
            if len(titulo) > LETRAS:
                erros.append(f"{quem} title {idioma}: comprido demais")
    return erros
