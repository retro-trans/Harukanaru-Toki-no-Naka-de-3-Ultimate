"""Codes for names typed with English letters. One 2-byte cell of a name holds one, two or three letters.
The name fields of the game are short (3 and 4 cells) and are part of the save data, so the codes must never change: they are kept in name_codes.json.
Run this file only to make that list for the first time."""
import collections, json, os, string
FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "name_codes.json")
LEADS = list(range(0x87, 0xA0)) + list(range(0xE0, 0xEB))          # first bytes of kanji; no kanji has a second byte below 0x40, so those codes are free
TRAILS = [t for t in range(1, 0x40) if t not in (0x0A, 0x25)]      # see codec.py
FAMILY = """smith johnson williams brown jones garcia miller davis rodriguez martinez hernandez lopez gonzalez wilson anderson thomas taylor moore jackson martin lee perez thompson
white harris sanchez clark ramirez lewis robinson walker young allen king wright scott torres nguyen hill flores green adams nelson baker hall rivera campbell mitchell carter roberts
gomez phillips evans turner diaz parker cruz edwards collins reyes stewart morris morales murphy cook rogers gutierrez ortiz morgan cooper peterson bailey reed kelly howard ramos kim cox
ward richardson watson brooks chavez wood james bennett gray mendoza ruiz hughes price alvarez castillo sanders patel myers long ross foster jimenez powell jenkins perry russell sullivan
bell coleman butler henderson barnes gonzales fisher vasquez simmons romero jordan patterson alexander hamilton graham reynolds griffin wallace moreno west cole hayes bryant herrera gibson
ellis tran medina aguilar stevens murray ford castro marshall owens harrison fernandez mcdonald woods washington kennedy wells vargas henry chen freeman webb tucker guzman burns crawford
olson simpson porter hunter gordon mendez silva shaw snyder mason dixon munoz hunt hicks holmes palmer wagner black robertson boyd rose stone salazar fox warren mills meyer rice schmidt
garza daniels ferguson nichols stephens soto weaver ryan gardner payne grant dunn kelley spencer hawkins arnold pierce hansen peters santos hart bradley knight elliott cunningham duncan
armstrong hudson carroll lane riley andrews alvarado ray delgado berry perkins hoffman johnston matthews pena richards contreras willis carpenter lawrence sandoval guerrero george chapman
rios estrada ortega watkins greene nunez wheeler valdez harper burke larson santiago maldonado morrison franklin carlson austin dominguez carr lawson jacobs obrien lynch singh vega bishop
montgomery oliver jensen harvey williamson gilbert dean sims espinoza howell wong reid hanson le mccoy garrett burton fuller wang weber welch rojas lucas marquez fields park yang little
muller schneider fischer becker schulz dubois moreau laurent rossi russo ferrari bianchi kowalski novak ivanov petrov johansson andersson hansson nilsson virtanen
kasuga tanaka suzuki sato takahashi watanabe yamamoto nakamura kobayashi yoshida yamada sasaki matsumoto inoue kimura hayashi shimizu yamazaki ikeda hashimoto fujiwara minamoto arikawa
hasegawa ishikawa fujita okada goto murakami kondo sakamoto endo aoki nishimura fukuda miura fujii matsuda nakajima harada ono tamura takeuchi kaneko wada nakayama ishida ueda morita""".split()
GIVEN = """mary patricia jennifer linda elizabeth barbara susan jessica sarah karen lisa nancy betty sandra margaret ashley kimberly emily donna michelle carol amanda melissa deborah stephanie
dorothy rebecca sharon laura cynthia amy kathleen angela shirley brenda emma anna pamela nicole samantha katherine christine helen debra rachel carolyn janet maria catherine heather diane
olivia julie joyce victoria ruth virginia lauren kelly christina joan evelyn judith andrea hannah megan cheryl jacqueline martha madison teresa gloria sara janice ann kathryn abigail sophia
frances jean alice judy isabella julia grace amber denise danielle marilyn beverly charlotte natalie theresa diana brittany doris kayla alexis lori marie james robert john michael david
william richard joseph thomas christopher charles daniel matthew anthony mark steven paul andrew joshua kenneth kevin brian george timothy ronald jason edward jeffrey ryan jacob nicholas
gary eric jonathan stephen larry justin scott brandon benjamin samuel gregory alexander patrick frank raymond jack dennis jerry tyler aaron jose adam nathan henry zachary douglas peter
kyle noah ethan jeremy walter christian keith roger terry austin sean gerald carl harold dylan arthur lawrence jordan jesse bryan billy bruce gabriel joe logan alan juan albert willie
elijah wayne randy vincent mason roy ralph bobby russell bradley philip eugene mia ava harper ella avery scarlett aria penelope chloe layla mila nora hazel madeline ellie lily violet zoey
stella aurora natasha lucy savannah audrey brooklyn bella claire skylar paisley everly caroline genesis emilia kennedy kinsley naomi aaliyah elena gabriella alexandra valentina
charlie alex sam robin morgan taylor casey riley quinn rowan phoenix sage luna iris ivy ruby pearl daisy flora sylvia eleanor beatrice josephine isabelle vivian miranda serena
nozomi sakura yuki hana aiko haruka misaki ayumi keiko yoko naoko rin akane asuka chihiro emi hikari kaori kumiko mai mariko megumi michiko midori miyuki momoko nanami natsuki rei reiko rika
sayuri shiori tomoko yui yuko yumi yuka makoto akira hiroshi kenji takeshi masaomi yuzuru saku kurou benkei kagetoki atsumori hinoe hakuryuu noelle amelie sofia ingrid freya astrid""".split()


