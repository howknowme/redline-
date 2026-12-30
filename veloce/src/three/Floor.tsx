import { useEffect, useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';
import { QUALITY, useStore } from '../store';
import { stage } from '../lib/stage';
import { loadShadow } from './assets';

/** Transparent studio floor: baked contact shadow, blurred planar reflection and motion streaks for the drive section. */
export function Floor() {
  const { carId, quality } = useStore(); const mirror = QUALITY[quality].mirror; const shadow = useRef<THREE.Mesh>(null); const mat = useRef<THREE.MeshBasicMaterial>(null);
  useEffect(() => { let live = true; loadShadow(carId).then((t) => { if (live && mat.current) { mat.current.map = t; mat.current.needsUpdate = true; } }, () => {}); return () => { live = false; }; }, [carId]);
  const refl = useMemo(() => {
    if (!mirror) return null;
    const r = new Reflector(new THREE.PlaneGeometry(9, 5.5), { textureWidth: mirror, textureHeight: Math.round(mirror * .625), multisample: mirror > 1024 ? 4 : 0, clipBias: .001,
      shader: { name: 'SoftReflection', uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null }, uK: { value: .34 } },
        vertexShader: 'uniform mat4 textureMatrix; varying vec4 vUv; varying vec2 q; void main(){ vUv = textureMatrix * vec4(position, 1.); q = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
        fragmentShader: `uniform sampler2D tDiffuse; uniform float uK; varying vec4 vUv; varying vec2 q;
          void main(){ vec2 p = vUv.xy / vUv.w; vec4 s = vec4(0.); float w = 0.; for (int i = -3; i <= 3; i++) for (int j = -3; j <= 3; j++) { float g = exp(-float(i * i + j * j) * .16); s += texture2D(tDiffuse, p + vec2(float(i) * .0016, float(j) * .0030)) * g; w += g; } s /= w;
            vec2 e = min(q, 1. - q); float f = smoothstep(0., .22, e.x) * smoothstep(0., .30, e.y); gl_FragColor = vec4(s.rgb, s.a * uK * f);
            #include <tonemapping_fragment>
            #include <colorspace_fragment>
          }` } });
    (r.material as THREE.ShaderMaterial).transparent = true; (r.material as THREE.ShaderMaterial).depthWrite = false; r.rotation.x = -Math.PI / 2; r.position.y = .002; r.renderOrder = -2; return r;
  }, [mirror]);
  useEffect(() => () => refl?.dispose(), [refl]);
  const streaks = useMemo(() => {
    const n = 90; const g = new THREE.PlaneGeometry(1, 1); const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { k: { value: 0 } },
      vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 u; uniform float k; void main(){ float a = smoothstep(0., .5, u.x) * smoothstep(1., .85, u.x) * smoothstep(0., .5, u.y) * smoothstep(1., .5, u.y); gl_FragColor = vec4(vec3(1.), a * k); }' });
    const o = new THREE.InstancedMesh(g, m, n); o.frustumCulled = false; o.renderOrder = -1;
    const seeds = Array.from({ length: n }, (_, i) => { const r = (k: number) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5; return x - Math.floor(x); }; const near = r(4) > .8; return { x: r(1) * 26, y: i % 3 ? .012 : .1 + r(2) * 2.6, z: near ? 2.2 + r(3) * 2 : -1.5 - r(3) * 6, l: .8 + r(5) * 2.6, h: .006 + r(6) * .016, v: .7 + r(7) * .6, flat: i % 3 !== 0 }; });
    return { o, m, seeds };
  }, []);
  const M = useMemo(() => new THREE.Matrix4(), []); const off = useRef(0);
  useFrame((_, dt) => {
    const sp = stage.speed; off.current += Math.min(dt, .05) * sp * .11; const k = THREE.MathUtils.clamp(sp / 220, 0, 1); streaks.m.uniforms.k.value = k * .5; streaks.o.visible = k > .01;
    if (streaks.o.visible) { streaks.seeds.forEach((s, i) => { const x = ((s.x + off.current * s.v) % 26) - 13; const l = s.l * (.3 + k * 2.2); M.makeScale(l, s.h * (s.flat ? 2 : 1), 1); if (s.flat) M.premultiply(new THREE.Matrix4().makeRotationX(-Math.PI / 2)); M.setPosition(x, s.y, s.z); streaks.o.setMatrixAt(i, M); }); streaks.o.instanceMatrix.needsUpdate = true; }
    const v = stage.pose.vis * (1 - stage.explode * .55) * (1 - Math.min(1, Math.abs(stage.swap) * 1.6)); if (mat.current) mat.current.opacity = .92 * v; if (shadow.current) shadow.current.visible = v > .01;
    if (refl) { (refl.material as THREE.ShaderMaterial).uniforms.uK.value = .36 * v * (1 - stage.explode); refl.visible = v > .02 && stage.explode < .6; }
  });
  return (
    <>
      {refl && <primitive object={refl} />}
      <mesh ref={shadow} rotation-x={-Math.PI / 2} position={[0, .004, 0]} renderOrder={-1}>
        <planeGeometry args={[7, 4]} /><meshBasicMaterial ref={mat} transparent depthWrite={false} color="#000" toneMapped={false} />
      </mesh>
      <primitive object={streaks.o} />
    </>
  );
}
