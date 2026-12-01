"""Genera el avatar del robot para Instagram (PNG estático + animación MP4/GIF)."""
import math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.dirname(os.path.abspath(__file__))
S = 1080          # tamaño final
SS = 2            # supersampling
W = S * SS

TEAL      = (38, 160, 140)
TEAL_LT   = (72, 205, 180)
TEAL_DK   = (20, 105, 92)
SCREEN    = (14, 30, 32)
SCREEN_LT = (26, 52, 54)
EYE       = (110, 240, 210)
BG_IN     = (24, 44, 52)
BG_OUT    = (8, 14, 18)


def radial_bg():
    small = Image.new("RGB", (256, 256))
    px = small.load()
    for y in range(256):
        for x in range(256):
            d = min(1.0, math.hypot(x - 128, y - 110) / 180)
            px[x, y] = tuple(int(BG_IN[i] + (BG_OUT[i] - BG_IN[i]) * d) for i in range(3))
    return small.resize((W, W), Image.BICUBIC)


def vgrad(size, top, bottom):
    w, h = size
    g = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        g.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return g.resize((w, h))


def rr_mask(box, r):
    m = Image.new("L", (W, W), 0)
    ImageDraw.Draw(m).rounded_rectangle(box, r, fill=255)
    return m


BASE = None


def base():
    """Fondo + cuerpo + pantalla (lo que no se mueve)."""
    global BASE
    if BASE is not None:
        return BASE[0].copy(), BASE[1]
    img = radial_bg()
    c = W // 2
    body = int(W * 0.64)
    bx0, by0 = c - body // 2, c - body // 2
    bbox = (bx0, by0, bx0 + body, by0 + body)
    br = int(body * 0.24)

    # sombra
    sh = Image.new("L", (W, W), 0)
    ImageDraw.Draw(sh).rounded_rectangle((bbox[0], bbox[1] + 40, bbox[2], bbox[3] + 40), br, fill=170)
    sh = sh.filter(ImageFilter.GaussianBlur(60))
    img.paste((0, 0, 0), mask=sh)

    # halo teal detrás
    halo = Image.new("L", (W, W), 0)
    ImageDraw.Draw(halo).rounded_rectangle(bbox, br, fill=90)
    halo = halo.filter(ImageFilter.GaussianBlur(110))
    img.paste(TEAL, mask=halo)

    # cuerpo con degradé
    img.paste(vgrad((W, W), TEAL_LT, TEAL_DK), mask=rr_mask(bbox, br))
    # brillo superior (degradé suave, sin corte)
    fade = vgrad((W, body), (70, 70, 70), (0, 0, 0)).convert("L")
    hl = Image.new("L", (W, W), 0); hl.paste(fade, (0, by0))
    from PIL import ImageChops
    hl = ImageChops.multiply(hl, rr_mask(bbox, br))
    img.paste((255, 255, 255), mask=hl)

    # pantalla
    pad = int(body * 0.115)
    sbox = (bbox[0] + pad, bbox[1] + pad, bbox[2] - pad, bbox[3] - pad)
    sr = int(br * 0.62)
    # borde interno oscuro
    img.paste(TEAL_DK, mask=rr_mask((sbox[0] - 8, sbox[1] - 8, sbox[2] + 8, sbox[3] + 8), sr + 8))
    img.paste(vgrad((W, W), SCREEN_LT, SCREEN), mask=rr_mask(sbox, sr))
    # reflejo de vidrio diagonal
    gl = Image.new("L", (W, W), 0)
    sw = sbox[2] - sbox[0]
    ImageDraw.Draw(gl).polygon([(sbox[0], sbox[1]), (sbox[0] + sw * 0.55, sbox[1]),
                                (sbox[0] + sw * 0.25, sbox[3]), (sbox[0], sbox[3])], fill=9)
    gl = Image.composite(gl, Image.new("L", (W, W), 0), rr_mask(sbox, sr))
    img.paste((255, 255, 255), mask=gl)

    BASE = (img, sbox)
    return img.copy(), sbox


def frame(look_x=0.0, look_y=0.0, open_=1.0):
    img, sbox = base()
    sw, sh = sbox[2] - sbox[0], sbox[3] - sbox[1]
    cx, cy = (sbox[0] + sbox[2]) / 2, (sbox[1] + sbox[3]) / 2
    ew, eh = sw * 0.155, sh * 0.42
    gap = sw * 0.17
    dx, dy = look_x * sw * 0.15, look_y * sh * 0.13
    h = max(ew * 0.55, eh * open_)
    glow = Image.new("L", (W, W), 0)
    eyes = Image.new("L", (W, W), 0)
    for side in (-1, 1):
        ex = cx + side * gap + dx
        ey = cy + dy
        box = (ex - ew / 2, ey - h / 2, ex + ew / 2, ey + h / 2)
        r = ew / 2
        ImageDraw.Draw(eyes).rounded_rectangle(box, r, fill=255)
        ImageDraw.Draw(glow).rounded_rectangle(box, r, fill=200)
    glow = glow.filter(ImageFilter.GaussianBlur(45))
    clip = rr_mask(sbox, 1)
    from PIL import ImageChops
    img.paste(EYE, mask=ImageChops.multiply(glow, clip))
    img.paste(EYE, mask=eyes)
    return img.resize((S, S), Image.LANCZOS)


def ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * max(0, min(1, t)))


# keyframes: (segundos, look_x, look_y)
KEYS = [(0.0, 0, 0), (0.8, 0, 0), (1.2, -1, 0), (2.0, -1, 0), (2.5, 1, 0), (3.3, 1, 0),
        (3.7, 0.4, -0.8), (4.4, 0.4, -0.8), (4.8, 0, 0), (6.0, 0, 0)]
BLINKS = [0.5, 3.45, 5.2, 5.5]
FPS, DUR = 30, 6.0


def pose(t):
    for (t0, x0, y0), (t1, x1, y1) in zip(KEYS, KEYS[1:]):
        if t0 <= t <= t1:
            k = ease((t - t0) / (t1 - t0))
            lx, ly = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
            break
    o = 1.0
    for b in BLINKS:
        d = abs(t - b) / 0.09
        if d < 1:
            o = min(o, d)
    return lx, ly, o


if __name__ == "__main__":
    frame().save(os.path.join(OUT, "avatar_instagram.png"))
    print("PNG listo")
    if "--anim" in sys.argv:
        fdir = os.path.join(OUT, "_frames"); os.makedirs(fdir, exist_ok=True)
        n = int(FPS * DUR)
        for i in range(n):
            frame(*pose(i / FPS)).save(os.path.join(fdir, f"f{i:04d}.png"))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{fdir}/f%04d.png",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-movflags", "+faststart",
                        os.path.join(OUT, "avatar_animado.mp4")], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{fdir}/f%04d.png",
                        "-vf", "fps=25,scale=540:540:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse",
                        os.path.join(OUT, "avatar_animado.gif")], check=True)
        print("Animación lista")
