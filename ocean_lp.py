import bpy, sys, math, random
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SHOT=argv[0] if argv else 'S1'; FRAME=int(argv[1]) if len(argv)>1 else 40
PREFIX=argv[2] if len(argv)>2 else '/tmp/lp'
W=int(argv[3]) if len(argv)>3 else 540; H=int(argv[4]) if len(argv)>4 else 960
SAMPLES=int(argv[5]) if len(argv)>5 else 24
random.seed(5)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)

def mat(name,color,rough=0.75,emit=None,estr=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough
    if emit is not None:
        b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=estr
    return m

def water(d=0.03):
    bpy.ops.mesh.primitive_cube_add(size=40); b=bpy.context.object
    m=bpy.data.materials.new('water'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); pv=nt.nodes.new('ShaderNodeVolumePrincipled')
    pv.inputs['Density'].default_value=d; pv.inputs['Color'].default_value=(0.008,0.030,0.055,1)
    pv.inputs['Anisotropy'].default_value=0.6; pv.inputs['Absorption Color'].default_value=(0.02,0.08,0.15,1)
    nt.links.new(pv.outputs['Volume'],out.inputs['Volume']); b.data.materials.append(m)

def snow(n=800,center=(0,0,0),spread=(3,3,4),r=(0.004,0.014)):
    verts=[];faces=[]
    for _ in range(n):
        c=Vector((center[0]+random.uniform(-spread[0],spread[0]),center[1]+random.uniform(-spread[1],spread[1]),center[2]+random.uniform(-spread[2],spread[2])))
        rr=random.uniform(*r); i0=len(verts)
        for dd in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]: verts.append((c.x+dd[0]*rr,c.y+dd[1]*rr,c.z+dd[2]*rr))
        for f in [(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]: faces.append(tuple(i0+k for k in f))
    me=bpy.data.meshes.new('snow'); me.from_pydata(verts,[],faces); me.update()
    ob=bpy.data.objects.new('snow',me); bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat('snowm',(0.8,0.9,0.95),0.9,emit=(0.7,0.85,0.95),estr=0.8)); return ob

def shaft(loc,energy=800,angle=30,color=(0.45,0.72,1.0),target=(0,0,-1.0)):
    bpy.ops.object.light_add(type='SPOT',location=loc); L=bpy.context.object
    L.data.energy=energy; L.data.spot_size=math.radians(angle); L.data.spot_blend=0.7
    L.data.color=color; L.data.shadow_soft_size=0.3
    L.rotation_euler=(Vector(target)-L.location).to_track_quat('-Z','Y').to_euler(); return L

def poly(verts, faces, m, name='p'):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(m)
    for p in ob.data.polygons: p.use_smooth=False
    return ob

def hull(sections, m, n=8, name='hull', roll=0.0):
    """sections: list of (x, cz, ry, rz) rings of n verts, bridged, capped."""
    verts=[]; faces=[]
    for (x,cz,ry,rz) in sections:
        for i in range(n):
            a=2*math.pi*i/n + roll
            verts.append((x, math.cos(a)*ry, cz+math.sin(a)*rz))
    for s in range(len(sections)-1):
        for i in range(n):
            a=s*n+i; b=s*n+(i+1)%n; c=(s+1)*n+(i+1)%n; d=(s+1)*n+i
            faces.append((a,b,c,d))
    faces.append(tuple(range(n-1,-1,-1)))
    base=(len(sections)-1)*n
    faces.append(tuple(range(base, base+n)))
    return poly(verts,faces,m,name)

def tri(p0,p1,p2,m,name='t'):
    return poly([p0,p1,p2],[(0,1,2)],m,name)

def sph(loc,scale,m,seg=10):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=loc)
    o=bpy.context.object; o.scale=scale; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth=False
    return o

