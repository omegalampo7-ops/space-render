import bpy, sys, math, random
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SHOT=argv[0] if argv else 'Q1'; FRAME=int(argv[1]) if len(argv)>1 else 40
PREFIX=argv[2] if len(argv)>2 else '/tmp/s2'
W=int(argv[3]) if len(argv)>3 else 540; H=int(argv[4]) if len(argv)>4 else 960
SAMPLES=int(argv[5]) if len(argv)>5 else 16
PHASE=float(argv[6]) if len(argv)>6 else 0.0
random.seed(9)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)

def mat(n,c,r=0.6,emit=None,es=0.0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r
    if emit is not None:
        b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=es
    return m
def water(d=0.012):
    bpy.ops.mesh.primitive_cube_add(size=40); b=bpy.context.object
    m=bpy.data.materials.new('w'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new('ShaderNodeOutputMaterial'); pv=nt.nodes.new('ShaderNodeVolumePrincipled')
    pv.inputs['Density'].default_value=d; pv.inputs['Color'].default_value=(0.008,0.03,0.055,1)
    pv.inputs['Anisotropy'].default_value=0.6; pv.inputs['Absorption Color'].default_value=(0.02,0.08,0.15,1)
    nt.links.new(pv.outputs['Volume'],o.inputs['Volume']); b.data.materials.append(m)
def snow(n=400,center=(0,0,0),spread=(2,2,2)):
    v=[];f=[]
    for _ in range(n):
        c=Vector((center[0]+random.uniform(-spread[0],spread[0]),center[1]+random.uniform(-spread[1],spread[1]),center[2]+random.uniform(-spread[2],spread[2])))
        r=random.uniform(0.003,0.010); i0=len(v)
        for d in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]: v.append((c.x+d[0]*r,c.y+d[1]*r,c.z+d[2]*r))
        for q in [(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]: f.append(tuple(i0+k for k in q))
    me=bpy.data.meshes.new('s'); me.from_pydata(v,[],f); me.update()
    ob=bpy.data.objects.new('snow',me); bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat('sm',(0.8,0.9,0.95),0.9,emit=(0.7,0.85,0.95),es=0.7)); return ob
def poly(v,f,m,n='p'):
    me=bpy.data.meshes.new(n); me.from_pydata(v,[],f); me.update()
    ob=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(ob); ob.data.materials.append(m)
    for p in ob.data.polygons: p.use_smooth=False
    return ob
def hull(secs,m,n=8,name='h',roll=0.0):
    v=[];f=[]
    for (x,cz,ry,rz) in secs:
        for i in range(n):
            a=2*math.pi*i/n+roll; v.append((x,math.cos(a)*ry,cz+math.sin(a)*rz))
    for s in range(len(secs)-1):
        for i in range(n):
            f.append((s*n+i,s*n+(i+1)%n,(s+1)*n+(i+1)%n,(s+1)*n+i))
    f.append(tuple(range(n-1,-1,-1))); b=(len(secs)-1)*n; f.append(tuple(range(b,b+n)))
    return poly(v,f,m,name)
def ico(loc,scale,m,sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1.0,location=loc)
    o=bpy.context.object; o.scale=scale; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth=False
    return o
def camera(loc,target,lens=50,fstop=None):
    cd=bpy.data.cameras.new('C'); C=bpy.data.objects.new('C',cd)
    bpy.context.scene.collection.objects.link(C); bpy.context.scene.camera=C
    C.location=loc; C.data.lens=lens; C.data.clip_start=0.005; C.data.clip_end=200
    if fstop:
        C.data.dof.use_dof=True; C.data.dof.aperture_fstop=fstop
        C.data.dof.focus_distance=(Vector(target)-Vector(loc)).length
    tg=bpy.data.objects.new('T',None); bpy.context.scene.collection.objects.link(tg); tg.location=target
    c=C.constraints.new('TRACK_TO'); c.target=tg; c.track_axis='TRACK_NEGATIVE_Z'; c.up_axis='UP_Y'
    return C
def area(loc,energy,size,color,target=(0,0,0)):
    bpy.ops.object.light_add(type='AREA',location=loc); L=bpy.context.object
    L.data.energy=energy; L.data.size=size; L.data.color=color
    L.rotation_euler=(Vector(target)-L.location).to_track_quat('-Z','Y').to_euler(); return L

# ---------- Q1: the eye, macro, ruler sliding across ----------
def q1(k):
    water(0.010); snow(300,center=(0,-0.6,0),spread=(1.6,1.2,1.6))
    sclera=mat('scl',(0.06,0.07,0.09),0.25)
    iris=mat('iris',(0.02,0.03,0.05),0.12)
    pupil=mat('pup',(0.004,0.004,0.006),0.08)
    glint=mat('glint',(0.9,0.97,1.0),0.3,emit=(0.85,0.95,1.0),es=6.0)
    tick=mat('tick',(0.75,0.80,0.85),0.7,emit=(0.7,0.8,0.9),es=0.5)
    eb=ico((0,0,0),(1.0,0.92,0.92),sclera,sub=3); eb.rotation_euler=(0,math.radians(-18),0)          # eyeball
    ir=ico((0,-0.98,0),(0.64,0.16,0.64),iris,sub=2)     # domed iris, not a flat disc
    pu=ico((0,-1.05,0),(0.32,0.12,0.32),pupil,sub=2)
    # thin iris ring (annulus) and one specular quad: cheap, no new modelling
    ri,ro=0.445,0.495; N=28; rv=[]; rf=[]
    for i in range(N):
        a=2*math.pi*i/N
        rv.append((math.cos(a)*ri,-1.14,math.sin(a)*ri)); rv.append((math.cos(a)*ro,-1.14,math.sin(a)*ro))
    for i in range(N):
        j=(i+1)%N; rf.append((2*i,2*i+1,2*j+1,2*j))
    ring=poly(rv,rf,glint,'ring')
    quad=poly([(-0.26,-1.17,0.30),(-0.14,-1.17,0.27),(-0.13,-1.17,0.21),(-0.25,-1.17,0.24)],[(0,1,2,3)],glint,'spec')
    # ruler: ticks sweeping across the lower third
    # ruler bar in front of the lens, ticks sweeping with the shot
    bar=poly([(-1.1,-1.03,-0.52),(1.1,-1.03,-0.52),(1.1,-1.03,-0.505),(-1.1,-1.03,-0.505)],[(0,1,2,3)],tick,'bar')
    for i in range(13):
        x=-1.02+i*0.17+0.34*k
        h=0.16 if i%5==0 else (0.09 if i%2==0 else 0.05)
        poly([(x,-1.18,-0.47),(x+0.013,-1.18,-0.47),(x+0.013,-1.18,-0.47+h),(x,-1.18,-0.47+h)],[(0,1,2,3)],tick,'tick')
    area((-1.6,-1.4,1.4),120,1.2,(0.45,0.7,1.0),(0,0,0))
    area((1.8,-0.6,0.4),40,2.0,(0.3,0.5,0.9),(0,0,0))
    camera((1.40-0.06*k,-4.55+0.30*k,0.62+0.03*k),(0.0,-0.60,-0.05),lens=45,fstop=2.8)

def tube(pts,rad,m,n=7,name='t'):
    v=[];f=[]
    for i,pp in enumerate(pts):
        p0=Vector(pp)
        if i==0: d=Vector(pts[1])-p0
        elif i==len(pts)-1: d=p0-Vector(pts[-2])
        else: d=Vector(pts[i+1])-Vector(pts[i-1])
        d.normalize(); up=Vector((0,0,1))
        if abs(d.dot(up))>0.95: up=Vector((1,0,0))
        a=d.cross(up).normalized(); b=d.cross(a).normalized()
        r=rad[i] if isinstance(rad,(list,tuple)) else rad
        for k in range(n):
            th=2*math.pi*k/n
            q=p0+a*(math.cos(th)*r)+b*(math.sin(th)*r); v.append((q.x,q.y,q.z))
    for s0 in range(len(pts)-1):
        for k in range(n):
            f.append((s0*n+k,s0*n+(k+1)%n,(s0+1)*n+(k+1)%n,(s0+1)*n+k))
    f.append(tuple(range(n-1,-1,-1))); base=(len(pts)-1)*n; f.append(tuple(range(base,base+n)))
    return poly(v,f,m,name)

def diver(loc,rz=0.0):
    skin=mat('div',(0.02,0.03,0.04),0.6); gear=mat('gear',(0.05,0.06,0.08),0.5)
    objs=[]
    objs.append(tube([(0,0,0.55),(0,0,0.05)],[0.16,0.19],skin,7,'d_torso'))
    objs.append(ico((0,0,0.78),(0.15,0.15,0.17),skin,sub=1))
    objs.append(tube([(0,0.10,0.62),(0,0.12,0.30)],[0.09,0.09],gear,6,'d_tank'))
    for sx in (-1,1):
        objs.append(tube([(sx*0.11,0,0.05),(sx*0.16,0.05,-0.45),(sx*0.14,0.10,-0.95)],[0.09,0.07,0.05],skin,6,'d_leg'))
        objs.append(tube([(sx*0.20,0,0.50),(sx*0.42,-0.05,0.30),(sx*0.52,-0.10,0.02)],[0.07,0.05,0.04],skin,6,'d_arm'))
    for o in objs:
        o.location=loc; o.rotation_euler=(0,0,rz)
    return objs

def smooth(ctrl,n=12):
    P=[Vector(c) for c in ctrl]
    P=[P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]
    out=[]
    for i in range(len(P)-3):
        p0,p1,p2,p3=P[i],P[i+1],P[i+2],P[i+3]
        for j in range(n):
            t=j/float(n); t2=t*t; t3=t2*t
            q=0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3)
            out.append((q.x,q.y,q.z))
    out.append((P[-2].x,P[-2].y,P[-2].z))
    return out

