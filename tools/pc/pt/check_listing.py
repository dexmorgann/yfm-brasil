#!/usr/bin/env python3
"""Checks a translated text listing against the one it was made from.

usage: check_listing.py source.txt translated.txt

Every [ID] and {:L...} line must be there, in order, and each item must keep
the codes of the source: the same {...} codes the same number of times, those
that end or branch it in the same order. Reports lines too wide for the box
they had room for in the source (a warning: the port wraps them).

Of the names, two things are the translator's: how far {f8 02 NN} moves one to
centre it, and OWN_WORDS, which the source puts together from pieces ("Old " +
"Card Shop") and a translation writes whole. A name has the room of the widest
of its kind in the source: they are shown in the same places."""
import re, sys, collections

HEAD = re.compile(r"^(\[[0-9A-F ]+\]|\{:L[0-9A-Z]+\})")
CODE = re.compile(r"\{[^}]*\}")
FLOW = re.compile(r"^\{(end|jump|choose|cont|choice|if|set|call|state)\b")
PLACE = re.compile(r"^\{f8 02 [0-9A-F]{2}\}$")
# The duelling ground and the card shop, today's and the old one (string ids; their second halves are at the labels).
OWN_WORDS = {"[835C]": "L8E72", "[835D]": "L8E8E", "[835F]": None}
SHARED = ("{:L8E66}", "{:L8E84}")          # the pieces they share in the source
KINDS = ((0x8300, "types"), (0x8318, "stars and attributes"), (0x8328, "duelists"), (0x8350, "places"))


def items(path):
    out, head, body, bank = [], None, [], ""
    for number, line in enumerate(open(path, encoding="utf-8").read().split("\n"), 1):
        if line.startswith("@bank"):
            bank = line
            continue
        if head is None and line.startswith("#"):
            continue
        if HEAD.match(line):
            if head is not None:
                out.append((head, "\n".join(body), at))
            head, body, at = bank + " " + line.split("#")[0].strip(), [], number
        elif head is not None:
            body.append(line)
    if head is not None:
        out.append((head, "\n".join(body), at))
    return out


def text_of(body):
    """The item's own text: up to the code that ends it."""
    m = re.search(r"\{end\}|\{jump [^}]*\}|\{choose [^}]*\}|\{cont\}|\{f8 1[78] [^}]*\}|\{f8 28 [^}]*\}", body)
    return body[: m.end()] if m else body


def widths(body):
    plain = CODE.sub(lambda m: "\n" if m.group(0) in ("{page}", "{nl}") else ("XXXXXXX" if m.group(0) == "{call L125A}" else ""), body)
    return [len(line) for line in plain.split("\n")] or [0]


def kind_of(head):
    """The first id of a name's kind, or None: @bank names [8303] -> 0x8300."""
    found = re.search(r"@bank names \[(83[0-9A-F]{2})\]$", head)
    return max(first for first, _ in KINDS if first <= int(found[1], 16)) if found else None


def written_whole(source, made):
    """Takes the names of OWN_WORDS out of both lists, once each says what it must: today's name and, at its label, the
    old one. Returns the lists left, and what is wrong."""
    wrong, names = [], {head.replace("@bank names ", ""): (body, at) for head, body, at in made if "@bank names" in head}
    if any(label in names for label in SHARED):
        return source, made, wrong          # in pieces, as the source: compared with it
    for head, label in OWN_WORDS.items():
        body, at = names.get(head, ("", 0))
        old, old_at = names.get(f"{{:{label}}}", ("", at)) if label else (None, at)
        start = f"{{if 0047 {label}}}" if label else ""
        if not (body.startswith(start) and text_of(body[len(start):]).endswith("{end}")):
            wrong.append(f"line {at} @bank names {head}: {start}, the name and {{end}} expected")
        if old is not None and not text_of(old).endswith("{end}"):
            wrong.append(f"line {old_at} @bank names {{:{label}}}: the old name and {{end}} expected")
    taken = {*OWN_WORDS, *SHARED, *(f"{{:{label}}}" for label in OWN_WORDS.values() if label)}
    return *([item for item in which if item[0].replace("@bank names ", "") not in taken] for which in (source, made)), wrong


def main():
    source, made = items(sys.argv[1]), items(sys.argv[2])
    count = len(made)
    source, made, wrong = written_whole(source, made)
    errors, warnings = len(wrong), 0
    for line in wrong:
        print(f"error: {line}")
    room = collections.Counter()
    for head, body, _ in source:
        if kind_of(head):
            room[kind_of(head)] = max(room[kind_of(head)], *widths(text_of(body)))
    if [h for h, _, _ in source] != [h for h, _, _ in made]:
        a, b = [h for h, _, _ in source], [h for h, _, _ in made]
        for i, (x, y) in enumerate(zip(a, b)):
            if x != y:
                print(f"error: item {i}: expected {x!r}, found {y!r} (line {made[i][2]})")
                break
        else:
            print(f"error: {len(a)} items in the source, {len(b)} here; first missing/extra: "
                  f"{(a[len(b):] or b[len(a):])[0]!r}")
        errors += 1
    for (head, src, _), (_, dst, at) in zip(source, made):
        s, d = CODE.findall(text_of(src)), CODE.findall(text_of(dst))
        if "@bank names" in head:
            s, d = ([c for c in codes if not PLACE.match(c)] for codes in (s, d))
        if collections.Counter(s) != collections.Counter(d):
            gone = collections.Counter(s) - collections.Counter(d)
            extra = collections.Counter(d) - collections.Counter(s)
            # A page more or less is the translator's to choose.
            for c in ("{page}", "{nl}", "{sp}"):
                gone.pop(c, None), extra.pop(c, None)
            if gone or extra:
                print(f"error: line {at} {head}: codes missing {dict(gone)} extra {dict(extra)}")
                errors += 1
        elif [c for c in s if FLOW.match(c)] != [c for c in d if FLOW.match(c)]:
            print(f"error: line {at} {head}: codes that branch are in another order")
            errors += 1
        if "@bank descriptions" in head:
            limit, rows = 20, 8
        else:
            limit, rows = max(max(widths(text_of(src))), 32 if "@bank dialog" in head else room[kind_of(head)]), 0
        w = widths(text_of(dst))
        if max(w) > limit:
            print(f"warning: line {at} {head}: a line of {max(w)} letters, room for {limit}")
            warnings += 1
        if rows and len(text_of(dst).split("\n")) > rows:
            print(f"error: line {at} {head}: {len(text_of(dst).split(chr(10)))} lines, room for {rows}")
            errors += 1
        for page in re.split(r"\{page\}", text_of(dst)):
            n = len(CODE.sub("", page).replace("\n", ""))
            if n > 250:
                print(f"error: line {at} {head}: a page of {n} letters, 250 at most")
                errors += 1
    print(f"{count} items, {errors} errors, {warnings} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
