# Source and current status

- Title: Harukanaru Toki no Naka de 3 Ultimate, PS Vita, Japan
- Content ID: `JP0106-PCSG00992_00-HARUKA3ULTIMATE0`, APP_VER 01.00, category gd, SDK 3.57
- Package SHA-256: `efe87d8118919c1a621aeb9e7b2133af9b230a05b7ebca3959a538af63c08e6b` (size 3283158416). Keep read-only.
- Target language: English (from the `*.en.json` convention in AGENTS.md).

## Source files

The tools work on decrypted files of your own copy, in `work/source/` (see the README for paths and checksums). `original/` is pristine: do not modify it.
The original files, the licence and every key stay out of git.

## Text candidates 

| File | Bytes | Contents |
| --- | --- | --- |
| EV/EVENTSCE.DAT | 6146048 | event scenes: dialogue and choices (66,511 records with EVENTHED) |
| EV/EVENTHED.DAT, EVENTREQ.DAT, EVV_*.DAT | 0.9 MB total | EVENTHED: scene index, words, dictionary, help texts |
| DATA.BIN | 599627383 | main archive: UI, images, fonts |
| eboot.bin | 1105936 | menu and system strings, text renderer |
| credit.png, sce_sys/manual/*.png (44) | - | text in images |
| sce_sys/trophy/NPWR11890_00/TROPHY.TRP | 3098928 | trophy names |
| movie/*.mp4 (4) | - | op and title: no text but the logo; ed_00 and ed_01: staff credits |

## Scope notes

- Ultimate includes the original game and Izayoiki (Japanese Wikipedia, VNDB).
- The Yasuhira route and seasonal after-stories are DLC and are not in this package.
- Whether a title update exists was not confirmed.

## Optional files
`work/build/optional/` holds `param.sfo` (English title) and `TROPHY.TRP` (English trophies). Neither is installed by the build. The Vita3K patch of a release includes both; Vita3K accepts them. The trophy file has no valid signature and may be refused by a real Vita, so the overlay for a real Vita leaves both out.

## Names in the credits
The credits give names in kanji only. Most cast names and some staff names are well-known readings. These staff readings are guesses from the kanji and should be corrected if a source turns up:
Akiko Matsunami, Keiko Nakajou, Shuka Machino, Lee Jeonghwa, Yoo Younghwan, Youjun Takagi, Ippo Igarashi, Chie Kobayashi, Mari Yoshida, Hiroshi Suzuki, Akira Watanabe, Masahiro Nakagawa, Satoko Ueda, Naoki Kanari, Masaki Kawasaki, Manami Chida, Asami Yamamoto, Kaori Watanabe,
Nobuyasu Furukawa, Hajime Kuon, Takuto Sakura, Kunihito Takahashi, Kenji Shimada, Takayuki Kanouchi, Momoko Makiuchi, Kayoko Takaya, Noritaka Murakami, Takeshi Morita, Atelier Roke.

## Command

    python -X utf8 tools/prepare.py      unpack fonts, file names, name tables and the Japanese text into work/source
