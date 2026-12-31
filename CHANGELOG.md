# Changelog

## 0.8.0 (2026-12-31, first public release, build test-22167630)

The game text, menus and pictures are the same as in 0.1.5. This version turns them into a patch that can be shared.

### Patches
- Retro Trans Automatic: makes an English package for Vita3K from the original PKG and its licence. It now includes the English home screen title and trophies, which were separate files before.
- Overlay for a real Vita with rePatch: program, text, pictures and manual. Experimental: it has never run on a console. The home screen title and trophies stay Japanese there.
- The two ending movies with English credits are separate patches, because they are too large for the package patch.
- No patch contains a complete game or a licence.
- The Vita3K package has one added file, `CREDITS/README.txt`. Vita3K cannot install the package without a folder that sorts before `DATA.BIN`.

### Changed
- The program file carries the game's own ID instead of a general one, which the overlay for a real Vita needs.
- New: `tools/release.py` packs and checks all of this.

## 0.1.5 (2026-12-30, local test build test-22167630, not released)

### Text uses the whole box
- Dialogue, choices, narration, help windows and the mini dictionary now fill each line before starting the next one. Before, lines were kept about equally long, which left much of the box empty.
- A single short word is not left alone on the last line: one more word moves down to join it.
- Full-screen narration has its own width limit, a little narrower than the dialogue bubble, so its lines stay inside the panel.

### Fixed
- Lines that begin with a form of address start with a capital ("My brother?" instead of "my brother?"). This affected 124 lines.

### Good to know
- About 2,000 of some 57,600 dialogue lines still end a word or so early, because the game stores at most 14 text units per line.

## 0.1.4 (2026-12-30, local test build test-9ab1c2a1, not released)

### English names for the heroine
- The name screen opens on a new ABC page with capital and small letters, a hyphen and an apostrophe. It takes the place of the Katakana page. Kanji and Hiragana are still there.
- The last name holds at least six letters and the first name at least eight. Longer names often fit, because common letter groups share a space: Rodriguez and Elizabeth do, Washington and Richardson lose their last letter.
- L and R and the left stick, in any direction, change between last and first name. The hints on the screen show left and right arrows. On the kanji page L and R keep their old use there.
- The cursor box stands behind the last letter.
- A typed name is shown as "Elizabeth Rodriguez" in the prompt, menus and save list, and as "Elizabeth" in dialogue, the text log and battle.
- Older saves and the default name, Nozomi Kasuga, are unchanged.

### Good to know
- A name typed with English letters is stored in the save as codes of this patch. The unpatched game and older test builds show such a name as garbage.
- As in the original game, the voices do not say a name you typed.

## 0.1.3 (2026-12-30, local test build test-846097e9, not released)

### New game font
- English is drawn in TeX Gyre Pagella, a free Palatino-style font (GUST Font License, copy in `tools/fonts`). Before, it was the plain full-width alphabet of the game's Japanese font.
- Numbers use the same font, so letters and digits match. The Japanese letters are unchanged.

### Menus
- Name entry: the kanji list stays inside its panel.
- Info submenu: the words no longer jump between left and centre, and the box is wider.
- Formation: the "Not in formation" box stays inside the page and its dots sit on the tile. The list of people that opens from it is a window of its own; before, half of the people were cut off.
- History runs from left to right, starting with Chapter 1. Items start at the top left. Direction buttons and touch follow.
- Battle: the command list sits in the gap between the enemies, and "Formation" is now "Rotate", which is what the command does.
- Bond Barriers: the chapter plate no longer runs under the title of the event.
- Battle badges: all names use the game font, so Nozomi's no longer looks different.
- Chapter chooser: more room between the chapter strips, and the question no longer covers the description.

### Fixed on the way
- B45: "Faces Seen" fits its plate in the Face Gallery.
- B46: prompts and notices are as high as their text; some were nine lines high for two lines. Yes and No are centred below them.
- B43, B47: spell names have more room on the Spells page and in battle, and are squeezed less.
- B51: help windows with several pages end below their text, too.
- B52: "???" on the battle badges of people you do not know yet is written from left to right.
- B53: the labels on the map are "Enter" and "Leave" now; "Go inside" and "Go outside" were squeezed. The two help pages that name them follow.
- B54: choices no longer cover the bubble when it stands at the top of the screen; they move below it, with their touch areas.
- B50: in the chapter chooser a tap on a strip chooses that chapter; it used to ask about the one already chosen.
- B48: the length of the key bar now follows the width of its text, so that its ornament does not run through the last word.

