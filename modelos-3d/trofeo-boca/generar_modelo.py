import numpy as np, manifold3d as mf, trimesh, sys, os
from manifold3d import Manifold as M, CrossSection as CS, FillRule, OpType
from scipy.interpolate import CubicSpline
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
OUT = sys.argv[1]
SEG = 40

def U(lst): 
    lst=[m for m in lst if not m.is_empty()]
    return M.batch_boolean(lst, OpType.Add) if lst else M()

def frame(c, T, P):
    Y = np.cross(T, P)
    return np.array([[P[0],Y[0],T[0],c[0]],[P[1],Y[1],T[1],c[1]],[P[2],Y[2],T[2],c[2]]])

def place(m, c, T, P): return m.transform(frame(c,T,P))

def ecyl(h, rx, ry, center=True):
    return M.cylinder(h, 1.0, 1.0, SEG, center).scale([rx, ry, 1])

def box_hull(p0, s0, p1, s1):
    """hull of two axis boxes (local coords), sizes (sx,sy,sz)"""
    pts=[]
    for p,s in ((p0,s0),(p1,s1)):
        for dx in (-1,1):
            for dy in (-1,1):
                for dz in (-1,1):
                    pts.append([p[0]+dx*s[0]/2,p[1]+dy*s[1]/2,p[2]+dz*s[2]/2])
    return M.hull_points(np.array(pts))

# ---------------- SPINE (image-derived centreline, mm; z up, x anterior(+)/posterior(-)) -------------
s = 250/1365.0
img = [(492,885),(530,840),(560,780),(588,700),(600,600),(590,500),(560,400),(520,300),(490,220),(470,140),(455,70),(445,35)]
pts = np.array([[(x-525)*s, (1390-y)*s] for x,y in img])
def build_spine():
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    cx = CubicSpline(d, pts[:,0]); cz = CubicSpline(d, pts[:,1]); L = d[-1]
    # 24 vertebrae from L5 (bottom) to C1 (top)
    names = ['L']*5 + ['T']*12 + ['C']*7
    r = np.r_[np.linspace(9.0,8.2,5), np.linspace(7.6,5.4,12), np.linspace(5.0,4.2,7)]
    h = np.r_[np.linspace(7.6,7.0,5), np.linspace(6.6,5.0,12), np.linspace(3.9,3.4,7)]
    dk= np.r_[np.linspace(2.6,2.2,5), np.linspace(1.8,1.4,12), np.linspace(1.4,1.2,7)]
    k = L/ (h.sum()+dk.sum()); h*=k; dk*=k
    blue, yellow = [], []
    yellow_band = set(range(8,13))   # mid-thoracic vertebrae in yellow like the photo
    pos = 0.0
    def at(t):
        c = np.array([cx(t),0,cz(t)]); T = np.array([cx(t,1),0,cz(t,1)]); T/=np.linalg.norm(T)
        P = np.array([-T[2],0,T[0]]) * -1  # posterior = -x side
        P = np.array([ T[2]*-1*-1,0,0])*0 + np.array([-T[2],0,T[0]])
        # make sure P points to -x
        if P[0] < 0: P = -P
        return c,T,P
    info=[]
    for i in range(24):
        # vertebra body centre
        tb = pos + h[i]/2
        c,T,P = at(tb)
        ri, hi = r[i], h[i]
        parts=[]
        body = ecyl(hi, ri*0.95, ri*1.15)
        parts.append(body)
        # neural arch ring behind body
        ro = ri*0.75; rin = ri*0.42; off = ri*0.95 + ro*0.55
        ring = ecyl(hi*0.75, ro*0.85, ro) - ecyl(hi*2, rin*0.8, rin)
        parts.append(ring.translate([-off,0,0]))
        # spinous process (posterior & caudal)
        kind = names[i]
        ang = {'L':12,'T':38,'C':18}[kind]; ln = {'L':1.25,'T':1.55,'C':1.1}[kind]*ri
        a = np.radians(ang)
        st = np.array([-off-ro*0.7,0,0]); tip = st + ln*np.array([-np.cos(a),0,-np.sin(a)])
        parts.append(box_hull(st,(ro*0.6,ri*0.35,hi*0.7), tip,(ri*0.3,ri*0.3,hi*0.55)))
        # transverse processes
        tl = {'L':1.25,'T':1.0,'C':0.75}[kind]*ri
        for sgn in (-1,1):
            st2 = np.array([-off*0.9, sgn*ro*0.7, 0]); tp2 = np.array([-off*1.15, sgn*(ro+tl), -hi*0.1])
            parts.append(box_hull(st2,(ri*0.45,ri*0.3,hi*0.55), tp2,(ri*0.35,ri*0.3,hi*0.45)))
        # small articular facets up/down
        for sgn in (-1,1):
            parts.append(ecyl(hi*1.25, ri*0.22, ri*0.22).translate([-off, sgn*ro*0.75, 0]))
        v = place(U(parts), c, T, P)
        if kind=='C': col = 'B' if i%2==0 else 'Y'
        else: col = 'Y' if i in yellow_band else 'B'
        (yellow if col=='Y' else blue).append(v)
        pos += h[i]
        # disc above (except after C1)
        if i < 23:
            c2,T2,P2 = at(pos + dk[i]/2)
            rd = (ri + r[i+1])/2*0.98
            disc = place(ecyl(dk[i]+0.6, rd*0.95, rd*1.15), c2, T2, P2)
            # disc colour contrasting with neighbours
            (blue if col=='Y' else yellow).append(disc)
            pos += dk[i]
    # ---- sacrum (yellow) ----
    c0,T0,P0 = at(0.0)
    r5 = r[0]
    loc = []
    top = [(0,0)]
    # profile points in local (x posterior-, y lateral, z along T downward negative)
    def L(x,y,z): return [x,y,z]
    pts3=[]
    for (x,z,wy) in [ (r5*0.9,0.5,r5*1.6),(-r5*0.9,0.5,r5*2.2),(-r5*2.2,-1,r5*2.4),
                      (r5*0.8,-6,r5*2.4),(-r5*2.6,-10,r5*2.6),(r5*0.2,-20,r5*1.8),
                      (-r5*2.2,-22,r5*1.6),(-r5*0.6,-34,r5*0.8),(-r5*1.2,-40,r5*0.35)]:
        for sy in (-1,1): pts3.append([x, sy*wy, z])
    sac = M.hull_points(np.array(pts3))
    # posterior ridge bumps
    for z in (-4,-11,-18,-25):
        sac = sac + M.sphere(r5*0.45, 24).scale([1.6,0.8,1]).translate([-r5*2.3+ (z/-40)*r5*1.0, 0, z])
    # sacral foramina (through holes along Y, visible from the front)
    for j,z in enumerate((-8,-15,-22,-29)):
        for sy in (-1,1):
            hole = M.cylinder(r5*3, r5*0.22,r5*0.22, 24, True).rotate([90,0,0])
            sac = sac - hole.translate([-r5*0.3 - j*r5*0.2, 0, z]).translate([0,0,0]) if False else sac
        hole = M.cylinder(r5*6, r5*0.24, r5*0.24, 24, True).rotate([90,0,0])
        sac = sac - hole.translate([-r5*0.5 - j*r5*0.15, 0, z])
    # tilt sacrum backwards a bit
    sac = sac.rotate([0,-18,0])
    sacp = place(sac, c0, T0, P0)
    yellow.append(sacp)
    me = sacp.to_mesh(); v = me.vert_properties[:,:3]
    low = v[np.argmin(v[:,2])]
    B = U(blue); Y = U(yellow) - B
    return B, Y, low

