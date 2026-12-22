"""Draws the artwork as shaded greyscale, dithers to 1-bit, bakes scripts/poster_images.py.
Needs Pillow + numpy locally; the GitHub Action only reads the baked file."""
import base64, io, math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
S = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(S))
from gen_ascii import _sdf

W, H = 400, 220
YY, XX = np.mgrid[0:H, 0:W].astype(float)

def ball(img, z, cx, cy, r, tone=1.0, depth=0.0):
    """lit sphere with a z-buffer; chains of these make tubes."""
    d2 = ((XX-cx)**2 + (YY-cy)**2) / (r*r); m = d2 < 1
    nz = np.sqrt(np.clip(1-d2, 0, 1)); h = depth + nz*r
    lum = np.clip(0.08 + 0.95*np.clip(-(XX-cx)/r*.5 - (YY-cy)/r*.6 + nz*.62, 0, 1), 0, 1)*tone
    m &= h > z; img[m] = lum[m]; z[m] = h[m]

def bez(p, t):
    u = 1-t
    return tuple(u**3*a + 3*u*u*t*b + 3*u*t*t*c + t**3*d for a, b, c, d in zip(*p))

def tube(img, z, p, r0, r1, n=160, scales=False, depth=0.0):
    for i in range(n+1):
        t = i/n; x, y = bez(p, t)
        tone = (1.0 if i % 5 else 0.35) if scales else 0.85
        ball(img, z, x, y, r0+(r1-r0)*t, tone, depth)

def poly(img, pts, tone, shade=True):
    m = Image.new("L", (W, H)); ImageDraw.Draw(m).polygon(pts, fill=255); m = np.array(m) > 0
    img[m] = (tone*np.clip(1.15 - (YY-min(y for _, y in pts))/160, .25, 1))[m] if shade else tone

def canvas(): return np.zeros((H, W)), np.full((H, W), -1e9)

def yinyang():
    cx, cy, R = 200, 110, 82
    dist = lambda x, y: np.hypot(XX-x, YY-y)
    d = dist(cx, cy)
    light = dist(cx, cy) < R
    yang = (XX < cx) & light
    yang = (yang | (dist(cx, cy-R/2) < R/2)) & ~(dist(cx, cy+R/2) < R/2)
    yang = (yang | (dist(cx, cy+R/2) < R/7)) & ~(dist(cx, cy-R/2) < R/7)
    lit = np.clip(1.05 - np.hypot(XX-(cx-40), YY-(cy-45))/190, .3, 1)   # one soft light across the disc
    img = np.where(yang, lit, lit*.14) * (d < R)
    img[(d >= R) & (d < R+4)] = .8
    img[(d >= R+11) & (d < R+13)] = .45
    return img

def scroll():
    img, z = canvas()
    poly(img, [(80, 48), (330, 36), (330, 178), (80, 188)], .9)
    for i in range(7):
        poly(img, [(110+i*30, 62), (116+i*30, 62), (116+i*30, 150-(i % 3)*18), (110+i*30, 150-(i % 3)*18)], .08, False)
    for x in (80, 330):
        tube(img, z, ((x, 28), (x, 80), (x, 140), (x, 196)), 17, 17, 240)
        for y in (18, 206): ball(img, z, x, y, 11, .8, 30)
    poly(img, [(276, 140), (310, 140), (310, 172), (276, 172)], .3, False)
    return img

def torii():
    img, z = canvas()
    img[(XX-205)**2 + (YY-100)**2 < 82**2] = .22
    for x0, x1 in ((125, 108), (285, 302)):
        tube(img, z, ((x0, 55), (x0, 100), (x1, 170), (x1, 225)), 12, 14, 240)
    tube(img, z, ((55, 38), (140, 66), (270, 66), (355, 38)), 11, 11, 320, depth=20)
    tube(img, z, ((80, 90), (160, 92), (250, 92), (330, 90)), 7, 7, 320, depth=20)
    poly(img, [(46, 18), (110, 34), (205, 40), (300, 34), (364, 18), (354, 36), (205, 56), (56, 36)], .75)
    for y in range(182, 220, 9): img[y:y+2, 30:390] = np.maximum(img[y:y+2, 30:390], .25)
    return img

def sakura():
    img, z = canvas(); r = random.Random(4)
    for p, a, b in ((((410, 40), (320, 70), (230, 140), (40, 165)), 13, 2), (((290, 92), (250, 40), (200, 35), (150, 30)), 6, 1),
                    (((220, 130), (200, 175), (170, 195), (125, 200)), 5, 1)):
        tube(img, z, p, a, b, 240)
        for i in range(2, 9):
            x, y = bez(p, i/8.5); x += r.randint(-14, 14); y += r.randint(-18, 18)
            s, turn, lift = r.randint(7, 12), r.random()*6, 25+r.random()*30
            for k in range(5):
                a2 = turn + k*math.tau/5
                ball(img, z, x+math.cos(a2)*s*.85, y+math.sin(a2)*s*.85, s*.68, 1, lift)
            ball(img, z, x, y, s*.34, .15, lift+s)
    return img

def crest(w=280, h=392):
    """the hero's own kabuto, raymarched as a still, on creased card stock."""
    r = random.Random(12)
    low = Image.fromarray(np.array([[r.randint(0, 255) for _ in range(6)] for _ in range(8)], np.uint8)).resize((w, h), Image.BICUBIC)
    a = np.array(low, float)/255; gy, gx = np.gradient(a)
    img = np.clip(.16 + (-gx - gy)*14, .04, .45)
    a3 = .35; ca, sa = math.cos(a3), math.sin(a3)
    def f(x, y, z): return _sdf(x*ca + z*sa, y, -x*sa + z*ca)
    L = (-.45, .6, -.66)
    for j in range(h):
        for i in range(w):
            x, y = (i - w/2)/108, (h/2 - j)/108 + .02
            if abs(x) > 1.1 or not -.8 < y < 1.15: continue
            t = -1.6
            while t < 1.4:
                d = f(x, y, t)
                if d < .004: break
                t += max(d*.55, .004)
            else: continue
            e = .004
            n = [f(x+e, y, t)-f(x-e, y, t), f(x, y+e, t)-f(x, y-e, t), f(x, y, t+e)-f(x, y, t-e)]
            k = math.sqrt(sum(c*c for c in n)) or 1
            img[j, i] = min(1, .1 + .95*max(0, sum(c/k*l for c, l in zip(n, L))))
    img[:, :3] = img[:, -3:] = img[:3] = img[-3:] = .8
    return img

def bake(a):
    buf = io.BytesIO()
    Image.fromarray((np.clip(a, 0, 1)*255).astype(np.uint8)).convert("1").save(buf, "PNG", optimize=True)
    return (a.shape[1], a.shape[0], base64.b64encode(buf.getvalue()).decode())

art = {f.__name__: bake(f()) for f in (yinyang, scroll, torii, sakura)}
(S/"poster_images.py").write_text("# generated by tools/make_posters.py\nPOSTERS = {\n" + "".join(f"  {k!r}: {v!r},\n" for k, v in art.items()) + "}\n")
print({k: len(v[2]) for k, v in art.items()})
