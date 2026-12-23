#!/usr/bin/env python3
"""Confere o português dos menus, avisos e janelas do port (src/pc/text/ui_pt.c).

O código é escrito em inglês e pede cada texto com Ui_Text (src/pc/text/ui_text.h); a lista de
pares inglês/português fica em ui_pt.c, com o que os mods incluídos mostram na janela Mods. Este
programa lê o código (e as frases que o lado Java do Android dá como motivo de uma falha) e os
mod.json, e diz:

  * os textos que aparecem na tela e ainda não têm par (aparecem em inglês);
  * os pares que nenhum texto do código usa mais (sobraram de uma mudança);
  * os pares cujos %s e %d não são os mesmos, na mesma ordem.

    python3 tools/pc/pt/check_ui.py            # confere; sai com erro se faltar algo
    python3 tools/pc/pt/check_ui.py --lista    # todos os textos do código, por arquivo
    python3 tools/pc/pt/check_ui.py --suspeitos  # frases do código que ninguém passa por Ui_Text

Não precisa compilar nada.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PAIRS = ROOT / "src/pc/text/ui_pt.c"

# Quem mostra texto: todo literal dado a estas funções é procurado em ui_pt.c.
SHOWS = {
    "Ui_Text", "Menu_ShowNotice", "Recorder_Notify", "Loading_Step", "Loading_Show", "Platform_ShowError",
    "Menu_DrawNotice", "Android_OfferStartupReport",
}
# Funções com o mesmo papel, mas de um arquivo só (o nome é comum demais para valer em todos).
SHOWS_IN = {
    "src/pc/platform/mods_window.c": {"text", "button", "centred", "wrap", "width_text", "message", "say"},
    "src/pc/platform/controls_window.c": {"text_w", "text_at", "text_clip", "text_right", "text_right_clip",
                                          "text_wrap", "button_w", "button", "segment", "tab_item", "say"},
    "src/pc/debug/recorder.c": {"notify", "after_stop"},
    "src/pc/platform/android.c": {"disc_call"},
    "src/pc/platform/ios_ui.m": {"put"},   # o motivo de uma falha, que ios.c mostra
}
# Tabelas cujos literais aparecem na tela.
TABLES = {
    "src/pc/platform/menu.c": {"menus", "submenus"},
    "src/pc/cards/ai_levels.c": {"levels"},
    "src/pc/platform/controls_window.c": {"pad_groups", "host_groups", "lists", "fixed_keys"},
    "src/pc/platform/controls.c": {"Controls_Actions", "Controls_HostActions", "BTN_NAMES", "TRIGGER_NAMES", "HAT_NAMES"},
    # as caixas do Android: Android_ShowMessageBox traduz o título, o texto e os botões
    "src/pc/platform/android.c": {"buttons", "welcome"},
    "src/pc/platform/android_report.c": {"with_save", "share_only"},
}
# As classes Java do Android que deixam para o C o motivo de uma falha (answer("failed", ...)).
JAVA = ROOT / "src/pc/platform/android"
JAVA_REASONS = ("DiscPicker", "ModsFolderPicker", "ModsFolderAccess", "ModsFolderBase", "OpenWith")
JAVA_LOG = re.compile(r"Log\.[a-z]+\((?:\"(?:\\.|[^\"\\])*\"|[^\";])*\);", re.S)
# Nomes de chaves de arquivo dentro dessas tabelas ("exit", "slot_1"): não aparecem.
KEY = re.compile(r"[a-z][a-z0-9_]*")
# Os mods que vêm com o jogo: a janela Mods mostra o que o mod.json diz. Os desta edição já são em português.
MODS = ROOT / "mods"
OURS = {"equilibrio", "grande-torneio", "cartas-novas", "decks-iniciais"}
# Nada do que se dá a estas funções aparece na tela.
SILENT = {
    "fprintf", "printf", "puts", "fputs", "perror", "LOG", "Log_Printf", "getenv", "setenv", "unsetenv", "strcmp", "strncmp",
    "strcasecmp", "strncasecmp", "strstr", "strchr", "strcspn", "strspn", "strpbrk", "fopen", "freopen", "sscanf",
    "Monitor_Fact", "Json_Member", "Json_Text", "GetMethodID", "GetStaticMethodID", "GetStaticFieldID", "GetFieldID",
    "NewStringUTF", "FindClass", "METHOD", "CHECKED", "PROPERTY", "Paths_User", "Paths_Program", "dlsym", "dlopen",
    "Settings_Named", "Settings_GetNamed", "Settings_SetNamed", "is_set", "SDL_SetHint", "SDL_GetHint", "assert",
    "add_detail", "json_text", "json_int", "json_number", "Memories_StateChunk", "put_line", "note_session",
    "SDL_IOFromFile", "popen", "system", "execlp", "execvp", "strtok", "strtok_r", "memcmp", "is", "knob", "knob_int",
    "_Static_assert", "__attribute__", "asm", "__asm__", "GuestRuntime_printf", "Crash_Note", "abort_with",
}
# Iguais nas duas línguas: não precisam de par.
SAME = {
    "OK", "VSync", "Gamma", "SPU", "Reverb", "Mods", "Mod", "Replay", "Esc", "Tab", "Select", "Start", "Yu-Gi-Oh! Forbidden Memories",
    "Yu-Gi-Oh!", "FORBIDDEN MEMORIES", "GitHub", "Discord", "Map", "Gaussian", "Windows", "Android", "Linux", "macOS", "Touchpad",
    "L1", "L2", "L3", "R1", "R2", "R3", "ID: %s", "%s: %s", "BIOS", "HD", "Original (PS1)", "Ritual %s", "Launcher",
    "Launcher...", "Widescreen (16:9)", "Rank", "Modpack", "Modpacks", "%d mod(s)%s", "%s: %lu MB.", "Decks: %s",
    "%d save%s%s%s%s", "Mods (%d)", "Yamyi Mods", "S/A-POW", "B/C/D", "S/A-TEC",
    "Control channel",                       # o canal de quem testa o jogo
    "label", "description", "type", "int",   # chaves de mod.json, não textos
}
# Nomes que o código monta com pedaços (controls.c: um eixo do controle e o lado dele).
COMPOSED = {f"{side}-Stick {axis} {end}" for side in "LR" for axis in "XY" for end in "+-"}
# Nomes que o SDL dá às teclas (controls_key_labels, em sdl.c): a janela Controles os mostra.
SDL_KEYS = {"Return", "Escape", "Keypad Enter"} | {f"Keypad {k}" for k in "0123456789+-*/.,="} | \
    {f"{side} {k}" for side in ("Left", "Right") for k in ("Shift", "Ctrl", "Alt", "GUI")}

TOKEN = re.compile(
    r'(?P<comment>/\*.*?\*/|//[^\n]*)|(?P<string>"(?:\\.|[^"\\\n])*")|(?P<char>\'(?:\\.|[^\'\\\n])*\')'
    r"|(?P<name>[A-Za-z_]\w*)|(?P<space>\s+)|(?P<other>.)", re.S)
ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", "a": "\a", "b": "\b", "f": "\f", "v": "\v"}
SETUPS = ({}, {"__ANDROID__": 1, "__LP64__": 1, "MEMORIES_PHONE": 1}, {"_WIN32": 1}, {"__APPLE__": 1, "__LP64__": 1},
          {"__APPLE__": 1, "__LP64__": 1, "MEMORIES_IOS": 1, "MEMORIES_PHONE": 1})
DIRECTIVE = re.compile(r"%(?:%|[-+ #0]*(?:\*|\d+)?(?:\.(?:\*|\d+)?)?(?:hh|h|ll|l|z|j|t)?[a-zA-Z])")


def unescape(literal):
    """O texto de um literal C, com as barras resolvidas (os bytes \\xNN viram UTF-8)."""
    body, out, i = literal[1:-1], bytearray(), 0
    while i < len(body):
        ch = body[i]
        if ch != "\\":
            out += ch.encode("utf-8")
            i += 1
        elif body[i + 1] == "x":
            digits = re.match(r"[0-9a-fA-F]+", body[i + 2:]).group(0)
            out.append(int(digits, 16) & 255)
            i += 2 + len(digits)
        elif body[i + 1] in "01234567":
            digits = re.match(r"[0-7]{1,3}", body[i + 1:]).group(0)
            out.append(int(digits, 8) & 255)
            i += 1 + len(digits)
        else:
            out += ESCAPES.get(body[i + 1], body[i + 1]).encode("utf-8")
            i += 2
    return out.decode("utf-8", "replace")


def active(source, macros):
    """O arquivo com as linhas que `macros` não compila trocadas por linhas vazias. Uma condição que
    este programa não entende vale dos dois lados."""
    out, stack = [], []   # de cada #if aberto: [o ramo de agora, os de antes dele]
    for line in source.split("\n"):
        found = re.match(r"\s*#\s*(ifdef|ifndef|if|elif|else|endif)\b(.*)", line)
        if found:
            word, rest = found.group(1), re.sub(r"/\*.*?\*/|//.*", "", found.group(2)).strip()
            if word in ("ifdef", "ifndef", "if"):
                stack.append([truth(word, rest, macros), []])
            elif word in ("elif", "else") and stack:
                now, before = stack[-1]
                before.append(now)
                now = truth("if", rest, macros) if word == "elif" else True
                if True in before:
                    now = False
                elif None in before and now is True:
                    now = None
                stack[-1][0] = now
            elif word == "endif" and stack:
                stack.pop()
            out.append("")
        else:
            out.append(line if all(state is not False for state, _ in stack) else "")
    return "\n".join(out)


def truth(word, rest, macros):
    known = ("__ANDROID__", "_WIN32", "__APPLE__", "__LP64__", "MEMORIES_IOS", "MEMORIES_PHONE")
    if word in ("ifdef", "ifndef"):
        if rest not in known:
            return None
        return (rest in macros) == (word == "ifdef")
    terms = re.sub(r"defined\s*\(\s*(\w+)\s*\)|defined\s+(\w+)", lambda m: m.group(1) or m.group(2), rest)
    if not re.fullmatch(r"[\w\s!&|()]*", terms):
        return None
    names = set(re.findall(r"[A-Za-z_]\w*", terms))
    if not names or not names <= set(known):
        return None
    expression = re.sub(r"[A-Za-z_]\w*", lambda m: str(m.group(0) in macros), terms)
    expression = expression.replace("&&", " and ").replace("||", " or ").replace("!", " not ")
    try:
        return bool(eval(expression, {"__builtins__": {}}))
    except SyntaxError:
        return None


def tokens(source):
    """(tipo, texto, linha) sem comentários nem espaços; literais seguidos já juntos, e as macros de
    texto do arquivo (#define AGAIN "...") no lugar delas."""
    defines = {}
    joined = re.sub(r"\\\n", " ", source)
    for name, value in re.findall(r"^[ \t]*#[ \t]*define[ \t]+(\w+)[ \t]+(.+)$", joined, re.M):
        parts = [m for m in TOKEN.finditer(value) if m.lastgroup not in ("space", "comment")]
        if parts and all(p.lastgroup == "string" or p.group(0) in defines for p in parts):
            defines[name] = "".join(unescape(p.group(0)) if p.lastgroup == "string" else defines[p.group(0)] for p in parts)
    out, line = [], 1
    for m in TOKEN.finditer(source):
        kind, body = m.lastgroup, m.group(0)
        at, line = line, line + body.count("\n")
        if kind in ("comment", "space"):
            continue
        if kind == "string" or (kind == "name" and body in defines):
            value = unescape(body) if kind == "string" else defines[body]
            if out and out[-1][0] == "text":
                out[-1] = ("text", out[-1][1] + value, out[-1][2])
            else:
                out.append(("text", value, at))
        else:
            out.append((kind, body, at))
    return out


def has_words(text):
    """Se há o que traduzir: uma palavra, ou o 's da posse em inglês ("%s's %s")."""
    return bool(re.search(r"[A-Za-zÀ-ÿ]{2}|'s\b", DIRECTIVE.sub("", text)))


def scan(path, literals):
    """Os literais com palavras de um arquivo: {(texto, linha): 'mostrado' | 'mudo' | 'outro'}. Todos os
    literais dele, até os só de %s, entram em `literals`."""
    found = {}
    name = path.relative_to(ROOT).as_posix()
    shows = SHOWS | SHOWS_IN.get(name, set())
    tables = TABLES.get(name, set())
    source = path.read_text(encoding="utf-8")
    for macros in SETUPS:
        stream = tokens(active(source, macros))
        literals.update(body for kind, body, _ in stream if kind == "text")
        calls, table_depth, depth = [], None, 0
        for i, (kind, body, line) in enumerate(stream):
            if kind == "other" and body in "([{":
                depth += 1
                calls.append(stream[i - 1][1] if body == "(" and i and stream[i - 1][0] == "name" else "")
                if body == "{" and table_depth is None and i >= 2 and stream[i - 1][1] == "=":
                    back = i - 2
                    while back > 0 and stream[back][1] in "[]" or stream[back][0] == "other" and stream[back][1].isdigit():
                        back -= 1
                    # nome[...] = {: volta até o nome
                    j = i - 2
                    level = 0
                    while j >= 0:
                        if stream[j][1] == "]":
                            level += 1
                        elif stream[j][1] == "[":
                            level -= 1
                        elif level == 0:
                            break
                        j -= 1
                    if j >= 0 and stream[j][1] in tables:
                        table_depth = depth
            elif kind == "other" and body in ")]}":
                if table_depth == depth:
                    table_depth = None
                depth -= 1
                if calls:
                    calls.pop()
            elif kind == "text" and has_words(body):
                inner = [c for c in calls if c]
                before = stream[i - 1][1] if i else ""
                if before in ("include", "define", "error", "pragma"):
                    continue
                if any(c in shows for c in inner) and not (inner and inner[-1] in SILENT):
                    what = "mostrado"
                elif table_depth is not None:
                    what = "mudo" if KEY.fullmatch(body) else "mostrado"
                elif any(c in SILENT for c in inner):
                    what = "mudo"
                else:
                    what = "outro"
                key = (body, line)
                if found.get(key) != "mostrado":
                    found[key] = what
    return found


def mod_texts():
    """[(texto, lugar)] do que os mod.json dos mods incluídos mostram na janela Mods."""
    for path in sorted(MODS.glob("*/mod.json")):
        if path.parent.name in OURS:
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        place = path.relative_to(ROOT).as_posix()
        for body in (data.get("name"), data.get("description")):
            if body:
                yield body, place
        for setting in data.get("settings", []):
            for body in (setting.get("label"), setting.get("description"), *setting.get("choices", [])):
                if body:
                    yield body, f"{place}, {setting['key']}"


def java_texts():
    """[(texto, lugar)]: as frases inteiras (acabam em ponto) das classes Java que dão um motivo ao C,
    fora do que vai para o registro (Log). "a" + "b" é um texto só, como em Java."""
    for name in JAVA_REASONS:
        path = JAVA / f"{name}.java"
        place = path.relative_to(ROOT).as_posix()
        source = JAVA_LOG.sub(lambda m: "\n" * m.group(0).count("\n"), path.read_text(encoding="utf-8"))
        joined = []
        for kind, body, line in tokens(source):
            if kind == "text" and len(joined) > 1 and joined[-1][1] == "+" and joined[-2][0] == "text":
                joined.pop()
                joined[-1] = ("text", joined[-1][1] + body, joined[-1][2])
            else:
                joined.append((kind, body, line))
        for kind, body, line in joined:
            if kind == "text" and " " in body and body.endswith("."):
                yield body, f"{place}:{line}"


def read_pairs():
    """[(inglês, português, linha)] de ui_pt.c."""
    if not PAIRS.exists():
        return []
    stream = tokens(PAIRS.read_text(encoding="utf-8"))
    out = []
    for i in range(len(stream) - 4):
        kinds = [t[0] for t in stream[i:i + 5]]
        if stream[i][1] == "{" and kinds[1] == "text" and stream[i + 2][1] == "," and kinds[3] == "text" and \
                stream[i + 4][1] == "}":
            out.append((stream[i + 1][1], stream[i + 3][1], stream[i + 1][2]))
    return out


def sources():
    for path in sorted([*(ROOT / "src/pc").rglob("*.c"), *(ROOT / "src/pc").rglob("*.m")]):
        name = path.relative_to(ROOT).as_posix()
        if name.startswith(("src/pc/text/ui_", "src/pc/cards/editor", "src/pc/platform/editor_")):
            continue
        yield path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--lista", action="store_true", help="todos os textos mostrados, por arquivo")
    parser.add_argument("--suspeitos", action="store_true", help="frases que não passam por uma função conhecida")
    parser.add_argument("arquivos", nargs="*", help="só estes arquivos (com --lista ou --suspeitos)")
    args = parser.parse_args()
    pairs = read_pairs()
    known = {english for english, _, _ in pairs}
    literals, shown = COMPOSED | SDL_KEYS, {}
    wanted = [(ROOT / a).resolve() for a in args.arquivos]
    for path in sources():
        name = path.relative_to(ROOT).as_posix()
        for (body, line), what in sorted(scan(path, literals).items(), key=lambda item: item[0][1]):
            if wanted and path not in wanted:
                continue
            if what == "mostrado":
                shown.setdefault(body, []).append(f"{name}:{line}")
                if args.lista:
                    print(f"{name}:{line}\t{body!r}{'' if body in known or body in SAME else '  FALTA'}")
            elif args.suspeitos and what == "outro" and body not in known and " " in body.strip():
                print(f"{name}:{line}\t{body!r}")
    for body, place in (*mod_texts(), *java_texts()):
        literals.add(body)
        if not wanted:
            shown.setdefault(body, []).append(place)
            if args.lista:
                print(f"{place}\t{body!r}{'' if body in known or body in SAME else '  FALTA'}")
    if args.lista or args.suspeitos:
        return 0
    problems = 0
    for body, places in shown.items():
        if body not in known and body not in SAME and has_words(body):
            print(f"sem par: {body!r} ({places[0]})")
            problems += 1
    seen = {}
    for english, local, line in pairs:
        if english in seen:
            print(f"ui_pt.c:{line}: {english!r} já está na linha {seen[english]}")
            problems += 1
        seen[english] = line
        if english not in literals:
            print(f"ui_pt.c:{line}: nenhum texto do código é {english!r}")
            problems += 1
        ours = [d for d in DIRECTIVE.findall(local) if d != "%%"]
        theirs = [d for d in DIRECTIVE.findall(english) if d != "%%"]
        if [d[-1] for d in ours] != [d[-1] for d in theirs] and "%Y" not in english and "%d/%m" not in local:
            print(f"ui_pt.c:{line}: {english!r} tem {theirs}, e o português {ours}")
            problems += 1
    print(f"{len(pairs)} pares, {len(shown)} textos mostrados, {problems} problema(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
