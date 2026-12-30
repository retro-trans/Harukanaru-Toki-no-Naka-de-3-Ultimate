# File formats and text engine

All program addresses are ELF addresses of the original `eboot.bin` (`work/source/bin/eboot.elf`).
In Vita3K, code runs 0x1000 higher and data 0x42000 higher.

## DATA.BIN ("CDAR" v4, `tools/cdar.py`)
Header `CDAR, 4, count, seed`, then sorted u32 name hashes, then (offset, size, packed size) triples. Payloads are
zlib or stored, aligned to 0x800; a stored file has packed size = size. All 6,380 entries have names: the nested archive (entry 1591, hash `40d98a14`)
contains a hash-to-name list, saved as `work/source/names.json`.
The nested archive also holds the fonts: `fo\defont16.bin` (main), `fo\fo_hlf.tm2` (half-width digits), `fo\fo_ruby.tm2`
(ruby), `fo\palette.bin`. Gaps between files hold leftover memory, so an unchanged rebuild differs only there.

## Textures (GXT, `tools/gxt.py`)
The files named `.tm2` are standard Vita GXT, mostly linear 4/8-bit palettised.
The palette must start on a 64-byte boundary, otherwise the image is not drawn.
Main font: 117 textures of 448x112, 16x4 glyphs of 28x28, 4 bpp, in Shift-JIS order.
Page = 3*(lead) + (trail >> 6) - K, with K = 0x184 (81-84), 0x18B (87), 0x18C (88-9F), 0x24C (E0-EA). Function `0x810BEEBC`.
Codes 85, 86, EB-FC draw the "missing" glyph, so they are free.

## Event script (EV/EVENTHED.DAT + EV/EVENTSCE.DAT, `tools/script.py`)
See the module header. `tools/script_text.py` exports 66,506 records and rebuilds both files; an unchanged rebuild is byte-equal.
Jumps are absolute 24-bit addresses.

## Text drawing
| Address | Role |
| --- | --- |
| 810C40B8 | draw one glyph (rect, colour, code, shade); scales the 28x28 cell to the rect |
| 810C46BA | vertical text, 134 call sites |
| 810C4896 | vertical text with horizontal digits, 31 call sites |
| 810C4AC4 | horizontal text, 69 call sites |
| 810C4DC0 | ruby text, 28 call sites |
| 810BAC58 | ASCII to full-width code table lookup |
| 810391D4 | append a string to the message buffer (event+0x3E0): 2-byte cells, at most 200 |
| 810A6A58 | dialogue bubble: per-cell typing, voice and wait logic |
| 810A712C | dialogue bubble: draws the bubble at (684,68) and 3 lines of 14 cells (a line break after a full row used to leave an empty line; the patch at 810A536A skips it, so English uses all 14) |

## English text design
- Text stays in 2-byte cells. 0x8840 + (ASCII - 0x20) is one letter. Unused codes (leads 85, 86, EB-FC; never ending in 00, 0A or 25, which the game searches for byte by byte) stand for chunks of
  English chosen by frequency (`tools/codec.py`), so English fits the original buffers and fixed-size strings.
- Line breaks (`Layout.wrap` in `tools/build.py`): lines are filled from the top. If the last line is narrower than 15% of the box, one word moves down to it. Limits: bubble 620 pixels, 14 cells, 3 lines; narration 590 pixels; choices 586, 13, 2; help windows 700, 15, 11; dictionary 680, 30, 6.
- Narration is every line of the speaker "narration" and every line between script commands 81 and 82 (`script_text.narrated`).
- Running text also uses the codes of the name screen (`tools/name_codes.json`: every pair of letters and 636 groups of three). They are stored in saves, so that file must never change.
- Chunks are chosen in rounds: lines that end early because of the cell limit count more in the next round, help windows most of all. The result is kept in `work/build/chunks.pickle` until a text or `codec.py` changes.
- The chunk and width tables are appended to `fo\palette.bin`, which the game loads whole (pointer at 811C4CA0, original size 0x1000).
- Latin letters, punctuation and half-width digits come from TeX Gyre Pagella (`tools/fonts`, GUST Font License), drawn by `tools/latin_font.py`: size 26 in a cell of 28x28, base line at 22, so tails longer than 6 rows are shortened a little. The advance of each letter goes into the width table. The digits are in font file 03 (`fo_hlf`). Up to 0.1.2 the letters were the game's own full-width ones.
- `tools/engine_patch.py` holds all program changes:

