YFM Re-Decomp, recompiled edition in Portuguese
===============================================

(Em português: LEIA-ME.txt)

A native PC version of Yu-Gi-Oh! Forbidden Memories (PlayStation, USA),
rebuilt from the decompiled game. It is a work in progress.

This is a fan edition of the Yu-Gi-Oh! Forbidden Memories Recompiled project
(https://github.com/krystalgamer/Yu-Gi-Oh-Forbidden-Memories-Recompiled). It
adds Brazilian Portuguese, a launcher with difficulty levels, a choice of 1,
3 or 5 cards per win and of the game's speed, new scenes and characters in the
story, a tournament of 18 opponents who play their strongest card, 28 cards,
12 themes of starter deck, balanced drops, and FM-Editor.html, a page that
makes mods in any browser (in Portuguese). It has no in-game editor.

You need your own copy of the game: no part of its disc comes with it,
apart from the text of the European releases' translations (below).


Getting started
---------------

1. Make a raw image of your Yu-Gi-Oh! Forbidden Memories disc (USA,
   SLUS-01411): the .bin file of a .bin/.cue pair.

2. Extract the whole release archive into a folder.

3. Start the game:
     Windows: memories-pc.exe
     Linux:   ./memories-pc   (see "Linux" below)

4. On the welcome screen, choose "Choose ROM..." and select your .bin.
   The game remembers its location; the ROM stays where you keep it.
   Cancel or Quit closes normally.

5. The launcher comes up before the game: choose the difficulty, the cards
   per win, the speed and the language, and press Play. Clear "Show at start"
   to go straight to the game; Game > Launcher... opens it again.

If you move or remove your ROM, setup asks you to locate it again. Choosing
an unsupported or unreadable file shows an error and lets you try again.
You can also place a .bin in the "game" folder beside the program to have
it detected automatically. The supported format is raw MODE2/2352, USA
SLUS-01411; select the .bin, not the .cue. ISO/CHD and other regions are
not supported.


Controls
--------

Keyboard (change these, or set up a controller, in Game > Controls on the
menu bar):

  Arrow keys   D-pad            X   Cross        S   Circle
  Enter        Start            Z   Square       A   Triangle
  Right Shift  Select           Q/W L1/R1        E/R L2/R2
                                T/Y L3/R3

  Esc          close an open menu; with none open, quit
  F5 / F7      save / load a state      F1, F2, F4  choose the state slot

Controllers (Xbox, PlayStation and most others) work out of the box.


Your files
----------

Settings, controls, memory cards, save states and your own mods are kept
in your user folder, not next to the program:

  Windows: Documents\My Games\YFM Re-Decomp
  Linux:   ~/.local/share/YFM Re-Decomp

Updates
-------

A build made in a GitHub repository tells you when that repository has a newer
release (Help > Check for updates at start turns it off). Do not update with
the original project's releases: they do not have what this edition adds.

To update, extract the new release into a fresh folder and launch it.
Your ROM selection, settings and memory-card saves stay in your user
folder. Save states may depend on the build; use an in-game save before
updating.


Mods
----

Game > Mods lists the mods the game found and lets you turn them on and
off. The release includes:

  3D Monsters  face-up monsters stand on their cards as 3D models
  Hand Camera  L1/R1 turn and L3/R3 zoom the duel camera while the
               hand is up
  AI Hard Mode optional opponent AI changes
  Yamyi Mods   optional gameplay adjustments
  Grande Torneio e História
               nine more duelists in the KaibaCorp tournament, 18 in all, and
               new scenes in the story (in Portuguese and English) with 15 more;
               they join the Free Duel too. Its setting "Cenas novas na história"
               turned off leaves the disc's own story and the tournament of 18
  Prêmios equilibrados
               every duelist gives the cards of its deck, by their rarity,
               and all 722 cards can be won
  Cartas novas 28 cards of the next generation, with pictures of your disc's
               own cards in other colors
  Decks iniciais variados
               12 themes of starter deck, one drawn for each new game
  Drop missing cards
               the 82 cards no duelist of the disc gives can be won (not
               needed with Prêmios equilibrados)
  Reward Pool Selector
               choose which card pool a won duel gives from

3D Monsters, Hand Camera and the four in Portuguese start enabled. The others
start disabled. If
you install the Forbidden Memories HD texture pack, it starts enabled when
the game finds it. Your saved choices take priority: a mod you turn off
stays off on later launches and after updates.

To make a mod yourself, open FM-Editor.html, in this folder, in a browser: it
changes drops, decks, duelists, fusions, cards and rules, works offline and on
a phone, and gives you a .zip to put in the mods folder. The project's advanced
FM Editor (tools/pc/fm_editor in the source) reaches the rest.

To install someone else's mod, put its folder in the "mods" folder of your
user folder. A mod that contains code runs as part of the game, so only
install mods from people you trust. Mod authors: see sdk/notes/modding.md,
sdk/examples/mods and sdk/tools. To build a code mod with nothing installed,
double-click sdk/build-mod.bat (64-bit Windows 10 version 1803 or newer, or 11;
a zip downloaded with a browser makes Windows SmartScreen ask once: "More
info", then "Run anyway") or run sdk/build-mod.sh (Linux x86-64 with python3
and glibc 2.34 or newer, such as Ubuntu 22.04 or Debian 12) and give it the
mod's folder: it fetches its compiler once and makes every object the mod
needs (build_mod.py is what it runs;
extract_images.py and upscale_pack.py make texture packs). A code mod for
the Android app is built through the game's guest pass (build_mod.py
--target aarch64-translated: sdk/tools/memories-guest-ir is in this SDK, and
llvm-mingw 20260922, the toolchain named in sdk/notes/modding.md, is all the
rest a Windows or Linux modder needs; see "Android code mods" there); a mod
built for the Android game before it (<name>.aarch64.o) needs building again.


Languages
---------

Game > Language plays the game in Brazilian Portuguese (this edition's own
translation, the menus too) or in the European releases' text: English
(Europe), French, German, Italian or Spanish, from the "languages" folder
beside the program. It takes effect when the game starts again.
Pictures with words in them (the main menu, the results screen) stay in
English.


Linux
-----

This is a 32-bit program, like the game it comes from. It needs the 32-bit
graphics driver (and, for sound, the 32-bit PulseAudio or ALSA library).
If you have Steam installed, you already have them. If not:

  Debian/Ubuntu:  sudo dpkg --add-architecture i386 && sudo apt update
                  sudo apt install libgl1:i386 libgl1-mesa-dri:i386 libpulse0:i386
  Fedora:         sudo dnf install mesa-libGL.i686 mesa-dri-drivers.i686 pulseaudio-libs.i686
  Arch:           enable [multilib], then: sudo pacman -S lib32-mesa lib32-libpulse

The build targets Debian 11-era system libraries. A desktop file picker
requires an XDG desktop portal or Zenity (package "zenity"). If the picker
is unavailable, put your .bin in the "game" folder beside the executable.


Problems
--------

If the game crashes or stops responding, it writes a report to the
"reports" folder in your user folder (crash-*.txt, hang-*.txt, and on
Windows a .dmp file) and shows where. Please include them, and
last-session.log from the same folder, when you report a problem.
