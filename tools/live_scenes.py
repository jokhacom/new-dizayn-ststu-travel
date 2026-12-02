import sys, subprocess, numpy as np, cv2
W, H, FPS, DUR = 960, 540, 24, 6.0
N = int(FPS * DUR)
X0, X1 = 120, 840  # real picture area; sides are blurred fill
rng = np.random.default_rng(7)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def gauss(cx, cy, sx, sy=None):
    sy = sy or sx
    return np.exp(-(((xx - cx) / sx) ** 2 + ((yy - cy) / sy) ** 2) / 2).astype(np.float32)

def sides(frame):
    # rebuild blurred side bands from the animated picture so they move too
    pic = frame[:, X0:X1]
    bg = cv2.resize(pic, (W, H))
    bg = cv2.GaussianBlur(bg, (0, 0), 28)
    bg = (bg.astype(np.float32) * 0.55).astype(np.uint8)
    out = bg.copy(); out[:, X0:X1] = pic
    return out

def dust(n, box, seed):
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = box
    return dict(x=r.uniform(x0, x1, n), y=r.uniform(y0, y1, n), vx=r.uniform(-6, 6, n),
                vy=r.uniform(-14, -4, n), s=r.uniform(1.0, 2.6, n), ph=r.uniform(0, 1, n), box=box)

def draw_dust(acc, D, t, strength, color):
    x0, y0, x1, y1 = D['box']
    layer = np.zeros((H, W), np.float32)
    for i in range(len(D['x'])):
        # loop-perfect motion: wraps inside the box over DUR
        px = x0 + (D['x'][i] - x0 + D['vx'][i] * t + 8 * np.sin(2 * np.pi * (t / DUR + D['ph'][i]))) % (x1 - x0)
        py = y0 + (D['y'][i] - y0 + D['vy'][i] * t * (DUR and 1)) % (y1 - y0)
        tw = 0.5 + 0.5 * np.sin(2 * np.pi * (2 * t / DUR + D['ph'][i]))
        cv2.circle(layer, (int(px), int(py)), max(1, int(D['s'][i])), float(tw), -1, cv2.LINE_AA)
    layer = cv2.GaussianBlur(layer, (0, 0), 1.2) * strength
    acc += layer[..., None] * np.array(color, np.float32)

def buxoro(base):
    b = base.astype(np.float32)
    hsv = cv2.cvtColor(base, cv2.COLOR_BGR2HSV).astype(np.float32)
    gold = ((hsv[..., 0] > 8) & (hsv[..., 0] < 32) & (hsv[..., 1] > 90) & (hsv[..., 2] > 120)).astype(np.float32)
    gold = cv2.GaussianBlur(gold, (0, 0), 1.5)
    gold[:, :X0] = 0; gold[:, X1:] = 0
    gH = gauss(485, 435, 42, 34)        # hand + needle
    gN = gauss(450, 200, 110, 90)       # head
    gV = gauss(230, 190, 60, 90)        # veil
    D = dust(45, (575, 10, 800, 380), 3)
    lamps = [(815, 286, 46), (772, 346, 40)]
    for k in range(N):
        t = k / FPS; p = t / DUR
        st = np.sin(2 * np.pi * 4 * p)                  # 4 stitches per loop
        dy = gH * (7 * st) + gN * (2.2 * np.sin(2 * np.pi * 2 * p))
        dx = gH * (4 * np.cos(2 * np.pi * 4 * p)) + gV * (3.0 * np.sin(2 * np.pi * p))
        f = cv2.remap(b, (xx - dx).astype(np.float32), (yy - dy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        # gold shimmer band sweeping diagonally twice per loop
        band = np.exp(-((((xx * 0.8 + yy) / 1400.0) - ((2 * p) % 1) * 1.6 + 0.3) ** 2) / 0.004)
        f += (gold * band)[..., None] * np.array([60, 110, 140], np.float32)
        # lamp flicker
        for i, (cx, cy, r) in enumerate(lamps):
            fl = 0.55 + 0.25 * np.sin(2 * np.pi * (6 * p + i * .3)) + 0.12 * np.sin(2 * np.pi * (11 * p + i)) + 0.08 * np.sin(2 * np.pi * (17 * p))
            f += (gauss(cx, cy, r) * fl)[..., None] * np.array([40, 120, 230], np.float32)
        draw_dust(f, D, t, 0.9, [150, 210, 255])
        yield sides(np.clip(f, 0, 255).astype(np.uint8))

def xiva(base):
    b = base.astype(np.float32)
    seam = 562
    D = dust(60, (300, 0, 760, 420), 5)
    gFace = gauss(400, 230, 90, 80)
    gSh = gauss(260, 380, 160, 90)
    for k in range(N):
        t = k / FPS; p = t / DUR
        # open over 0-3.4s, hold, settle back by 6s (loops cleanly)
        if t < 3.4: o = 0.5 - 0.5 * np.cos(np.pi * t / 3.4)
        elif t < 4.4: o = 1.0
        else: o = 0.5 + 0.5 * np.cos(np.pi * (t - 4.4) / 1.6)
        gap = 34 * o
        # right door leaf slides away from seam; hand rides with it
        w = np.clip((xx - (seam - 30)) / 40, 0, 1); w = w * w * (3 - 2 * w)
        w *= np.clip(1 - (xx - seam) / (X1 - seam) * 0.6, 0.4, 1)
        dx = gap * w
        dy = gSh * (2.0 * np.sin(2 * np.pi * 2 * p))   # breathing
        f = cv2.remap(b, (xx - dx).astype(np.float32), (yy - dy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        # light pouring through the opening (kept behind the arm at the bottom)
        cxl = seam + gap * 0.5
        col = np.exp(-((xx - cxl) / (3 + gap * 0.45)) ** 2)
        vert = np.clip((450 - yy) / 60, 0, 1)
        f += (col * vert * o)[..., None] * np.array([170, 225, 255], np.float32)
        # rays fanning left over the boy
        ang = np.arctan2(yy - 200, xx - cxl)
        rays = (0.6 + 0.4 * np.sin(ang * 22 + 2 * np.pi * p)) * np.clip((cxl - xx) / 420, 0, 1) * np.clip(1 - (cxl - xx) / 520, 0, 1)
        f += (rays * o * 0.35)[..., None] * np.array([90, 160, 230], np.float32)
        f += (gFace * o * 0.45)[..., None] * np.array([40, 90, 150], np.float32)
        draw_dust(f, D, t, 1.0 * o + 0.15, [170, 220, 255])
        yield sides(np.clip(f, 0, 255).astype(np.uint8))

def main(name, src, out):
    base = cv2.imread(src)
    gen = {'buxoro': buxoro, 'xiva': xiva}[name](base)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '24', '-preset', 'slow', '-movflags', '+faststart', '-an', out], stdin=subprocess.PIPE)
    for fr in gen: p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()

if __name__ == '__main__':
    main(*sys.argv[1:4])
