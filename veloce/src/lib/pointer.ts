import { stage } from './stage';
import { useStore } from '../store';
import { onFrame } from './scroll';

/** Drag anywhere on the scene to rotate, pinch / ctrl+wheel to zoom in inspect mode, keyboard arrows for access. */
export function startPointer() {
  let id = -1, lx = 0, ly = 0, lt = 0, axis = 0, sx = 0, sy = 0; const touches = new Map<number, { x: number; y: number }>(); let pinch = 0;
  let tx = 0, ty = 0; const ease = onFrame(() => { stage.px += (tx - stage.px) * .12; stage.py += (ty - stage.py) * .12; if (Math.abs(tx - stage.px) + Math.abs(ty - stage.py) < .0008) { stage.px = tx; stage.py = ty; } });
  const free = (t: EventTarget | null) => !(t as HTMLElement)?.closest?.('[data-ui], button, a, input, select, dialog'); const ok = () => { const s = useStore.getState(); return s.section === 'hero' || s.section === 'engineering' || s.section === 'configure' || s.section === 'outro'; };
  const down = (e: PointerEvent) => { touches.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (e.button || !free(e.target) || !ok()) return; id = e.pointerId; lx = sx = e.clientX; ly = sy = e.clientY; lt = e.timeStamp; axis = e.pointerType === 'mouse' ? 1 : 0; stage.idle = 0; if (axis) { stage.drag = true; document.body.classList.add('dragging'); } };
  const move = (e: PointerEvent) => {
    if (touches.has(e.pointerId)) touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (e.pointerType === 'mouse') { tx = (e.clientX / innerWidth) * 2 - 1; ty = (e.clientY / innerHeight) * 2 - 1; }
    if (touches.size === 2) { const [a, b] = [...touches.values()]; const d = Math.hypot(a.x - b.x, a.y - b.y); if (pinch && (useStore.getState().inspect || useStore.getState().section === 'configure')) stage.zoom = Math.min(1, Math.max(0, stage.zoom + (d - pinch) / 260)); pinch = d; return; }
    if (e.pointerId !== id) return; if (!axis) { const dx = Math.abs(e.clientX - sx), dy = Math.abs(e.clientY - sy); if (dx + dy < 8) return; if (dy > dx) { id = -1; return; } axis = 1; stage.drag = true; }
    const dx = e.clientX - lx, dy = e.clientY - ly, dt = Math.max(1, e.timeStamp - lt) / 1000; lx = e.clientX; ly = e.clientY; lt = e.timeStamp; stage.idle = 0;
    if (useStore.getState().interior) { stage.look.yaw = Math.max(-150, Math.min(150, stage.look.yaw + dx * .16)); stage.look.pitch = Math.max(-38, Math.min(48, stage.look.pitch + dy * .13)); return; }
    const k = 300 / Math.min(innerWidth, 1400); stage.yaw += dx * k; stage.pitch += dy * .10; stage.vyaw = stage.vyaw * .6 + ((dx * k) / dt) * .4; stage.vpitch = stage.vpitch * .6 + ((dy * .1) / dt) * .4;
  };
  const up = (e: PointerEvent) => { touches.delete(e.pointerId); if (touches.size < 2) pinch = 0; if (e.pointerId !== id) return; id = -1; if (e.timeStamp - lt > 90) stage.vyaw = stage.vpitch = 0; stage.vyaw = Math.max(-420, Math.min(420, stage.vyaw)); stage.drag = false; document.body.classList.remove('dragging'); };
  const wheel = (e: WheelEvent) => { const s = useStore.getState(); if (!s.inspect) return; e.preventDefault(); e.stopPropagation(); stage.zoom = Math.min(1, Math.max(0, stage.zoom - e.deltaY * .0011)); stage.idle = 0; };
  const key = (e: KeyboardEvent) => { if (!ok() || (e.target as HTMLElement).closest('input, select, dialog')) return; const d = { ArrowLeft: -9, ArrowRight: 9 }[e.key]; if (d) { stage.vyaw = d * 9; stage.idle = 0; } if (e.key === 'Escape') useStore.getState().set({ inspect: false, interior: false, focus: null }); };
  addEventListener('pointerdown', down); addEventListener('pointermove', move, { passive: true }); addEventListener('pointerup', up); addEventListener('pointercancel', up); addEventListener('wheel', wheel, { passive: false, capture: true }); addEventListener('keydown', key);
  return () => { ease(); removeEventListener('pointerdown', down); removeEventListener('pointermove', move); removeEventListener('pointerup', up); removeEventListener('pointercancel', up); removeEventListener('wheel', wheel, { capture: true }); removeEventListener('keydown', key); };
}
