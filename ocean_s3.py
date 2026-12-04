import bpy, sys, math, random
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SHOT=argv[0] if argv else 'Q1'; FRAME=int(argv[1]) if len(argv)>1 else 40
PREFIX=argv[2] if len(argv)>2 else '/tmp/s3'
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

# ---------- R1: the depth, a line dropping into black ----------
def r1(k):
    water(0.020); snow(420,center=(0,0,0),spread=(2.2,1.4,3.2))
    line=mat('line',(0.30,0.36,0.44),0.5,emit=(0.30,0.40,0.52),es=0.30)
    tick=mat('tick',(0.40,0.46,0.54),0.5,emit=(0.40,0.50,0.62),es=0.45)
    # the line pays out upward past a big lander: ticks stream through the whole first second
    zo=0.62*k
    tube([(0,0.35,-3.2+zo),(0.02,0.35,0.2+zo),(-0.02,0.35,3.4+zo)],[0.012,0.014,0.012],line,5,'line')
    for i in range(26):
        z=-3.0+0.42*i+zo
        w=0.14 if i%4==0 else 0.075
        poly([(-w,0.33,z),(w,0.33,z),(w,0.33,z+0.016),(-w,0.33,z+0.016)],[(0,1,2,3)],tick,'tick')
    lander=mat('land',(0.05,0.06,0.08),0.45); lamp=mat('lamp',(1.0,0.95,0.8),0.2,emit=(1.0,0.92,0.7),es=18.0)
    land=ico((0.0,0.30,0.30),(0.27,0.27,0.46),lander,sub=1)
    try: land.rotation_euler=(0.35*math.sqrt(k),0.25*math.sqrt(k),1.55*math.sqrt(k))
    except Exception: pass
    ico((0.0,0.13,0.62),(0.075,0.075,0.075),lamp,sub=1)
    bpy.ops.object.light_add(type='POINT',location=(0.0,0.11,0.64))
    L=bpy.context.object; L.data.energy=45; L.data.color=(1.0,0.92,0.72); L.data.shadow_soft_size=0.04
    area((-1.4,-1.0,1.6),14,1.2,(0.30,0.45,0.70),(0,0,0))
    camera((0.30,-2.30+0.12*math.sqrt(k),1.05),(0.0,0.30,0.42),lens=52,fstop=4.0)

# ---------- R2: the surface, a globe turning ----------
def r2(k):
    water(0.004); snow(180,center=(0,-1.0,0),spread=(2.4,1.2,2.4))
    sea=mat('sea',(0.012,0.055,0.16),0.35); land=mat('land',(0.055,0.075,0.055),0.55)
    g=ico((0,0,0),(1.0,1.0,1.0),sea,sub=3)
    g.rotation_euler=(math.radians(12),math.radians(-6),0.06*k)
    random.seed(4)
    for i in range(16):
        th=random.uniform(0,2*math.pi); ph=math.acos(random.uniform(-0.85,0.85))
        r=1.0; x=r*math.sin(ph)*math.cos(th); y=r*math.sin(ph)*math.sin(th); z=r*math.cos(ph)
        o=ico((0,0,0),(0.26+random.uniform(0,0.20),0.26+random.uniform(0,0.20),0.035),land,sub=1)
        o.parent=g
        o.location=(x*0.995,y*0.995,z*0.995)
        o.rotation_euler=Vector((x,y,z)).normalized().to_track_quat('Z','Y').to_euler()
    area((-2.2,-2.6,2.4),260,3.0,(0.45,0.70,1.0),(0,0,0))
    area((2.4,-1.2,-1.0),30,3.0,(0.15,0.25,0.45),(0,0,0))
    # OPENING, only for the 'R2o' variant: the camera starts close and low on the globe
    # and pulls back to the master camera, which it reaches exactly at frame 48.
    if OPEN_K48 is None:
        wm=0.0
    else:
        uu=min(max(k,0.0)/OPEN_K48,1.0); wm=(1.0-uu)**1.6
    cm=(0.0,-6.40,0.35); co=(0.0,-3.95,0.08)
    cl=tuple(co[i]*wm+cm[i]*(1.0-wm) for i in range(3))
    camera(cl,(0,0,0),lens=52,fstop=4.0)