### Person page (Info > People)
- New layout: portrait and values in a card at the upper left, role, age and birthday below it, bonds on the right in two blocks that share one left edge.
- Role, Age and Birthday have plates of one width, with space between plate and text.
- "Attack", "Endure" and "Spirit" are no longer squeezed; the Honey Moon circle is round.

### Help
- 18 help windows named places from the old upright menus (for example "on the left" for save details that are now on the right). They match the horizontal menus now.

## 0.1.2 (2026-12-30, build test-5b5f1cb4, local test build, not released)

### Menus read from left to right
- The menus no longer show English turned on its side. Options, voice list, Download, Extras and its galleries, main menu, prompts, title ribbon, help and key bars, load and save, map menu and all its pages, name and birthday entry, chapter list and chooser, battle commands, spells, answers, formation, results and notices are horizontal now.
- Long lists use two columns: the voice list, notes and person pages.
- The direction buttons and touch follow the new places.
- Item, skill and companion cards have a wider frame, so that the English stays inside.
- Battle badges sit a little higher and no longer cover the help line.
- The key bar is one tile longer; its ornament no longer touches the last word.
- The Yes/No box sits a little lower, clear of prompts with four lines.

### Text
- Shorter labels where the space is fixed: "CGs Seen", "Faces Seen", "For Two" (cooperative skill), "Play this chapter?".
- Chapter descriptions hold at most four lines; the build checks it.

### Real hardware (not tested)
- The program is larger than the original and its data starts at a higher address. The emulator accepts this; a real Vita has not been tried.
- Every widget goes through one extra step before it is drawn. Speed on a real Vita is unknown.

Known: neighbouring chapter strips overlap the selected one, as in the original.

## 0.1.1 (2026-12-30, build test-9a484a80, local test build, not released)

Fixed during the third playtest (report in `work/playtests/haruka3-20261230-0153`):
- B39: some battle speech lost words to stars and drew the rest outside the bubble. 20 lines were affected.
- B38: a line spoken by three people at once now ends inside its short bubble.
- B36: labels with a linked word inside them were cut, such as "Power of Ryuujin" on the battle result.
- B33: "Nozomi" fits her battle badge.
- B32: the page icon of full-screen narration no longer covers the text.
- B31: the save list shows minutes with two digits (10:08, not 10:8). This was already so in the original.
- B29: place cards of the house rooms show their names.
- B26, B28, B30, B34: long names in the voice list, capitals in the Learn list, spell names and headings on the formation screens.
- B27, B35: the reset help and the second battle help break their lines evenly.
- A dozen long lines reworded so that they still fit.

Known: on the map, the dialogue bubble covers the end of the place card while one line of the next objective is shown (B37). After a lost battle the map keeps showing the dialogue keys; the original game does this too (B40).

## 0.1.0 (2026-12-29, build test-385a3d2e, local test build, not released)

### Game changes
- Dialogue, name plates, captions and choices use horizontal, proportional English.
- Choices are a vertical list: up/down (or left/right) moves, touch areas follow.
- Help, notice and prompt windows were vertical in the original. They are now horizontal and proportional, Japanese included.
- The text log lists entries as rows instead of columns. Up/Down now moves between entries and a tap selects the row it touches.
- The mini-dictionary pop-up is horizontal, and linked words in the dialogue can be tapped where they are drawn.
- The whole script is in English: every scene, choice, dictionary entry, help window, person note and battle line. See `docs/coverage.md` for counts and for what stays Japanese on purpose.
- Menus, battle labels and the save list are in English. The panels are built for upright text, so English runs down them turned sideways; long labels are narrowed to fit.
- Interface pictures (menu cards, buttons, battle panels, signs, chapter marks, poems, credits) are redrawn in English.
- The staff credits inside the two ending movies are in English. Names in Latin letters are untouched.
- The manual (44 pages) is in English with English screens. Three small pictures show a different screen from the original, because the original one needs a late save.
- Home screen text and the "Trial" label on the start picture are in English. English title (`param.sfo`) and trophies are separate optional files.
- The default heroine name stays Japanese inside the game and in saves, and is only shown as Nozomi Kasuga. The game compares it to decide whether the voices say it.
- All name plates and forms of address are in English for the whole game, and all names and titles except the developer's.
- Names inserted by the game (dialogue, captions, dictionary, text log) come from an English table. A default heroine is Nozomi Kasuga; a typed name stays as typed.
- Dialogue starts a little further right and lower, clear of the bubble's rounded corners. Lines hold at most 13 cells.

