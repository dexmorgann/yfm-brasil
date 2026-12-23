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
        1, ["So you're the famous Yugi?", "My brother put this whole\nthing together! To get to him,\nyou go through me first!",
            "He bet you'd make it to the\nfinals. I bet you fall\nright here!"],
        ["Então você é o famoso Yugi?", "Meu irmão organizou tudo isto!\nPra chegar até ele, primeiro\nvai ter que passar por mim!",
            "Ele apostou que você chega à\nfinal. Eu apostei que você\ncai aqui mesmo!"],
        ["You beat Mokuba! He ran off\nto tell his big brother..."],
        ["Você ganhou do Mokuba! Ele saiu\ncorrendo pra contar pro irmão..."],
        "Rex Raptor is up next.", "O próximo é o Rex Raptor."),
    "tea": falas(
        2, ["Surprise, Yugi! My shift is\nover, so I signed up too!", "We're friends, but don't think\nI'm going easy on you!",
            "Dancing, dueling... The secret\nis the same: knowing when to\ntake the next step."],
        ["Surpresa, Yugi! Meu turno na\nloja acabou e eu me inscrevi!", "Somos amigos, mas não pense\nque vou pegar leve com você!",
            "Dançar, duelar... O segredo é\no mesmo: saber a hora do\npróximo passo."],
        ["Phew! You got me, Yugi.\nI'll be cheering for you\nfrom here!"],
        ["Ufa! Você me pegou, Yugi.\nAgora vou torcer por você\ndaqui da loja!"],
        "Now it's Weevil Underwood.", "Agora é o Weevil Underwood.", character=22),
    "bonz": falas(
        3, ["Heheheh... The graveyard\nis hungry today...", "Last night it wouldn't keep\nquiet. They all whispered:\n'He is awake.'",
            "Who woke up, Yugi?", "Oh, well. My zombies never\nstay buried for long!"],
        ["Hihihi... O cemitério está\nfaminto hoje...", "Ontem à noite ele não parava\nquieto. Todos cochichavam:\n'Ele acordou.'",
            "Quem foi que acordou, Yugi?", "Tanto faz. Meus zumbis nunca\nficam enterrados por muito\ntempo!"],
        ["Bonz left looking pale! Well,\npaler than usual..."],
        ["O Bonz saiu pálido! Bom,\nmais pálido do que já era..."],
        "Mai Valentine is waiting.", "A Mai Valentine é a próxima."),
    "mako": falas(
        4, ["Can you smell the sea, Yugi?\nThe tide is coming in!",
            "My father used to say the sea\nremembers everything. Today it\ntold me about a desert. Odd!",
            "The ocean is my duel field,\nand I'll drag you down\nto the bottom of it!"],
        ["Sente o cheiro do mar, Yugi?\nÉ a maré subindo!",
            "Meu pai dizia que o mar lembra\nde tudo. Hoje ele me falou de\num deserto. Que estranho!",
            "O oceano é o meu campo de\nduelo, e eu vou te levar\npro fundo!"],
        ["Mako says you duel\nlike a storm at sea!"],
        ["O Mako disse que você duela\ncomo uma tempestade!"],
        "Bandit Keith comes next.", "Agora vem o Bandit Keith."),
    "espa-roba": falas(
        5, ["My powers have already shown\nme every card you hold...", "And... a palace in flames? And\nan old man who won't let go of\nyour hand?",
            "Hey, that wasn't in the script!\nI mean... in my powers!", "Never mind! I know how this\nends: with your defeat!"],
        ["Meus poderes já me mostraram\ntodas as suas cartas...", "E... um palácio em chamas? E um\nvelho que não solta a sua mão?",
            "Ei, isso não estava no roteiro!\nQuer dizer... nos meus poderes!", "Não importa! Eu sei como isto\ntermina: com a sua derrota!"],
        ["I guess Espa Roba's powers\ndidn't see that one coming!"],
        ["Acho que os poderes do Espa\nRoba não previram essa, hein?"],
        "The finals are about to start!", "As finais já vão começar!"),
    "panik": falas(
        6, ["Look around you... It's\ngetting dark, isn't it?", "In my castle of shadows,\nno one ever sees the\nfinal blow coming.",
            "But the night has a master,\nkid, and it isn't me.\nHe is already on his way."],
        ["Olhe em volta... Está ficando\nescuro, não está?", "No meu castelo de sombras,\nninguém vê o golpe final\nchegando.",
            "Mas a noite tem dono, garoto,\ne não sou eu.\nEle já está vindo."],
        ["You lit up Panik's castle!\nThat was amazing!"],
        ["Você acendeu a luz no castelo\ndo Panik! Foi incrível!"],
        "Bakura is the next one.", "O Bakura é o próximo."),
    "para-e-dox": falas(
        7, ["Two doors, but a single path!\nOnly one leads to victory!",
            "We copied this labyrinth from\na very old stone. There were\npeople trapped inside it!",
            "Choose well, little duelist...\n...because we already chose!"],
        ["Duas portas, um só caminho!\nE só uma leva à vitória!",
            "Copiamos este labirinto de uma\npedra muito antiga. Havia gente\npresa dentro dela!",
            "Escolha bem, duelista...\n...porque nós já escolhemos!"],
        ["The brothers got lost in\ntheir own labyrinth! Haha!"],
        ["Os irmãos se perderam no\npróprio labirinto! Haha!"],
        "Pegasus is next. Be careful!", "Agora é o Pegasus. Cuidado!"),
    "arkana": falas(
        8, ["Ladies and gentlemen! The\ngreatest magician in all\nof dueling: me!", "Your Dark Magician is just\na cheap copy of mine!",
            "They say the first one was a\nreal man, sealed in a stone.\nNow that is what I call a trick!"],
        ["Senhoras e senhores! O maior\nmágico de todos os duelos:\neu mesmo!", "O seu Dark Magician é só uma\ncópia barata do meu!",
            "Dizem que o primeiro foi um\nhomem de verdade, trancado numa\npedra. Isso é que é truque!"],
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
