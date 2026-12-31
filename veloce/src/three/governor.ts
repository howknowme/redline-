const MIN = .6;
/** Watches real frame times and trades resolution for smoothness. Steps down quickly, tries to climb back only once. */
export class Governor {
  scale = 1; private times: number[] = []; private skip = 0; private good = 0; private retried = false; private was = 0; private locked = false;
  reset() { this.scale = 1; this.retried = this.locked = false; this.was = 0; this.pause(); }
  /** Drawing stopped: the next frame gap says nothing about speed. */
  pause() { this.times.length = 0; this.skip = 2; this.good = 0; }
  /** Feed one drawn frame (ms). Returns 'drop' when a smaller picture is not enough. */
  tick(ms: number, busy: boolean): 'drop' | null {
    if (busy) { this.pause(); return null; } if (this.skip > 0) { this.skip--; return null; }
    this.times.push(ms); const n = this.times.length; if (n < (ms > 120 ? 8 : 40)) return null;
    const mid = [...this.times].sort((a, b) => a - b)[n >> 1]; this.times.length = 0; const was = this.was; this.was = 0;
    if (mid <= 21) { if (this.scale < 1 && !this.retried && ++this.good > 25) { this.good = 0; this.retried = true; this.scale = Math.min(1, this.scale / .85); } return null; }
    this.good = 0; if (this.locked) return null;
    // a smaller picture changed nothing: either the browser caps the frame rate (battery saver) or pixels are not the bottleneck
    if (was && mid > was * .94) { this.locked = true; if (mid < 36) { this.scale = 1; return null; } return 'drop'; }
    if (this.scale <= MIN) { this.locked = true; return mid > 28 ? 'drop' : null; }
    this.was = mid; this.scale = Math.max(MIN, this.scale * (mid > 34 ? .7 : .85)); this.skip = 2; return null;
  }
}