### Fixed during the first playtest
- B01: Japanese punctuation drawn with the wrong shapes in horizontal text.
- B02: prompt answers overlapped or could not be tapped.
- B03: furigana drawn over the dialogue bubble.
- B04: dialogue bubble touching the key bar.
- B05: text log drawn in vertical columns, then clipped.
- B06: dictionary pop-up drawn vertically.
- B07: text log ignored Up/Down and taps on its rows.
- B08: scrolling the log to an older entry left its name above the top edge.
- B09: name plates lost their right border and names sat off-centre.
- B10: Saku and Kagetoki's plates now follow the glossary order (Kajiwara Saku, Kajiwara Kagetoki).
- B11: the birthday prompt no longer inserts the date as Japanese numerals.

### Fixed while translating the opening
- Lines made only of a name code were built empty, so a name vanished from the sentence. The build now reports any lost code.
- A full 14-cell line followed by a line break left an empty line.
- A place name in a caption and the speaker names in the text log stayed Japanese.

### Fixed during the second playtest (test-f49fdc07)
- B12, B20: two lines reworded that read badly around a linked word or name.
- B13: long lines keep clear of the bubble's right edge.
- B14: classmates and other text name plates were missing.
- B15, B17, B18: linked words now show in English in English lines and in Japanese in lines that are still Japanese, also in battle talk, key bars and the save list.
- B16: every form of address has an English version.
- B19: a line in the rain scene showed placeholder text and the wrong speaker.
- B21: plural of "Priestess".
- B22: the dictionary pop-up has an English heading.
- B23: "No" was cut to "N" in the name and birthday prompts.
- B24: "Delete a letter" was missing from the name-entry key bar.
- B25: lines are split more evenly.

### Fixed while translating the rest
- Text log showed "KasugaNozomi" in a new game.
- Save and load list, battle panel and menus showed the default name in Japanese.
- Labels were cut or overlapped: Delete, Kanji/Hiragana/Katakana, gallery cards, tags on the People page, "0 coop skills".
- A clipped last line in person notes hid a word.
- The Extras help named the galleries differently from the menu. "Dragon God" is now "Ryuujin" everywhere.
- Skill, item and memory descriptions were cut after their first line in the one-line help bar. They now scroll in full.
- Extras: long names ran over the counts in the three galleries, and two headings ran off their panel or over the page number.
- Ending movies: pale patches behind the credits while one background fades into the next.

### Tools
- New: `tools/review.py` (consistency check), `tools/image_text.py` (pictures), `tools/manual.py`, `tools/ending.py` (ending movies), `tools/livearea.py`, `tools/trophies.py`, `tools/build_wait.sh`, `tools/load_newest.sh`, `tools/unlock_test.py` (test copy with every memory open), `tools/package.py` (numbered test package).
- The build reports key bars and prompt answers that do not fit their buffer, missing forms of address and doubled plurals. `--uneven`, `--line ID` and `--cells` show how lines are split.
- `tools/simulate_words.py` tests the English word routines without the emulator. `tools/build.py --original` puts the unpatched files back for comparison. `tools/emu.py read` pages through a scene and keeps every line.
- The program patcher refuses to patch code that has been reused.
- `tools/batch.py` exports and imports translation batches, `tools/titles.py` holds the English names table, `tools/coverage.py` writes the coverage report.
- Package decryption, archive, texture, font and script tools with unchanged-rebuild checks.
- Repeatable build, relocation-safe program patcher, memory check, routine simulator, emulator route script.
- `tools/cycle.sh` and `tools/cycle_log.sh` rebuild, cold boot and load the story save. Each build gets a "test-XXXXXXXX" ID.
- `tools/shot.py` archives a playtest screenshot with its build ID.
- `tools/strip_jp.py` writes the `*.en.json` copies that may be committed.
- Provisional sourced glossary: `work/glossary/glossary.json`.

### Hardware notes
- Not tested on a real console.
- Ending movies are encoded again in the original's format (H.264 High level 3.1, no B-frames, 960 x 544, 29.97 frames, same sound track). If they do not play, put the original `movie` files back.
- The English trophy file cannot carry a valid Sony signature. A real Vita may refuse it, so it is not part of the default files.
- 588 bytes are left in the program's own code area; nothing was enlarged or moved.
- The Vita3K sound-memory fix (`tools/emu_patch.py`) is for the emulator only and is not part of the game patch.
