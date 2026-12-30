"""English staff credits in the two ending movies.
usage: ending.py NAME FROM TO OUT.mkv     (NAME ed_00 or ed_01; one stretch, lossless)     ending.py join NAME PART... OUT.mp4     ending.py still NAME FRAME... OUT.png     ending.py prepare NAME (done by itself when needed, about 2 minutes)

The Japanese is lifted off with the picture behind it from neighbouring frames (the roll moves about 3.8 pixels a frame), and smooth filling where no
neighbour is clear. Needs ffmpeg. The result keeps the original's format for the console: H.264 High level 3.1, no B-frames, 960 x 544, 29.97 frames, same sound."""
import os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import ending_text as T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); MOV = os.path.join(ROOT, "work/source/movie"); W, H = 960, 544; TOP = 780; END = 4110
FONT = "C:/Windows/Fonts/pala.ttf"; BOLD = "C:/Windows/Fonts/palab.ttf"; CX = 468; L, R = 419, 520
GOLD = ((208, 246, 255), (10, 130, 205))                                     # letters and glow of the first cards, blue-green-red


class Clip:
    def __init__(self, name): self.c = cv2.VideoCapture(os.path.join(MOV, name + ".mp4")); self.n = 0; self.b = {}
    def __getitem__(self, i):
        if i not in self.b:
            if i < self.n or i > self.n + 200: self.c.set(cv2.CAP_PROP_POS_FRAMES, i); self.n = i
            while self.n <= i: ok, f = self.c.read(); assert ok, self.n; self.b[self.n] = f; self.n += 1
        return self.b[i]
    def drop(self, i):
        for k in [k for k in self.b if k < i]: del self.b[k]


