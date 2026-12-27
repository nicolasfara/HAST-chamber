import FreeCAD as App, Part, Import
from FreeCAD import Vector as V
# Dinkle DT-55-B01W/X-02, pitch 10. Footprint origin = pin 1, pole 2 at +10 x. KiCad model coords: y up.
P=10.0; N=2
L=P*(N-1)+12.0          # 22
X0=-6.0                 # left end (fab)
D=15.5; H=18.0
body=[]; metal=[]
# barriers (full height); outer 1.6 thick, inner 1.2
bars=[(X0,X0+1.6)]+[(P*i+4.4,P*i+5.6) for i in range(N-1)]+[(X0+L-1.6,X0+L)]
for a,b in bars:
    body.append(Part.makeBox(b-a,D,H,V(a,-D/2,0)))
# floor plate between barriers
body.append(Part.makeBox(L,D,2.0,V(X0,-D/2,0)))
for i in range(N):
    cx=P*i
    # central screw pedestal (8.0 wide, 9.0 deep), top at 11
    body.append(Part.makeBox(8.0,9.0,11.0,V(cx-4.0,-4.5,0)))
    # clamp washer plate 8.0 x 8.0 x 0.8
    metal.append(Part.makeBox(7.6,7.6,0.8,V(cx-3.8,-3.8,11.0)))
    # M3.5 screw head D6.5 x 2.4 with cross recess
    head=Part.makeCylinder(3.25,2.4,V(cx,0,11.8))
    s1=Part.makeBox(4.0,0.8,1.0,V(cx-2.0,-0.4,13.2)); s2=Part.makeBox(0.8,4.0,1.0,V(cx-0.4,-2.0,13.2))
    metal.append(head.cut(s1).cut(s2))
    # PCB pin 1.6 (x) x 0.8 (y), 5.5 below board
    metal.append(Part.makeBox(1.6,0.8,5.5,V(cx-0.8,-0.4,-5.5)))
b=body[0].fuse(body[1:]).removeSplitter()
m=metal[0].fuse(metal[1:])
doc=App.newDocument("dt55")
o1=doc.addObject("Part::Feature","Body"); o1.Shape=b
o2=doc.addObject("Part::Feature","Metal"); o2.Shape=m
for o,c in ((o1,(0.15,0.15,0.15)),(o2,(0.82,0.82,0.85))):
    try:
        mat=App.Material(); mat.DiffuseColor=c; o.ShapeAppearance=(mat,)
    except Exception as e: print("appearance fail",e)
doc.recompute()
Import.export([o1,o2],"./DT-55-B01X-02.step")
bb=b.fuse(m).BoundBox
print("BBOX",bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax, "valid",b.isValid(),m.isValid())

def wrl_shape(shape, color, spec=0.2, shin=0.3):
    pts,tris=shape.tessellate(0.02)
    s=1/2.54
    pl=", ".join("%.4f %.4f %.4f"%(p.x*s,p.y*s,p.z*s) for p in pts)
    il=", ".join("%d,%d,%d,-1"%t for t in tris)
    return ("Shape { appearance Appearance { material Material { diffuseColor %.3f %.3f %.3f specularColor %.2f %.2f %.2f shininess %.2f } }\n"
            " geometry IndexedFaceSet { creaseAngle 0.5 coord Coordinate { point [ %s ] } coordIndex [ %s ] } }\n")%(color+(spec,spec,spec,shin,pl,il))
with open("./DT-55-B01X-02.wrl","w") as f:
    f.write("#VRML V2.0 utf8\n# Dinkle DT-55-B01X-02 simplified model, generated from Dinkle catalog drawing (L22 D15.5 H18, pin 1.6x0.8x5.5)\n")
    f.write(wrl_shape(b,(0.10,0.10,0.10),0.1,0.1))
    f.write(wrl_shape(m,(0.80,0.80,0.83),0.6,0.6))
print("WRL done")
