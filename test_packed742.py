from test_render742 import bind, P, F, I, Vec, c, math, sys
import hashlib
from zipfile import ZipFile

class Output(c.Structure):
    _fields_ = [("clip",F*4),("color",Vec),("eye",Vec)]

class Request(c.Structure):
    _fields_ = [("direction",Vec),("lod",F),("fog",F)]

U = c.c_ubyte
Row = F*4
octa = bind("oct",Vec,U,U)
vertex = bind("packed",I,P(U),P(Row),P(Row),c.c_uint,P(Output))
request = bind("request",Request,P(Row),Vec)
fragment = bind("fragment",Vec,P(Row),Vec,Vec,F)

def check(v,expected):
    assert math.dist((v.x,v.y,v.z),expected)<2e-6,(a,b,v.x,v.y,v.z,expected)

if len(sys.argv)>2:
    with ZipFile(sys.argv[2]) as z:
        for name,digest in [
            ("00032db8","dc6814fff5c1bb9d862b325c3ca055c60b14832b4a0f9f643879571ba98dea2c"),
            ("000338ab","a12a65404013fdb16b2e34cf2feb3888e255862bdce201b90453992bf76b1c5f")]:
            raw = z.read("shaders/shaders/shaders_glsl3.pack/"+name+".glsl")
            assert hashlib.sha256(raw).hexdigest()==digest

for a in range(256):
    for b in range(256):
        x,y = a/127-1,b/127-1
        z = 1-abs(x)-abs(y)
        t = min(1,max(-z,0))
        check(octa(a,b),(x-math.copysign(t,x),y-math.copysign(t,y),z))

cb,rows = (Row*61)(),(Row*384)()
cb[0],cb[1],cb[2],cb[3] = Row(1,2,0,1),Row(0,0,1,2),Row(0,1,0,0),Row(1,0,0,0)
cb[11],cb[15],cb[16] = Row(4,5,6),Row(1,1,1),Row(0,0,-1)
out = Output()
raw = (U*8)(0,255,0,127,127,255,128,0)
for i in range(128):
    rows[3*i:3*i+3] = Row(1,0,0,i),Row(0,1,0,1),Row(0,0,1,2)
    assert vertex(raw,cb,rows,i,out)
    assert math.dist(out.clip,[i+3.5,3.5,1.5,i-.5])<1e-5
    check(out.eye,(4.5-i,3.5,4.5))
    check(out.color,(1,(128/255)**2,0))
assert not vertex(raw,cb,rows,128,out)
cb[20][1]=2
for flag,w in [(2,1),(0,0),(0,1)]:
    cb[58],cb[59],cb[60]=Row(flag,1,0,w),Row(1,0,0),Row(0,0,1)
    for bias in [0,.25]:
        cb[18]=Row(0,.4,-.2,bias)
        r=request(cb,Vec(3,4,0))
        check(r.direction,(-4,-3,0) if flag!=2 and w else (-3,-4,0))
        assert abs(r.fog-(.5-bias))<1e-6 and abs(r.lod-max(.4,.5-bias)*5)<1e-6
        cb[19]=Row(.25,0,0)
        rgb=fragment(cb,Vec(0,1,-1),Vec(1,0,0),r.fog)
        check(rgb,(math.sqrt(.375),math.sqrt(.5),0) if bias else (1,1,0))
print("Packed normal domain, 128 instance slots and environment branches passed")