| Surface | Hook | State |
| --- | --- | --- |
| Dialogue bubble and name plate | 810A753C, 810A7194, 810A767A, 810A81AA | horizontal, seen in game |
| Caption window (dates, notices) | 810ABF64 | horizontal, sized to the text, seen in game |
| Choices | 810AB056 and its input loop 810AA264 | stacked bars, up/down selects, seen in game |
| Shared horizontal text (settings, battle text, 69 call sites) | 810C4AC4 rewritten | proportional |
| Help, notice and prompt windows | 810ABF64 (same routine as captions), prompts 810ACD0A, 810ACA5E | vertical in the original, now horizontal; answers and their touch areas on the last line |
| Text log | 810ACEB8 (entry), 810A44D6 and 810A456E (glints) | rows instead of columns; only for the log, up/down act as right/left (81157F68, 81157FAA) and taps are tested against the drawn row (810B82A4) |
| Full-screen narration | 810A9A98 | horizontal, seen in game (start of Chapter 2) |
| Mini dictionary: linked words, highlight, pop-up | bubble 810A7608, 810A73CC, 810A795E; narration 810A99FA, 810A98EC, 810A9BA6 | horizontal box above the word (below it for words in the upper half) |
| Two-speaker layout | 810A7194 | positions set, not yet seen in game |
| Vertical labels (810C46BA: 134 call sites, 810C4896: 31) | both routines | English turned sideways, seen in game; Japanese as before |

### Mini dictionary data
- A cell id of 30000 + length * 1000 + word marks the first cell of a linked word. Ids sit beside the text cells (bubble +0x112 for text +0x166).
- Dialogue object: +0x20C selected link (-1 = closed), +0x1C40 + 8n link list (word, line, column, length), +0x3E0 entry text (0x0A ends a line), +0x890 its ids.
- 81049BD0 (table 812ED470, word) returns the title. Pop-up frame: vtable +0x34 (object, x, y, columns, [sp] lines) = 41 * columns + 31 by 28 * lines + 38 pixels.

### Names and titles
- The game copies names from tables in the program. The patch looks up the same number in an English table appended to `palette.bin`
  (`tools/titles.py`): 0-999 titles, 1000 and 1001 the default surname and given name, from 1002 one short name per speaker number.
- 81049BD0 (title by number) and 810391D4 (append to the message buffer, for cell ids from 30000) are hooked. The linked word is identified by its id, because the text pointer is a copy.
- Speaker numbers: 1-12 party (81049D7C, halfword at 812ED470 + 0x7804 + 0x34 * number), 13-87 others (8104A1D2, halfword at 812ED470 + 0xC2DA + 2 * number).
- Text log names: party 810A3CA8 and 810A400A, heroine 810A3B94 and 810A3EE4, second speaker 810A38A0, 810A38AE, 810A3DC4, 810A3DD2, title 810A3C6E and 810A3FC8.
- Forms of address: word record 1452 + 24 * speaker + target. English versions are in `address.json`, written by `tools/batch.py address`.

### Text log data
- Records of 0x2EC bytes at 81308AC0: name +0, voice +0x5C, line count +0x60, text +0x104 (32 bytes a line), second part +0x1A4 / +0x248.
- Entries are drawn in screen coordinates. Their container clips each one to the old column, so the patch sets its own clip rectangle.

## Patching rules learned
- Program words can be changed by the loader in two ways: relocation segments, and lists of references to imported variables (the stack guard,
  reached from the import table). `tools/elfpatch.py` knows both and refuses to overwrite such a word unless told to drop the reference.
- Dropped relocation entries are reused for new ones, never left as type 0.
- `tools/memcheck.py` compares the loaded program with the built file; it must report 0 unexpected differences.
- Code space: about 1.7 KB free after the original code, plus the bodies of replaced routines (`Program.cave`).

## Emulator note
Vita3K 4766 reports its own structure sizes from `sceNgsRackGetRequiredMemorySize`, which overflows a fixed area in this
game and crashes it at boot, patched or not. `tools/emu_patch.py` writes a Vita3K-only fix. It is not part of the game patch.

## Notes from the second playtest
- Word tokens in English records are written as 0x2000 + number. The token reader (810386B8) and the append routine (810391D4) return the English title for those; plain numbers stay Japanese, for lines that are still Japanese and often drawn vertically.
- English forms of address use new word records from 2640 on: 2640 + (old record - 1452). The same forms with a capital, for the start of a sentence, follow from 3216 on (marker `.u` in `tools/build.py`).
- 811583B8 (formatted copy) drops English letter codes. 810386C4, 81039AA8 and 81039AC0 call a plain copy instead.
- The dictionary pop-up is one routine for dialogue and narration. The original code it replaced (810A7978 to 810A7A3E, 810A9BBC to 810A9C86) holds other new routines, so nothing may be patched there.
- 8103A770 (word number, target, cells with end mark, 0) copies a fixed text into a buffer. Key bars allow 27 cells (8104DF70). The yes/no line allowed 8 and now allows 17 (810AC504, buffer +0x470 to +0x497). These texts must stay on one line.
- Hardware: all of these stay inside the program's own code and buffers. None of it has been tested on a real Vita.

