import numpy as np, trimesh
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from shapely import affinity
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

OUT="/home/user/clasificador-lego/yin-yang/"
R=50.0; RIM=2.2; Ri=R-RIM; BASE=3.0; TOP=6.0
res=256
disc=Point(0,0).buffer(R,res); inner=Point(0,0).buffer(Ri,res)
yin = unary_union([inner.intersection(box(-R,-R,0,R)), Point(0,Ri/2).buffer(Ri/2,res)]).difference(Point(0,-Ri/2).buffer(Ri/2,res))
dr=Ri/8
yin = yin.difference(Point(0,Ri/2).buffer(dr,res)).union(Point(0,-Ri/2).buffer(dr,res))

fp=FontProperties(fname="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
lines=["QUE EL AIRE LLEVE MIS SUEÑOS","QUE EL AGUA LOS NUTRA","QUE EL FUEGO LOS IMPULSE","QUE LA TIERRA LOS SOSTENGA"]
def text_geom(s):
    tp=TextPath((0,0),s,size=10,prop=fp)
    g=Polygon()
    for p in tp.to_polygons():
        if len(p)>=3: g=g.symmetric_difference(Polygon(p).buffer(0))
    return g
geoms=[text_geom(s) for s in lines]
maxw=max(g.bounds[2]-g.bounds[0] for g in geoms)
lh=7.6  # line pitch (mm)
ys=[1.5*lh,0.5*lh,-0.5*lh,-1.5*lh]
# scale so widest line fits chord at outermost line
ymax=1.5*lh+2.5
chord=2*np.sqrt(Ri**2-ymax**2)*0.92
s=chord/maxw
txt=[]
for g,y in zip(geoms,ys):
    g=affinity.scale(g,s,s,origin=(0,0))
    b=g.bounds; cx=(b[0]+b[2])/2; cy=(b[1]+b[3])/2
    txt.append(affinity.translate(g,-cx,y-cy))
text=unary_union(txt)
print("cap height mm ~", 7.3*s, "scale",s)
raised = yin.symmetric_difference(text).intersection(inner).union(disc.difference(inner))
raised = raised.buffer(0)

def extrude(geom,h,z0):
    ms=[]
    polys = geom.geoms if hasattr(geom,'geoms') else [geom]
    for p in polys:
        p=p.simplify(0.01).buffer(0)
        if p.is_empty or p.geom_type!='Polygon' or p.area<1e-3: continue
        m=trimesh.creation.extrude_polygon(p,h); m.apply_translation([0,0,z0]); ms.append(m)
    return ms
parts=extrude(disc,BASE,0)+extrude(raised,TOP-BASE,BASE-0.01)
mesh=trimesh.boolean.union(parts,engine="manifold",check_volume=False)
print("watertight",mesh.is_watertight,"faces",len(mesh.faces),"bounds",mesh.bounds)
mesh.export(OUT+"yin_yang_10cm.stl")

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(8,8)); ax.set_aspect('equal'); ax.axis('off')
def fill(g,c):
    for p in (g.geoms if hasattr(g,'geoms') else [g]):
        ax.fill(*p.exterior.xy,color=c,lw=0)
        for i in p.interiors: ax.fill(*i.xy,color='white' if c!='white' else '#222',lw=0)
fill(disc,'white'); fill(raised,'#222')
plt.savefig(OUT+"vista_previa_10cm.png",dpi=150,bbox_inches='tight')