def rod(points,r,m,res=2):
    cu=bpy.data.curves.new('c','CURVE'); cu.dimensions='3D'; cu.resolution_u=3
    cu.bevel_depth=r; cu.bevel_resolution=res; cu.use_fill_caps=True
    sp=cu.splines.new('POLY'); sp.points.add(len(points)-1)
    for i,p in enumerate(points): sp.points[i].co=(*p,1)
    ob=bpy.data.objects.new('rod',cu); bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(m)
    bpy.context.view_layer.objects.active=ob; ob.select_set(True)
    bpy.ops.object.convert(target='MESH')
    o=bpy.context.object
    for p in o.data.polygons: p.use_smooth=False
    return o

def camera(loc,target,lens=50,fstop=None):
    cd=bpy.data.cameras.new('C'); C=bpy.data.objects.new('C',cd)
    bpy.context.scene.collection.objects.link(C); bpy.context.scene.camera=C
    C.location=loc; C.data.lens=lens; C.data.clip_start=0.01; C.data.clip_end=200
    if fstop:
        C.data.dof.use_dof=True; C.data.dof.aperture_fstop=fstop
        C.data.dof.focus_distance=(Vector(target)-Vector(loc)).length
    tg=bpy.data.objects.new('T',None); bpy.context.scene.collection.objects.link(tg); tg.location=target
    c=C.constraints.new('TRACK_TO'); c.target=tg; c.track_axis='TRACK_NEGATIVE_Z'; c.up_axis='UP_Y'
    return C

# ---------------- SHOT 1: low-poly anglerfish ----------------
def shot1(k):
    water(0.016); snow(700, center=(-0.8,-1.4,0.3), spread=(3.0,2.6,3.4))
    body_m=mat('body',(0.010,0.012,0.016),0.70)
    jaw_m =mat('jaw',(0.008,0.009,0.012),0.75)
    tooth_m=mat('tooth',(0.90,0.94,0.97),0.40,emit=(0.80,0.92,1.0),estr=0.55)
    glow_m=mat('lure',(0.85,1.0,0.92),0.4,emit=(0.62,1.0,0.82),estr=140)
    fin_m =mat('fin',(0.010,0.011,0.014),0.8)
    # faceted body mass: deep head, tapering to a small tail
    secs=[(-0.46,0.05,0.26,0.32),(-0.30,0.06,0.34,0.42),(-0.08,0.05,0.34,0.40),
          (0.14,0.04,0.28,0.33),(0.40,0.03,0.20,0.24),(0.66,0.02,0.14,0.17),(0.90,0.01,0.09,0.11),(1.06,0.0,0.05,0.06)]
    hull(secs, body_m, n=7, name='body', roll=math.pi/2)
    # upper jaw: one big angular plane, tipped up
    up=[(-0.42,0.16,0.20),(-0.42,-0.16,0.20),(-0.98,-0.09,0.46),(-0.98,0.09,0.46)]
    poly(up,[(0,1,2,3)],jaw_m,'upjaw')
    # lower jaw: one big angular plane, tipped down
    lo=[(-0.40,0.15,-0.06),(-0.40,-0.15,-0.06),(-0.92,-0.08,-0.44),(-0.92,0.08,-0.44)]
    poly(lo,[(0,3,2,1)],jaw_m,'lojaw')
    # oversized triangular teeth, flat cards, along both jaw rims
    for s in (1,-1):
        for i in range(5):
            t=i/4.0
            # upper teeth point down from the upper jaw rim
            a=Vector((-0.46-t*0.48, s*(0.155-0.065*t), 0.21+t*0.24))
            b=Vector((-0.52-t*0.48, s*(0.145-0.065*t), 0.19+t*0.24))
            tri((a.x,a.y,a.z),(b.x,b.y,b.z),(-0.50-t*0.48, s*(0.150-0.065*t), 0.06+t*0.24), tooth_m)
            # lower teeth point up
            c=Vector((-0.44-t*0.46, s*(0.145-0.065*t), -0.07-t*0.33))
            d=Vector((-0.50-t*0.46, s*(0.135-0.065*t), -0.09-t*0.33))
            tri((c.x,c.y,c.z),(d.x,d.y,d.z),(-0.48-t*0.46, s*(0.140-0.065*t), 0.06-t*0.33), tooth_m)
    # eye: one small faceted sphere
    for s in (1,-1):
        sph((-0.10, s*0.30, 0.26),(0.045,0.045,0.045), mat('eye',(0.02,0.02,0.03),0.15))
    # pectoral fin: flat angular card
    for s in (1,-1):
        tri((0.10,s*0.24,-0.06),(0.34,s*0.42,-0.30),(0.30,s*0.24,-0.02), fin_m)
    # tail fin: three flat cards
    for a in (-0.5,0,0.5):
        tri((1.00,0,0.0),(1.30,0.02*math.sin(a),0.26*math.cos(a)),(1.30,0.02*math.sin(a),-0.26*math.cos(a)), fin_m)
    # illicium: thin curved rod, few segments
    pts=[(-0.05,0,0.40),(0.10,0,0.62),(-0.10,0,0.80),(-0.44,0,0.84),(-0.72,0,0.74)]
    rod(pts, 0.012, body_m)
    sph((-0.76,0,0.72),(0.055,0.055,0.055), glow_m)
    bpy.ops.object.light_add(type='POINT',location=(-0.76,0,0.72))
    L=bpy.context.object; L.data.energy=26; L.data.color=(0.62,1.0,0.82); L.data.shadow_soft_size=0.06
    # rim light from behind: the silhouette light
    bpy.ops.object.light_add(type='AREA',location=(1.4,-1.0,1.0))
    B=bpy.context.object; B.data.energy=1500; B.data.size=0.9; B.data.color=(0.28,0.60,1.0)
    B.rotation_euler=(Vector((-0.1,0,0.05))-B.location).to_track_quat('-Z','Y').to_euler()
    shaft((-1.2,1.0,3.0),energy=300,angle=24,target=(-0.4,0,0.05))
    camera((0.06-0.30*k, -3.95+0.15*k, 0.06),(0.12,0,0.06), lens=30, fstop=4.0)


