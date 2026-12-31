# Debug tools

All commands run from the project root with `py -3.11 -X utf8`. The emulator is a separate copy in `work/emulator/vita3k` (volume 0, headless, port 18820).

| Command | Use |
| --- | --- |
| `tools/prepare.py` | once: unpack what the other tools need from your own decrypted copy |
| `tools/build.py [--install] [--trace]` | build the English files, report problems (codes, width, lines), copy them into the project emulator |
| `tools/emu.py start / stop` | start or stop the project emulator only |
| `tools/emu.py intro [title, menu, name, birthday]` | go to the first scene, or stop at that screen (recognises screens, no fixed timing) |
| `tools/emu.py play OUT.png STEP...` | press buttons and save a contact sheet |
| `tools/emu.py skip / mash` | run through scenes quickly |
| `tools/cycle.sh` | stop, build, install, cold boot, load the newest story save; the build ID goes to the current playtest folder |
| `tools/cycle_log.sh OUT.png` | the same, then four lines on and the text log |
| `tools/shot.py STAGE FRAME SCREEN ROUTE [BUG RESULT NOTE]` | add a frame to the current playtest's screenshot list |
| `tools/build.py --original` | put the unpatched files back into the project emulator |
| `tools/build.py --uneven / --line ID / --cells` | show lines that split unevenly, one line's split, or the length of key bars and answers |
| `tools/emu.py read OUT.png SECONDS ANSWERS` | page through a scene and keep a frame of every line |
| `tools/test_rows.py` | run the dialogue line splitter alone on 84 messages, full rows included |
| `tools/scene_test.py SCENE [RECORD]`, `restore` | TEST ONLY: loading save slot 5 plays that scene and then jumps to the record, e.g. `224 s224:49` for narration. The set-up is skipped, so speakers may show as ??? and the scene can stop after a choice. A normal `--install` build also undoes it |
| `tools/simulate_words.py` | run the word routines (with the letter groups of the last build) alone and compare them with the word lists |
| `tools/memcheck.py` | compare the loaded program with the build (after `--install` and `start`) |
| `tools/test_names.py` | type, read and delete some 680 names with the program's own routines, without the emulator (under a minute) |
| `TEST_NAME="Given Family" tools/build.py --engine --install` | throwaway program: opening the list of saves gives the heroine this name, to check menus with an old save. Build again without it afterwards |
| `tools/simulate.py` | run the shared horizontal text routine alone and list what it would draw |
| `tools/trace_text.py read` | which code draws the text on screen now (needs a `--trace` build) |
| `tools/find_text.py HEX [BEFORE] [SHOWN]` | find bytes, such as a line's codes, in the running emulator's memory (read only, a few seconds) |
| `tools/gdb.py`, `tools/watch.py` | breakpoints and memory change search |
| `tools/disasm.py FROM TO`, `tools/xref.py ADDR...` | read the original program |
| `tools/script_text.py extract / check` | export the script; prove the unchanged rebuild |
| `tools/batch.py import SCENE FILE` | import lines written as `number\|text`; reports missing records and codes |
| `tools/batch.py plates FILE`, `tools/batch.py address` | import name plates; write the forms of address from the tables in the tool |
| `tools/titles.py` | English names table and the short names used in the text log |
| `tools/coverage.py` | write `docs/coverage.md` |
| `tools/review.py [CHECK [COUNT]]` | find leftovers, odd lengths, missing names and other likely problems in the whole translation |
| `tools/build_wait.sh [--install]` | build and wait for the result (about 70 seconds; stop the emulator first, never run two at once) |
| `tools/load_newest.sh OUT.png STEP...` | start, load the newest save, then press buttons like `emu.py play` |
| `tools/image_text.py OUT` | sheets of the English pictures |
| `tools/manual.py OUTDIR [PAGE...]` | draw the manual pages (put them in `work/build/sce_sys/manual`) |
| `tools/livearea.py work/build` | home screen files, and the optional `param.sfo` |
| `tools/release.py VERSION RETRO_TRANS_TOOLS` | pack the build as patches for a public release (see the top of the file) |
| `tools/trophies.py work/build/optional/TROPHY.TRP` | optional English trophies |
| `tools/ending.py prepare / still / join` | English credits in the ending movies; see the note at the top of the file |
| `tools/package.py 0.x.y` | pack the current build as `work/output/haruka3-en-0.x.y.zip` and check it (holds game data: local testing only). Older packages are kept as `haruka3-en-OLD.from-NEW.xdelta`; rebuild one with `xdelta3 -d -B 1073741824 -s NEW.zip FILE.xdelta OLD.zip` |
| `tools/unlock_test.py [restore]` | TEST ONLY: installs a copy of the program that counts every memory as seen (patch at 8103CC2E), to reach late scenes from Extras > Memories. `restore` puts the real program back; always run it afterwards |
| `tools/eboot_text.py` | list Japanese strings in the program |
| `tools/ui_table.py`, `tools/image_patch.py OUT.png` | interface images, original and English |

