# Corazón para colgar del espejo del auto + gancho impreso. Letras como pieza aparte (para pintarlas de negro).
import sys, numpy as np, trimesh
from shapely.geometry import Point, Polygon, box, LineString
from shapely.ops import unary_union
from shapely import affinity
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

OUT = "/home/user/clasificador-lego/corazon-auto/"
ANCHO = 100.0          # ancho del corazón (mm)
BASE, TOP = 3.0, 5.0   # base roja 3 mm, relieve (borde y letras) hasta 5 mm
RIM = 2.2
Y_TEXTO = float(sys.argv[1]) if len(sys.argv) > 1 else -2.0   # centro del bloque de texto (más negativo = más abajo)

t = np.linspace(0, 2*np.pi, 2000, endpoint=False)
x = 16*np.sin(t)**3; y = 13*np.cos(t)-5*np.cos(2*t)-2*np.cos(3*t)-np.cos(4*t)
heart = Polygon(np.c_[x, y]).buffer(0)
b = heart.bounds; s = ANCHO/(b[2]-b[0]); heart = affinity.scale(heart, s, s, origin=(0, 0))
b = heart.bounds; heart = affinity.translate(heart, 0, -(b[1]+b[3])/2).simplify(0.02)
inner = heart.buffer(-RIM, join_style=1)

# argolla arriba, en el centro
ydip = max(p[1] for p in LineString([(0, -200), (0, 200)]).intersection(heart).coords)
R_TAB, R_HOLE = 6.5, 3.2; tab_c = (0, ydip+R_HOLE+1.2)
tab = Point(tab_c).buffer(R_TAB, 128)
hole = Point(tab_c).buffer(R_HOLE, 128)
body2d = heart.union(tab).difference(hole)
rim2d = heart.difference(inner).union(tab.difference(heart)).difference(hole)

# texto
fp = FontProperties(fname="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
FRASE = "MI HERIDA YA NO ME DETIENE, AHORA ME IMPULSA A SER QUIEN SOY"
words = FRASE.split()
def tg(s_):
    tp = TextPath((0, 0), s_, size=10, prop=fp); g = Polygon()
    for p in tp.to_polygons():
        if len(p) >= 3: g = g.symmetric_difference(Polygon(p).buffer(0))
    return g
REF = tg("H").bounds; CAP10 = REF[3]-REF[1]          # alto de mayúscula a size=10
def width(s_, k): return TextPath((0, 0), s_, size=10*k, prop=fp).get_extents().width
def chord(yc, h):
    return min(LineString([(-200, yy), (200, yy)]).intersection(inner).length for yy in (yc-h/2, yc+h/2))
MARGEN = 0.80                                        # cuánto del ancho del corazón ocupa cada renglón
BAJAR = float(sys.argv[1]) if len(sys.argv) > 1 else 9.0
def layout(cap):
    k = cap/CAP10; pitch = cap*1.55
    y = ydip - BAJAR - cap/2                         # primer renglón (BAJAR = mm por debajo de la argolla)
    rest = list(words); out = []
    while rest:
        avail = MARGEN*chord(y, cap*1.2)
        line = []
        while rest and width(" ".join(line+[rest[0]]), k) <= avail: line.append(rest.pop(0))
        if not line: return None
        out.append((" ".join(line), y)); y -= pitch
    return out
cap = 9.0
while cap > 2 and layout(cap) is None: cap -= 0.1
L = layout(cap)
# centrar verticalmente el bloque en la zona útil (entre la argolla y donde se acaba el ancho)
print("renglones:", [l for l, _ in L])
k = cap/CAP10; txt = []
for l, yc in L:
    g = affinity.scale(tg(l), k, k, origin=(0, 0)); bb = g.bounds
    txt.append(affinity.translate(g, -(bb[0]+bb[2])/2, yc-cap/2-bb[1] if False else yc-(REF[1]*k)-cap/2))
print("altura de letra %.1f mm" % cap)
text = unary_union(txt).intersection(inner)

def ext(geom, h, z0):
    out = []
    for p in (geom.geoms if hasattr(geom, 'geoms') else [geom]):
        p = p.simplify(0.01).buffer(0)
        if p.is_empty or p.geom_type != "Polygon" or p.area < 1e-3: continue
        m = trimesh.creation.extrude_polygon(p, h); m.apply_translation([0, 0, z0]); out.append(m)
    return out
U = lambda ms: trimesh.boolean.union(ms, engine="manifold", check_volume=False)
cuerpo = U(ext(body2d, BASE, 0)+ext(rim2d, TOP-BASE, BASE-0.01))
letras = U(ext(text, TOP-BASE, BASE))
completo = U([cuerpo, letras])
for n, m in [("corazon_cuerpo_ROJO", cuerpo), ("corazon_letras_NEGRO", letras), ("corazon_completo_1color", completo)]:
    print(n, "watertight", m.is_watertight, np.round(m.bounds, 1).tolist()); m.export(OUT+n+".stl")
try:
    sc3 = trimesh.Scene()
    c2 = cuerpo.copy(); c2.visual.face_colors = [210, 30, 40, 255]
    l2 = letras.copy(); l2.visual.face_colors = [20, 20, 20, 255]
    sc3.add_geometry(c2, node_name="cuerpo_rojo"); sc3.add_geometry(l2, node_name="letras_negras")
    sc3.export(OUT+"corazon_rojo_letras_negras.3mf")
except Exception as e: print("3mf:", e)

# gancho para el espejo (se imprime acostado, aparte)
GW, GT = 3.4, 3.4   # ancho y espesor de la varilla
def arc(cx, cy, r, a0, a1, n=80):
    a = np.radians(np.linspace(a0, a1, n)); return list(zip(cx+r*np.cos(a), cy+r*np.sin(a)))
rb = 4.2+GW/2; rt = 13+GW/2; L = 85
pts = arc(rb, 0, rb, 60+360, 180, 120)[::-1][::-1]   # gancho chico (corazón)
pts = arc(rb, 0, rb, 420, 180, 120)                  # de la punta hacia el vástago
pts += [(0, L)]
pts += arc(-rt, L, rt, 0, 245, 160)[1:]              # gancho grande (espejo)
hook2d = LineString(pts).buffer(GW/2, 32)
gancho = U(ext(hook2d, GT, 0))
print("gancho watertight", gancho.is_watertight, np.round(gancho.bounds, 1).tolist())
gancho.export(OUT+"gancho_espejo.stl")

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(9, 8)); ax.set_aspect('equal'); ax.axis('off')
def fill(g, c, h, dx=0):
    for p in (g.geoms if hasattr(g, 'geoms') else [g]):
        p = affinity.translate(p, dx, 0)
        ax.fill(*p.exterior.xy, color=c, lw=0)
        for i in p.interiors: ax.fill(*i.xy, color=h, lw=0)
fill(body2d, '#D61E28', 'white'); fill(rim2d, '#A3141C', '#D61E28'); fill(hole, 'white', 'white'); fill(text, '#151515', '#D61E28')
fill(affinity.translate(hook2d, 0, 0), '#555', 'white', dx=80)
ax.text(80, -12, "gancho", ha='center', fontsize=9, color='#555')
plt.savefig(OUT+"vista_previa.png", dpi=150, bbox_inches='tight')