def organ(ctrl,rctrl,m,n=9,name='o'):
    pts=smooth(ctrl,14)
    rads=[]
    for i in range(len(pts)):
        t=i/float(len(pts)-1)*(len(rctrl)-1)
        a=min(int(t),len(rctrl)-2); f=t-a
        rads.append(rctrl[a]*(1-f)+rctrl[a+1]*f)
    return tube(pts,rads,m,n,name)

def diver(loc,rz=0.0):
    skin=mat('div',(0.03,0.045,0.06),0.6); gear=mat('gear',(0.06,0.075,0.09),0.5)
    objs=[]
    objs.append(tube([(0,0,0.55),(0,0,0.05)],[0.16,0.19],skin,7,'d_torso'))
    objs.append(ico((0,0,0.80),(0.15,0.15,0.17),skin,sub=1))
    objs.append(tube([(0,0.10,0.62),(0,0.12,0.30)],[0.09,0.09],gear,6,'d_tank'))
    for sx in (-1,1):
        objs.append(tube([(sx*0.11,0,0.05),(sx*0.16,0.05,-0.45),(sx*0.14,0.10,-0.95)],[0.09,0.07,0.05],skin,6,'d_leg'))
        objs.append(tube([(sx*0.20,0,0.50),(sx*0.42,-0.05,0.30),(sx*0.52,-0.10,0.02)],[0.07,0.05,0.04],skin,6,'d_arm'))
    for o in objs:
        o.location=loc; o.rotation_euler=(0,0,rz)
    return objs

