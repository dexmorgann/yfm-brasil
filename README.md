# Yu-Gi-Oh! Forbidden Memories: edição recompilada

O **Yu-Gi-Oh! Forbidden Memories** (PS1, USA) rodando direto no computador e no
celular Android, em português, com a história original e cenas novas, um torneio
maior, adversários que jogam bem e prêmios equilibrados.

É uma edição de fã do [Yu-Gi-Oh! Forbidden Memories
Recompiled](https://github.com/krystalgamer/Yu-Gi-Oh-Forbidden-Memories-Recompiled):
o jogo refeito a partir do código decompilado, não um emulador. **Traga a sua
cópia do jogo**; nada do disco vem junto, a não ser o texto das versões europeias.
O trabalho todo, do primeiro pedido até aqui, está contado em [Como esta edição foi
feita](notes/processo.md).

![O launcher: dificuldade, cartas por vitória, velocidade e idioma](docs/screenshots/launcher.jpg)

## O que esta edição tem

- **Português do Brasil** nos menus e em todos os textos do jogo
  ([como foi feito](tools/pc/pt/README.md)).
- **A história do disco, inteira e na ordem**, com cenas novas e 20 encontros pelo
  caminho ([como ficou](notes/historia.md)). O atalho do original, que pulava o Egito e
  ia direto para o torneio, não existe mais.
- **O fim do jogo tem volta.** No original, do labirinto e do Santuário das Trevas não se
  saía: era vencer um atrás do outro, sem salvar. Aqui dá para voltar à cidade depois de
  cada vitória, e todo adversário vencido fica logo no Duelo Livre
  ([como é](notes/historia.md#por-que-não-dava-mais-para-voltar)).
- **Torneio KaibaCorp com 18 duelos** em vez de 9, com a força subindo aos poucos
  ([a tabela](notes/torneio.md)).
- **32 personagens do desenho e do mangá**, com nome, rosto e baralho próprios, também
  no Duelo Livre: três Joeys, dois Yugis, Mokuba, Téa, Kisara, Marik...
  ([quem são](notes/torneio.md#os-personagens-novos)).
- **Um deck inicial diferente a cada jogo novo**, de um entre 12 temas
  ([quais são](notes/decks-iniciais.md)).
- **60 cartas novas**, das gerações seguintes à do jogo: monstros, rituais,
  equipamentos, magias e armadilhas ([a lista](notes/mais-cartas.md)).
- **Rituais que dá para usar:** os monstros que eles pedem também valem da mão
  ([como usar, e quando vale a pena](notes/rituais.md)).
- **Adversários que jogam a carta mais forte das cinco da mão** e fundem:
  raramente nas primeiras rodadas, quase sempre no fim.
- **14 níveis de dificuldade**, do Passeio no Cairo ao Pesadelo de Nitemare,
  contando o Original do PS1 e um em que o adversário tem as mesmas chances que
  você ([o que cada um faz](notes/dificuldade.md)).
- **Quem joga com uma carta dá essa carta.** As 782 caem de alguém, e quanto mais fraco
  o adversário, mais difícil é ganhar as melhores dele
  ([as chances](notes/torneio.md#os-prêmios)).
- **1, 3 ou 5 cartas por vitória**, escolhidas no launcher.
- **Velocidade de 0,5x a 4x, ou máxima**, com a música sempre no tempo dela.
- **FM Editor em português**, por toque, no celular ou no computador
  ([guia](tools/pc/editor_facil/README.md)).
- Do projeto original: tela larga, resolução até 4x, monstros em 3D, saves de
  emulador, controles e mods. O editor de cartas de dentro do jogo saiu.

![O FM Editor no computador e no celular](docs/screenshots/fm-editor-facil.jpg)

## Jogar

**Os pacotes prontos ficam em [Releases](../../releases).** Se ainda não houver nenhum lá,
[compile do código](#compilar). O guia de quem joga vai junto do programa:
[`LEIA-ME.txt`](tools/pc/release/LEIA-ME.txt). Em resumo: extraia o pacote, abra
`memories-pc.exe` (Windows) ou `./memories-pc` (Linux), aponte o `.bin` do seu
disco americano (SLUS-01411) e aperte **JOGAR**. No Android, instale o `.apk` e
escolha o `.bin` na primeira tela. Para **iPhone** há um `.ipa`, já jogado no
simulador da Apple e ainda não num aparelho: [como baixar e instalar](notes/iphone.md).

O save de um emulador (`.mcr`, `.mcd`, `.srm`, `.gme`...) entra por **Arquivo >
Importar saves...**.

## Compilar

| Para | Comando | Precisa de |
|---|---|---|
| Jogar agora, do código | `./play.sh` ou `play.bat`, com o `.bin` em `game/` | Python 3; no Linux, também `gcc` |
| Linux | `python3 tools/pc/build_game32.py` | gcc de 32 bits (`gcc-multilib`) |
| Android | `python3 tools/pc/build_game32.py --target android-arm64-v8a` | SDK e NDK do Android, JDK 17 |
| iPhone | `python3 tools/pc/build_arm64.py --target ios` e `python3 tools/pc/package_ios.py`, ou o [`ios.yml`](.github/workflows/ios.yml) no GitHub | um Mac com Xcode; o do GitHub serve |
| O FM Editor | `python3 tools/pc/editor_facil/montar.py` | Python 3 |

Os detalhes estão em [PC build](notes/pc-build.md) e [macOS
build](notes/macos-build.md). `python3 tools/pc/package.py --player` faz os pacotes de
Windows e Linux desta edição. A cada mudança, o
[`pc-build.yml`](.github/workflows/pc-build.yml) compila o jogo e roda os testes que não
precisam do disco.

## Onde mexer

| O quê | Onde |
|---|---|
| Decks, rivais e raridades | [`tools/pc/torneio`](tools/pc/torneio), que gera `mods/grande-torneio` e `mods/equilibrio` |
| Níveis de dificuldade e a cabeça dos adversários | `src/pc/cards/ai_levels.c`, `ai_brain.c`, `ai_planner.c`; o [simulador](notes/dificuldade.md#medir) mede cada mudança |
| Cartas novas e decks iniciais | `cartas_novas.py` e `iniciais.py`, em [`tools/pc/torneio`](tools/pc/torneio) |
| Cenas da história | [`roteiro.txt`](notes/historia.md#mudar-o-roteiro), na mesma pasta |
| Launcher | `src/pc/platform/launcher_window.c` |
| Textos do jogo em português | [`languages/pt.txt`](languages/pt.txt) |
| Menus em português | `src/pc/text/ui_pt.c` |
| FM Editor | [`tools/pc/editor_facil`](tools/pc/editor_facil/README.md) |

---

# The original project

This edition is built on **Yu-Gi-Oh! Forbidden Memories Recompiled**, a native PC
port of the game's decompiled source: the game code was decompiled by hand and AI
that matches the original byte for byte, then ported to PC. What follows is its
own front page. Its releases, its [Discord](https://discord.gg/7DbsjUtsEQ) and its
issue tracker are the original project's: this edition's changes are not theirs to
support.

- Up to 4x internal resolution, widescreen and HD text
- **3D Monsters**: face-up monsters stand on the field as their battle models
- Optional **Forbidden Memories HD** pack: redrawn cards, frames and portraits
- Mods: framework for new cards past the original 722, fusions, textures, music, gameplay tables
- The advanced **[FM Editor](tools/pc/fm_editor/README.md)** (Python): cards, art, fusions, duelists, decks, packs, the title screen and more
- **Game > Language**: the European releases' own English, French, German, Italian and Spanish

**HD pack:** from the original project's
[releases](https://github.com/Unchiga/Yu-Gi-Oh-Forbidden-Memories-Recompiled/releases),
download `yfm-redecomp-hd-mod-<version>.zip` and extract it into the game folder, so
that `mods/assets-hd` stands beside the other mods. It is on by default.

**Languages:** `languages/*.txt` is the text of the five European releases, read off the
PAL discs by the port itself, and `pt.txt`, this edition's translation. With the discs in
`game/pal`, `python3 tools/pc/export_languages.py` writes the five again, and `--check`
compares them ([Translations](notes/translation.md), "The official languages"). They are
the only game data in the repository: text, no pictures.

**Code mods** need a build for each system; on macOS ARM64 see
[macOS code mods](notes/modding.md#native-macos-arm64-code-mods), and for save states'
limits there, [save-state compatibility](notes/macos-arm64.md#save-state-use-and-compatibility).

## Decompilation

A byte-matching decompilation of the seven PlayStation releases of
**Yu-Gi-Oh! Forbidden Memories**. Every change must rebuild each retail
executable and overlay exactly.

> [!IMPORTANT]
> No game data or proprietary Psy-Q tools are included. Place legally obtained
> copies beneath `game/` (ignored by Git); see [setup](notes/setup.md).

### Supported discs

Single-track BIN images, as catalogued by Redump:

| Version | Serial | BIN CRC32 | BIN SHA-256 |
|---|---|---|---|
| North American | `SLUS-01411` | `73e4c771` | `6e22494a45bf50fa2d239cd3819a57163a5f9b91e0365babc3e101509b5c3a7c` |
| Japanese | `SLPM-86398` | `4e518766` | `d7258b02b563c46b3eb6795004ad484abe7d0eba46202f916a08821c7c85505e` |
| European | `SLES-03947` | `bf9bfdd1` | `0c8e0a04ffdeaff65b9eb1965d3eecace2782f628ba86e8deb28ea0ebc934f22` |
| French | `SLES-03948` | `e3002118` | `9ef0d0ba5e42b838bd8312ecfe4071b09c44bc08ee896f6b76f913a41fe4b835` |
| German | `SLES-03949` | `c243c4f8` | `6285a80fccca6145ef865aa3db55b472d200d6ba0a11bf0528e869d6bf8e279c` |
| Italian | `SLES-03950` | `260df093` | `8bc2ef9ffee44ab9aae85b67b41337f3b1f50d87598f11a3f60e5dfaf7109d73` |
| Spanish | `SLES-03951` | `1b25094c` | `9a83440569ff080b408ab89db6d44444d0ec55dc853b1fd47fb523bd2647e13d` |

### Project status

<details>
<summary>Progress</summary>

<!-- BEGIN GENERATED PROGRESS -->

| Version | Main exe | credits | duel_effects | exodia | free_duel | main_menu | options | overworld | password | MODEL |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| North American (`SLUS-01411`) | 1,195/1,195 | 6/6 | 85/85 | 7/7 | 9/9 | 31/31 | in main | 30/30 | 27/27 | 5,911/5,911 |
| Japanese (`SLPM-86398`) | 1,196/1,196 | 6/6 | 85/85 | 7/7 | 9/9 | 31/31 | in main | 30/30 | 27/27 | 5,911/5,911 |
| European (`SLES-03947`) | 1,201/1,201 | 5/5 | 85/85 | 7/7 | 9/9 | 31/31 | 16/16 | 30/30 | 54/54\* | 5,911/5,911 |
| French (`SLES-03948`) | 1,201/1,201 | 5/5 | 85/85 | 7/7 | 9/9 | 155/155 | 16/16 | 30/30 | 54/54\* | 5,911/5,911 |
| German (`SLES-03949`) | 1,201/1,201 | 5/5 | 85/85 | 7/7 | 9/9 | 155/155 | 16/16 | 30/30 | 54/54\* | 5,911/5,911 |
| Italian (`SLES-03950`) | 1,201/1,201 | 5/5 | 85/85 | 7/7 | 9/9 | 155/155 | 16/16 | 30/30 | 54/54\* | 5,911/5,911 |
| Spanish (`SLES-03951`) | 1,201/1,201 | 5/5 | 85/85 | 7/7 | 9/9 | 155/155 | 16/16 | 30/30 | 54/54\* | 5,911/5,911 |

_Matched C functions / inventoried functions. Main exe counts game-owned code (Psy-Q SDK assembly is kept as-is); MODEL sums every other MODEL.MRG image once per disc location. Generated by `make progress` from `config/*/functions.csv` and `config/*/overlays/*_functions.csv`._

\* Every version stores the combined name-entry/password module twice, once for the name-entry package and once for the password package. The PAL releases register both copies; North America and Japan register only the password copy.

<!-- END GENERATED PROGRESS -->

</details>

### Quick start

Place each version's executable and `DATA` archives under `game/` at the paths
listed in its `config/<serial>/files.sha256`, e.g. `game/SLUS_014.11` and
`game/DATA/*.MRG` for North America, or `game/japanese/SLPM_863.98` and
`game/japanese/DATA/*.MRG` for Japan. For North America, `make disc-files`
extracts the `DATA` files from `game/rpg-yfm.bin`/`.cue`.

```sh
make tools                                   # pinned Python env, binutils, GCC 2.8.1 and MASPSX
make compiler-272-prebuilt compiler-280-prebuilt   # GCC 2.7.2 CDK and 2.8.0, used by MODEL overlays
make compiler-272-cygnus                     # Cygnus GCC 2.7.2 from source, used by the safechk module (safecheck2003)
make verify-inputs                           # check the North American inputs
MAKEFLAGS=-j"$(nproc)" make match            # rebuild SLUS-01411 and compare byte-for-byte
MAKEFLAGS=-j"$(nproc)" make match-overlays   # extract, rebuild and compare its overlays
```

Other versions use `verify-<region>-inputs`, `<region>-match` and
`<region>-match-overlays` with `japanese`, `european`, `french`, `german`,
`italian` or `spanish`. For edit loops, seed the cache after a clean match and
use `make match-incremental` (see [build](notes/build.md#incremental-edit-builds)).
`make audit` runs the full repository check. Lower `-j` on memory-constrained
systems.

### Repository layout

| Path | Contents |
|---|---|
| `src/game/` | Matching C for the main executables, with per-version wrappers in `japanese/`, `european/`, `french/`, `german/`, `italian/`, `spanish/` |
| `src/overlays/` | Matching C for the runtime overlays, one directory per module family |
| `src/psyq/` | Psy-Q SDK declarations |
| `src/types.h` | Fixed-width integer types shared by every C file |
| `config/<serial>/` | Per-version function inventories, matching manifests, symbols, split and overlay configuration; the named compiler profiles are in `config/slus_01411/compiler_profiles.json` |
| `tools/project/` | Build, split, matching, inventory and report scripts (with tests) |
| `tools/bootstrap/` | Pinned toolchain and Python environment installers |
| `tools/trace/`, `tools/ida/` | Emulator trace scripts and IDA symbol import/export |
| `notes/` | Research and detailed documentation |
| `game/` | Retail inputs (ignored) |
| `tmp/` | Generated split output, builds, extracted overlays and reports (ignored) |

Run all commands from the repository root.

### Decompilation docs

- [Setup](notes/setup.md), [build](notes/build.md) and [toolchain](notes/toolchain.md)
- [Psy-Q runtime and SDK](notes/psyq.md)
- [Runtime overlays](notes/overlays/README.md) and [French matching](notes/french-matching.md)
- [Decompilation plan](notes/decompilation-plan.md) and [semantic naming](notes/semantic-naming-pass.md)

## Docs

Em português: [como esta edição foi feita](notes/processo.md) · [história](notes/historia.md)
· [torneio, personagens e prêmios](notes/torneio.md) · [decks
iniciais](notes/decks-iniciais.md) · [cartas novas](notes/mais-cartas.md) ·
[dificuldade](notes/dificuldade.md) · [FM Editor](tools/pc/editor_facil/README.md) ·
[tradução](tools/pc/pt/README.md)

[Modding](notes/modding.md) · [Advanced FM Editor](tools/pc/fm_editor/README.md) · [More cards](notes/more-cards.md) ·
[More duelists](notes/more-duelists.md) · [Fusion helper](notes/fusion-helper.md) · [Card drops](notes/card-drops.md) ·
[Card packs](notes/card-packs.md) · [Translations](notes/translation.md) · [Updates](notes/updates.md) ·
[Setup](notes/setup.md) · [Build](notes/build.md) · [Releases](notes/pc-release.md)

## License

The PC port (`src/pc/`, `tools/pc/`, `tests/pc/`, `mods/`, `examples/` and the build
and play scripts) is [MIT](LICENSE), by Unchiga and the Yu-Gi-Oh! Forbidden Memories
Re-Decomp contributors: keep the copyright notice, and please link back to [the original
project](https://github.com/krystalgamer/Yu-Gi-Oh-Forbidden-Memories-Recompiled). This
edition's changes are under the same license. The decompilation builds on [memories-decomp](https://github.com/krystalgamer/memories-decomp)
by its authors. Yu-Gi-Oh! and Forbidden Memories belong to Konami.
