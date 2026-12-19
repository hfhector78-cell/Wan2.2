#!/usr/bin/env python3
"""Prozedurale 2D-Animation für Shot 2 und Shot 3 ("The Golden Drop" v2).
Material: Figur + Aironix-Box aus dem Original (char.png / box.png), Seeds, Keimlinge, Sterne
und Comic-Schrift werden hier gezeichnet. Ausgabe: 1080x1920, 30 fps, direkt per ffmpeg.
Aufruf: python3 animate.py shot2|shot3 [--frames a,b,c] [--png-dir DIR]
"""
import math, subprocess, sys, os
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
CHAR_POS, BOX_POS = (26, 499), (675, 1226)
PIVOT_L = (430, 1140)                    # Füße der Figur (lokal)
PIVOT_W = (CHAR_POS[0] + PIVOT_L[0], CHAR_POS[1] + PIVOT_L[1])
HAND_L = (824, 371)                      # offene Handfläche (lokal)
HOLES = [(753, 1471), (850, 1471), (945, 1471)]
BOX_PIVOT = (BOX_POS[0] + 175, BOX_POS[1] + 418)
GOLD, GREEN, INK = (217, 165, 32), (84, 140, 52), (24, 18, 12)
FONT = "/usr/share/fonts/truetype/freefont/FreeSansBoldOblique.ttf"

# ---------- Hilfsfunktionen ----------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(u): u = clamp(u); return u*u*(3-2*u)
def out_back(u, s=2.2): u = clamp(u); return 1 + (s+1)*(u-1)**3 + s*(u-1)**2
def lerp(a, b, u): return a + (b-a)*u
def kf(t, pts):
    """Keyframes [(t, v), ...] mit weicher Interpolation."""
    if t <= pts[0][0]: return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1: return lerp(v0, v1, smooth((t-t0)/(t1-t0)))
    return pts[-1][1]

plate = None
def load_assets():
    global plate, CHAR, BOX
    CHAR = cv2.imread(os.path.join(HERE, "char.png"), cv2.IMREAD_UNCHANGED)
    BOX = cv2.imread(os.path.join(HERE, "box.png"), cv2.IMREAD_UNCHANGED)
    src = cv2.imread(os.path.join(HERE, "..", "..", "shot2_start.png"))
    m = np.zeros(src.shape[:2], np.uint8)
    for im, (x, y) in [(CHAR, CHAR_POS), (BOX, BOX_POS)]:
        m[y:y+im.shape[0], x:x+im.shape[1]] |= (im[:, :, 3] > 0).astype(np.uint8)
    m[600:900, 700:1000] = 1            # Seeds im Original
    m[1640:1700, 100:800] = 1           # Bodenstriche
    m = cv2.dilate(m, np.ones((15, 15), np.uint8))
    # Hintergrund: maskierter Mittelwert (normalisierte Faltung) -> glatte Vignette ohne Figur
    keep = (1 - m).astype(np.float32)
    num = cv2.GaussianBlur(src.astype(np.float32)*keep[:, :, None], (0, 0), 70)
    den = cv2.GaussianBlur(keep, (0, 0), 70)[:, :, None] + 1e-4
    plate = (num/den).astype(np.float32)
    plate = np.where(keep[:, :, None] > 0.5, cv2.GaussianBlur(src, (0, 0), 25).astype(np.float32)*0.0 + plate, plate)

def warp_rgba(img, M):
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))

def blend(canvas, rgba):
    a = rgba[:, :, 3:4].astype(np.float32) / 255.0
    canvas[:] = canvas*(1-a) + rgba[:, :, :3].astype(np.float32)*a

def transform(local_pivot, world_pivot, sx=1, sy=1, rot=0, dx=0, dy=0):
    th = math.radians(rot)
    R = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
    A = R @ np.diag([sx, sy])
    t = np.array(world_pivot) + np.array([dx, dy]) - A @ np.array(local_pivot)
    return np.hstack([A, t[:, None]]).astype(np.float32), A, t