# ---------- R3: the oxygen, a bloom from above ----------
def r3(k):
    water(0.004); snow(260,center=(0,-0.8,0),spread=(2.2,1.0,2.2))
    bloom=mat('bloom',(0.03,0.13,0.10),0.7,emit=(0.05,0.22,0.15),es=0.9)
    sea=mat('sea',(0.004,0.010,0.018),0.8)
    poly([(-7,-1.2,-7),(7,-1.2,-7),(7,-1.2,7),(-7,-1.2,7)],[(0,1,2,3)],sea,'floor')
    random.seed(11)
    bl=[bloom,mat('bloom2',(0.028,0.115,0.090),0.7,emit=(0.045,0.20,0.14),es=0.8),mat('bloom3',(0.035,0.150,0.115),0.68,emit=(0.060,0.26,0.18),es=1.0)]
    for i in range(380):
        d=2.00*(random.random()**0.55); th=random.uniform(0,2*math.pi)
        x=d*math.cos(th); z=d*math.sin(th)
        rr=random.uniform(0.05,0.17)*(1.0-0.35*(d/2.00))
        o=ico((x+0.05*k,-1.14+random.uniform(0,0.06),z),(rr*random.uniform(1.05,1.75),rr*0.15,rr*random.uniform(0.55,1.05)),bl[random.randrange(3)],sub=1)
        o.rotation_euler=(random.uniform(-0.10,0.10),random.uniform(-0.10,0.10),random.uniform(0,math.pi))
    # CORE: a single bloom core, large and low in frame, present for the whole shot so a
    # stranger can name what they are looking at before reading anything.
    corem=mat('core',(0.06,0.28,0.20),0.42,emit=(0.08,0.45,0.32),es=1.0)
    corehot=mat('corehot',(0.12,0.50,0.38),0.35,emit=(0.50,1.00,0.85),es=7.0)
    c1=ico((0.05,-0.98,-0.48),(0.46,0.26,0.40),corem,sub=2)
    _r2=random.Random(7)
    for v in c1.data.vertices:
        v.co=v.co*(1.0+_r2.uniform(-0.16,0.16))
    for f0 in c1.data.polygons: f0.use_smooth=False
    c2=ico((-0.10,-1.00,-0.56),(0.26,0.17,0.24),corem,sub=1)
    c3=ico((0.24,-0.99,-0.36),(0.20,0.13,0.18),corem,sub=1)
    for f0 in list(c2.data.polygons)+list(c3.data.polygons): f0.use_smooth=False
    ch=ico((0.02,-0.82,-0.48),(0.22,0.13,0.19),corehot,sub=1)
    for f0 in ch.data.polygons: f0.use_smooth=False
    bpy.ops.object.light_add(type='POINT',location=(0.03,-0.70,-0.48))
    CL=bpy.context.object; CL.data.energy=260; CL.data.color=(0.40,1.0,0.80); CL.data.shadow_soft_size=0.20
    bpy.ops.object.light_add(type='SUN',location=(0,0,0)); S=bpy.context.object
    S.data.energy=4.5; S.data.color=(0.75,0.88,1.0); S.rotation_euler=(math.radians(18),0,0)
    area((-1.6,-2.2,2.2),40,2.0,(0.40,0.65,1.0),(0,0,0))
    # OPENING, only for the 'R3o' variant: frame one is close and low on the dense centre
    # of the bloom, so there is a subject to look at, then the camera pulls back to the
    # master's wide field, reaching it exactly at frame 48.
    if OPEN_K48 is None:
        wm=0.0
    else:
        uu=min(max(k,0.0)/OPEN_K48,1.0); wm=(1.0-uu)**1.6
    cm=(0.20,2.95,0.55); co=(0.10,0.55,0.10)
    tm=(0.0,-1.05,-0.05); to=(0.0,-1.14,0.0)
    cl=tuple(co[i]*wm+cm[i]*(1.0-wm) for i in range(3))
    tl=tuple(to[i]*wm+tm[i]*(1.0-wm) for i in range(3))
    camera(cl,tl,lens=45,fstop=4.0)

# ---------- R4: the unmapped floor, a sonar sweep ----------
def r4(k):
    water(0.014); snow(300,center=(0,-0.5,0),spread=(2.6,0.8,2.6))
    floor=mat('floor',(0.010,0.014,0.020),0.75); strip=mat('strip',(0.26,0.42,0.58),0.5,emit=(0.28,0.46,0.64),es=1.1)
    ring=mat('ring',(0.5,0.8,1.0),0.25,emit=(0.55,0.85,1.0),es=5.0)
    import random as _r
    _r.seed(3)
    vs=[];fs=[];N=12
    for i in range(N+1):
        for j in range(N+1):
            x=-3.0+6.0*i/N; z=-3.0+6.0*j/N
            vs.append((x,-1.0+_r.uniform(-0.10,0.10),z))
    for i in range(N):
        for j in range(N):
            a=i*(N+1)+j; fs.append((a,a+1,a+N+2,a+N+1))
    poly(vs,fs,floor,'floor')
    zz=-2.90
    while zz<2.90:
        w=random.uniform(0.15,0.42); zl=random.uniform(0.05,0.15); off=random.uniform(-0.12,0.12)
        if random.random()>0.20:
            poly([(-0.46+off,-0.965,zz),(0.46+off,-0.965,zz),(0.46+off,-0.965,zz+zl),(-0.46+off,-0.965,zz+zl)],[(0,1,2,3)],strip,'strip')
        zz+=w
    if OPEN_K48 is None:
        wm=0.0
    else:
        uu=min(max(k,0.0)/OPEN_K48,1.0); wm=(1.0-uu)**1.6
    bpy.ops.mesh.primitive_torus_add(major_radius=0.50+0.050*k-0.20*wm,minor_radius=0.012,major_segments=44,minor_segments=5,location=(0,-0.962,0.2))
    o=bpy.context.object; o.data.materials.append(ring)
    for f0 in o.data.polygons: f0.use_smooth=False
    area((-1.8,-2.0,2.4),120,1.6,(0.35,0.55,0.85),(0,0,0))
    cm=(0.0,1.55,2.35); co=(0.0,0.75,1.15)
    tm=(0.0,-1.0,0.0); to=(0.0,-0.962,0.20)
    cl=tuple(co[i]*wm+cm[i]*(1.0-wm) for i in range(3))
    tl=tuple(to[i]*wm+tm[i]*(1.0-wm) for i in range(3))
    camera(cl,tl,lens=40,fstop=4.0)

