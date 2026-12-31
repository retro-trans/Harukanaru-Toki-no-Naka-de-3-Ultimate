"""Pack the current build as patches for a public release. Nothing in the result is a game file: every patch needs the player's own copy.
usage: release.py VERSION RETRO_TRANS_TOOLS        e.g. 0.8.0 E:/Projects/retro-trans-tools      (commit first: the manifest names the current commit)
       release.py inventory RETRO_TRANS_TOOLS PKG LICENCE        once: size and SHA-256 of every file of a clean installation, as Retro Trans unpacks it (work/source/inventory.json)
Output in work/output/release-VERSION:
  *-Vita-PKG-patches.zip + VITA-PKG.json          Retro Trans Automatic, for Vita3K
  *-Vita-rePatch-patches.zip + VITA-REPATCH.json  overlay for a real Vita
  *-ending-movie-N.xdelta + BUILD-MANIFEST.json   the two ending movies, which are too large for the ZIPs"""
import hashlib, json, os, re, shutil, subprocess, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

R = Path(__file__).resolve().parent.parent; B = R / "work/build"; O = R / "work/source/original"
TITLE = "PCSG00992"; CONTENT = "JP0106-PCSG00992_00-HARUKA3ULTIMATE0"; SHORT = "Haruka3-Ultimate-English"; GAME = "harukanaru-toki-no-naka-de-3-ultimate"
NAME = "Harukanaru Toki no Naka de 3 Ultimate"; REPO = "retro-trans/Harukanaru-Toki-no-Naka-de-3-Ultimate"
PKG = dict(bytes=3283158416, sha256="efe87d8118919c1a621aeb9e7b2133af9b230a05b7ebca3959a538af63c08e6b"); APP = "0.5.24"
# What the console allows the program to do. ID and capabilities are in the header of the game's own eboot.bin; the attributes are the ones games
# get from the console (the same in two other released games). No secrets: the rest is zero.
AUTH = bytes.fromhex("e003ce1c10000021" + "00" * 8 + "2000000040000f0000000000ffffffff" + "00" * 16 + "40058007400033000400002540000000" + "000000000000000000000000ffffffff" + "00" * 64)
# Added to the Vita3K package. Its folder must sort before DATA.BIN: Vita3K makes the game folder when it meets the first folder of a package, and
# the patcher writes the files in alphabetical order. Without it, DATA.BIN comes first, is lost, and the installation fails.
CREDITS = """Harukanaru Toki no Naka de 3 Ultimate - English translation {v}

Project lead: pow
Translation and tools: made with Claude (Anthropic), directed by pow
Project: https://github.com/retro-trans/Harukanaru-Toki-no-Naka-de-3-Ultimate
Discord: https://discord.gg/nZBZfTDfCP

This patch is free. Do not sell it. The translation is under CC BY-NC 4.0 (https://creativecommons.org/licenses/by-nc/4.0/).
It is an unofficial fan translation. The game belongs to Koei Tecmo.

The English font is TeX Gyre Pagella by GUST e-foundry, under this licence:

"""
MOVIES = ("movie/ed_00.mp4", "movie/ed_01.mp4")