def suckrow(ctrl,count,rad,m,dirv=(0,-1,0),start=0.15,end=0.92,spread=1.0,cam=None,size=1.0,inner=None):
    pts=smooth(ctrl,18); n=len(pts); dv=Vector(dirv).normalized()
    ref=None
    if cam is not None:
        cams=[Vector(cam)-Vector(pts[0]),Vector(cam)-Vector(pts[-1])]
        ref=sum(c.length for c in cams)/2.0
    for i in range(count):
        t=start+(end-start)*i/max(count-1,1)
        idx=min(int(t*(n-1)),n-1)
        q=Vector(pts[idx]); d=(Vector(pts[min(idx+1,n-1)])-Vector(pts[max(idx-1,0)])).normalized()
        side=d.cross(dv).normalized()
        for sgn in (-1,1):
            off=dv*rad*0.88+side*rad*0.55*sgn*spread
            p=q+off
            nrm=off.normalized()
            k=1.0
            if cam is not None and ref:
                dist=(Vector(cam)-p).length
                k=max(0.45,min(1.9,ref/dist))
            r=rad*0.30*k*size
            if inner is not None:
                bpy.ops.mesh.primitive_torus_add(major_radius=r*0.74,minor_radius=r*0.26,major_segments=12,minor_segments=6,location=(p.x,p.y,p.z))
                o=bpy.context.object; o.rotation_euler=nrm.to_track_quat('Z','Y').to_euler()
                o.data.materials.append(m)
                for f0 in o.data.polygons: f0.use_smooth=False
                pc=p-nrm*(r*0.16)
                bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r*0.60,depth=r*0.12,location=(pc.x,pc.y,pc.z))
                o2=bpy.context.object; o2.rotation_euler=nrm.to_track_quat('Z','Y').to_euler()
                o2.data.materials.append(inner)
                for f0 in o2.data.polygons: f0.use_smooth=False
            else:
                bpy.ops.mesh.primitive_cylinder_add(vertices=9,radius=r,depth=r*0.85,location=(p.x,p.y,p.z))
                o=bpy.context.object; o.rotation_euler=nrm.to_track_quat('Z','Y').to_euler()
                o.data.materials.append(m)
                for f0 in o.data.polygons: f0.use_smooth=False