def shot2(k):
    water(0.016); snow(600, center=(0,-1.4,-0.4), spread=(2.6,2.2,2.6))
    skin=mat('dumbo',(0.82,0.62,0.60),0.60)
    skin2=mat('dumbo2',(0.72,0.52,0.51),0.64)
    silt=mat('silt',(0.09,0.09,0.10),0.95)
    bpy.ops.mesh.primitive_plane_add(size=16, location=(0,0,-1.55))
    fl=bpy.context.object
    sub=fl.modifiers.new('s','SUBSURF'); sub.subdivision_type='SIMPLE'; sub.levels=4; sub.render_levels=4
    bpy.ops.object.modifier_apply(modifier='s')
    random.seed(3)
    for v in fl.data.vertices:
        d=(v.co.x**2+v.co.y**2)**0.5
        v.co.z += random.uniform(-0.06,0.06) + (0.12 if d>3 else 0.0)
    fl.data.materials.append(silt)
    for pp in fl.data.polygons: pp.use_smooth=False
    secs=[(-0.26,0,0.16,0.16),(-0.16,0,0.28,0.26),(-0.02,0,0.33,0.30),(0.12,0,0.30,0.27),(0.22,0,0.20,0.18),(0.30,0,0.09,0.08)]
    mant=hull(secs, skin, n=7, name='mantle', roll=math.pi/2)
    mant.rotation_euler=(0,math.radians(-90),0); mant.location=(0,0,0.18)
    for s in (1,-1):
        f=poly([(s*0.24,-0.10,0.34),(s*0.64,-0.14,0.44),(s*0.66,0.10,0.30),(s*0.26,0.08,0.24)],[(0,1,2,3)],skin2,'ear')
        f.rotation_euler=(math.radians(s*8),0,0)
    for i in range(8):
        a=2*math.pi*i/8 + 0.2
        base=Vector((0.18*math.cos(a),0.18*math.sin(a),-0.08))
        mid =Vector((0.28*math.cos(a),0.28*math.sin(a),-0.28))
        tip =Vector((0.30*math.cos(a+0.35),0.30*math.sin(a+0.35),-0.48))
        d=(mid-base); L=d.length
        seg=hull([(-L/2,0,0.072,0.072),(0,0,0.062,0.062),(L/2,0,0.042,0.042)],skin2,n=5,name='arm')
        seg.rotation_euler=d.to_track_quat('X','Z').to_euler(); seg.location=(base+mid)/2
        d2=(tip-mid); L2=d2.length
        seg2=hull([(-L2/2,0,0.042,0.042),(L2/2,0,0.012,0.012)],skin2,n=5,name='arm2')
        seg2.rotation_euler=d2.to_track_quat('X','Z').to_euler(); seg2.location=(mid+tip)/2
        a2=a+2*math.pi/8
        poly([(0.17*math.cos(a),0.17*math.sin(a),-0.10),(0.17*math.cos(a2),0.17*math.sin(a2),-0.10),
              (0.27*math.cos(a2),0.27*math.sin(a2),-0.30),(0.27*math.cos(a),0.27*math.sin(a),-0.30)],[(0,1,2,3)],skin,'web')
    for s in (1,-1):
        sph((s*0.16,-0.22,0.16),(0.045,0.045,0.045),mat('eye',(0.03,0.03,0.04),0.15))
    shaft((0.7,0.9,3.2),energy=520,angle=30,target=(0,0,-0.4))
    bpy.ops.object.light_add(type='AREA',location=(-1.4,-1.6,0.4))
    F=bpy.context.object; F.data.energy=70; F.data.size=3.0; F.data.color=(0.35,0.55,0.95)
    F.rotation_euler=(Vector((0,0,-0.2))-F.location).to_track_quat('-Z','Y').to_euler()
    camera((0.35-0.20*k, -2.30+0.15*k, 0.42),(-0.02,0,-0.22), lens=32, fstop=4.0)