def ident(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while c := f.read(1 << 22): h.update(c)
    return dict(bytes=os.path.getsize(p), sha256=h.hexdigest())


def targets():
    """Files of the build that replace a file of the game: path in the game -> file."""
    T = {}
    for p in sorted(B.rglob("*")):
        r = p.relative_to(B).as_posix()
        if p.is_file() and r in SRC and r not in MOVIES: T[r] = p
    T["sce_sys/param.sfo"] = B / "optional/param.sfo"; T["sce_sys/trophy/NPWR11890_00/TROPHY.TRP"] = B / "optional/TROPHY.TRP"
    return T


def console(r): return r == "eboot.bin" or r == "DATA.BIN" or r.startswith(("EV/", "sce_sys/manual/"))


def pack(name, js, data, D, out):
    raw = (json.dumps(data, indent=1) + "\n").encode(); (out / js).write_bytes(raw)
    with zipfile.ZipFile(out / name, "x", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        def put(n, b): i = zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o100644 << 16; z.writestr(i, b)
        put(js, raw)
        for row in [x["patch"] for x in data["files"]] + data.get("extras", []): put(row["name"], (D / row["name"]).read_bytes())


def inventory(tools, pkg, lic):
    sys.path.insert(0, tools); from retro_trans import core, vita_pkg; from retro_trans.vita_downloads import VitaReleaseClient
    cache = core.cache_directory(); (R / "work/output").mkdir(exist_ok=True)
    with vita_pkg.decrypted_source(Path(pkg), Path(lic), R / "work/output/x.pkg", VitaReleaseClient(cache=cache), cache, None, None, title_id=TITLE, workspace=True, package_identity=PKG) as w:
        L = [dict(path=f.relative_to(w["source"]).as_posix(), **ident(f)) for f in sorted(w["source"].rglob("*")) if f.is_file()]
    (R / "work/source/inventory.json").write_text(json.dumps(L, indent=1)); print(len(L), "files")


def main(v, tools):
    global SRC
    assert re.fullmatch(r"0\.\d+\.\d+", v); sys.path.insert(0, tools); from retro_trans import core, release, vita_repatch, vita_translation
    SRC = {x["path"]: dict(bytes=x["bytes"], sha256=x["sha256"]) for x in json.load(open(R / "work/source/inventory.json"))}
    out = R / ("work/output/release-" + v); D = R / "work/output/release-tmp"; assert not out.exists(), str(out) + " exists"; shutil.rmtree(D, ignore_errors=True); D.mkdir(parents=True)
    git = lambda *a: subprocess.run(["git", "-C", str(R), *a], capture_output=True, text=True, check=True).stdout.strip()
    commit = git("rev-parse", "HEAD"); dirty = git("status", "--porcelain"); assert not dirty or "--draft" in sys.argv, "commit first:\n" + dirty
    orig = lambda r: (R / "work/source" / r) if r in MOVIES else O / r
    T = targets()
    with core.engine_context() as engine:
        def one(r):
            t, s = T[r], orig(r); n = "VITA-" + r.replace("/", "-") + ".xdelta"; assert ident(s) == SRC[r], "not the original: " + r
            subprocess.run([str(engine), "-e", "-D", "-A", "-9", "-S", "none", "-B", str(1 << 30 if r == "DATA.BIN" else 1 << 24), "-s", str(s), str(t), str(D / n)], check=True)
            back = D / (n + ".check"); core.decode(engine, s, D / n, back, t.stat().st_size); assert ident(back) == ident(t), r; back.unlink()
            return dict(path=r, source=SRC[r], target=ident(t), patch=dict(name=n, **ident(D / n)))
        with ThreadPoolExecutor(4) as ex: rows = list(ex.map(one, T))
    # the ending movies and the standard manifest
    cfg = dict(package_ids=[dict(platform="PS Vita", kind="vita-content-id", id=CONTENT)], game_id=GAME, game_name=NAME, platform="PS Vita", version=v, source_commit=commit,
               patches=[dict(patch="%s-v%s-ending-movie-%d.xdelta" % (SHORT, v, i + 1), edition="ending-movie-%d" % (i + 1), language="en", source_version="original", source_format="mp4", target_format="mp4",
                             source=str(orig(m)), target=str(B / m)) for i, m in enumerate(MOVIES)])
    lib = json.load(open(Path(tools) / "retro_trans/resources/game-library.json", encoding="utf8")); (D / "config.json").write_text(json.dumps(cfg)); release.build_release(D / "config.json", out, library=lib)
    (D / "CREDITS-README.txt").write_text(CREDITS.format(v=v) + (R / "tools/fonts/GUST-FONT-LICENSE.txt").read_text(encoding="utf8"), encoding="utf8", newline="\n")
    extra = dict(path="CREDITS/README.txt", name="CREDITS-README.txt", **ident(D / "CREDITS-README.txt")); assert min([*SRC, extra["path"]]) == extra["path"]
    a = "%s-v%s-Vita-PKG-patches.zip" % (SHORT, v); b = "%s-v%s-Vita-rePatch-patches.zip" % (SHORT, v)
    pack(a, "VITA-PKG.json", vita_translation.validate(dict(schema=vita_translation.SCHEMA, name=NAME + " - English", build=v, title_id=TITLE, content_id=CONTENT, target="Vita3K", minimum_app_version=APP,
         engine="pfs-v5-pkg-key2", package=PKG, source_files=[dict(path=k, **x) for k, x in SRC.items()], files=rows, extras=[extra])), D, out)
    pack(b, "VITA-REPATCH.json", vita_repatch.validate(dict(schema=vita_repatch.SCHEMA, title_id=TITLE, app_version="01.00", name=NAME + " - English (real Vita, untested)", build=v, minimum_app_version=APP,
         package=dict(content_id=CONTENT, **PKG), files=[r for r in rows if console(r["path"])], auth=dict(hex=AUTH.hex(), sha256=hashlib.sha256(AUTH).hexdigest()))), D, out)
    vita_repatch.auth_matches(B / "eboot.bin", AUTH); shutil.rmtree(D)
    print("build", (B / "build_id").read_text(), "commit", commit)
    for p in sorted(out.iterdir()): print("%12d %s" % (p.stat().st_size, p.name))


if __name__ == "__main__":
    if sys.argv[1] == "inventory": inventory(os.path.abspath(sys.argv[2]), *sys.argv[3:5])
    else: main(sys.argv[1], os.path.abspath(sys.argv[2]))