def frame_all(lens=40,margin=1.02,dirv=(0,-1,0.08),shift=(0,0,0),target_shift=(0,0,0)):
    objs=[o for o in bpy.data.objects if o.type=='MESH' and o.name not in ('snow','water','Cube','Plane') and not o.name.startswith('Plane')]
    xs=[];ys=[];zs=[]
    for o in objs:
        for c in o.bound_box:
            p=o.matrix_world @ Vector(c); xs.append(p.x); ys.append(p.y); zs.append(p.z)
    ctr=Vector(((min(xs)+max(xs))/2,(min(ys)+max(ys))/2,(min(zs)+max(zs))/2))+Vector(target_shift)
    ext=Vector((max(xs)-min(xs),max(ys)-min(ys),max(zs)-min(zs)))
    sensor=36.0
    hfov=2*math.atan((sensor*(W/H)/2)/lens) if W<H else 2*math.atan((sensor/2)/lens)
    dist=(ext.x/2*margin)/math.tan(hfov/2)
    loc=ctr-Vector(dirv).normalized()*dist+Vector(shift)
    C=camera(loc,ctr,lens=lens)
    return C

# ---------- Q2: length, the animal running past the frame edge ----------
def q2(k):
    water(0.005); snow(280,center=(0,-1.6,0),spread=(5.0,1.8,4.5))
    body=mat('body',(0.020,0.023,0.032),0.38)
    fin=mat('fin',(0.028,0.032,0.042),0.45); suck=mat('suck',(0.10,0.09,0.09),0.35)
    parts=[]
    parts.append(organ([(-4.6,0,0.0),(-3.6,0,0.05),(-2.4,0,0.10),(-1.2,0,0.12),(-0.2,0,0.08),(0.35,0,0.0)],
                       [0.05,0.34,0.62,0.80,0.66,0.48],body,11,'mantle'))
    parts.append(poly([(-3.9,0,0.0),(-4.8,0,1.10),(-5.6,0,0.0),(-4.8,0,-1.10)],[(0,1,2,3)],fin,'fin'))
    parts.append(ico((0.40,0,0.02),(0.46,0.42,0.46),body,sub=2))
    eye=mat('eye',(0.004,0.004,0.006),0.10); gl=mat('gl',(0.9,0.95,1.0),0.2,emit=(0.85,0.95,1.0),es=5.0)
    parts.append(ico((0.66,-0.34,0.14),(0.15,0.15,0.15),eye,sub=2))
    parts.append(ico((0.74,-0.42,0.20),(0.035,0.035,0.035),gl,sub=1))
    for a in range(8):
        ang=2*math.pi*a/8.0; side=1 if a%2==0 else -1
        c=[]; r=[]
        for i in range(5):
            t=i/4.0
            c.append((0.45+2.6*t, math.cos(ang)*(0.22+0.60*t)+0.26*math.sin(2.4*t)*side,
                      math.sin(ang)*(0.22+0.60*t)-0.50*t*t+0.20*math.sin(2.8*t)))
            r.append(0.165*(1-0.62*t))
        parts.append(organ(c,r,body,9,'arm'))
        if a<4: suckrow(c,7,0.10,suck,dirv=(0,-0.9,0.3),start=0.2,end=0.85,spread=0.9)
    for a in range(2):
        ang=math.pi*0.5+a*math.pi; side=1 if a==0 else -1
        c=[]; r=[]
        for i in range(6):
            t=i/5.0
            c.append((0.45+3.9*t, math.cos(ang)*(0.18+0.36*t)+0.28*math.sin(2.0*t)*side,
                      math.sin(ang)*(0.18+0.36*t)-1.45*t*t))
            r.append(0.11*(1-0.72*t))
        parts.append(organ(c,r,body,9,'tent'))
    for o in parts:
        o.rotation_euler=(0,math.radians(-18),0); o.location=(-0.40+2.0*k,0,0.10+0.06*math.sin(2*math.pi*k))
    D=diver((2.70,-2.30,-1.30),rz=math.radians(-8))
    torch=mat('torch',(0.9,0.95,1.0),0.2,emit=(0.85,0.95,1.0),es=10.0)
    ico((2.70,-2.44,-1.78),(0.02,0.02,0.02),torch,sub=1)
    area((-3.4,-2.4,3.0),240,3.0,(0.40,0.65,1.0),(0,0,0))
    area((2.6,-1.4,-1.2),55,4.0,(0.20,0.32,0.55),(0,0,0))
    area((1.8,-4.2,-2.2),45,0.9,(0.55,0.75,1.0),(2.70,-2.30,-1.30))
    area((0.4,2.9,1.9),260,2.6,(0.40,0.62,1.0),(0.2,0,0.2))
    frame_all(lens=38,margin=0.62,dirv=(0,-1,0.08),shift=(0.45*k,0,0),target_shift=(0.55,0,0.35))

