"""Render the hero ring for the landing — a clean procedural band (numpy ray-march, no photo, no 3D toolchain).

    python3 tools/landing/render_ring.py            # writes docs/assets/landing/ring-{black,silver}.webp

Geometry: a band ring (rounded rectangular cross-section) with the optical-sensor window on the inner face and the
touch pad on the outer face — the SR116 / JY-Y3 silhouette, not a specific product photo. The same still is the
reduced-motion fallback of the 3D stage (T2).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

OUT = Path(__file__).resolve().parents[2] / "docs" / "assets" / "landing"
W, H = 1600, 1100
SS = 1  # supersample (1 = fast preview, 2 = final)

# ring dims (mm → scene units): mid radius 10.3, band 8 tall, 2.6 thick
R, HALF_T, HALF_H, ROUND = 10.3, 1.1, 3.6, 0.6


def normalize(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def sdf(p):
    """Rounded band: torus-like sweep of a rounded rectangle around the Y axis."""
    rxz = np.sqrt(p[..., 0] ** 2 + p[..., 2] ** 2)
    q = np.stack([rxz - R, p[..., 1]], -1)
    e = np.abs(q) - np.array([HALF_T - ROUND, HALF_H - ROUND])
    d = np.linalg.norm(np.maximum(e, 0), axis=-1) + np.minimum(np.maximum(e[..., 0], e[..., 1]), 0) - ROUND
    return d


def normal(p, eps=1e-3):
    ex = np.array([eps, 0, 0]); ey = np.array([0, eps, 0]); ez = np.array([0, 0, eps])
    n = np.stack([sdf(p + ex) - sdf(p - ex), sdf(p + ey) - sdf(p - ey), sdf(p + ez) - sdf(p - ez)], -1)
    return normalize(n)


def rot_x(a):
    c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def render(material: str, w=W, h=H, ss=SS, tilt=-58.0, yaw=22.0, elev=None, az=None):
    w2, h2 = w * ss, h * ss
    ys, xs = np.mgrid[0:h2, 0:w2].astype(np.float64)
    u = (xs - w2 / 2) / (h2 / 2)
    v = -(ys - h2 / 2) / (h2 / 2)
    # camera: 3/4 view, slightly above, looking at the origin
    cam = np.array([0.0, 0.0, 34.0])
    # hero: rot_x(-58)·rot_y(22) == elevation 51.8°, azimuth 37.3°; the turn sequence drives (elev, az) directly
    M = rot_y(np.radians(az)) @ rot_x(np.radians(-elev)) if elev is not None else rot_x(np.radians(tilt)) @ rot_y(np.radians(yaw))
    ro = M @ cam
    fwd = normalize(-ro); right = normalize(np.cross(fwd, np.array([0, 1, 0.0]))); up = np.cross(right, fwd)
    fov = 0.42
    rd = normalize(fwd + (u[..., None] * fov) * right + (v[..., None] * fov) * up)
    ro = np.broadcast_to(ro, rd.shape).copy()

    t = np.full(u.shape, 18.0)
    hit = np.zeros(u.shape, bool)
    alive = np.ones(u.shape, bool)
    for _ in range(140):
        p = ro + rd * t[..., None]
        d = sdf(p)
        h_now = d < 2e-3
        hit |= h_now & alive
        alive &= ~h_now & (t < 60)
        t = np.where(alive, t + d * 0.9, t)
    p = ro + rd * t[..., None]
    n = normal(p)

    # --- material features on the surface ---
    rxz = np.sqrt(p[..., 0] ** 2 + p[..., 2] ** 2)
    ang = np.arctan2(p[..., 2], p[..., 0])
    inner = rxz < R  # inner face (touches the finger)
    # optical sensor window: small rounded rect on the inner face, front-ish
    win_ang = np.radians(-70)
    da = np.abs(((ang - win_ang + np.pi) % (2 * np.pi)) - np.pi)
    # touch pad: a faint plus on the outer face
    pad_ang = np.radians(115)
    dp = np.abs(((ang - pad_ang + np.pi) % (2 * np.pi)) - np.pi)
    plus = (~inner) & (((dp < 0.028) & (np.abs(p[..., 1]) < 1.0)) | ((dp < 0.12) & (np.abs(p[..., 1]) < 0.22)))

    # --- lighting: studio environment sampled along the REFLECTED ray (metals live on reflections) ---
    vdir = -rd
    ndv = np.clip((n * vdir).sum(-1), 0, 1)
    refl = normalize(rd - 2 * (n * rd).sum(-1)[..., None] * n)

    def softbox(dirn, centre, size, gain):
        c = normalize(np.array(centre, float))
        cosang = np.clip((dirn * c).sum(-1), -1, 1)
        return gain * np.exp(-((np.arccos(cosang)) ** 2) / (2 * size ** 2))

    def env(dirn):
        sky = 0.10 + 0.22 * np.clip(dirn[..., 1], 0, 1) + 0.04 * np.clip(-dirn[..., 1], 0, 1)
        e = sky + softbox(dirn, [0.5, 1.0, 0.9], 0.28, 1.15)     # big key softbox, top-front-right
        e += softbox(dirn, [-1.0, 0.25, 0.2], 0.16, 0.55)        # rim strip, left
        e += softbox(dirn, [0.2, -0.3, 1.0], 0.55, 0.12)         # floor bounce
        e += 0.30 * np.exp(-((dirn[..., 1] - 0.35) ** 2) / 0.05)  # horizon band (studio wall)
        return e

    L1 = normalize(np.array([0.5, 1.0, 0.9]))
    ndl1 = np.clip((n * L1).sum(-1), 0, 1)
    e_r = env(refl)
    e_n = env(n)  # diffuse-ish irradiance proxy

    if material == "black":
        f0 = 0.10
        F = f0 + (1 - f0) * (1 - ndv) ** 5
        col = 0.010 + 0.04 * e_n + F * e_r * 0.90
        tint = np.array([0.97, 0.985, 1.0])
    else:  # brushed silver
        brush = 0.5 + 0.5 * np.sin(ang * 700.0 + p[..., 1] * 2.0) * np.sin(ang * 131.0 + 0.7)
        brush = 0.90 + 0.10 * brush
        F = 0.92 + 0.08 * (1 - ndv) ** 5
        col = (0.22 * e_n + F * e_r * 1.25) * brush + 0.06 * ndl1
        tint = np.array([1.0, 0.99, 0.975])

    rgb = col[..., None] * tint
    # sensor window on the inner face: dark glass oval, two emitters + a photodiode, faint glass highlight
    oval = inner & (((da / 0.17) ** 2 + (p[..., 1] / 1.55) ** 2) < 1)
    glass = inner & (((da / 0.145) ** 2 + (p[..., 1] / 1.3) ** 2) < 1)
    dot = lambda a0, y0, r_: inner & (((da - a0) ** 2 * 60 + (p[..., 1] - y0) ** 2) < r_ ** 2)
    rgb = np.where(oval[..., None], rgb * 0.30 + 0.02, rgb)
    rgb = np.where(glass[..., None], np.array([0.05, 0.055, 0.065]) + 0.18 * (e_r[..., None] ** 2) * 0.3, rgb)
    rgb = np.where(dot(0.06, 0.7, 0.28)[..., None], np.array([0.25, 0.75, 0.40]) * 0.9, rgb)
    rgb = np.where(dot(0.06, -0.7, 0.28)[..., None], np.array([0.80, 0.22, 0.20]), rgb)
    rgb = np.where(dot(0.0, 0.0, 0.32)[..., None], np.array([0.22, 0.22, 0.25]), rgb)
    # touch pad: a faint plus on the outer face
    rgb = np.where(plus[..., None], rgb * 0.82 + 0.015, rgb)

    rgb = np.clip(rgb, 0, 1) ** (1 / 2.2)
    alpha = hit.astype(np.float64)
    img = np.concatenate([rgb, alpha[..., None]], -1)
    im = Image.fromarray((img * 255).astype(np.uint8), "RGBA")
    if ss > 1:
        im = im.resize((w, h), Image.LANCZOS)
    # contact shadow (soft ellipse under the ring) baked into alpha so the hero needs no extra layer
    return im


def with_shadow(im: Image.Image) -> Image.Image:
    w, h = im.size
    sh = Image.new("L", (w, h), 0)
    from PIL import ImageDraw
    d = ImageDraw.Draw(sh)
    d.ellipse([w * 0.22, h * 0.70, w * 0.80, h * 0.86], fill=120)
    sh = sh.filter(ImageFilter.GaussianBlur(55))
    shadow = Image.merge("RGBA", [Image.new("L", (w, h), 0)] * 3 + [sh])
    return Image.alpha_composite(shadow, im)


def trim(im: Image.Image, pad=40) -> Image.Image:
    bbox = im.getchannel("A").point(lambda a: 255 if a > 4 else 0).getbbox()
    l, t, r, b = bbox
    return im.crop((max(0, l - pad), max(0, t - pad), min(im.width, r + pad), min(im.height, b + pad)))


def camera_path(p: float) -> tuple[float, float]:
    """T2 'the turn' — scroll progress p∈[0,1] → (elevation, azimuth) in degrees. Starts exactly on the hero's 3/4 view
    (51.8°, 37.3°), climbs to look straight through the band while it spins (inner face + sensor window sweep past),
    then drops edge-on and lands with the touch pad (outer face, ang 115° → az 335°) facing the camera."""
    ease = lambda x: x * x * (3 - 2 * x)  # noqa: E731
    if p < 0.5:  # sensor window (inner face, ang ≈ 330°) faces the camera on the far side around p ≈ .37
        q = ease(p / 0.5); return 51.8 + (82 - 51.8) * q, 37.3 - 140 * q
    q = ease((p - 0.5) / 0.5); return 82 + (8 - 82) * q, -102.7 + (-25 - -102.7) * q


def render_sequence(n: int = 36, w: int = 900, h: int = 620, ss: int = 1, mats=("black", "silver"), quality: int = 82):
    """docs/assets/landing/turn/{mat}-NN.webp — same canvas for every frame (no trim) so the ring never jumps."""
    out = OUT / "turn"; out.mkdir(parents=True, exist_ok=True)
    for mat in mats:
        for i in range(n):
            elev, az = camera_path(i / (n - 1))
            im = render(mat, w=w, h=h, ss=ss, elev=elev, az=az)
            f = out / f"{mat}-{i:02d}.webp"; im.save(f, "WEBP", quality=quality, method=6)
            print(f.name, f"{elev:6.1f} {az:6.1f}", f.stat().st_size, "B", flush=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "turn":
        render_sequence(n=int(sys.argv[2]) if len(sys.argv) > 2 else 36, ss=int(sys.argv[3]) if len(sys.argv) > 3 else 1)
        sys.exit(0)
    ss = int(sys.argv[1]) if len(sys.argv) > 1 else SS
    for mat in ("black", "silver"):
        im = trim(with_shadow(render(mat, ss=ss)))
        im.save(OUT / f"ring-{mat}.webp", "WEBP", quality=88, method=6)
        print(mat, im.size, (OUT / f"ring-{mat}.webp").stat().st_size, "B webp")