def star(cx,cy,R):
    p=[]
    for k in range(10):
        a = np.pi/2 + k*np.pi/5; rr = R if k%2==0 else R*0.42
        p.append([cx+rr*np.cos(a), cy+rr*np.sin(a)])
    return np.array(p)

def text_cs(t, size, family='DejaVu Serif', weight='bold'):
    tp = TextPath((0,0), t, size=size, prop=FontProperties(family=family, weight=weight))
    polys = [p for p in tp.to_polygons(closed_only=True) if len(p)>2]
    cs = CS([np.array(p) for p in polys], FillRule.EvenOdd)
    b = cs.bounds()
    return cs.translate([-(b[0]+b[2])/2, -(b[1]+b[3])/2])

def shield_outline(w=38, h=46):
    # Boca-style shield: flat top with notched corners, straight sides, pointed bottom
    t=[]; hw=w/2
    t += [(-hw,h*0.32),(-hw,h*0.5),(-hw*0.82,h*0.5),(-hw*0.70,h*0.44),(-hw*0.25,h*0.5),(0,h*0.47),
          (hw*0.25,h*0.5),(hw*0.70,h*0.44),(hw*0.82,h*0.5),(hw,h*0.5),(hw,h*0.32)]
    for u in np.linspace(0,1,18)[1:]:
        t.append((hw*(1-u**2.4)**0.75, h*0.32 - u*h*0.82))
    for x,y in reversed(t[11:-1]): t.append((-x,y))
    t = t[1:] if False else t
    return np.array(t)

