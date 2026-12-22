"""Render assets/decor/herringbone.jpg: a seamless ivory herringbone cloth, thread by thread.

Usage (from the repo root): python3 data/scripts/make-fabric.py
Needs numpy and ffmpeg. The 1024px tile is shown at 512px, so it stays sharp on retina screens.
"""
import subprocess
import numpy as np

OUT = 'assets/decor/herringbone.jpg'
SIZE, SS = 1024, 4            # tile size, supersampling
THREADS = 256                 # threads each way across the tile
TURN = 16                     # threads before the twill changes direction
WARP = np.array([252, 248, 243.])
WEFT = np.array([244, 235, 225.])
RELIEF, SHADE = 0.040, 0.050  # how strongly light and gaps between threads show

rng = np.random.default_rng(7)
N = SIZE * SS
P = N // THREADS


def noise(sx, sy, n=N):
    """Seamless unit-variance noise, blurred by sx / sy pixels."""
    f = np.fft.fft2(rng.standard_normal((n, n)))
    fx, fy = np.fft.fftfreq(n)[None, :], np.fft.fftfreq(n)[:, None]
    a = np.fft.ifft2(f * np.exp(-2 * np.pi**2 * ((fx * sx)**2 + (fy * sy)**2))).real
    return (a - a.mean()) / a.std()


y, x = np.mgrid[0:N, 0:N].astype(float)
# threads are never perfectly straight
x2 = (x + 0.9 * noise(6, 90)) % N
y2 = (y + 0.9 * noise(90, 6)) % N
i, j = (x2 // P).astype(int) % THREADS, (y2 // P).astype(int) % THREADS
u, v = (x2 / P) % 1 * 2 - 1, (y2 / P) % 1 * 2 - 1


def zig(t):
    t = t % (2 * TURN)
    return np.where(t < TURN, t, 2 * TURN - 1 - t)


# 2/2 twill: each thread passes over two, then under two
warp_h = 0.62 * np.sqrt(1 - 0.92 * u**2) + 0.5 * np.sin(np.pi * ((zig(i) + y2 / P) % 4) / 2)
weft_h = 0.62 * np.sqrt(1 - 0.92 * v**2) - 0.5 * np.sin(np.pi * ((zig(x2 / P - .5) + .5 + j + .5) % 4) / 2)
warp_h += 0.035 * noise(1.0, 14)   # fibres lie along each thread
weft_h += 0.035 * noise(14, 1.0)
top = warp_h > weft_h
h = np.maximum(warp_h, weft_h)

# light from the top left
gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * P / 2
gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * P / 2
light = np.tanh((gx * .6 + gy * .8) / 2.2)
gap = np.clip((0.95 - h) / 0.95, 0, 1)**1.3

# yarn varies a little from thread to thread, with an occasional thicker stretch
tone = np.where(top, rng.normal(0, .004, THREADS)[i] + .004 * noise(3, 160),
                rng.normal(0, .005, THREADS)[j] + .005 * noise(160, 3))
fibre = np.where(top, noise(.8, 9), noise(9, .8)) * .006
lum = 1 + RELIEF * light - SHADE * gap + tone + fibre + .003 * noise(120, 120)

# shadows in cream cloth go warm, not grey
img = np.where(top[..., None], WARP, WEFT) * lum[..., None]**np.array([.85, 1.05, 1.25])
img = img.reshape(SIZE, SS, SIZE, SS, 3).mean((1, 3))
raw = np.clip(img + rng.uniform(-.5, .5, img.shape), 0, 255).round().astype(np.uint8)
print('mean', raw.mean((0, 1)).round(1), 'std', raw.std().round(2), 'min', raw.min())
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{SIZE}x{SIZE}', '-i', '-',
                '-frames:v', '1', '-pix_fmt', 'yuvj444p', '-q:v', '4', OUT], input=raw.tobytes(), check=True)
