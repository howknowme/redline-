/** Mutable per-frame state shared by the scroll timeline, pointer input and the WebGL rig. Never triggers React renders. */
export interface Pose { az: number; el: number; r: number; tx: number; ty: number; sx: number; sy: number; /** vertical shift on portrait screens */ my: number; fov: number; vis: number }
export const POSES = {
  hero: { az: -40, el: 6, r: 7.5, tx: 0, ty: .54, sx: .07, sy: -.02, my: .05, fov: 30, vis: 1 },
  engIn: { az: -58, el: 12, r: 10.4, tx: 0, ty: .62, sx: -.15, sy: -.01, my: .21, fov: 30, vis: 1 },
  engMid: { az: -22, el: 15, r: 12.6, tx: .1, ty: 1.02, sx: -.15, sy: 0, my: .22, fov: 30, vis: 1 },
  engOut: { az: 40, el: 17, r: 13.0, tx: .2, ty: 1.05, sx: -.15, sy: 0, my: .22, fov: 30, vis: 1 },
  configure: { az: -46, el: 8, r: 9.6, tx: 0, ty: .55, sx: -.13, sy: -.02, my: .16, fov: 30, vis: 1 },
  perfIn: { az: 0, el: 3.2, r: 9.6, tx: 0, ty: .60, sx: 0, sy: .075, my: .075, fov: 30, vis: 1 },
  perfOut: { az: 14, el: 2.4, r: 9.0, tx: 0, ty: .60, sx: 0, sy: .075, my: .075, fov: 34, vis: 1 },
  gone: { az: 70, el: 6, r: 13, tx: 0, ty: .6, sx: -.95, sy: 0, my: 0, fov: 30, vis: 0 },
  outro: { az: 138, el: 6, r: 9.2, tx: 0, ty: .55, sx: .17, sy: -.05, my: .12, fov: 30, vis: 1 },
} satisfies Record<string, Pose>;

export const stage = {
  pose: { ...POSES.hero } as Pose, explode: 0, time: 0, speed: 0, perf: 0,
  drag: false, yaw: 0, pitch: 0, vyaw: 0, vpitch: 0, zoom: 0, look: { yaw: 0, pitch: 0 },
  px: 0, py: 0, idle: 0, /** 1 while two cars trade places */ swap: 0, intro: 0,
  /** projected anchor of the highlighted component, css pixels */
  anchor: { x: 0, y: 0, on: false },
  shot: null as null | ((done: (c: HTMLCanvasElement) => void) => void),
};
if (import.meta.env.DEV || new URLSearchParams(location.search).has('debug')) (window as unknown as { __stage: typeof stage }).__stage = stage;

export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const smooth = (x: number) => { const t = clamp(x); return t * t * (3 - 2 * t); };
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const mixPose = (a: Pose, b: Pose, t: number): Pose => { const o = {} as Pose; for (const k of Object.keys(a) as (keyof Pose)[]) o[k] = lerp(a[k], b[k], t); return o; };

/** Acceleration model: monotone cubic through published 0–100 / 0–200 times and top speed. Approximate by design. */
export function accel(t100: number, t200: number, vmax: number) {
  const pts: [number, number][] = [[0, 0], [t100, 100], [t200, 200]];
  const tv = t200 * (1 + Math.max(.3, (vmax - 200) / 95) * 1.55); pts.push([tv, vmax]);
  const n = pts.length; const d = pts.slice(1).map((p, i) => (p[1] - pts[i][1]) / (p[0] - pts[i][0]));
  const m = pts.map((_, i) => (i === 0 ? d[0] * 1.45 : i === n - 1 ? 0 : (2 * d[i - 1] * d[i]) / (d[i - 1] + d[i])));
  return { total: tv, v: (t: number) => { const x = clamp(t, 0, tv); let i = 0; while (i < n - 2 && x > pts[i + 1][0]) i++; const h = pts[i + 1][0] - pts[i][0]; const s = (x - pts[i][0]) / h; const s2 = s * s, s3 = s2 * s;
    return (2 * s3 - 3 * s2 + 1) * pts[i][1] + (s3 - 2 * s2 + s) * h * m[i] + (-2 * s3 + 3 * s2) * pts[i + 1][1] + (s3 - s2) * h * m[i + 1]; } };
}
