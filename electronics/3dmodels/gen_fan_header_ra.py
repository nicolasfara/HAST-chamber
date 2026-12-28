import FreeCAD as App, Part, Import
from FreeCAD import Vector as V
# Right-angle 4-pin PWM fan header, 2.54 mm pitch, short friction lock over pins 1-3.
# Body, pins and lock depth: LCSC C722720 (2510-4AW). Lock width: Molex 47053-1000.
# Footprint origin = pin 1, pins at +x, mating side at -y in model coordinates (y up).
P=2.54; N=4; NAME="FanPinHeader_1x04_P2.54mm_Horizontal"
SQ=0.64; ZP=2.9          # pin section, pin axis height
box=lambda x0,x1,y0,y1,z0,z1: Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
body=[box(-1.27,P*3+1.27,-3.0,-0.6,0,5.8),          # base
      box(0.33,4.75,-11.5,-3.0,0,1.0),              # friction lock
      box(0.33,4.75,-6.0,-5.0,1.0,1.4)]             # latch
metal=[]
for i in range(N):
    x=P*i
    metal+=[box(x-SQ/2,x+SQ/2,-11.0,SQ/2,ZP-SQ/2,ZP+SQ/2),
            box(x-SQ/2,x+SQ/2,-SQ/2,SQ/2,-3.4,ZP)]
b=body[0].fuse(body[1:]).removeSplitter()
m=metal[0].fuse(metal[1:]).removeSplitter()
doc=App.newDocument("fan")
o1=doc.addObject("Part::Feature","Body"); o1.Shape=b
o2=doc.addObject("Part::Feature","Metal"); o2.Shape=m
for o,c in ((o1,(0.93,0.91,0.84)),(o2,(0.82,0.82,0.85))):
    try:
        mat=App.Material(); mat.DiffuseColor=c; o.ShapeAppearance=(mat,)
    except AttributeError:
        pass                # no colours without the FreeCAD GUI
doc.recompute()
Import.export([o1,o2],"./"+NAME+".step")
bb=b.fuse(m).BoundBox
print("BBOX",bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax,"valid",b.isValid(),m.isValid())

def wrl_shape(shape, color, spec=0.2, shin=0.3):
    pts,tris=shape.tessellate(0.02)
    s=1/2.54
    pl=", ".join("%.4f %.4f %.4f"%(p.x*s,p.y*s,p.z*s) for p in pts)
    il=", ".join("%d,%d,%d,-1"%t for t in tris)
    return ("Shape { appearance Appearance { material Material { diffuseColor %.3f %.3f %.3f specularColor %.2f %.2f %.2f shininess %.2f } }\n"
            " geometry IndexedFaceSet { creaseAngle 0.5 coord Coordinate { point [ %s ] } coordIndex [ %s ] } }\n")%(color+(spec,spec,spec,shin,pl,il))
with open("./"+NAME+".wrl","w") as f:
    f.write("#VRML V2.0 utf8\n# Right-angle 4-pin fan header, simplified model, see gen_fan_header_ra.py\n")
    f.write(wrl_shape(b,(0.93,0.91,0.84),0.1,0.1))
    f.write(wrl_shape(m,(0.80,0.80,0.83),0.6,0.6))
print("WRL done")