def make():
    low, up = string.ascii_lowercase, string.ascii_uppercase
    pairs = [a + b for a in up + low for b in low] + [a + b for a in up + low for b in "-'"] + [a + b for a in "-'" for b in up + low]
    room = len(LEADS) * len(TRAILS) - len(pairs)

    def cells(s, T):
        c = [0] * (len(s) + 1)
        for i in range(len(s) - 1, -1, -1): c[i] = 1 + min(c[i + n] for n in (1, 2, 3) if n < 3 and i + n <= len(s) or n == 3 and s[i:i + 3] in T)
        return c[0]
    names = [(n.capitalize(), 3) for n in FAMILY] + [(n.capitalize(), 4) for n in GIVEN]; T = set()
    while len(T) < room:                                        # add the group that brings most of the names that do not fit yet closer to their field
        C = collections.Counter()
        for s, k in names:
            over = cells(s, T) - k
            if over > 0:
                for i in range(len(s) - 2):
                    t = s[i:i + 3]
                    if t not in T: C[t] += 1.0 / over + (.5 if i % 3 == 0 else 0) + (.5 if (len(s) - i) % 3 == 0 else 0)
        if not C: break
        T |= {t for t, _ in C.most_common(4)}
    C = collections.Counter(s[i:i + 3] for s, _ in names for i in range(len(s) - 2))
    for t, _ in C.most_common():
        if len(T) >= room: break
        T.add(t)
    T = sorted(T)[:room]; bad = [s for s, k in names if cells(s, set(T)) > k]; print(len(pairs), "pairs", len(T), "groups; do not fit:", len(bad), bad)
    return pairs + T


def table():
    """36 rows of 64 entries of 4 bytes, by first and second byte."""
    codes = [l << 8 | t for l in LEADS for t in TRAILS]; runs = json.load(open(FILE, encoding="utf8")); assert len(runs) <= len(codes) and len(set(runs)) == len(runs)
    d = bytearray(len(LEADS) * 256)
    for c, r in zip(codes, runs): i = LEADS.index(c >> 8) * 256 + (c & 255) * 4; d[i:i + len(r)] = r.encode()
    return bytes(d)


def codes():
    """{letters: code}"""
    return dict(zip(json.load(open(FILE, encoding="utf8")), (l << 8 | t for l in LEADS for t in TRAILS)))


def pack(s):
    """Fewest cells for some letters, as bytes."""
    runs = json.load(open(FILE, encoding="utf8")); codes = [l << 8 | t for l in LEADS for t in TRAILS]; T = dict(zip(runs, codes)); best = [b""] + [None] * len(s)
    for i in range(1, len(s) + 1):
        best[i] = min((best[i - n] + (T[s[i - n:i]] if n > 1 else 0x8820 + ord(s[i - 1])).to_bytes(2, "big") for n in (1, 2, 3) if i >= n and (n == 1 or s[i - n:i] in T)), key=len)
    return best[-1]


if __name__ == "__main__":
    assert not os.path.exists(FILE), "the list exists already; changing it breaks names in saves"
    json.dump(make(), open(FILE, "w", encoding="utf8", newline="\n"))
