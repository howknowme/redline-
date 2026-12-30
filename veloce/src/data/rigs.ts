import { MOVES, type Moves } from './engineering';

/** Per-model constants the scene needs; vectors use the GLB frame: x — к корме (0 = передняя ось), y — вверх, z — влево. */
export interface Rig { eye: [number, number, number]; tyre: number; wheels: [string, string][]; moves: Moves; /** fixed lower or rear colour of a two-tone body */ second?: string }

/** Front-engined cars: the engine rises out of the bay instead of leaving through the tail. */
const front = (gearbox: Moves[string]['t'], over: Moves = {}): Moves => ({ ...MOVES, Engine: { t: [-.16, .40, 0], a: .52, b: 1 }, Transmission: { t: gearbox, a: .52, b: 1 }, Exhaust: { t: [.50, -.06, 0], a: .46, b: .95 }, RearBumper: { t: [1.02, 0, 0], a: .14, b: .62 }, Taillights: { t: [1.0, .40, 0], a: .16, b: .60 }, Hood: { t: [-.55, .98, 0], r: [0, 0, .16], a: 0, b: .42 }, ...over });

const MID: Moves = { ...MOVES, Engine: { t: [.30, .46, 0], a: .52, b: 1 }, Transmission: { t: [.10, .06, 0], a: .52, b: 1 } };

/** Mid-engined cars on the licensed bodies: cabin and high-voltage parts leave separately. */
const HYBRID: Moves = { ...MID, RearBumper: { t: [1.15, 0, 0], a: .14, b: .62 }, Taillights: { t: [1.10, .40, 0], a: .16, b: .60 }, Exhaust: { t: [.72, -.02, 0], a: .46, b: .95 }, Cooling: { t: [-1.10, .16, 0], a: .30, b: .84 }, Ancillaries: { t: [-.20, .92, 0], a: .40, b: .92 }, Dashboard: { t: [-.34, .74, 0], a: .44, b: .96 }, Seats: { t: [.06, .86, 0], a: .42, b: .94 } };

const RIGS: Record<string, Rig> = {
  'porsche-911-gt3-rs': { eye: [1.40, 1.06, .365], tyre: .35, wheels: [['y5', 'Forged Y'], ['mesh', 'Magnesium'], ['blade10', 'Blade 10']], moves: { ...MOVES, Dashboard: { t: [-.30, .74, 0], a: .44, b: .96 }, Seats: { t: [.10, .80, 0], a: .42, b: .94 } } },
  'toyota-supra-mk4': { eye: [1.60, 1.045, -.365], tyre: .33, wheels: [['five', 'Factory 5'], ['mesh', 'Mesh'], ['blade10', 'Blade 10']], moves: front([.05, .12, 0], { Cooling: { t: [-1.55, .10, 0], a: .30, b: .84 }, Ancillaries: { t: [-.10, 1.02, 0], a: .40, b: .92 }, Dashboard: { t: [-.30, .74, 0], a: .44, b: .96 }, Seats: { t: [.10, .80, 0], a: .42, b: .94 } }) },
  'nissan-gt-r-r35': { eye: [1.72, 1.13, .365], tyre: .356, wheels: [['mesh', 'Nismo 6'], ['double5', 'Double 5'], ['blade10', 'Blade 10']], moves: front([.10, .10, 0], { Dashboard: { t: [-.30, .74, 0], a: .44, b: .96 }, Seats: { t: [.10, .80, 0], a: .42, b: .94 } }) },
  'mercedes-amg-gt': { eye: [1.92, 1.07, .40], tyre: .343, wheels: [['five', 'Factory 10'], ['mesh', 'Cross-spoke'], ['blade10', 'Blade 10']], moves: front([.10, .10, 0], { Dashboard: { t: [-.30, .74, 0], a: .44, b: .96 }, Seats: { t: [.10, .80, 0], a: .42, b: .94 } }) },
  'audi-r8-v10': { eye: [1.38, 1.02, .365], tyre: .328, wheels: [['five', 'Factory 5'], ['double5', 'Double 5'], ['blade10', 'Blade 10']], moves: HYBRID },
  'bmw-m4-competition': { eye: [1.78, 1.13, .39], tyre: .342, wheels: [['mesh', 'M 826'], ['double5', 'Double 5'], ['blade10', 'Blade 10']], moves: front([.05, .12, 0], { Dashboard: { t: [-.30, .74, 0], a: .44, b: .96 }, Seats: { t: [.10, .80, 0], a: .42, b: .94 } }) },
  'ferrari-sf90-stradale': { eye: [1.45, 1.0, .365], tyre: .35, wheels: [['five', 'Factory 5'], ['double5', 'Double 5'], ['mesh', 'Mesh']], moves: HYBRID },
  'lamborghini-revuelto': { eye: [1.40, .98, .42], tyre: .365, wheels: [['y5', 'Factory Y'], ['double5', 'Double 5'], ['mesh', 'Mesh']], moves: HYBRID },
  'mclaren-720s': { eye: [1.38, .96, .36], tyre: .34, wheels: [['double5', 'Double 5'], ['mesh', 'Mesh'], ['blade10', 'Blade 10']], moves: HYBRID },
  'bugatti-chiron': { eye: [1.24, 1.0, .39], tyre: .35, second: '#050c1d', wheels: [['multi7', 'Factory'], ['blade10', 'Blade 10'], ['mesh', 'Mesh']], moves: HYBRID },
};
export const rigFor = (id: string): Rig => RIGS[id] ?? RIGS['porsche-911-gt3-rs'];
export const SLOTS = ['y5', 'mesh', 'blade10'] as const;
