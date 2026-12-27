"""npz_to_vdb.py <npz dir> <vdb dir>    needs pyopenvdb (Ubuntu: python3-openvdb)"""
import sys, glob, os
import numpy as np, pyopenvdb as vdb
src, dst = sys.argv[1:3]; os.makedirs(dst, exist_ok=True)
for p in sorted(glob.glob(src + '/e_*.npz')):
    o = os.path.join(dst, os.path.basename(p).replace('.npz', '.vdb'))
    if os.path.exists(o): continue
    z = np.load(p); dx = float(z['dx']); n = z['D'].shape; gs = []
    for k, name in (('D', 'density'), ('T', 'temperature'), ('G', 'dust')):
        g = vdb.FloatGrid(); g.copyFromArray(z[k].astype(np.float32), tolerance=.004); g.name = name; g.saveFloatAsHalf = True
        t = vdb.createLinearTransform(voxelSize=dx); t.translate((-n[0] * dx / 2 + dx / 2, -n[1] * dx / 2 + dx / 2, dx / 2)); g.transform = t; g.gridClass = vdb.GridClass.FOG_VOLUME; gs.append(g)
    vdb.write(o, grids=gs)
print(len(glob.glob(dst + '/*.vdb')), 'vdb files', sum(os.path.getsize(f) for f in glob.glob(dst + '/*.vdb')) // 1000000, 'MB')
