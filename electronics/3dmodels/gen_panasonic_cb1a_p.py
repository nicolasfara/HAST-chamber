# Panasonic CB1a-P / CB1aF-P (1 Form A, PC board type) simplified model.
# Source: Panasonic CB relays catalog, "DIMENSIONS 1. PC board type": body 26.0 x 22.0 x 25.0,
# terminals 0.8 thick, 2.15 wide (tip 1.0), 4.5 below board; pattern 30 -> coil 9.5, 30 -> 87 17.9, coil +-8.4.
# Coordinates follow footprint HAST:Relay_SPST_Panasonic_CB1aF-P (KiCad model frame: y up).
# Run: freecadcmd -c "exec(open('gen_panasonic_cb1a_p.py').read())"   (from this folder)
import FreeCAD as App, Part, Import, os
from FreeCAD import Vector as V
OUT=os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
BW,BD,BH=26.0,22.0,25.0
body=Part.makeBox(BW,BD,BH-0.6,V(-BW/2,-BD/2,0.6))
try: body=body.makeFillet(1.0,[e for e in body.Edges if abs(e.BoundBox.ZMin-e.BoundBox.ZMax)>1])
except Exception: pass
# 4 standoff bumps 0.6 high
for sx in (-1,1):
    for sy in (-1,1):
        body=body.fuse(Part.makeBox(2,2,0.6,V(sx*11.5-1,sy*9.5-1,0)))
def tab(x,y,along_x):
    w,t,L=2.15,0.8,4.5
    if along_x: return Part.makeBox(w,t,L+0.6,V(x-w/2,y-t/2,-L))
    return Part.makeBox(t,w,L+0.6,V(x-t/2,y-w/2,-L))
# footprint pads (KiCad y down) -> model y up: y_model = -y_pad
pins=[tab(7.5,0,True),     # 14 = 30 COM, slot along x
      tab(-10.4,0,False),  # 13 = 87 NO, slot along y
      tab(-2.0,8.4,True),  # A1 = 86 (pad y -8.4)
      tab(-2.0,-8.4,True)] # A2 = 85
metal=pins[0].fuse(pins[1:])
doc=App.newDocument("cb")
o1=doc.addObject("Part::Feature","Body"); o1.Shape=body
o2=doc.addObject("Part::Feature","Pins"); o2.Shape=metal
Import.export([o1,o2],os.path.join(OUT,"Panasonic_CB1a-P.step"))
def wrl(shape,c,sp):
    pts,tris=shape.tessellate(0.02); s=1/2.54
    return ("Shape { appearance Appearance { material Material { diffuseColor %.3f %.3f %.3f specularColor %.2f %.2f %.2f shininess %.2f } }\n geometry IndexedFaceSet { creaseAngle 0.5 coord Coordinate { point [ %s ] } coordIndex [ %s ] } }\n"
            %(c+(sp,sp,sp,sp,", ".join("%.4f %.4f %.4f"%(p.x*s,p.y*s,p.z*s) for p in pts),", ".join("%d,%d,%d,-1"%t for t in tris))))
with open(os.path.join(OUT,"Panasonic_CB1a-P.wrl"),"w") as f:
    f.write("#VRML V2.0 utf8\n# Panasonic CB1a-P simplified model (26x22x25)\n")
    f.write(wrl(body,(0.08,0.08,0.08),0.1)); f.write(wrl(metal,(0.80,0.80,0.83),0.6))
bb=body.fuse(metal).BoundBox
print("BBOX",bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax,body.isValid(),metal.isValid())