# ---------- Q3: the first photographs, strobe in the dark ----------
def q3(k):
    water(0.012); snow(320,center=(0,-0.9,0),spread=(2.0,1.2,2.4))
    arm=mat('arm',(0.034,0.029,0.036),0.40); suck=mat('suck',(0.10,0.095,0.095),0.35)
    rope=mat('rope',(0.26,0.24,0.19),0.65); bait=mat('bait',(0.9,0.85,0.5),0.3,emit=(1.0,0.78,0.28),es=26.0)
    tube([(0.02,0.55,-2.8),(0.03,0.55,0.2),(0.01,0.55,2.8)],[0.011,0.013,0.011],rope,5,'rope')
    ico((0.10,0.16,0.42),(0.055,0.055,0.070),bait,sub=1)
    hero=[(-0.30,0.05,-1.65),(0.05,-0.02,-0.75),(0.30,-0.05,0.05),(0.18,0.06,0.72),(-0.15,0.16,1.05)]
    organ(hero,[0.115,0.105,0.095,0.080,0.055],arm,10,'hero')
    suckrow(hero,9,0.10,suck,dirv=(0,-1,0.15),start=0.15,end=0.9,spread=1.0,cam=(0.12,-2.75,0.55),size=1.15)
    for c,r in [([(1.15,0.70,1.10),(0.70,0.45,0.55),(0.30,0.28,0.10),(-0.05,0.22,-0.20)],[0.085,0.075,0.062,0.040]),
                ([(1.20,0.30,-0.90),(0.72,0.10,-0.30),(0.25,0.05,0.20),(-0.10,0.12,0.55)],[0.080,0.070,0.058,0.038]),
                ([(1.05,0.95,-0.10),(0.62,0.75,0.15),(0.18,0.60,0.30),(-0.20,0.50,0.22)],[0.070,0.060,0.048,0.030])]:
        organ(c,r,arm,9,'arm')
    organ([(1.05,0.55,0.35),(1.9,0.62,0.62),(2.9,0.70,0.52)],[0.52,0.72,0.46],mat('m',(0.012,0.013,0.019),0.42),11,'mantle')
    bpy.ops.object.light_add(type='POINT',location=(0.10,0.05,0.42))
    L=bpy.context.object; L.data.energy=40*(0.75+0.35*math.sin(2*math.pi*k)); L.data.color=(1.0,0.86,0.55); L.data.shadow_soft_size=0.05
    bpy.ops.object.light_add(type='POINT',location=(0.12,-1.35,0.60))
    L2=bpy.context.object; L2.data.energy=90*(0.18+0.82*max(0.0,math.sin(2*math.pi*2.2*k))**6); L2.data.color=(0.85,0.92,1.0); L2.data.shadow_soft_size=0.01
    area((-1.3,-0.9,0.9),2.0,0.8,(0.22,0.36,0.62),(0,0,0))
    camera((0.12+0.07*k,-2.75+0.22*k,0.55+0.03*k),(0.05,0.20,0.15),lens=46,fstop=5.6)

