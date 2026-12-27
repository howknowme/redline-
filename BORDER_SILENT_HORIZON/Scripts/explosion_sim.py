"""Fire and smoke solver for the explosion shot (numpy, numba, scipy). Writes one .npz per frame, fire_render.py turns them into image cards.
explosion_sim.py <outdir> [frames] [scale]    Stable fluids, MacCormack scalars, spectral projection, vorticity confinement, burning fuel with gas expansion."""
import sys, time, os
import numpy as np, scipy.fft as sf
from numba import njit, prange
out = sys.argv[1]; NF = int(sys.argv[2]) if len(sys.argv) > 2 else 100; q = float(sys.argv[3]) if len(sys.argv) > 3 else 1.; os.makedirs(out, exist_ok=True)
dx = .1 / q; N = (int(144 * q), int(144 * q), int(152 * q)); SUB = 2; dt = .80 / 24 / SUB          # slightly slowed down
f4 = np.float32; R = np.random.default_rng(5)
x, y, z = [(np.arange(n, dtype=f4) + .5) * dx for n in N]; x -= N[0] * dx / 2; y -= N[1] * dx / 2; X, Y, Z = np.meshgrid(x, y, z, indexing='ij')


@njit(parallel=True, fastmath=True)
def adv(q, u, v, w, h):
    a, b, c = q.shape; o = np.empty_like(q)
    for i in prange(a):
        for j in range(b):
            for k in range(c):
                X = min(max(i - h * u[i, j, k], 0.), a - 1.001); Y = min(max(j - h * v[i, j, k], 0.), b - 1.001); Z = min(max(k - h * w[i, j, k], 0.), c - 1.001)
                A, B, C = int(X), int(Y), int(Z); f, g, e = X - A, Y - B, Z - C
                o[i, j, k] = (1 - f) * ((1 - g) * ((1 - e) * q[A, B, C] + e * q[A, B, C + 1]) + g * ((1 - e) * q[A, B + 1, C] + e * q[A, B + 1, C + 1])) + f * ((1 - g) * ((1 - e) * q[A + 1, B, C] + e * q[A + 1, B, C + 1]) + g * ((1 - e) * q[A + 1, B + 1, C] + e * q[A + 1, B + 1, C + 1]))
    return o


@njit(parallel=True, fastmath=True)
def mac(q, u, v, w, h):
    a, b, c = q.shape; f = adv(q, u, v, w, h); r = adv(f, u, v, w, -h); o = np.empty_like(q)
    for i in prange(a):
        for j in range(b):
            for k in range(c):
                A = int(min(max(i - h * u[i, j, k], 0.), a - 1.001)); B = int(min(max(j - h * v[i, j, k], 0.), b - 1.001)); C = int(min(max(k - h * w[i, j, k], 0.), c - 1.001))
                lo = 1e9; hi = -1e9
                for d in range(8):
                    s = q[A + (d & 1), B + ((d >> 1) & 1), C + (d >> 2)]; lo = min(lo, s); hi = max(hi, s)
                o[i, j, k] = min(max(f[i, j, k] + .5 * (q[i, j, k] - r[i, j, k]), lo), hi)
    return o


kx = (2 * np.pi * sf.fftfreq(N[0], dx)).astype(f4)[:, None, None]; ky = (2 * np.pi * sf.rfftfreq(N[1], dx)).astype(f4)[None, :, None]; kz = (np.pi * np.arange(N[2]) / (N[2] * dx)).astype(f4)[None, None, :]
K2 = kx ** 2 + ky ** 2 + kz ** 2; K2[0, 0, 0] = 1; damp = np.exp(-(np.sqrt(K2) * dx / np.pi) ** 8 * 2).astype(f4)
F2 = lambda a: sf.rfftn(a, axes=(0, 1), workers=4); I2 = lambda a: sf.irfftn(a, s=N[:2], axes=(0, 1), workers=4)


def project(u, v, w, src):
    U, V = F2(sf.dct(u, 2, axis=2, norm='ortho', workers=4)), F2(sf.dct(v, 2, axis=2, norm='ortho', workers=4)); W = F2(sf.dst(w, 2, axis=2, norm='ortho', workers=4)); S = F2(sf.dct(src, 2, axis=2, norm='ortho', workers=4))
    D = 1j * kx * U + 1j * ky * V; D[..., 1:] += kz[..., 1:] * W[..., :-1]; p = -(D - S) / K2; p[0, 0, 0] = 0
    U -= 1j * kx * p; V -= 1j * ky * p; W[..., :-1] += kz[..., 1:] * p[..., 1:]; W[..., -1] = 0
    U *= damp; V *= damp; W[..., :-1] *= damp[..., 1:]
    g = lambda a, f: f(I2(a), 2, axis=2, norm='ortho', workers=4).astype(f4)
    return g(U, sf.idct), g(V, sf.idct), g(W, sf.idst)


def grad(a, ax): return np.gradient(a, dx, axis=ax)


def lumpy(amp, k, seed):
    r = np.random.default_rng(seed); a = np.zeros(N, f4)
    for _ in range(9): d = r.normal(size=3); d /= np.linalg.norm(d); a += np.sin((X * d[0] + Y * d[1] + Z * d[2]) * k * r.uniform(.6, 1.6) + r.uniform(0, 6.28)).astype(f4)
    return a * amp / 3


