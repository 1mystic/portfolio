"""Render the gold cloud screen used on the quotes page. Needs numpy and ffmpeg."""
import subprocess, sys
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parents[2] / "assets/decor"

def noise(h, w, cell, rng):
    gh, gw = h // cell + 3, w // cell + 3
    g = rng.random((gh, gw)); y = np.arange(h) / cell; x = np.arange(w) / cell
    yi, xi = y.astype(int), x.astype(int); fy, fx = y - yi, x - xi
    fy = (fy * fy * (3 - 2 * fy))[:, None]; fx = (fx * fx * (3 - 2 * fx))[None]
    a = g[yi][:, xi]; b = g[yi][:, xi + 1]; c = g[yi + 1][:, xi]; d = g[yi + 1][:, xi + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def render(name, w, h, bands, r, seed):
    """bands: (x0, x1, row) in fractions of width and in rows of height 1.72r from top (or from bottom if negative)."""
    rng = np.random.default_rng(seed)
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    sd = np.full((h, w), 1e4, np.float32)
    k = r * .34
    for x0, x1, row in bands:
        cy = row * 1.72 * r if row >= 0 else h + (row + 1) * 1.72 * r
        ax, bx = x0 * w, x1 * w
        d = np.hypot(X - np.clip(X, ax, bx), Y - cy) - r
        t = np.clip(.5 + .5 * (sd - d) / k, 0, 1)
        sd = sd * (1 - t) + d * t - k * t * (1 - t)          # smooth union: soft inner corners
    sd += (noise(h, w, 46, rng) - .5) * 5
    # lacquer: deep madder with a warm glow in the middle and a faint weave
    glow = np.exp(-(((X / w - .5) / .46) ** 2 + ((Y / h - .5) / .5) ** 2))
    base = np.stack([np.full((h, w), v, np.float32) for v in (66, 17, 15)], -1)
    base += glow[..., None] * np.array([34, 9, 5])
    weave = (np.sin(X * np.pi / 2 + (Y // 2 % 2) * np.pi) * .5 + rng.normal(0, .55, (h, w))) * 1.7
    base += (weave + (noise(h, w, 190, rng) - .5) * 8)[..., None] * np.array([1, .5, .45])
    # gold leaf: square sheets, each a little different, seams where they overlap
    s = int(r * 1.9)
    jx = X + (noise(h, w, 80, rng) - .5) * 9; jy = Y + (noise(h, w, 80, rng) - .5) * 9
    ix, iy = (jx // s).astype(int), ((jy + (jx // s % 2) * s * .5) // s).astype(int)
    sheet = rng.random((iy.max() + 3, ix.max() + 3))[iy + 1, ix + 1]
    ex = np.minimum(jx % s, s - jx % s); yy = (jy + (jx // s % 2) * s * .5) % s; ey = np.minimum(yy, s - yy)
    seam = np.exp(-np.minimum(ex, ey) / 1.6)
    wear = noise(h, w, 7, rng) * .5 + noise(h, w, 23, rng) * .5
    lum = .93 + (sheet - .5) * .11 + seam * .09 + (wear - .5) * .16 + rng.normal(0, .022, (h, w))
    lum *= 1.05 - .22 * np.abs(Y / h - .5)
    lum += np.clip(1 + sd / 7, 0, 1) * .13                     # raised edge
    gold = np.clip(lum, .3, 1.15)[..., None] * np.array([229, 177, 92])
    worn = np.clip((wear - .84) * 9, 0, .35) * np.clip(-sd / 30, 0, 1)
    gold = gold * (1 - worn[..., None]) + np.array([126, 52, 28]) * worn[..., None]
    shadow = np.clip(1 - sd / 26, 0, 1) ** 2 * .45
    img = base * (1 - shadow[..., None])
    a = np.clip(.5 - sd / 1.4, 0, 1)[..., None]
    img = img * (1 - a) + gold * a
    # sunago: flecks of cut leaf that thin out away from the clouds
    n = int(w * h / 620)
    fx, fy = rng.integers(4, w - 6, n), rng.integers(4, h - 6, n)
    keep = (sd[fy, fx] > 2) & (rng.random(n) < np.exp(-sd[fy, fx] / (r * .62)) * .8)
    for x, y in zip(fx[keep], fy[keep]):
        z = rng.choice([1, 2, 2, 3, 4], p=[.4, .25, .15, .15, .05]); b = rng.uniform(.55, 1)
        img[y:y + z, x:x + max(1, z + rng.integers(-1, 2))] = np.array([222, 168, 84]) * b
    raw = np.clip(img, 0, 255).astype(np.uint8).tobytes()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-",
                    "-frames:v", "1", "-q:v", "4", str(OUT / name)], input=raw, check=True)
    print(name, (OUT / name).stat().st_size // 1024, "KB")

render("gold-clouds.jpg", 2200, 1240, [
    (-.1, .30, 0), (-.1, .43, 1), (-.1, .21, 2), (-.1, .10, 3),
    (.70, 1.1, 0), (.84, 1.1, 1), (.93, 1.1, 2),
    (.52, 1.1, -1), (.66, 1.1, -2), (.80, 1.1, -3), (.90, 1.1, -4),
    (-.1, .25, -1), (-.1, .12, -2)], 58, 4)
render("gold-clouds-tall.jpg", 900, 1500, [
    (-.1, .55, 0), (-.1, .80, 1), (-.1, .34, 2), (.90, 1.1, 0),
    (.30, 1.1, -1), (.52, 1.1, -2), (.80, 1.1, -3), (-.1, .06, -1)], 50, 9)
render("gold-clouds-wide.jpg", 2200, 440, [
    (-.1, .20, 0), (-.1, .29, 1), (-.1, .06, 2), (.74, 1.1, 0), (.90, 1.1, 1),
    (.56, 1.1, -1), (.80, 1.1, -2), (.95, 1.1, -3), (-.1, .13, -1), (-.1, .04, -2)], 27, 6)
render("gold-clouds-square.jpg", 900, 860, [
    (-.1, .48, 0), (-.1, .68, 1), (-.1, .14, 2), (.92, 1.1, 0),
    (.44, 1.1, -1), (.74, 1.1, -2), (.94, 1.1, -3), (-.1, .04, -1)], 38, 3)
