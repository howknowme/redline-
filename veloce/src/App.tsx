import { Suspense, lazy, useEffect } from 'react';
import { useStore } from './store';
import { goTo, lockScroll, startScroll } from './lib/scroll';
import { startPointer } from './lib/pointer';
import { Background, Cursor, Fallback, GiantType, Loader, Nav, SlowNotice } from './ui/Chrome';
import { Hero } from './sections/Hero';
import { Engineering } from './sections/Engineering';
import { Configure } from './sections/Configure';
import { Performance } from './sections/Performance';
import { MapSection } from './sections/MapSection';
import { Collection } from './sections/Collection';
import { Outro } from './sections/Outro';

const Stage = lazy(() => import('./three/Stage'));

export default function App() {
  const { webgl, ready, interior, inspect, section } = useStore();
  useEffect(() => { const a = startScroll(), b = startPointer(); return () => { a(); b(); }; }, []);
  useEffect(() => { lockScroll(!ready || interior || inspect); }, [ready, interior, inspect]);
  useEffect(() => { if (!ready) return; const h = location.hash.slice(1); if (h === 'configure' || h === 'engineering' || h === 'performance' || h === 'map' || h === 'collection') { const t = setTimeout(() => goTo(h, true), 60); return () => clearTimeout(t); } }, [ready]);
  return (
    <>
      <Background /><GiantType />
      {webgl ? <Suspense fallback={null}><Stage /></Suspense> : <Fallback />}
      <Nav />
      <main className={`main at-${section}`}><Hero /><Engineering /><Configure /><Performance /><MapSection /><Collection /><Outro /></main>
      <SlowNotice /><Loader /><Cursor />
    </>
  );
}