def shot3(k):
    water(0.016); snow(600, center=(0,-1.2,-0.6), spread=(2.8,2.2,2.4))
    shell=mat('shell',(0.22,0.20,0.16),0.55)
    shell2=mat('shell2',(0.16,0.15,0.12),0.6)
    legm=mat('leg',(0.24,0.21,0.17),0.65)
    silt=mat('silt',(0.09,0.09,0.10),0.95)
    bpy.ops.mesh.primitive_plane_add(size=16, location=(0,0,-0.58))
    fl=bpy.context.object
    sub=fl.modifiers.new('s','SUBSURF'); sub.subdivision_type='SIMPLE'; sub.levels=4; sub.render_levels=4
    bpy.ops.object.modifier_apply(modifier='s')
    random.seed(4)
    for v in fl.data.vertices: v.co.z += random.uniform(-0.04,0.04)
    fl.data.materials.append(silt)
    for pp in fl.data.polygons: pp.use_smooth=False
    for i in range(8):
        x=-0.80+i*0.235
        r=0.30-0.014*i
        pl=hull([(-0.13,0.0,r*0.72,r*0.42),(0.0,0.02,r*0.95,r*0.52),(0.13,0.0,r*0.80,r*0.46)],shell,n=6,name='plate')
        pl.location=(x,0,0.10)
    hd=hull([(-0.16,0,0.20,0.12),(0.0,0,0.26,0.16),(0.14,0,0.22,0.13)],shell2,n=6,name='head')
    hd.location=(-1.02,0,0.08)
    for s in (1,-1):
        rod([(-1.10,s*0.10,0.06),(-1.34,s*0.22,0.02),(-1.54,s*0.34,-0.10)],0.014,legm)
    for i in range(7):
        x=-0.72+i*0.235
        for s in (1,-1):
            p0=Vector((x,s*0.20,0.02)); p1=Vector((x+0.06,s*0.32,-0.30)); p2=Vector((x+0.02,s*0.26,-0.52))
            d=(p1-p0); L=d.length
            seg=hull([(-L/2,0,0.035,0.035),(L/2,0,0.026,0.026)],legm,n=4,name='leg')
            seg.rotation_euler=d.to_track_quat('X','Z').to_euler(); seg.location=(p0+p1)/2
            d2=(p2-p1); L2=d2.length
            seg2=hull([(-L2/2,0,0.024,0.024),(L2/2,0,0.010,0.010)],legm,n=4,name='leg2')
            seg2.rotation_euler=d2.to_track_quat('X','Z').to_euler(); seg2.location=(p1+p2)/2
    for a in (-0.45,0,0.45):
        poly([(0.95,0,0.02),(1.28,0.30*math.sin(a),0.06*math.cos(a)),(1.28,-0.02,0.24*math.cos(a)-0.10)],[(0,1,2)],shell2,'tail')
    shaft((-0.6,0.9,3.2),energy=380,angle=26,target=(0,0,-0.3))
    bpy.ops.object.light_add(type='AREA',location=(0.4,1.7,0.55))
    RB=bpy.context.object; RB.data.energy=260; RB.data.size=1.4; RB.data.color=(0.26,0.52,1.0)
    RB.rotation_euler=(Vector((0.1,0,0.05))-RB.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.light_add(type='AREA',location=(1.8,-1.6,0.7))
    B=bpy.context.object; B.data.energy=28; B.data.size=1.6; B.data.color=(0.30,0.55,1.0)
    B.rotation_euler=(Vector((-0.2,0,0))-B.location).to_track_quat('-Z','Y').to_euler()
    camera((0.10-0.22*k, -4.05+0.15*k, 0.34),(0.02,0,-0.16), lens=28, fstop=3.2)


# ---------------- SHOT 4: the dark, three points of light ----------------
def shot4(k):
    water(0.020); snow(1100, center=(0,-2.0,-0.4), spread=(3.0,2.6,3.6))
    glow=mat('gl',(0.85,1.0,0.9),0.4,emit=(0.62,1.0,0.82),estr=150)
    glow2=mat('gl2',(0.85,1.0,0.9),0.4,emit=(0.62,1.0,0.82),estr=120)
    for loc,m,e in [((-1.10,0.35,0.30),glow,16),((0.05,-0.55,-0.10),glow2,10),((1.05,0.20,0.14),glow,20)]:
        sph(loc,(0.032,0.032,0.032),m,seg=8)
        bpy.ops.object.light_add(type='POINT',location=loc)
        L=bpy.context.object; L.data.energy=e; L.data.color=(0.62,1.0,0.82); L.data.shadow_soft_size=0.04
    shaft((0.2,0.6,3.4),energy=220,angle=24,target=(0,-1.0,-0.2))
    camera((0,-3.05-1.6*k,0.10),(0,-1.0,-0.02), lens=26, fstop=4.0)

{'S1':shot1,'S2':shot2,'S3':shot3,'S4':shot4}[SHOT](0.0)

sc=bpy.context.scene; sc.render.engine='CYCLES'
sc.cycles.device='CPU'; sc.cycles.samples=SAMPLES; sc.cycles.use_denoising=True
sc.cycles.max_bounces=5; sc.cycles.volume_bounces=2
sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'
sc.render.filepath=f'{PREFIX}_{SHOT}_{FRAME:04d}.png'
import os as _os
if _os.environ.get('SKIP_RENDER') != '1':
    bpy.ops.render.render(write_still=True); print('WROTE',sc.render.filepath)