# ---------- R5: the close, four numbers in one dark ocean ----------
def r5(k):
    w=bpy.data.worlds.new('w5'); w.use_nodes=True
    w.node_tree.nodes['Background'].inputs['Color'].default_value=(0.002,0.004,0.008,1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value=1.0
    bpy.context.scene.world=w
    water(0.0008); snow(260,center=(0,-1.0,0),spread=(2.2,1.2,2.4))
    glow=mat('glow',(0.9,0.95,1.0),0.2,emit=(0.75,0.88,1.0),es=9.0)
    pts=[(-0.19,-0.02,-0.12),(0.00,0.02,0.02),(0.15,0.05,0.16),(0.255,0.075,0.285)]
    sizes=[0.085,0.074,0.062,0.052]
    subs=[1,3,3,3]
    esses=[4.5,4.0,3.2,2.4]
    if OPEN_K48 is None:
        wm=0.0
    else:
        uu=min(max(k,0.0)/OPEN_K48,1.0); wm=(1.0-uu)**1.6
    dy=-0.17*wm; dz=0.23*wm
    for i,(x,y,z) in enumerate(pts):
        gm=mat('glow0',(0.9,0.95,1.0),0.2,emit=(0.80,0.90,1.0),es=esses[0]) if i==0 else mat('glow%d'%i,(0.9,0.95,1.0),0.2,emit=(0.75,0.88,1.0),es=esses[i])
        o2=ico((x,y+dy,z+dz),(sizes[i],sizes[i],sizes[i]),gm,sub=subs[i])
        if i>0:
            for f1 in o2.data.polygons: f1.use_smooth=True
        bpy.ops.object.light_add(type='POINT',location=(x,y+dy-0.05,z+dz))
        L=bpy.context.object; L.data.energy=9-1.6*i; L.data.color=(0.7,0.85,1.0); L.data.shadow_soft_size=0.06
    area((-1.6,-1.6,1.8),3,1.4,(0.18,0.28,0.52),(0,0,0))
    cm=(0.0,-2.05+0.047*k,0.18-0.02*k); co=(0.0,-1.00,0.0)
    tm=(0.0,0.02,0.12); to=(-0.09,-0.17,0.19+dz*0.5)
    cl=tuple(co[i]*wm+cm[i]*(1.0-wm) for i in range(3))
    tl=tuple(to[i]*wm+tm[i]*(1.0-wm) for i in range(3))
    camera(cl,tl,lens=46,fstop=3.5)

NM={'R1':259,'R2':159,'R3':159,'R4':230,'R5':242}
OPEN_K48=None
if SHOT.endswith('o'):
    BASE=SHOT[:2]
    PHASE=10.0*(FRAME-1)/(NM[BASE]-1)
    OPEN_K48=10.0*(48-1)/(NM[BASE]-1)
{'R1':r1,'R2':r2,'R3':r3,'R4':r4,'R5':r5,'R5o':r5,'R4o':r4,'R2o':r2,'R3o':r3}[SHOT](PHASE)

sc=bpy.context.scene; sc.render.engine='CYCLES'
sc.cycles.device='CPU'; sc.cycles.samples=SAMPLES; sc.cycles.use_denoising=True
sc.cycles.use_adaptive_sampling=True; sc.cycles.adaptive_threshold=0.02; sc.cycles.adaptive_min_samples=8
sc.cycles.denoiser='OPENIMAGEDENOISE'
sc.cycles.max_bounces=5; sc.cycles.volume_bounces=2
sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'
sc.render.filepath=f'{PREFIX}_{SHOT}_{FRAME:04d}.png'
import os
if os.environ.get('SKIP_RENDER')!='1':
    bpy.ops.render.render(write_still=True); print('WROTE',sc.render.filepath)
