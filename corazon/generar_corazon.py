import numpy as np, trimesh
from shapely.geometry import Point, Polygon, box, LineString
from shapely.ops import unary_union
from shapely import affinity
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

OUT="/home/user/clasificador-lego/corazon/"
RIM=3.0; BASE=3.0; TOP=6.0; res=256
t=np.linspace(0,2*np.pi,2000,endpoint=False)
x=16*np.sin(t)**3; y=13*np.cos(t)-5*np.cos(2*t)-2*np.cos(3*t)-np.cos(4*t)
heart=Polygon(np.c_[x,y]).buffer(0)
b=heart.bounds; s=160/(b[2]-b[0])
heart=affinity.scale(heart,s,s,origin=(0,0))
b=heart.bounds; heart=affinity.translate(heart,0,-(b[1]+b[3])/2).simplify(0.02)
inner=heart.buffer(-RIM,join_style=1)
# vertical axis of heart: from top dip to bottom tip
ys=[p[1] for p in LineString([(0,-200),(0,200)]).intersection(heart).coords]
ybot,ytop=min(ys),max(ys)
r=(ytop-ybot)/4; cu=ytop-r; cl=ybot+r
W=200
yin=inner.intersection(box(-W,-W,0,W)).union(Point(0,cu).buffer(r,res).intersection(inner)).difference(Point(0,cl).buffer(r,res))
dr=r/3.5
dr=8.5
yin=yin.difference(Point(-42,44).buffer(dr,res)).union(Point(42,44).buffer(dr,res))

fp=FontProperties(fname="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
lines=["MI HERIDA","YA NO ME DETIENE,","AHORA ME IMPULSA","A SER QUIEN SOY"]
def tg(s_):
    tp=TextPath((0,0),s_,size=10,prop=fp); g=Polygon()
    for p in tp.to_polygons():
        if len(p)>=3: g=g.symmetric_difference(Polygon(p).buffer(0))
    return g
geoms=[tg(l) for l in lines]
cap=7.3
lh=12.0
y0=float(__import__('sys').argv[1]) if len(__import__('sys').argv)>1 else 8
lys=[y0+1.5*lh-i*lh for i in range(4)]
def chord(yc,h):
    band=inner.intersection(box(-W,yc-h/2,W,yc+h/2))
    # narrowest width over band ~ intersect with top & bottom lines
    ws=[]
    for yy in (yc-h/2,yc+h/2):
        seg=LineString([(-W,yy),(W,yy)]).intersection(inner)
        ws.append(seg.length)
    return min(ws)
sc=min(0.88*chord(yc,cap*s0)/(g.bounds[2]-g.bounds[0]) for g,yc in zip(geoms,lys) for s0 in [0.8])
txt=[]
for g,yc in zip(geoms,lys):
    g=affinity.scale(g,sc,sc,origin=(0,0)); bb=g.bounds
    txt.append(affinity.translate(g,-(bb[0]+bb[2])/2,yc-(bb[1]+bb[3])/2))
text=unary_union(txt)
print("bounds heart",heart.bounds,"cap mm",cap*sc)
raised=yin.symmetric_difference(text).intersection(inner).union(heart.difference(inner)).buffer(0)
def ext(geom,h,z0):
    out=[]
    for p in (geom.geoms if hasattr(geom,'geoms') else [geom]):
        if p.area<1e-3: continue
        p=p.simplify(0.01).buffer(0)
        if p.is_empty or p.geom_type!="Polygon": continue
        m=trimesh.creation.extrude_polygon(p,h); m.apply_translation([0,0,z0]); out.append(m)
    return out
mesh=trimesh.boolean.union(ext(heart,BASE,0)+ext(raised,TOP-BASE,BASE-0.01),engine="manifold",check_volume=False)
print("watertight",mesh.is_watertight,mesh.bounds)
mesh.export(OUT+"corazon_mi_herida.stl")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(8,8)); ax.set_aspect('equal'); ax.axis('off')
def fill(g,c,h):
    for p in (g.geoms if hasattr(g,'geoms') else [g]):
        ax.fill(*p.exterior.xy,color=c,lw=0)
        for i in p.interiors: ax.fill(*i.xy,color=h,lw=0)
fill(heart,'white','white'); fill(raised,'#222','white')
plt.savefig(OUT+"vista_previa.png",dpi=150,bbox_inches='tight')