def build_base_and_shield(low):
    brown, blue, yellow = [], [], []
    W,D,H = 118, 76, 28
    # HUECA: paredes 2.4 mm, techo 2.4 mm, abajo abierta, con nervios internos para que el techo no se caiga
    wt=1.6
    outer = M.cube([W,D,H]).translate([-W/2,-D/2,0]) + M.cube([86,44,12]).translate([-50,-8,H])
    inner = (M.cube([W-2*wt,D-2*wt,H-wt]).translate([-W/2+wt,-D/2+wt,-1]) +
             M.cube([86-2*wt,44-2*wt,12+1]).translate([-50+wt,-8+wt,H-wt-1]))
    shell = outer - inner
    ribs=[]
    for x in np.arange(-W/2+wt+24, W/2-wt-10, 24):
        ribs.append(M.cube([1.0,D,H+12]).translate([x-0.5,-D/2,0]))
    for y in np.arange(-D/2+wt+24, D/2-wt-10, 24):
        ribs.append(M.cube([W,1.0,H+12]).translate([-W/2,y-0.5,0]))
    shell = shell + (U(ribs) ^ inner.translate([0,0,0]))
    brown.append(shell)
    # wood-like chamfer: small top lip
    # rod supporting the sacrum
    rx, ry = low[0]+3.0, low[1]
    brown.append(M.cylinder(low[2]+7, 3.2,3.2, 32).translate([rx,ry,0]))
    brown.append(M.cylinder(H+12, 5,5, 32).translate([rx,ry,0]))
    print('rod at', rx, ry, 'top', low[2]+7)
    # plaque on front face
    pw,ph = 98,22
    pl = M.cube([pw,1.6,ph]).translate([-pw/2,-D/2-1.6, 3])
    yellow.append(pl)
    # plaque raised border
    ol = CS.square([pw-3,ph-3],True); il = CS.square([pw-5,ph-5],True)
    brd = (ol - il).extrude(0.6).rotate([90,0,0]).translate([0,-D/2-1.6,3+ph/2])
    # text (blue, raised 0.8mm)
    l1 = text_cs("Todo se puede ajustar,", 6.0); l2 = text_cs("menos la pasión por Boca", 6.0)
    def fit(cs, maxw):
        b=cs.bounds(); sc=min(1.0, maxw/(b[2]-b[0])); return cs.scale([sc,sc])
    l1 = fit(l1, pw-10); l2 = fit(l2, pw-10)
    for cs,zc in ((l1, 3+ph*0.70),(l2, 3+ph*0.30)):
        blue.append(cs.extrude(0.8).rotate([90,0,0]).translate([0,-D/2-1.6,zc]))
    blue.append(brd)
    # ---- shield: stands on base top in front of the step, facing -Y ----
    so = CS([shield_outline()], FillRule.EvenOdd)
    si = so.offset(-2.2, mf.JoinType.Round)
    sz = H + 1 + 23.5  # centre height
    sx, sy = 6, -10.4
    def onshield(cs, th, y0):
        return cs.extrude(th).rotate([90,0,0]).translate([sx, y0, sz])
    yellow.append(onshield(so, 5.0, sy+2.5))                 # back plate (gold rim)
    blue.append(onshield(si, 1.2, sy-2.5))                    # blue field
    front = sy-3.7
    feats = []
    for row,(yy,n) in enumerate([(17,6),(13,7),(9,7),(-10,6),(-14,5),(-18,3)]):
        span = {6:28,7:30,5:22,3:12}[n]
        for xx in np.linspace(-span/2, span/2, n):
            feats.append(CS([star(xx,yy,1.5)], FillRule.Positive))
    txt = text_cs("CABJ", 9.5, family='DejaVu Sans', weight='bold')
    feats.append(txt.translate([0,0]))
    # yellow horizontal stripe behind letters would be off-brand; keep letters only
    for f in feats: yellow.append(onshield(f, 0.8, front))
    # shield foot (brown) so it sits on the base
    brown.append(M.cube([16,8,3]).translate([sx-8, sy-3.5, H-0.5]))
    return U(brown), U(blue), U(yellow)

def save(m, path):
    me = m.to_mesh()
    t = trimesh.Trimesh(me.vert_properties[:,:3], me.tri_verts, process=True)
    t.export(path); return t

if __name__=='__main__':
    B, Y, low = build_spine()
    br, bl, ye = build_base_and_shield(low)
    # final colour sets (no overlaps between colours)
    BLUE = (B + bl) - br
    YEL  = (Y + ye) - BLUE - br
    BROWN = br
    whole = BLUE + YEL + BROWN
    bb = whole.bounding_box(); zmin=bb[2]; height=bb[5]-bb[2]
    print('trophy bbox', np.round(bb,1), 'height', round(height,1))
    sc = 250.0/height
    def fin(m): return m.translate([0,0,-zmin]).scale([sc,sc,sc])
    os.makedirs(OUT+'/trofeo', exist_ok=True); os.makedirs(OUT+'/solo-columna', exist_ok=True)
    for name,m in (('amarillo_PETG',YEL),('azul',BLUE),('base_marron',BROWN)):
        t=save(fin(m), f'{OUT}/trofeo/trofeo_{name}.stl'); print(name, round(t.volume/1000,2),'cm3', t.is_watertight)
    t=save(fin(whole), f'{OUT}/trofeo/trofeo_completo_1color.stl'); print('whole', round(t.volume/1000,2))
    # spine only, scaled to 250 mm tall
    sp = B + Y
    b2 = sp.bounding_box(); s2 = 250.0/(b2[5]-b2[2])
    print('spine native height', round(b2[5]-b2[2],1))
    def fin2(m): return m.translate([-(b2[0]+b2[3])/2, -(b2[1]+b2[4])/2, -b2[2]]).scale([s2]*3)
    for name,m in (('amarillo_PETG',Y),('azul',B),('completa_1color',sp)):
        t=save(fin2(m), f'{OUT}/solo-columna/columna_{name}.stl'); print('col',name, round(t.volume/1000,2), t.is_watertight, np.round(t.extents,1))