Addresses: code at run time = listed address + 0x1000. Data moves with the size of the program (0x20000 in 0.1.2; `trace_draw.slide()` reads it from the emulator's log). Known addresses are in `docs/formats.md`.

Build ID (`work/build/build_id`): fingerprint of the program, the script files and every archive entry the build replaces.
Builds before 2026-12-29 09:00 hashed the whole output files instead, so their IDs cannot be recomputed with the current tool.

`memcheck.py` pauses the game while it reads, so do not run it at the same time as `emu.py play` or `read`.

## Tools for the horizontal menus

- `tools/ui_proposal.py`: writes `work/ui/0.1.2/proposal.html`, the menu layout proposal with old and current pictures side by side.
| Command | Use |
| --- | --- |
| `tools/build.py --engine --install` | program only, a few seconds. Add `--tracedraw` for a survey build: the menus keep their original columns and every draw is logged |
| `tools/build_wait.sh --install` | full build, in the background (under a minute; four to five minutes after a dialogue text or `codec.py` changes, because the letter groups are chosen again; stop the emulator first and wait for `=== done`) |
| `tools/survey.py NAME STEPS...` | picture, widgets and every draw of a screen, into `work/ui/survey` (needs `--tracedraw`) |
| `tools/widgets.py`, `tools/trace_draw.py`, `tools/funcs.py HEX...` | widgets on screen, log of the draws, function with its callers and tables |
| `tools/load_slot.py SLOT [CURSOR]` | load a save from the title, checking each step. The cursor starts on the newest save. Not for survey builds |
| `tools/until.py CLASS[,CLASS] SECONDS [BUTTON,BUTTON...]` | press buttons in turn until a widget of that class is on screen |
| `tools/step.py FOLDER KEYS...` | press keys one by one, timed by display frames, and keep a picture after each. Use it instead of `emu.py play` when the PC is busy |
| `tools/opening.py OUT.png BUTTON [SECONDS]` | what is on screen while a page opens |
| `tools/card_info.py` | kind and picture sizes of the info card on screen |
| `tools/unlock_test.py chooser` | TEST ONLY: the chapter chooser opens at the end of Chapter 1. `restore` undoes it |
| `tools/unlock_test.py pages` | TEST ONLY: everyone who has not joined counts as "not in formation", and all Bond Barriers of a person are shown as broken. `restore` undoes it |
| `tools/card_test.py SCENE TEXT CONSTANTS [people/spells]` | TEST ONLY: changes the first commands after a text into item, companion, skill or cooperative skill cards. `card_test.py 9 17 350,357,361` shows them right after save slot 5. `restore` undoes it |

Always put the real program and script back after a TEST ONLY tool (any `--install` build does it too).

## Addresses found for the horizontal menus
| Address | What |
| --- | --- |
| 810DB0F0 | draws one widget; the hook of `tools/turn.py`. Key = drawing routine, entry +0x2C of the table of the class |
| 810BB032 | start of a drawing pass |
| 81051F92, 8109EC48 | frames made of nine pieces |
| 8106B46C | People page of one person (`PERSON` in `tools/turn.py`). 8106B54A, 8106B5C8, 8106B6B4: plates of role, age and birthday; 8106B564: person number for the role; 8106B260: card with the three values |
| 810528BC | coloured label (tag). Its length comes from the text; a smallest length for the next one can be set (`least` in `tools/engine_patch.py`) |
| 810C1B2A, 810C1B7C | clipping rectangles |
| 81059432, 8105BA6E, 8105DEFA | chapter list, chapter chooser, chapter title card. 8105ACF0 loop of the chooser, 8105837A branch that opens it |
| 8104C794 | command menu: six cards on the map, three on the chapter list, two in dialogue (+0x24 = its left edge) |
| 81045C3E | info card: item shown, received or lost, skill, companion (kind at +0x144) |
| 81046C96 | notice of a cooperative skill |
| 8103A01A | builds a text from a word number; the limit is in cells |
| 81059D8C | distance of the strips in the chapter chooser in percent (kept at +0x69 of 9CShouList); table of places 811C413C, the chosen strip is the sixth |
| 8104DF7A | length of the key bar in tiles of 28 pixels, from the width of its text (kept at 81308450 + 0x74; one more with the back button) |

## Addresses found in the third playtest
| Address | What |
| --- | --- |
| 81049A9C, 81063D38 | place card on the map: copies the name, draws it |
| 810AEB8A to 810AEC72 | save list: date and time, formats at 811C4B70 to 811C4B78 |
| 810A9CA6 | full-screen narration: position of the page icon |
| 81092702 to 81092A0E | battle badges: names |
| 810A132C, 810A1494, 810A163C, 810A17E4 | battle speech: split the text at byte 0A and draw each part (columns 42 pixels apart). The search ignores two-byte codes, so no code may end in 0A |