## Horizontal menus (`tools/turn.py`)
- The game still builds its menus as columns, from right to left. While a widget draws, everything it draws is mapped to a horizontal place: a column becomes a row, letters and small pictures stay upright. Touches and the direction buttons are mapped back, so the game's own logic is unchanged.
- A layout (`T`) is a list of regions (`R(from, to, letter size)`). The first region that holds the middle of a drawing counts; the last one takes the rest. `MENUS` gives the layout for a widget by its drawing routine, and which layout the widgets beside it use.
- Voice list, chapter descriptions, notes and person pages are split into two columns because a single one would not fit.
- Panels that appear a moment before their page have a layout of their own (`EARLY`); without it the old upright panel flashed while a page opened.
- `mirror=True` with `up=True`: left and right change places, used by History, whose tiles are mirrored once more in `tools/image_text.py` so that they read correctly. `swap=True` also swaps the left and right buttons.
- `tag=LIMITS`: clipping limits set by the page still count when a layout has several regions (letter table and kanji list on the name screen).
- `over=True`: a window that opens over a page takes over from it; the widgets of the page keep the layout given for them (`RESERVE`, the people who are not in the formation; `CHOOSE`).
- Badges in battle are drawn 22 pixels higher, so that they do not cover the help line.
- Help windows name places on the screen (upper right, lower left). When a layout changes, check the words 2028 to 2160 as well.

## Sideways labels
- Menus that the step above does not cover keep their upright shape. English letters are turned 90 degrees clockwise and run down the column (`engine_patch.vertical`); the step above starts from this form, too. `tools/labels.py` lists the room for each word number; a first character of 1 to 8 narrows the text by that many sixteenths.
- Every label is one text cell, because the game copies many labels into buffers for one to four Japanese characters. Ruby above such labels is off.
- Tag boxes take their length from the text (helper at 810527C4, 810528E0, 81052A44).
- Formatted numbers go through 810C4AC4 (horizontal) and 810C4896 (sideways). Long help-bar texts scroll.
- Some labels only point to a word above 999 (w93, w101, w102, w417, w2097). They are exported as records too (`script_text.REFS`).
- Enemy names: table at file offset 0xE987, 0x34 bytes an entry.

## Default heroine name
- English names (`tools/name_codes.py`, `tools/name_entry.py`): the fields stay at 3 and 4 cells of 2 bytes, so saves keep their layout. One cell holds one to three letters. Codes for two and three letters have a lead byte 0x87-0x9F or 0xE0-0xEA and a second byte 0x01-0x3F (without 0x0A and 0x25), which Shift-JIS never uses. One letter is the font code 0x8820 + ASCII. The list is in `tools/name_codes.json`. **Never change that list**: it would change the names in existing saves.
- Both text routines write out the letters of a code while drawing. The name screen packs again after each letter (three, two or one letter a cell).
- The battle badge splits names of 3 and 4 characters into two columns (810926DE); names in English letters take the one-line path.
- Real hardware: not tested. The letter table and routines sit in the added program area, and nothing is written outside the two name fields and the patch's own buffers.
- Family name at 812EB016, given name at 812EB01E. 8105550E compares them with the defaults at 81300300 and 81300306, and the result switches the voices that say the name.
- So w1 and w2 stay Japanese (`build.KEEP`). A text that is exactly the default name is drawn in English by the sideways routines, the save list (810B011C to 810B01FC) and the log. A typed name is drawn as typed.

## Pictures and movies
- Pictures: `.tm2` entries are GXT. `image_patch.gxt` writes 8-bit palette GXT of the same size. The picture list is in `tools/image_text.py`.
- `movie/ed_00.mp4` and `ed_01.mp4` hold the same staff roll over two endings of the picture. The roll starts at frame 780, moves 3.9 down to 2.8 pixels a frame, and the last name rests from about frame 4020.
- `sce_sys/trophy/.../TROPHY.TRP`: big-endian header, SHA-1 at 0x1C over the file with that field empty; TROP.SFM and TROPCONF.SFM start with a signature.

## Windows, prompts and the key bar (0.1.3)
- Caption and help windows (drawing routine 810ABF50) are sized to the measured text. They end after their last line with text, or one line later when they have a page icon (+0x468). Exception: older prompts without an icon and with +0x498 = 0 keep their height, because their answers are written on the last line.
- The Yes/No box stands centred 22 pixels below the window that was drawn last; that window leaves its lower edge in a variable of the patch (`p.low` in `tools/engine_patch.py`).
- The key bar takes its number of tiles from the width of its text. The game used half the number of bytes, which was right for Japanese only.
- Chapter chooser: strips stand at 75% of the distances in the table 811C413C (60% in the original). `touch()` in `tools/turn.py` makes a region that only touches use.
- The dialogue bubble stands at the top while a second window is open (window +0x2D0 -> +0x221). The choice bars read two words of the patch (`p.updown`): shift, and where bubbles were drawn since the last frame. If only at the top, bars, glow, text and touch areas (choice object +0x24C) go 164 pixels lower.