def letters(d, x, y, size, align, t, lim=None):
    """Draw one line as an alpha picture (four times too large, then reduced)."""
    z = 4; f = ImageFont.truetype(FONT, size * z); w = f.getlength(t)
    while lim and w > lim * z: size -= 1; f = ImageFont.truetype(FONT, size * z); w = f.getlength(t)
    a, b = f.getmetrics(); im = Image.new("L", (int(w) + 8 * z, a + b)); ImageDraw.Draw(im).text((4 * z, 0), t, font=f, fill=255, stroke_width=1, stroke_fill=255); w /= z
    im = np.asarray(im.resize((im.width // z, im.height // z), Image.BOX)).astype(np.float32) / 255
    x0 = int(round({"l": x, "m": x - w / 2, "r": x - w}[align])) - 4; y0 = int(round(y - size * .40 - (a - .78 * size * z) / z)); h, k = im.shape; assert x0 >= 0 and x0 + k <= W, (t, x0, k)
    d[y0:y0 + h, x0:x0 + k] = np.maximum(d[y0:y0 + h, x0:x0 + k], im[:, :k])


def layer(a, core, glow):
    """Letters with a soft glow as premultiplied colour and alpha."""
    g = np.clip(cv2.GaussianBlur(cv2.dilate(a, np.ones((3, 3))), (0, 0), 3.2) * 1.5, 0, .85)[..., None]; a = a[..., None]
    return np.dstack([core * a + glow * g * (1 - a), a + g * (1 - a)]).astype(np.float32)


hp = lambda g, s=14: g - cv2.GaussianBlur(g, (0, 0), s)
ELL = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)


def fill(im, m):
    """Smooth filling of the masked places from what surrounds them."""
    P = [(im.astype(np.float32) * (1 - m[..., None]), (1 - m).astype(np.float32))]
    for _ in range(7): c, w = P[-1]; P.append((cv2.pyrDown(c), cv2.pyrDown(w)))
    c, w = P[-1]; o = c / np.maximum(w, 1e-4)[..., None]
    for c, w in P[-2::-1]: o = cv2.pyrUp(o, dstsize=(c.shape[1], c.shape[0])); k = np.clip(w, 0, 1)[..., None]; o = np.where(k > 1e-3, c + (1 - k) * o, o)
    return o


def light(o, g, m):
    """How much lighter frame o is than frame g, smoothly over the whole picture, judged where neither has text (m)."""
    k = (W // 8, H // 8); w = cv2.resize(1 - m.astype(np.float32), k, interpolation=cv2.INTER_AREA); d = cv2.resize((o - g) * (1 - m.astype(np.float32))[..., None], k, interpolation=cv2.INTER_AREA)
    P = [(cv2.GaussianBlur(d, (0, 0), 1.5), cv2.GaussianBlur(w, (0, 0), 1.5))]
    for _ in range(4): c, w = P[-1]; P.append((cv2.pyrDown(c), cv2.pyrDown(w)))
    c, w = P[-1]; u = c / np.maximum(w, 1e-3)[..., None]
    for c, w in P[-2::-1]: u = cv2.pyrUp(u, dstsize=(c.shape[1], c.shape[0])); a = np.clip(w * 1.5, 0, 1)[..., None]; u = a * c / np.maximum(w, 1e-3)[..., None] + (1 - a) * u
    return cv2.resize(u, (W, H), interpolation=cv2.INTER_LINEAR)


class Roll:
    """Everything that is worked out once: the roll without its background, masks, English pictures, and the cards."""
    def __init__(self, name):
        f = os.path.join(MOV, "prepared_%s.npz" % name)
        if not os.path.exists(f): self.prepare(f, name)
        z = np.load(f); self.off, self.every, self.pan, self.mask, self.eng, self.amp, self.lastoff, self.lastamp, self.lastmask, self.lasteng = [z[k] for k in ("off", "every", "pan", "mask", "eng", "amp", "lastoff", "lastamp", "lastmask", "lasteng")]
        self.cards = [(z["cm%d" % i], z["ce%d" % i]) for i in range(len(T.CARDS))]

    def prepare(self, f, name):
        v = Clip(name); off = np.load(os.path.join(MOV, "scroll.npy")); off = off - off[TOP]; N = int(off[3905]) + 1200; s = np.zeros((N, W, 3), np.float32); w = np.zeros((N, W), np.float32)
        for i in range(836, 3828, 3):
            y = off[i]; k = int(y); g = cv2.warpAffine(v[i].astype(np.float32), np.float32([[1, 0, 0], [0, 1, y - k]]), (W, H + 1)); m = np.zeros((H + 1, W), np.float32); m[4:H - 4] = 1; m[375:, :392] = 0
            s[k:k + H + 1] += g * m[..., None]; w[k:k + H + 1] += m; v.drop(i)
        s /= np.maximum(w, 1)[..., None]; g = s.mean(-1); d = hp(g); c = (d > 13).astype(np.uint8); c[cv2.dilate(cv2.morphologyEx(c, cv2.MORPH_OPEN, np.ones((61, 1), np.uint8)), np.ones((3, 5), np.uint8)) > 0] = 0
        c = c * (cv2.filter2D(c.astype(np.float32), -1, np.ones((9, 9), np.float32)) >= 6); mask = np.zeros((N, W), np.uint8); eng = np.zeros((N, W, 4), np.float32)
        for y, k, t in T.ROLL:
            a, b = {"r": (13, 13), "s": (17, 17)}.get(k, (23, 24)); x0, x1 = (90, 420) if k == "2" and t.endswith("|") else (90, 910); q = np.zeros_like(c)
            for x0, x1 in T.PLACE.get(y, [(x0, x1)]): q[y - a:y + b, x0:x1] = c[y - a:y + b, x0:x1]
           
            part = cv2.dilate(q[y - 60:y + 60], ELL(15)); mask[y - 60:y + 60] |= part
            if not t: continue
            # colours: the letters' own, and their glow exaggerated from the ring around them
            z = q[y - 60:y + 60] > 0; near = (cv2.dilate(z.astype(np.uint8), ELL(4)) > 0) & ~(cv2.dilate(z.astype(np.uint8), ELL(1)) > 0); far = (cv2.dilate(z.astype(np.uint8), ELL(18)) > 0) & ~(cv2.dilate(z.astype(np.uint8), ELL(12)) > 0)
            p = s[y - 60:y + 60]; core = np.clip(np.percentile(p[z], 80, 0) + 25, 0, 255); n, o = p[near].mean(0), p[far].mean(0); glow = np.clip(n + (n - o) * 1.2 - 12, 0, 255)
            A = np.zeros((120, W), np.float32)
            if k == "r": letters(A, CX, 60, 20, "m", t, 700)
            elif k == "s": letters(A, CX, 60, 25, "m", t, 780)
            elif k == "n": letters(A, CX, 60, 32, "m", t, 780)
            elif k == "2": l, r = t.split("|"); letters(A, L, 60, 32, "r", l, 320); r and letters(A, R, 60, 32, "l", r, 360)
            else: l, r = t.split("|"); letters(A, L, 60, 19, "r", l, 330); letters(A, R, 60, 32, "l", r, 385)
            e = layer(A, core, glow); b = eng[y - 60:y + 60]; b[:] = e + b * (1 - e[..., 3:])
        every = cv2.dilate(c, ELL(12)); every[10240:] = 0; latin = np.zeros_like(c)
        for y in (882, 3085, 3130, 3175, 3221, 3267, 3314, 5628, 5673): latin[y - 23:y + 24] = c[y - 23:y + 24]
        latin[3425:3475, 440:] = c[3425:3475, 440:]; every |= mask; mask[cv2.dilate(latin, ELL(4)) > 0] = 0
        # the group picture slides slowly behind the last part of the roll
        pan = np.zeros((END, 2)); last = None; win = cv2.createHanningWindow((250, 400), cv2.CV_32F)
        for t in range(3400, 3906):
            g = hp(v[t].astype(np.float32).mean(-1), 6)[60:460, 705:955]
            if last is not None: (dx, dy), q_ = cv2.phaseCorrelate(last, g, win); pan[t] = (dx, dy) if q_ > .3 and abs(dx) < 4 and abs(dy) < 4 else pan[t - 1]
            last = g; v.drop(t - 3)
        pan = np.cumsum(cv2.GaussianBlur(pan, (1, 9), 0), 0); print("pan", pan[[3450, 3500, 3600, 3700, 3800, 3905]].round(1).tolist())
        out = {"every": every, "pan": pan}; TPL = []; amp = np.zeros((END, len(T.CARDS), 24), np.float32)
        for i, (a, b, E) in enumerate(T.CARDS):
            F = np.arange(a, b + 1); mid = np.mean([v[int(t)].astype(np.float32) for t in F[len(F) * 35 // 100:len(F) * 65 // 100]], 0); d = hp(mid.mean(-1), 10); c = (d > 7).astype(np.uint8); q = np.zeros_like(c); rows = sorted({e[1] for e in E}); cols = [0, 440, W] if i in (4, 5, 6) else [0, W]
            for y in rows: h = 15 if i == 0 and y == 218 else 24; x0 = 180 if i == 0 else {1: 440, 2: 440, 3: 440, 4: 120, 5: 120, 6: 225}[i]; q[y - h:y + h, x0:910] = c[y - h:y + h, x0:910]
            if i == 6: q[415:460, 225:400] = (hp(mid[..., 1] - mid[..., 0] * .8, 10)[415:460, 225:400] > 6)      # over the pendant: the letters are yellower
            q[(cv2.dilate(q, np.ones((3, 3), np.uint8)) & (cv2.filter2D(q.astype(np.float32), -1, np.ones((9, 9), np.float32)) < 7)) > 0] = 0
            out["cm%d" % i] = cv2.dilate(q, ELL(14)); A = np.zeros((len(E), H, W, 4), np.float32); 
            TPL.append(d * q)
            for j, (x, y, z, al, s_) in enumerate(E):
                B = np.zeros((H, W), np.float32); letters(B, x, y, z, al, s_, 236 if i == 1 and z == 18 else None); A[j] = layer(B, np.float32(GOLD[0]), np.float32(GOLD[1]));
            out["ce%d" % i] = A
        for i, (a, b, E) in enumerate(T.CARDS):                              # how strongly each line shows, told apart from the cards before and after it
            near = [i] + [k for k in (i - 1, i + 1) if 0 <= k < len(T.CARDS)]
            for t in range(a, b + 1):
                g = hp(v[t].astype(np.float32).mean(-1), 10); use = [k for k in near if T.CARDS[k][0] <= t <= T.CARDS[k][1]]
                for j, (x, y, z, al, s_) in enumerate(E):
                    u, w_ = ((0, 440) if x < 440 else (440, W)) if i in (4, 5, 6) else (0, W); S = (slice(y - 24, y + 24), slice(u, w_)); X = np.stack([TPL[k][S].ravel() for k in use]); X = X[:, ::2]; Y = g[S].ravel()[::2]
                    amp[t, i, j] = np.linalg.solve(X @ X.T + np.eye(len(use)) * 50, X @ Y)[0]
            q = amp[a:b + 1, i, :len(E)]; q[:] = np.clip(cv2.GaussianBlur(q, (1, 5), 0) * 1.03 - .03, 0, 1); q[:2] = q[-2:] = 0
        # the last name slides in, comes to rest and fades: follow it in the picture
        v = Clip("ed_00")                                                    # the same in both
        t0 = np.mean([v[t].astype(np.float32) for t in range(4030, 4046)], 0); d = hp(t0.mean(-1), 10); q = np.zeros((H, W), np.uint8); q[222:308, 300:660] = (d > 12)[222:308, 300:660]; D = (d * q)[222:308, 300:660]; lo, la = np.zeros(END), np.zeros(END, np.float32); last = 0
        for t in range(4045, 3829, -1):
            g = hp(v[t].astype(np.float32).mean(-1), 10); g = np.pad(g, ((0, 120), (0, 0))); r = {}
            for o in range(max(0, int(last) - 2), min(int(last) + 7, 340)): r[o] = float((g[222 + o:308 + o, 300:660] * D)[:max(4, min(86, H - 222 - o))].sum())
            o = max(r, key=r.get); x, y, z = r.get(o - 1, 0), r[o], r.get(o + 1, 0); last = o + (0 if o == 0 or x + z >= 2 * y else .5 * (x - z) / (x - 2 * y + z)); lo[t] = last
        k = np.arange(3830, 4046); g = lo[k]; ok = g < 235; P = np.polyfit((k[ok] - 3950) / 100, g[ok], 5); lo[k] = np.where(ok, cv2.GaussianBlur(g.astype(np.float32).reshape(-1, 1), (1, 7), 0).ravel(), g)
        k = np.arange(3830, 3884); lo[k] = lo[3884] + 2.9 * (3884 - k)         # before that it is still below the screen
        for t in range(3830, END): g = hp(v[t].astype(np.float32).mean(-1), 10); la[t] = np.clip((g[222:308, 300:660] * D).sum() / (D * D).sum(), 0, 1) if t > 4040 else 1
        B = np.zeros((H, W), np.float32); [letters(B, 474, y, 20 if k == "r" else 32, "m", t) for y, k, t in T.LAST]
        np.savez(f, off=off, mask=mask, eng=(np.clip(eng, 0, 255)).astype(np.float32), amp=amp, lastoff=lo, lastamp=la, lastmask=cv2.dilate(q, ELL(14)), lasteng=layer(B, np.float32((240, 240, 252)), np.float32((95, 90, 190) if name == "ed_00" else (185, 85, 95))), **out)

    def hidden(self, t, every=False):
        """Where Japanese stands in frame t; every=True: any text."""
        m = np.zeros((H, W), np.uint8)
        if TOP + 5 < t < 3905: y = self.off[t]; k = int(round(y)); p = (self.every if every else self.mask)[k:k + H]; m[:len(p)] |= p
        for i, (a, b, _) in enumerate(T.CARDS):
            if a <= t <= b and self.amp[t, i].max() > .02: m |= self.cards[i][0]
        if 3830 <= t < END and self.lastamp[t] > .02: o = int(round(self.lastoff[t])); p = self.lastmask[:H - o]; m[o:] |= p if o else self.lastmask
        return m

    def over(self, f, e, k=1.0): return e[..., :3] * k + f * (1 - e[..., 3:] * k)

    def frame(self, v, t):
        im = v[t]; m = self.hidden(t)
        if not m.any(): return im
        o = im.astype(np.float32); ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; S = (slice(y0, y1), slice(x0, x1)); need = m[S] > 0; card = t < TOP
        sides = []; reach = 0 if card or t > 3890 else 38
        for sign in (-1, 1):
            c = np.zeros(need.shape + (3,), np.float32); w = np.zeros(need.shape, np.float32); left = need.copy()
            for d in range(4, reach, 4):
                q = t + sign * d
                if q < 1 or q >= 4340 or not left.any() or (q < TOP) != card: break
                g, b = v[q], self.hidden(q, True); dx, dy = self.pan[t] - self.pan[q] if 3400 < min(q, t) and max(q, t) < 3905 else (0, 0)
                if abs(dx) + abs(dy) > .05:
                    M = np.float32([[1, 0, dx], [0, 1, dy]]); g = cv2.warpAffine(g, M, (W, H), borderMode=cv2.BORDER_REPLICATE); b = cv2.warpAffine(b, M, (W, H), flags=cv2.INTER_NEAREST)
                ok = left & (b[S] == 0)
                if not ok.any(): continue
                g = g.astype(np.float32); c[ok] = (g + light(o, g, np.maximum(b, m) > 0))[S][ok]; w[ok] = 1 / d; left &= ~ok
            sides.append((c, w))
        w = sides[0][1] + sides[1][1]; got = w > 0; c = (sides[0][0] * sides[0][1][..., None] + sides[1][0] * sides[1][1][..., None]) / np.maximum(w, 1e-6)[..., None]
        z = o[S]; z[got] = c[got]; rest = np.zeros((H, W), np.float32); rest[S] = need & ~got
        if card and t > 660:                                                  # the pendant stands under the last card: take it from an earlier frame and match the light
            P = v[640][320:].astype(np.float32); D = o[320:] - P; k = rest[320:].copy(); k[:, 420:] = rest[320:, 420:]; D = fill(D, k) + P; z = (k > 0) & (np.arange(W) < 400); o[320:][z] = D[z]; rest[320:][z] = 0
        if rest.any(): p = fill(o, rest); r = rest > 0; o[r] = p[r]
        soft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)[..., None] * (m[..., None] > 0); o = cv2.GaussianBlur(o, (0, 0), .8) * soft * .5 + o * (1 - soft * .5)
        if TOP + 5 < t < 3905:
            y = self.off[t]; k = int(y); e = self.eng[k:k + H + 1]; e = np.pad(e, ((0, H + 1 - len(e)), (0, 0), (0, 0))); a = y - k; o = self.over(o, e[:H] * (1 - a) + e[1:H + 1] * a)
        for i, (a, b, E) in enumerate(T.CARDS):
            if a <= t <= b:
                for j in range(len(E)):
                    if self.amp[t, i, j] > .02: o = self.over(o, self.cards[i][1][j], self.amp[t, i, j])
        if 3830 <= t < END and self.lastamp[t] > .02: o = self.over(o, cv2.warpAffine(self.lasteng, np.float32([[1, 0, 0], [0, 1, self.lastoff[t]]]), (W, H)), self.lastamp[t])
        return np.clip(o + .5, 0, 255).astype(np.uint8)


FF = ["ffmpeg", "-v", "error", "-y"]
if __name__ == "__main__":
    a = sys.argv[1:]; cv2.setNumThreads(2)
    if a[0] == "join":
        src = os.path.join(MOV, a[1] + ".mp4"); lst = a[-1] + ".txt"; open(lst, "w").write("".join("file '%s'\n" % os.path.abspath(p).replace("\\", "/") for p in a[2:-1]))
        subprocess.run(FF + ["-f", "concat", "-safe", "0", "-i", lst, "-i", src, "-map", "1:a", "-map", "0:v", "-c:a", "copy", "-c:v", "libx264", "-threads", "6", "-profile:v", "high", "-level", "3.1", "-pix_fmt", "yuv420p", "-bf", "0", "-refs", "2", "-g", "30", "-colorspace", "smpte170m", "-color_primaries", "smpte170m", "-color_trc", "smpte170m", "-color_range", "tv",
                             "-b:v", "3500k", "-maxrate", "6000k", "-bufsize", "6000k", "-preset", "slow", "-r", "30000/1001", "-map_metadata", "-1", "-brand", "mp42", a[-1]], check=True); os.remove(lst); print("written", a[-1])
    elif a[0] == "still":
        r = Roll(a[1]); v = Clip(a[1]); L_ = []
        for t in map(int, a[2:-1]): L_.append(r.frame(v, t))
        while len(L_) % 3: L_.append(L_[0] * 0)
        cv2.imwrite(a[-1], np.vstack([np.hstack(L_[k:k + 3]) for k in range(0, len(L_), 3)]))
    elif a[0] == "prepare": Roll(a[1]); print("prepared")
    else:
        r = Roll(a[0]); v = Clip(a[0]); n0, n1 = int(a[1]), int(a[2])
        p = subprocess.Popen(FF + ["-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "960x544", "-r", "30000/1001", "-i", "-", "-c:v", "libx264", "-threads", "2", "-qp", "0", "-preset", "ultrafast", "-pix_fmt", "yuv420p", a[3]], stdin=subprocess.PIPE)
        for t in range(n0, n1): p.stdin.write(r.frame(v, t).tobytes()); v.drop(t - 110)
        p.stdin.close(); assert p.wait() == 0; print("frames", n0, n1)