# ---------- Q4: the close, suckers filling the frame ----------
def q4(k):
    water(0.012); snow(200,center=(0,-0.6,0),spread=(1.4,0.8,1.6))
    arm=mat('arm',(0.050,0.043,0.050),0.40); suck=mat('suck',(0.42,0.36,0.31),0.28); suckin=mat('suckin',(0.010,0.010,0.012),0.55)
    c=[(-1.3,-0.30,-1.25),(-0.5,-0.46,-0.35),(0.45,-0.52,0.45),(1.25,-0.42,0.92),(1.9,-0.34,0.80)]
    a4=organ(c,[0.30,0.27,0.23,0.17,0.11],arm,11,'arm')
    suckrow(c,9,0.215,suck,dirv=(0.05,-0.88,-0.46),start=0.08,end=0.94,spread=1.05,cam=(0.85,-1.95,-1.55),size=1.25,inner=suckin)
    area((-1.6,-1.5,1.9),70,1.0,(0.45,0.70,1.0),(0,0,0))
    area((1.6,0.4,-1.0),14,1.6,(0.20,0.30,0.55),(0,0,0))
    a4.rotation_euler=(0,0,0.045*k); a4.location=(0.10*k,0,0.06*k)
    camera((0.85-0.03*k,-1.95+0.30*k,-1.55+0.04*k),(0.10,-0.45,0.10),lens=42,fstop=3.2)

{'Q1':q1,'Q2':q2,'Q3':q3,'Q4':q4}[SHOT](PHASE)

sc=bpy.context.scene; sc.render.engine='CYCLES'
sc.cycles.device='CPU'; sc.cycles.samples=SAMPLES; sc.cycles.use_denoising=True
sc.cycles.use_adaptive_sampling=False
sc.cycles.seed=0
sc.cycles.use_animated_seed=False
sc.cycles.max_bounces=5; sc.cycles.volume_bounces=2
sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'
sc.render.filepath=f'{PREFIX}_{SHOT}_{FRAME:04d}.png'
import os
if os.environ.get('SKIP_RENDER')!='1':
    bpy.ops.render.render(write_still=True); print('WROTE',sc.render.filepath)