u, v, w, T, D, F, G = [np.zeros(N, f4) for _ in range(7)]; r2 = np.sqrt(X ** 2 + Y ** 2)
G += .55 * np.exp(-(Z / .28) ** 2) * (r2 < 5.2) * np.clip(1 + lumpy(.8, 3., 3), 0, 2); G *= 1 - np.clip((r2 - 3.6) / 1.6, 0, 1)      # loose dust on the ground


def blast(c, rad, fuel, kick, seed):
    global u, v, w, T, F, D
    dxs = X - c[0], Y - c[1], Z - c[2]; r = np.sqrt(sum(d * d for d in dxs)) + 1e-3; m = np.clip((rad * (1 + lumpy(.32, 3.2, seed)) - r) / (.35 * rad), 0, 1).astype(f4)
    F += fuel * m; T = np.maximum(T, 1.4 * m); D += .25 * m
    jet = np.clip(1 + lumpy(1.3, 2.2, seed + 1), .1, 3.2) * kick * np.exp(-(r / (rad * 1.5)) ** 2)
    u += (dxs[0] / r * jet).astype(f4); v += (dxs[1] / r * jet).astype(f4); w += (np.abs(dxs[2]) / r * jet * 1.15).astype(f4)
    g = 10. * np.exp(-(Z / .55) ** 2) * np.exp(-((r2 - 1.9) / 1.3) ** 2) * np.clip(1 + lumpy(.9, 2.4, seed + 2), 0, 2); u += (X / (r2 + .1) * g).astype(f4); v += (Y / (r2 + .1) * g).astype(f4)     # ground shock


edge = np.ones(N, f4)
for a, n, ax in ((x, N[0], 0), (y, N[1], 1)):
    s = [1, 1, 1]; s[ax] = n; edge *= np.clip((n * dx / 2 - np.abs(a)) / 1.0, 0, 1).reshape(s) ** .25
edge *= (np.clip((N[2] * dx - z) / 1.5, 0, 1) ** .25)[None, None, :]
wreck = (np.clip(1.25 - np.sqrt((X / 1.0) ** 2 + (Y / 2.1) ** 2 + ((Z - .75) / .62) ** 2), 0, 1) * 1.6).clip(0, 1).astype(f4)
t0 = time.time()
for fr in range(NF):
    for s in range(SUB):
        n = fr * SUB + s; h = dt / dx
        if n == 0: blast((0, .3, 1.35), .95, .9, 9., 11)
        if n == 9: blast((.25, -.9, 1.0), 1.35, 1.5, 10., 23)
        if n == 17: blast((-.55, .8, 1.5), .9, 1.1, 8., 37)
        if n > 24:
            fl = np.clip(.55 + lumpy(.9, 2.6, 100 + n // 6), 0, 1.4) * wreck; F = np.maximum(F, .10 * fl); T = np.maximum(T, .75 * fl); D += dt * 3.4 * wreck * fl
        burn = np.minimum(F, dt * 5.5 * (.25 + F)) * (T > .22); F -= burn; T += burn * 3.0; D += burn * 1.15
        T -= dt * (.42 * T + .85 * T ** 4 / (1 + .15 * T ** 3)); np.clip(T, 0, 6, out=T); D *= 1 - dt * .05; w += dt * (6.6 * np.minimum(T, 2.2) - .5 * np.minimum(D, 2.) - 1.1 * G)
        wx, wy, wz = grad(w, 1) - grad(v, 2), grad(u, 2) - grad(w, 0), grad(v, 0) - grad(u, 1); mg = np.sqrt(wx ** 2 + wy ** 2 + wz ** 2) + 1e-4; nx, ny, nz = grad(mg, 0), grad(mg, 1), grad(mg, 2); L = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2) + 1e-3
        e = dt * dx * 9.; u += e * (ny * wz - nz * wy) / L; v += e * (nz * wx - nx * wz) / L; w += e * (nx * wy - ny * wx) / L
        m = np.clip(D * 1.5 + T * .6 - .1, 0, 1) * dt * 26.; j = n // 4 * 10            # small-scale turbulence inside the cloud
        u += m * lumpy(1., 5.5, 900 + j); v += m * lumpy(1., 5.5, 901 + j); w += m * lumpy(.8, 5.5, 902 + j)
        k = 1 - np.exp(-dt * .25 * np.clip(Z / 4, 0, 1.5)); u += k * (.9 - u); v += k * (-.35 - v)                         # light wind aloft
        u, v, w = project((u * edge).astype(f4), (v * edge).astype(f4), (w * edge).astype(f4), (burn / dt * 1.15 * 1.25).astype(f4))
        T, D, F, G = [mac(a.astype(f4), u, v, w, h) for a in (T, D, F, G)]; u, v, w = adv(u, u, v, w, h), adv(v, u, v, w, h), adv(w, u, v, w, h)
        D *= edge; G *= edge
    np.savez_compressed(f'{out}/e_{fr:04d}.npz', D=np.where(D > .012, D, 0).astype(np.float16), T=np.where(T > .05, T, 0).astype(np.float16), G=np.where(G > .012, G, 0).astype(np.float16), dx=dx)
    if fr % 5 == 0: print(f'[SIM] {fr} {time.time() - t0:.0f}s  T {T.max():.2f} D {D.max():.2f} w {w.max():.1f} |u| {np.abs(u).max():.1f} top {z[np.max(np.where((D > .1).any((0, 1)))[0], initial=0)]:.1f}', flush=True)
