# Harukanaru Toki no Naka de 3 Ultimate — translation project

An English translation of **Harukanaru Toki no Naka de 3 Ultimate** (PlayStation Vita, Koei Tecmo, 2017), and the tools it is built with.
It supports the Japanese release, **PCSG00992**, version 01.00.

![Dialogue, a choice, the dictionary, narration and a help window in English](work/ui/0.1.5/overview.png)

## Contribute

The whole script is translated, but no human has proofread it yet, and most of the story has not been played in English.
To help with proofreading, playtesting or bug reports, on this project or the next one, please join the Discord:

**[discord.gg/nZBZfTDfCP](https://discord.gg/nZBZfTDfCP)**

The parts that most need a reader or a player are listed under [Status](#status).

## Play it

The current patch is on the [releases page](https://github.com/retro-trans/Harukanaru-Toki-no-Naka-de-3-Ultimate/releases/latest).

The translation covers:

- All 759 scenes, with their choices and narration, and the mini dictionary.
- Menus, battle text, help and tutorials, laid out horizontally instead of in columns.
- Text in pictures, the staff credits in both ending movies, and the 44 pages of the manual.
- English letters on the name screen.

Voices stay in Japanese. The Yasuhira route and the seasonal after-stories were sold as DLC and are not translated.

### Apply

You need Windows, the original Japanese package (`.pkg`, 3,283,158,416 bytes) and the matching licence (`work.bin` or `.rif`) from your own
copy of the game. [Getting work.bin](https://github.com/retro-trans/retro-trans-tools/blob/main/docs/VITA_WORK_BIN.md) explains how to
export it; use the folder `PCSG00992` where that page says `PCSG00264`.

| You play on | Input | Patch |
| --- | --- | --- |
| Vita3K emulator | original PKG and licence | `Haruka3-Ultimate-English-v0.8.0-Vita-PKG-patches.zip` |
| Real Vita with rePatch (**experimental, never tested**) | original PKG and licence | `Haruka3-Ultimate-English-v0.8.0-Vita-rePatch-patches.zip` |
| Either: English credits in the two ending movies (optional) | `movie/ed_00.mp4` and `movie/ed_01.mp4` | `Haruka3-Ultimate-English-v0.8.0-ending-movie-1.xdelta` and `-2.xdelta` |

1. Open [Retro Trans](https://github.com/retro-trans/retro-trans-tools/releases/latest), choose **Automatic**, and click **Refresh catalog**.
2. Select your original PKG and its licence, choose a new file name, and click **Patch**. It finds and downloads the patch itself.
   Allow 16 GB of free space.
3. In Vita3K, choose **File > Install .pkg**, and select the new package and the same licence.

The [release notes](https://github.com/retro-trans/Harukanaru-Toki-no-Naka-de-3-Ultimate/releases/latest) cover a real Vita, the ending
movies and checksums. Keep a copy of your saves: saves made in the unpatched Japanese game have not been tested. Start the game fresh after
patching; do not load an emulator snapshot from the Japanese version.

## Translate it

To fix a line, or to take the game into another language, you need your own copy of the game as **decrypted** files. This repository has no
tools or keys for decrypting it. Put the files here:

| Path | File | Size | SHA-1 |
| --- | --- | --- | --- |
| `work/source/original/DATA.BIN` | main archive | 599,627,383 | `bb0703d3a3d965a222244645a92fd466dd78e63b` |
| `work/source/original/EV/EVENTHED.DAT` | scene index and words | 448,512 | `23d4c35d474065099e7160d4770e475ee5bcd067` |
| `work/source/original/EV/EVENTSCE.DAT` | scenes | 6,146,048 | `d590d4b8cb17cadf4e9dbc4fd23bd04b44da97dd` |
| `work/source/bin/eboot.elf` | the program, as an ELF | 2,134,976 | `d26de778af1ddf0df15c510d54606a0a9f0aae9b` |

Then:

```sh
python -X utf8 tools/prepare.py              # unpack fonts, names and the Japanese text (once)
python -X utf8 tools/script_text.py check    # prove that an unchanged script rebuilds byte for byte
#   ... edit the "en" fields in work/translation/en/*.en.json ...
python -X utf8 tools/build.py                # build into work/build; lists every line that does not fit
```

A full build takes about five minutes. It wraps the lines itself, so write each line as normal text. Keep codes in braces, such as
`{w47}` (a name or dictionary word) and `{c21}` (the heroine's name), exactly as they are. The Japanese for each ID is in
`work/source/text/script.json` after `prepare.py`; it stays on your PC.

## What is here

| Path | Contents |
| --- | --- |
| [docs/formats.md](docs/formats.md) | how the archive, scripts, fonts and text engine work |
| [docs/debug_tools.md](docs/debug_tools.md) | every tool, and shortcuts for testing scenes |
| [docs/source.md](docs/source.md) | the supported edition, where its text is, and guessed staff names |
| [docs/coverage.md](docs/coverage.md) | what is translated, by scene |
| [tools/](tools) | text export, build, checking, picture and playtest tools |
| [work/translation/en/](work/translation/en) | the English translation, by scene |
| [work/glossary/glossary.json](work/glossary/glossary.json) | characters and terms, with sources |
| [tools/release.py](tools/release.py) | packs a build as patches for a release |
| [work/ui/](work/ui) | screenshots of the current version |
| [BASE_RULES.md](BASE_RULES.md) | general rules for a project like this |
| [CHANGELOG.md](CHANGELOG.md) | every version and what changed |
| [LICENSE.md](LICENSE.md) | what you may do with the tools and the translation |

## Using these tools

You need Windows and Python 3.11:

```sh
pip install numpy pillow opencv-python capstone keystone-engine unicorn
```

The pictures are drawn with fonts that come with Windows and Microsoft Office (Palatino Linotype, Arial, Segoe UI, Monotype Corsiva).
The ending credits (`ending.py`) also need `ffmpeg`. The tools never change the original files; their output goes to `work/build`.

The playtest tools (`emu.py`, `step.py`, `scene_test.py` and others) also need a local controller for Vita3K, which is not included. You do not
need them to build.

## Do not sell this

This translation is free. Do not sell it, and do not sell anything made with it: no pre-patched game files, no loaded memory cards or
consoles, no paywalled downloads.

You are welcome to fork it, fix it, or translate it into another language, for noncommercial use and with credit. The tools are under
[PolyForm Noncommercial 1.0.0](LICENSE-TOOLS.md). The English text, docs and any released patches are under
[CC BY-NC 4.0](LICENSE-TEXT.txt). [LICENSE.md](LICENSE.md) says what each one covers.

It is an unofficial fan translation of a game owned by Koei Tecmo. This repository has no game files and no Japanese script. You need your
own copy of the game.

## Credits

| Role | |
| --- | --- |
| Project lead | pow |

Translation, tools and reverse engineering were done with Claude (Anthropic), directed by pow. The translation is machine-produced and
then checked by machine: every line for consistency, and the first 11 scenes a second time against the Japanese.

The English font is [TeX Gyre Pagella](https://ctan.org/pkg/tex-gyre-pagella) by GUST e-foundry, under the
[GUST Font License](tools/fonts/GUST-FONT-LICENSE.txt). Sources for names and terms are listed in the glossary.

## Status

| | |
| --- | --- |
| Translation | 66,504 of 66,511 script records |
| Second reading against the Japanese | 11 of 759 scenes (s007 to s017), by machine |
| Human proofreading | not started |
| Playtesting | partial, in the Vita3K emulator only |

**Played in English:** the opening through Chapter 1, and Chapter 2 up to the morning after Mount Kurama, with most menus, a lost battle, and
saving and loading.

**Not played yet:** the rest of Chapter 2 and everything after it, apart from a few single scenes and both final ending movies.

**Not tested on a real Vita.** Keep a copy of your saves. To go back, remove the `rePatch/PCSG00992` folder. The patched program is larger than the original, and a console may treat it differently from the emulator.

**Known limits:** about 2,000 of some 57,600 dialogue lines end a word or so early, because the game limits how much text one line holds. A
heroine's name typed in English letters shows as garbage if that save is opened in the unpatched game. The voices never say a typed name, as in the original.

[CHANGELOG.md](CHANGELOG.md) lists every version.
