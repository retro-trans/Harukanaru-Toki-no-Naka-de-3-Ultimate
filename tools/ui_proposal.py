"""Write work/ui/0.1.2/proposal.html: old (0.1.1) and current (0.1.2) pictures side by side, and proposed changes with mock-ups."""
import json, os, html
from PIL import Image, ImageOps
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); O = os.path.join(R, "work/ui/0.1.2/proposal")
P = os.path.join(R, "work/playtests/haruka3-20261230-0153"); F = os.path.join(R, "work/emulator/frames")
L = json.load(open(P + "/screenshots.json", encoding="utf8")); L = L if isinstance(L, list) else L.get("screenshots") or list(L.values())[0]
ID = {x["id"]: x["file"] for x in L}
def new(n): return Image.open(f"{F}/{n:04d}.png").convert("RGB")
def old(n): return Image.open(f"{R}/work/ui/survey/{n}.png" if isinstance(n, str) else f"{P}/{ID[n]}").convert("RGB")
def put(im, name, w=None):
    if w: im = im.resize((w, round(w * im.height / im.width)), Image.LANCZOS)
    im.save(f"{O}/{name}.png"); return f'<img src="proposal/{name}.png" alt="" loading="lazy">'
PAIRS = [("Main menu", 2, 7998), ("Options", 3, 7991), ("Voice per character", 111, 7996), ("Download", 8, 7918), ("Extras", 11, 8163), ("CG Gallery", 12, 8165), ("Music Gallery", 17, 8168), ("Load and save", 19, 8012), ("Yes/No prompt", 21, 8014),
         ("Name entry", "n3", 8182), ("Birthday", "b20", 8189), ("Map choice", 60, 8018), ("Place card", 80, 8067), ("Map menu", 27, 8020), ("Info submenu", 160, 8021), ("People", 35, 8027), ("Person", 36, 8026), ("Person: skills", 43, 8198), ("Person: notes", 45, 8200),
         ("Spells", 159, 8030), ("Cooperative Skills", 47, 8033), ("Skills", 56, 8046), ("Learn", 120, 8052), ("Learn: level", 53, 8053), ("Formation", 62, 8060), ("Records", 73, 8064), ("Chapter chooser", "chooser", 8157),
         ("Battle commands", 91, 8087), ("Battle: spell", 102, 8118), ("Battle: info", 101, 8114), ("Battle: formation", 95, 8108), ("Battle speech", 92, 8128), ("Battle result", 130, 8139)]
rows = "".join(f"<tr><th>{t}</th><td>{put(old(a), 'old%02d' % i, 400)}</td><td>{put(new(b), 'new%02d' % i, 400)}</td></tr>" for i, (t, a, b) in enumerate(PAIRS))

def commands():
    a, b = new(8087), new(8088); c = b.copy()
    for y in (106, 153, 199, 244): c.paste(a.crop((408, y, 552, y + 28)), (554, y))
    return a, c
def history():
    a = new(8039); c = a.copy(); q, e = 138, 182; c.paste(a.crop((300, q, 301, e)).resize((90, e - q)), (634, q))
    two, arrow, one = a.crop((640, q, 677, e)), ImageOps.mirror(a.crop((677, q, 685, e))), a.crop((685, q, 716, e))
    c.paste(one, (240, q)); c.paste(arrow, (271, q)); c.paste(two, (279, q)); return a, c
def items():
    a = new(8207); c = a.copy(); box = (234, 74, 725, 452); c.paste(ImageOps.mirror(a.crop(box)), box[:2]); return a, c
def pair(name, ab, box=None):
    a, b = (x.crop(box) if box else x for x in ab); return f'<div class="p"><figure>{put(a, name + "_now", 480)}<figcaption>Now</figcaption></figure><figure>{put(b, name + "_mock", 480)}<figcaption>Mock-up</figcaption></figure></div>'
def now(name, n, box=None): im = new(n); return f'<div class="p"><figure>{put(im.crop(box) if box else im, name + "_now", 480)}<figcaption>Now</figcaption></figure></div>'
C = [("Fix first", [
        ("Kanji list on the name screen", "The fourth row sits below its panel. Make the panel one row taller.", now("kanji", 8184, (380, 60, 960, 440))),
        ("Info submenu", "Words jump between left and centre as the cursor passes. Keep all of them on the left, and widen the box so that \"Cooperative Skills\" is no longer squeezed.", pair("submenu", (new(8038), new(8021)), (40, 40, 520, 320))),
        ("\"Not in formation\" list and unlocked Bond Barriers", "Not seen yet: the story has not unlocked them. The list of people left out may come out jumbled. Open both with a temporary test copy and give each its own layout.", "")]),
     ("Reading order", [
        ("History", "Chapters run from right to left. Start on the left, turn the arrows, and swap the left and right buttons to match.", pair("history", history())),
        ("Items", "The first item is at the top right. Start at the top left; buttons and touch follow.", pair("items", items()))]),
     ("Easier to read", [
        ("Battle commands", "The list covers the middle enemy. Move it into the gap to the right. Needs a check with one, two and three enemies.", pair("commands", commands())),
        ("\"Formation\" in battle", "The word is squeezed to fit. Use \"Rotate\", which is also what the command does.", now("rotate", 8094, (380, 180, 580, 290))),
        ("Name on Nozomi's badge", "It uses another typeface than the other badges, because the player can change the name. Redraw the other badges in the same typeface.", now("badge", 8094, (90, 340, 960, 520))),
        ("Chapter chooser", "The next chapter's strip covers the previous title, and the prompt covers the description. Space the strips out and move the prompt below the text.", now("chooser", 8157))]),
     ("Separate, larger job", [
        ("English letters for the player's name", "The name screen only offers Japanese letters. Add an A to Z page. The name fields are short, so the length limit and the save data must be examined first.", now("letters", 8182))])]
n = 0; body = ""
for h, xs in C:
    body += f"<h2>{h}</h2>"
    for t, d, p in xs: n += 1; body += f"<section><h3>{n}. {html.escape(t)}</h3><p>{html.escape(d)}</p>{p}</section>"
open(os.path.join(R, "work/ui/0.1.2/proposal.html"), "w", encoding="utf8", newline="\n").write(f"""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Menu layout proposal</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:1040px;margin:32px auto;padding:0 16px;color:#222;background:#fff}}h1{{font-size:26px}}h2{{margin-top:40px;border-bottom:1px solid #ccc}}h3{{margin:24px 0 4px}}p{{max-width:70ch;margin:4px 0 12px}}
.p{{display:flex;gap:16px;flex-wrap:wrap}}figure{{margin:0;flex:0 1 480px}}img{{max-width:100%;display:block}}figcaption{{color:#555;font-size:14px}}th{{text-align:left;vertical-align:top;padding:8px 16px 8px 0;font-weight:600}}td{{padding:8px 8px 8px 0}}</style>
<h1>Menu layout proposal</h1><p>Pictures of the current state are from build 0.1.2 in the emulator. Mock-ups are edited pictures, not the game.</p>{body}
<h2>Screens that were sideways: 0.1.1 and 0.1.2</h2><table><tr><th></th><th>0.1.1 or earlier</th><th>0.1.2</th></tr>{rows}</table></html>""")
print(n, "changes,", len(PAIRS), "pairs")