# ---------- Zeichnen (PIL) ----------
def new_layer(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))
def comp(canvas, layer):
    blend(canvas, np.array(layer)[:, :, [2, 1, 0, 3]])

def star(d, cx, cy, r, color=GOLD):
    pts = []
    for k in range(8):
        rr = r if k % 2 == 0 else r*0.28
        a = math.pi/4*k - math.pi/2
        pts.append((cx + rr*math.cos(a), cy + rr*math.sin(a)))
    d.polygon(pts, fill=color + (255,), outline=INK + (255,))

def seed_sprite():
    s = 4; w, h = 70*s, 96*s
    im = Image.new("RGBA", (w+40*s, h+40*s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    box = (20*s, 20*s, 20*s+w, 20*s+h)
    d.ellipse(box, fill=GOLD + (255,), outline=INK + (255,), width=6*s//2)
    d.ellipse((20*s+w*0.22, 20*s+h*0.14, 20*s+w*0.45, 20*s+h*0.42), fill=(255, 236, 150, 255))
    im = im.resize((im.width//s, im.height//s), Image.LANCZOS)
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGBA2BGRA)
SEED = None

def draw_seed(canvas, pos, angle=0, scale=1.0):
    h, w = SEED.shape[:2]
    th = math.radians(angle)
    A = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])*scale
    t = np.array(pos) - A @ np.array([w/2, h/2])
    M = np.hstack([A, t[:, None]]).astype(np.float32)
    blend(canvas, warp_rgba(SEED, M))

def draw_sprout(d, base, height, sway=0.0):
    if height < 3: return
    bx, by = base
    tx, ty = bx + sway*height*0.15, by - height
    for width, col in [(20, INK), (11, GREEN)]:
        d.line([(bx, by), (bx + sway*height*0.05, by - height*0.5), (tx, ty)], fill=col + (255,), width=width, joint="curve")
    k = clamp(height/90)
    for sgn in (-1, 1):
        L, Wd = 78*k, 34*k
        pts = []
        for i in range(24):
            a = 2*math.pi*i/24
            x, y = L/2*(1+math.cos(a)), Wd/2*math.sin(a)
            ang = math.radians(sgn*28 + (0 if sgn > 0 else 180))
            pts.append((tx + (x*math.cos(ang) - y*math.sin(ang)), ty + (x*math.sin(ang) + y*math.cos(ang))))
        d.polygon(pts, fill=(98, 160, 58, 255), outline=INK + (255,), width=5)

def comic_text(layer, text, center, size, t, t0, dur=0.9, rot=-6):
    u = (t - t0)
    if u < 0 or u > dur: return
    sc = out_back(u/0.18) if u < 0.18 else 1.0
    alpha = 1.0 if u < dur-0.2 else clamp((dur-u)/0.2)
    f = ImageFont.truetype(FONT, int(size*max(sc, 0.05)))
    tmp = Image.new("RGBA", (900, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(tmp)
    d.text((450, 200), text, font=f, anchor="mm", fill=GOLD + (int(255*alpha),), stroke_width=10, stroke_fill=INK + (int(255*alpha),))
    tmp = tmp.rotate(rot, resample=Image.BICUBIC)
    layer.alpha_composite(tmp, (int(center[0]-450), int(center[1]-200)))

def burst(d, c, t, t0, n=7, r0=150, r1=260, dur=0.5):
    u = (t-t0)/dur
    if u < 0 or u > 1: return
    for k in range(n):
        a = 2*math.pi*k/n + 0.3
        ra, rb = lerp(r0, r1, smooth(u)), lerp(r0+40, r1+70, smooth(u))
        w = int(12*(1-u)) + 2
        d.line([(c[0]+ra*math.cos(a), c[1]+ra*math.sin(a)), (c[0]+rb*math.cos(a), c[1]+rb*math.sin(a))], fill=GOLD + (255,), width=w)

def sparkles(d, c, t, t0, n=6, dur=0.7, rad=130):
    u = (t-t0)/dur
    if u < 0 or u > 1: return
    for k in range(n):
        a = 2*math.pi*k/n + k*0.7
        r = rad*smooth(u)*(0.6 + 0.4*((k*37) % 5)/5)
        s = 22*math.sin(math.pi*u)*(0.7 + 0.3*(k % 2))
        star(d, c[0]+r*math.cos(a), c[1]+r*math.sin(a) - 20*u, s)

# ---------- Shot-Definitionen ----------
def char_pose_shot2(t, landed_t):
    sx = sy = 1.0; rot = dx = dy = 0.0
    breath = 0.008*math.sin(2*math.pi*1.1*t)
    sy += breath; sx -= breath*0.5
    sy *= kf(t, [(0.3, 1), (0.85, 0.93), (1.0, 1.07), (1.4, 1.0)])
    sx *= kf(t, [(0.3, 1), (0.85, 1.05), (1.0, 0.96), (1.4, 1.0)])
    rot += kf(t, [(0.3, 0), (0.85, -4), (1.0, 5), (1.45, 0)])
    # Siegessprünge
    v0 = landed_t + 0.12
    if t > v0:
        u = t - v0
        for hop in range(3):
            h0, hd = hop*0.42, 0.42
            if h0 <= u < h0+hd:
                p = (u-h0)/hd
                dy -= 120*math.sin(math.pi*p)*(1-hop*0.2)
                sy *= 1 + 0.07*math.sin(math.pi*p); sx *= 1 - 0.04*math.sin(math.pi*p)
                rot += 5*math.sin(2*math.pi*p)*(1 if hop % 2 == 0 else -1)
        if 3*0.42 <= u < 3*0.42+0.2:
            q = (u-3*0.42)/0.2; sy *= 1 - 0.07*math.sin(math.pi*q); sx *= 1 + 0.05*math.sin(math.pi*q)
    return sx, sy, rot, dx, dy

def render(shot, t, frame_index=0):
    canvas = plate.copy()
    layer = new_layer(); d = ImageDraw.Draw(layer)
    shake = (0, 0)
    if shot == "shot2":
        launch = [0.95 + 0.12*i for i in range(3)]; fly = 0.85
        land = [l + fly for l in launch]
        sx, sy, rot, dx, dy = char_pose_shot2(t, land[-1])
    else:
        t_s = [0.4, 0.9, 2.4]
        sx = sy = 1.0; rot = dx = dy = 0.0
        breath = 0.008*math.sin(2*math.pi*1.1*t); sy += breath; sx -= breath*0.5
        lean = kf(t, [(1.35, 0), (1.7, 1), (2.35, 1), (2.45, 0)])
        rot += 6*lean; dx += 30*lean; sy *= 1 - 0.05*lean; sx *= 1 + 0.03*lean
        if 2.4 <= t < 3.2:   # Schreck: zurückspringen
            u = (t-2.4)/0.8
            dx -= 70*math.sin(math.pi*min(u*1.2, 1))*(1-u*0.3)
            rot += -10*math.sin(math.pi*min(u*1.3, 1))
            sy *= 1 + 0.08*math.sin(math.pi*min(u*2, 1)); sx *= 1 - 0.05*math.sin(math.pi*min(u*2, 1))
        if t >= 3.2:         # Lachen: kleine Hüpfer
            u = t - 3.2
            for hop in range(3):
                h0, hd = hop*0.4, 0.4
                if h0 <= u < h0+hd:
                    p = (u-h0)/hd
                    dy -= 60*math.sin(math.pi*p)
                    sy *= 1 + 0.05*math.sin(math.pi*p); rot += 3*math.sin(2*math.pi*p)
        if 2.4 <= t < 2.7:
            a = 7*(1-(t-2.4)/0.3); shake = (a*math.sin(t*90), a*math.cos(t*70))

    # Schatten
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(shadow)
    hop_h = max(0.0, -dy)
    sw = 760*(1 - hop_h/500); sa = int(55*(1 - hop_h/300))
    sd.ellipse((PIVOT_W[0]+dx-sw/2+30, PIVOT_W[1]-14, PIVOT_W[0]+dx+sw/2+30, PIVOT_W[1]+26), fill=(60, 45, 30, max(sa, 0)))
    comp(canvas, shadow.filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(10)))

    # Box (Squash bei Landungen / Wackeln)
    bsy, bsx, bdx = 1.0, 1.0, 0.0
    if shot == "shot2":
        for l in land:
            u = t - l
            if 0 <= u < 0.35: bsy *= 1 - 0.07*math.exp(-u*9)*math.cos(u*40); bsx *= 1 + 0.03*math.exp(-u*9)*math.cos(u*40)
    else:
        if 1.9 <= t < 2.3: bdx = 5*math.sin((t-1.9)*70)
        if 2.4 <= t < 2.8:
            u = t-2.4; bsy *= 1 - 0.06*math.exp(-u*7)*math.cos(u*35)
    Mfin, _, _ = transform((175, 418), (BOX_POS[0]+175, BOX_POS[1]+418), sx=bsx, sy=bsy, dx=bdx)
    boxwarp = warp_rgba(BOX, Mfin)

    # Hand-Position der Figur
    cm, A, tt = transform((PIVOT_L[0], PIVOT_L[1]), PIVOT_W, sx=sx, sy=sy, rot=rot, dx=dx, dy=dy)
    # Figur-Bild liegt bei CHAR_POS; lokale Pivot-Koordinate ist PIVOT_L
    charwarp = warp_rgba(CHAR, cm)
    hand = A @ (np.array(HAND_L) - np.array(PIVOT_L)) + np.array(PIVOT_W) + np.array([dx, dy])
    head = A @ (np.array((300, 130)) - np.array(PIVOT_L)) + np.array(PIVOT_W) + np.array([dx, dy])

    blend(canvas, charwarp)
    # ---- Seeds ----
    if shot == "shot2":
        for i in range(3):
            if t < launch[i]:
                # kreisen über der Handfläche (Jonglieren)
                ph = t*5.0 + i*2.1
                gather = smooth((t-0.35)/0.5)
                r = lerp(55, 8, gather)
                pos = (hand[0] + r*math.cos(ph)*(1 if i != 1 else -1), hand[1] - lerp(120, 24, gather) - 30*math.sin(ph*1.3+i))
                draw_seed(canvas, pos, angle=ph*40, scale=lerp(1.0, 0.9, gather))
            elif t < land[i]:
                u = (t-launch[i])/fly
                p0 = np.array([hand0[0], hand0[1]])
                p1 = np.array([HOLES[i][0], HOLES[i][1]-30])
                x = lerp(p0[0]+8*i, p1[0], u); y = lerp(p0[1], p1[1], u) - 4*560*u*(1-u)
                for k in range(1, 5):   # Schweif
                    uu = max(u-0.025*k, 0); xx = lerp(p0[0]+8*i, p1[0], uu); yy = lerp(p0[1], p1[1], uu) - 4*560*uu*(1-uu)
                    dd = ImageDraw.Draw(layer)
                    dd.ellipse((xx-12*(1-k*0.18), yy-12*(1-k*0.18), xx+12*(1-k*0.18), yy+12*(1-k*0.18)), fill=GOLD + (int(130*(1-k*0.22)),))
                sq = 1 + 0.1*math.sin(u*math.pi)
                draw_seed(canvas, (x, y), angle=u*540*(1 if i % 2 == 0 else -1), scale=0.95*sq)
            elif t < land[i] + 0.14:
                u = (t-land[i])/0.14
                draw_seed(canvas, (HOLES[i][0], HOLES[i][1]-26*(1-u)), angle=0, scale=0.9*(1-u))
    else:
        pass

    blend(canvas, boxwarp)

    # ---- Overlays ----
    layer2 = new_layer(); d = ImageDraw.Draw(layer2)
    layer2.alpha_composite(layer)
    if shot == "shot2":
        for i, l in enumerate(land):
            sparkles(d, (HOLES[i][0], HOLES[i][1]-30), t, l, n=5, dur=0.6, rad=90)
            comic_text(layer2, "PLINK", (790 + 85*i, 1150 - 95*i), 64, t, l, dur=0.6, rot=-12 + 10*i)
        if launch[0]-0.05 < t < launch[0]+0.2:
            u = (t-launch[0]+0.05)/0.25
            for k in range(4):
                y = hand[1]-40+ k*24
                d.line([(hand[0]-60-40*u, y), (hand[0]-170-60*u, y+20)], fill=INK + (int(255*(1-u)),), width=5)
        burst(d, head + np.array([-30, -10]), t, land[-1]+0.1, n=9)
        comic_text(layer2, "YES!", (800, 380), 150, t, land[-1]+0.2, dur=1.4, rot=-7)
    else:
        for i, ts in enumerate(t_s):
            u = t - ts
            if u >= 0:
                pass
        comic_text(layer2, "?", (head[0]+160, head[1]-200), 170, t, 1.4, dur=1.0, rot=8)
        comic_text(layer2, "!!", (head[0]+100, head[1]-230), 190, t, 2.55, dur=0.9, rot=-10)
        comic_text(layer2, "BOING!", (700, 1090), 130, t, 2.42, dur=1.0, rot=-9)
        comic_text(layer2, "HA HA!", (330, 410), 140, t, 3.35, dur=1.3, rot=-7)
        sparkles(d, (HOLES[0][0], HOLES[0][1]-80), t, t_s[0], n=6, dur=0.8, rad=110)
        sparkles(d, (HOLES[1][0], HOLES[1][1]-80), t, t_s[1], n=6, dur=0.8, rad=110)
        sparkles(d, (HOLES[2][0], HOLES[2][1]-120), t, t_s[2], n=8, dur=0.9, rad=150)
        sparkles(d, (700, 900), t, 3.3, n=8, dur=1.2, rad=260)
        # Keimlinge (vor der Box-Rückwand, hinter der Lippe -> einfach über der Box)
        for i, ts in enumerate(t_s):
            u = t - ts
            if u < 0: continue
            if i < 2:
                hgt = 118*out_back(u/0.4, 2.8); sw = math.sin(u*14)*math.exp(-u*5)*1.2
            else:
                if u < 0.14: hgt = 118 + 330*smooth(u/0.14)
                else:
                    hgt = 118 + 330*math.exp(-(u-0.14)*3.2)*math.cos((u-0.14)*9)*max(0, 1-(u-0.14)*0.55)
                    hgt = max(hgt, 40)
                sw = math.sin(u*18)*math.exp(-u*3)*2
            draw_sprout(d, (HOLES[i][0], HOLES[i][1]-14), hgt, sw)
    # Sprites hinter der Box-Lippe: Keimlinge werden zuletzt über die Box gelegt
    comp(canvas, layer2)

    out = np.clip(canvas, 0, 255).astype(np.uint8)
    if shake != (0, 0):
        M = np.float32([[1, 0, shake[0]], [0, 1, shake[1]]]); out = cv2.warpAffine(out, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
    return out

hand0 = None
def main():
    global SEED, hand0
    shot = sys.argv[1]; load_assets(); SEED = seed_sprite()
    dur = 4.5 if shot == "shot2" else 5.0
    n = int(dur*FPS)
    # Startposition der Hand für den Wurf (Figur in Ruhe)
    cm, A, tt = transform(PIVOT_L, PIVOT_W)
    hand0 = A @ (np.array(HAND_L) - np.array(PIVOT_L)) + np.array(PIVOT_W) - np.array([0, 60])
    if "--frames" in sys.argv:
        idx = [int(x) for x in sys.argv[sys.argv.index("--frames")+1].split(",")]
        outdir = sys.argv[sys.argv.index("--png-dir")+1]; os.makedirs(outdir, exist_ok=True)
        for k in idx: cv2.imwrite(os.path.join(outdir, f"{shot}_{k:03d}.png"), render(shot, k/FPS))
        return
    out = os.path.join(HERE, "..", "out", f"{shot}_silent.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for k in range(n): ff.stdin.write(render(shot, k/FPS).tobytes())
    ff.stdin.close(); ff.wait(); print("fertig", out)

if __name__ == "__main__":
    main()
