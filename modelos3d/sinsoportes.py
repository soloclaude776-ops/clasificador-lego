import sys, numpy as np, trimesh, manifold3d as mf
from scipy import ndimage
from skimage import measure
src, dst = sys.argv[1], sys.argv[2]
m = trimesh.load(src)
p = 0.25  # mm por voxel (capa = p, ángulo 45°)
lo = m.bounds[0] - 2*p
vg = m.voxelized(p).fill()
O = vg.matrix.copy()  # x,y,z
org = vg.translation  # center of voxel [0,0,0]
nz = O.shape[2]
S = O.copy()
st = ndimage.generate_binary_structure(2, 1)  # 1 vóxel en cruz ≈ 45°
for z in range(nz-1, 0, -1):
    need = ndimage.binary_erosion(S[:, :, z], st, border_value=0)
    S[:, :, z-1] |= need
add = S & ~O
print('vóxeles agregados', add.sum(), '≈ cm3', round(add.sum()*p**3/1000, 2))
# engordar el agregado medio vóxel dentro del original para que se fusione
add = ndimage.binary_dilation(add, iterations=1) & S
pad = np.pad(add, 1)
v, f, _, _ = measure.marching_cubes(pad.astype(np.float32), 0.5)
v = (v - 1) * p + org
fill = trimesh.Trimesh(v, f, process=True)
fill.fix_normals()
def to_mf(t):
    return mf.Manifold(mf.Mesh(t.vertices.astype(np.float32), t.faces.astype(np.uint32)))
res = to_mf(m) + to_mf(fill)
out = res.to_mesh()
r = trimesh.Trimesh(out.vert_properties[:, :3], out.tri_verts)
# nada por debajo de la cama
r.vertices[:, 2] = np.maximum(r.vertices[:, 2], 0)
print('watertight', r.is_watertight, 'ext', r.extents.round(1), 'vol cm3', round(r.volume/1000, 1))
n = r.face_normals; c = r.triangles_center
over = (n[:, 2] < -np.cos(np.radians(46))) & (c[:, 2] > 0.3)
print('voladizo restante mm2', r.area_faces[over].sum().round(1))
r.export(dst)
