import bpy, math, sys, os
from mathutils import Vector
# Usage: blender -b -P apophis_shots.py -- SHOT START END SAMPLES OUTPREFIX WIDTH HEIGHT EARTH_JPG CLOUDS_JPG NIGHT_JPG
# SHOT in S1..S6. Scene 1 of the Apophis long, all shots move.
a=sys.argv[sys.argv.index('--')+1:]
SHOT=a[0]; F0=int(a[1]); F1=int(a[2]); SAMP=int(a[3]); OUT=a[4]
W=int(a[5]); H=int(a[6]); EARTH_TEX=a[7]; CLOUD_TEX=a[8]; NIGHT_TEX=a[9] if len(a)>9 else ''
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=SAMP
sc.cycles.use_denoising=True; sc.cycles.threads_mode='AUTO'
sc.render.resolution_x=W; sc.render.resolution_y=H
sc.render.fps=24; sc.frame_start=1; sc.frame_end=360
sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=0.25
try:
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
except Exception: pass
ER=6371.0
# ---- world: layered stars ----
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
nt=w.node_tree; nt.nodes.clear()
bg=nt.nodes.new('ShaderNodeBackground'); out=nt.nodes.new('ShaderNodeOutputWorld')
tc=nt.nodes.new('ShaderNodeTexCoord')
v1=nt.nodes.new('ShaderNodeTexVoronoi'); v1.inputs['Scale'].default_value=70
m1=nt.nodes.new('ShaderNodeMath'); m1.operation='LESS_THAN'; m1.inputs[1].default_value=0.035
v2=nt.nodes.new('ShaderNodeTexVoronoi'); v2.inputs['Scale'].default_value=260
m2=nt.nodes.new('ShaderNodeMath'); m2.operation='LESS_THAN'; m2.inputs[1].default_value=0.012
m2b=nt.nodes.new('ShaderNodeMath'); m2b.operation='MULTIPLY'; m2b.inputs[1].default_value=4.0
ad=nt.nodes.new('ShaderNodeMath'); ad.operation='ADD'
nt.links.new(tc.outputs['Generated'],v1.inputs['Vector']); nt.links.new(v1.outputs['Distance'],m1.inputs[0])
nt.links.new(tc.outputs['Generated'],v2.inputs['Vector']); nt.links.new(v2.outputs['Distance'],m2.inputs[0])
nt.links.new(m2.outputs[0],m2b.inputs[0]); nt.links.new(m1.outputs[0],ad.inputs[0]); nt.links.new(m2b.outputs[0],ad.inputs[1])
nt.links.new(ad.outputs[0],bg.inputs['Strength']); bg.inputs['Color'].default_value=(0.85,0.9,1,1)
nt.links.new(bg.outputs[0],out.inputs[0])
# ---- sun ----
bpy.ops.object.light_add(type='SUN'); S=bpy.context.object
S.data.angle=math.radians(2.0)
SUNV={'S1':(0.85,0.15,-0.40),'S2':(0.3,-1.0,-0.15),'S3':(0.0,-1.0,-0.25),'S4':(0.85,-0.3,-0.40),'S5':(1.0,0.25,-0.15),'S6':(0.3,-1.0,-0.15)}[SHOT]
SUN_E={'S3':1.2,'S4':9.0}.get(SHOT,7.5)
ATM_S={'S3':0.4}.get(SHOT,1.6)
sq=Vector(SUNV).to_track_quat('-Z','Y'); S.rotation_euler=sq.to_euler()
sundir=-(sq@Vector((0,0,-1))).normalized()
S.data.energy=SUN_E
# ---- Earth (day tex + clouds + atmosphere + night lights emission) ----
def make_earth(night):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=ER,segments=128,ring_count=64)
    E=bpy.context.object; bpy.ops.object.shade_smooth()
    m=bpy.data.materials.new('e'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links
    pb=n['Principled BSDF']; pb.inputs['Roughness'].default_value=0.42
    t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(EARTH_TEX)
    l.new(t.outputs['Color'],pb.inputs['Base Color'])
    if night:
        geo=n.new('ShaderNodeNewGeometry')
        vm=n.new('ShaderNodeVectorMath'); vm.operation='DOT_PRODUCT'; vm.inputs[1].default_value=sundir
        mr=n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=-0.25; mr.inputs['From Max'].default_value=0.25; mr.inputs['To Min'].default_value=1.0; mr.inputs['To Max'].default_value=0.0
        tn=n.new('ShaderNodeTexImage'); tn.image=bpy.data.images.load(NIGHT_TEX)
        ramp=n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=0.30; ramp.color_ramp.elements[0].color=(0,0,0,1); ramp.color_ramp.elements[1].position=0.55; ramp.color_ramp.elements[1].color=(1,1,1,1)
        mul=n.new('ShaderNodeMath'); mul.operation='MULTIPLY'
        em=n.new('ShaderNodeEmission'); em.inputs['Strength'].default_value=2.0
        ads=n.new('ShaderNodeAddShader'); o=n.get('Material Output') or n.new('ShaderNodeOutputMaterial')
        l.new(geo.outputs['Normal'],vm.inputs[0]); l.new(vm.outputs['Value'],mr.inputs['Value'])
        sep=n.new('ShaderNodeSeparateRGB'); l.new(t.outputs['Color'],sep.inputs[0])
        s1=n.new('ShaderNodeMath'); s1.operation='SUBTRACT'; l.new(sep.outputs['R'],s1.inputs[0]); l.new(sep.outputs['B'],s1.inputs[1])
        s2=n.new('ShaderNodeMath'); s2.operation='SUBTRACT'; l.new(sep.outputs['G'],s2.inputs[0]); l.new(sep.outputs['B'],s2.inputs[1])
        sm=n.new('ShaderNodeMath'); sm.operation='ADD'; l.new(s1.outputs[0],sm.inputs[0]); l.new(s2.outputs[0],sm.inputs[1])
        sc2=n.new('ShaderNodeMath'); sc2.operation='MULTIPLY'; sc2.inputs[1].default_value=2.0; sc2.use_clamp=True; l.new(sm.outputs[0],sc2.inputs[0])
        lm=n.new('ShaderNodeMath'); lm.operation='MULTIPLY'; l.new(ramp.outputs[0],lm.inputs[0]); l.new(sc2.outputs[0],lm.inputs[1])
        l.new(mr.outputs['Result'],mul.inputs[0]); l.new(tn.outputs['Color'],ramp.inputs['Fac']); l.new(lm.outputs[0],mul.inputs[1])
        l.new(mul.outputs[0],em.inputs['Color']); l.new(pb.outputs[0],ads.inputs[0]); l.new(em.outputs[0],ads.inputs[1]); l.new(ads.outputs[0],o.inputs[0])
    E.data.materials.append(m)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=ER*1.004,segments=96,ring_count=48)
    CL=bpy.context.object; bpy.ops.object.shade_smooth()
    cm=bpy.data.materials.new('c'); cm.use_nodes=True; cn=cm.node_tree.nodes; cl=cm.node_tree.links; cn.clear()
    ct=cn.new('ShaderNodeTexImage'); ct.image=bpy.data.images.load(CLOUD_TEX)
    cpb=cn.new('ShaderNodeBsdfPrincipled'); cpb.inputs['Roughness'].default_value=0.9; cpb.inputs['Base Color'].default_value=(0.82,0.84,0.88,1)
    ctr=cn.new('ShaderNodeBsdfTransparent'); cmx=cn.new('ShaderNodeMixShader'); co=cn.new('ShaderNodeOutputMaterial')
    cl.new(ct.outputs['Color'],cmx.inputs['Fac']); cl.new(ctr.outputs[0],cmx.inputs[1]); cl.new(cpb.outputs[0],cmx.inputs[2]); cl.new(cmx.outputs[0],co.inputs[0])
    CL.data.materials.append(cm)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=ER*1.014,segments=96,ring_count=48)
    A=bpy.context.object; bpy.ops.object.shade_smooth()
    am=bpy.data.materials.new('a'); am.use_nodes=True; an=am.node_tree.nodes; al=am.node_tree.links; an.clear()
    lw=an.new('ShaderNodeFresnel'); lw.inputs['IOR'].default_value=1.45
    pw=an.new('ShaderNodeMath'); pw.operation='POWER'; pw.inputs[1].default_value=3.2
    em=an.new('ShaderNodeEmission'); em.inputs['Color'].default_value=(0.35,0.6,1,1); em.inputs['Strength'].default_value=ATM_S
    tr=an.new('ShaderNodeBsdfTransparent'); mx=an.new('ShaderNodeMixShader'); o=an.new('ShaderNodeOutputMaterial')
    al.new(lw.outputs[0],pw.inputs[0]); al.new(pw.outputs[0],mx.inputs['Fac']); al.new(tr.outputs[0],mx.inputs[1]); al.new(em.outputs[0],mx.inputs[2]); al.new(mx.outputs[0],o.inputs[0])
    A.data.materials.append(am)
    return E,CL,A
# ---- rock ----
def make_rock():
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7,radius=0.17)
    P=bpy.context.object; bpy.ops.object.shade_smooth()
    P.scale=(1.5,0.95,0.95)
    t1=bpy.data.textures.new('t1','CLOUDS'); t1.noise_scale=1.15; t1.noise_depth=5
    d1=P.modifiers.new('d1','DISPLACE'); d1.texture=t1; d1.strength=0.065
    t2=bpy.data.textures.new('t2','CLOUDS'); t2.noise_scale=2.8; t2.noise_depth=4
    d2=P.modifiers.new('d2','DISPLACE'); d2.texture=t2; d2.strength=0.022
    t3=bpy.data.textures.new('t3','VORONOI'); t3.noise_scale=1.3; t3.noise_intensity=0.35
    d3=P.modifiers.new('d3','DISPLACE'); d3.texture=t3; d3.strength=-0.05; d3.texture_coords='GLOBAL'
    pm=bpy.data.materials.new('p'); pm.use_nodes=True; pn=pm.node_tree.nodes; pl=pm.node_tree.links
    pp=pn['Principled BSDF']; pp.inputs['Roughness'].default_value=0.96
    tco=pn.new('ShaderNodeTexCoord')
    nn=pn.new('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value=10; nn.inputs['Detail'].default_value=14
    rr=pn.new('ShaderNodeValToRGB'); rr.color_ramp.elements[0].color=(0.09,0.075,0.062,1); rr.color_ramp.elements[1].color=(0.42,0.36,0.29,1)
    bp=pn.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=0.65; bp.inputs['Distance'].default_value=0.065
    vf=pn.new('ShaderNodeTexVoronoi'); vf.feature='F1'; vf.inputs['Scale'].default_value=3.2
    cr1=pn.new('ShaderNodeValToRGB'); cr1.color_ramp.elements[0].position=0.24; cr1.color_ramp.elements[0].color=(0.05,0.05,0.05,1); cr1.color_ramp.elements[1].position=0.55; cr1.color_ramp.elements[1].color=(0.85,0.85,0.85,1); cr1.color_ramp.interpolation='EASE'
    bp2=pn.new('ShaderNodeBump'); bp2.inputs['Strength'].default_value=0.45; bp2.inputs['Distance'].default_value=0.04
    vf2=pn.new('ShaderNodeTexVoronoi'); vf2.feature='F1'; vf2.inputs['Scale'].default_value=9
    cr2=pn.new('ShaderNodeValToRGB'); cr2.color_ramp.elements[0].position=0.33; cr2.color_ramp.elements[0].color=(0.1,0.1,0.1,1); cr2.color_ramp.elements[1].position=0.46; cr2.color_ramp.elements[1].color=(1,1,1,1); cr2.color_ramp.interpolation='EASE'
    bp3=pn.new('ShaderNodeBump'); bp3.inputs['Strength'].default_value=0.5; bp3.inputs['Distance'].default_value=0.02
    nn2=pn.new('ShaderNodeTexNoise'); nn2.inputs['Scale'].default_value=60; nn2.inputs['Detail'].default_value=8; nn2.inputs['Roughness'].default_value=0.8
    bp4=pn.new('ShaderNodeBump'); bp4.inputs['Strength'].default_value=0.4; bp4.inputs['Distance'].default_value=0.01
    vf3=pn.new('ShaderNodeTexVoronoi'); vf3.feature='F1'; vf3.inputs['Scale'].default_value=2.2
    cr3=pn.new('ShaderNodeValToRGB'); cr3.color_ramp.elements[0].position=0.18; cr3.color_ramp.elements[0].color=(0.05,0.05,0.05,1); cr3.color_ramp.elements[1].position=0.60; cr3.color_ramp.elements[1].color=(0.85,0.85,0.85,1); cr3.color_ramp.interpolation='EASE'
    bp5=pn.new('ShaderNodeBump'); bp5.inputs['Strength'].default_value=0.5; bp5.inputs['Distance'].default_value=0.05
    pl.new(tco.outputs['Object'],nn.inputs['Vector']); pl.new(nn.outputs['Fac'],rr.inputs['Fac']); pl.new(rr.outputs[0],pp.inputs['Base Color'])
    pl.new(nn.outputs['Fac'],bp.inputs['Height']); pl.new(bp.outputs[0],bp2.inputs['Normal'])
    pl.new(tco.outputs['Object'],vf.inputs['Vector']); pl.new(vf.outputs['Distance'],cr1.inputs['Fac']); pl.new(cr1.outputs[0],bp2.inputs['Height'])
    pl.new(tco.outputs['Object'],vf2.inputs['Vector']); pl.new(vf2.outputs['Distance'],cr2.inputs['Fac']); pl.new(cr2.outputs[0],bp3.inputs['Height']); pl.new(bp2.outputs[0],bp3.inputs['Normal'])
    pl.new(tco.outputs['Object'],nn2.inputs['Vector']); pl.new(nn2.outputs['Fac'],bp4.inputs['Height']); pl.new(bp3.outputs[0],bp4.inputs['Normal'])
    pl.new(tco.outputs['Object'],vf3.inputs['Vector']); pl.new(vf3.outputs['Distance'],cr3.inputs['Fac']); pl.new(cr3.outputs[0],bp5.inputs['Height']); pl.new(bp4.outputs[0],bp5.inputs['Normal']); pl.new(bp5.outputs[0],pp.inputs['Normal'])
    P.data.materials.append(pm)
    return P
def make_point(radius,strength):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius,segments=16,ring_count=8)
    o=bpy.context.object
    m=bpy.data.materials.new('pt'); m.use_nodes=True; mn=m.node_tree.nodes; mn.clear()
    me=mn.new('ShaderNodeEmission'); me.inputs['Color'].default_value=(1.0,0.93,0.78,1); me.inputs['Strength'].default_value=strength
    mo=mn.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(me.outputs[0],mo.inputs[0])
    o.data.materials.append(m)
    return o
# ---- camera + compositor ----
bpy.ops.object.camera_add(); C=bpy.context.object; sc.camera=C
C.data.lens=70; C.data.dof.use_dof=True; C.data.dof.aperture_fstop=20; C.data.clip_start=0.01; C.data.clip_end=900000
tg=bpy.data.objects.new('tg',None); sc.collection.objects.link(tg)
cn=C.constraints.new('TRACK_TO'); cn.target=tg; cn.track_axis='TRACK_NEGATIVE_Z'; cn.up_axis='UP_Y'
sc.use_nodes=True
cn2=sc.node_tree; cn2.nodes.clear()
rl=cn2.nodes.new('CompositorNodeRLayers')
g1=cn2.nodes.new('CompositorNodeGlare'); g1.glare_type='FOG_GLOW'; g1.quality='HIGH'; g1.threshold=1.2; g1.size=7; g1.mix=0
g2=cn2.nodes.new('CompositorNodeGlare'); g2.glare_type='STREAKS'; g2.quality='HIGH'; g2.threshold=3.0; g2.streaks=6; g2.angle_offset=0.4; g2.fade=0.93; g2.mix=0
ld=cn2.nodes.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value=0.008
cp=cn2.nodes.new('CompositorNodeComposite')
cn2.links.new(rl.outputs['Image'],g1.inputs['Image'])
if SHOT in ('S1','S4','S5'):
    cn2.links.new(g1.outputs['Image'],g2.inputs['Image']); cn2.links.new(g2.outputs['Image'],ld.inputs['Image'])
else:
    cn2.links.new(g1.outputs['Image'],ld.inputs['Image'])
cn2.links.new(ld.outputs['Image'],cp.inputs['Image'])
# ---- per-shot setup ----
night = SHOT=='S3' and os.environ.get('NIGHT','1')=='1'
E,CL,A = make_earth(night)
objs={}
if SHOT=='S1':
    P=make_rock(); objs['P']=P
    E.location=(5200,38000*0.97,-13500); CL.location=E.location; A.location=E.location
    C.data.dof.use_dof=True; C.data.dof.focus_object=P
    C.data.shift_x=0.02; C.data.shift_y=-0.03
    bpy.ops.object.light_add(type='AREA',location=(E.location.x*0.6,E.location.y*0.6,E.location.z*0.6)); F=bpy.context.object
    F.data.energy=2.5e10; F.data.size=9000; F.data.color=(0.45,0.65,1.0)
    F.rotation_euler=(Vector((0,0,0))-F.location).to_track_quat('-Z','Y').to_euler()
    def move(f):
        k=(f-1)/359.0
        ang=math.radians(-7+10*k); r=2.0-0.5*k
        C.location=(r*math.sin(ang),-r*math.cos(ang),0.10+0.08*k)
        tg.location=(0,0,0)
        P.rotation_euler=(math.radians(20+60*k),math.radians(10),math.radians(40+110*k))
        E.rotation_euler=(0,0,math.radians(8*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(8*k+3))
elif SHOT=='S2':
    # GEO belt crossing: Earth at origin, asteroid as bright point crossing inside GEO ring
    import random
    random.seed(7)
    RG=42157.0
    for i in range(110):
        th=random.uniform(0,2*math.pi); zr=random.uniform(-0.02,0.02)
        s=make_point(250,1.5)
        s.location=(RG*math.cos(th),RG*math.sin(th),RG*zr)
    P=make_point(800,5); objs['P']=P
    TR=[make_point(800*(0.8**i),5*(0.55**i)) for i in range(1,7)]
    C.data.lens=45; C.data.dof.use_dof=False
    pa=Vector((-85000,-15000,18000)); pb=Vector((45000,52000,18500))
    def move(f):
        k=(f-1)/359.0
        P.location=pa+(pb-pa)*k
        for i,tp in enumerate(TR):
            tp.location=pa+(pb-pa)*max(0.0,k-(i+1)*0.012)
        dolly=1.0-0.10*k
        C.location=(0,-85000*dolly,30000*dolly)
        tg.location=(0,0,0)
        E.rotation_euler=(0,0,math.radians(6*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(6*k+3))
elif SHOT=='S3':
    # surface POV: night side, city lights, asteroid point crossing the sky
    P=make_point(300,6); objs['P']=P
    TR=[make_point(300*(0.8**i),6*(0.55**i)) for i in range(1,7)]
    C.data.lens=32; C.data.dof.use_dof=False
    pa=Vector((-8000,6000,6500)); pb=Vector((8000,10000,7500))
    def move(f):
        k=(f-1)/359.0
        P.location=pa+(pb-pa)*k
        for i,tp in enumerate(TR):
            tp.location=pa+(pb-pa)*max(0.0,k-(i+1)*0.012)
        C.location=(0,-14000,6000)
        tg.location=(0,2000,500)
        E.location=(0,0,0); CL.location=(0,0,0); A.location=(0,0,0)
        E.rotation_euler=(0,0,math.radians(2*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(2*k+1))
elif SHOT=='S4':
    # close flyby: camera rides alongside the tumbling rock
    P=make_rock(); objs['P']=P
    E.location=(1500,42000,-5000); CL.location=E.location; A.location=E.location
    C.data.lens=55; C.data.dof.use_dof=True; C.data.dof.focus_object=P; C.data.dof.aperture_fstop=14
    bpy.ops.object.light_add(type='AREA',location=(E.location.x*0.6,E.location.y*0.6,E.location.z*0.6)); F=bpy.context.object
    F.data.energy=9e9; F.data.size=9000; F.data.color=(0.45,0.65,1.0)
    F.rotation_euler=(Vector((0,0,0))-F.location).to_track_quat('-Z','Y').to_euler()
    def move(f):
        k=(f-1)/359.0
        ang=math.radians(30-50*k); r=0.95-0.30*k
        C.location=(r*math.sin(ang),-r*math.cos(ang),0.06)
        tg.location=(0,0,0)
        P.rotation_euler=(math.radians(15+120*k),math.radians(8),math.radians(30+240*k))
        E.rotation_euler=(0,0,math.radians(5*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(5*k+2))
elif SHOT=='S5':
    # limb silhouette: rock recedes across the sunlit limb
    P=make_rock(); objs['P']=P
    E.location=(1500,20000,-4500); CL.location=E.location; A.location=E.location
    C.data.lens=60; C.data.dof.use_dof=False; C.data.shift_y=-0.04
    def move(f):
        k=(f-1)/359.0
        P.location=(1.2+2.0*k, 5.0+20.0*k, -0.4-4.0*k)
        C.location=(0,-2.5,0.15)
        tg.location=P.location
        P.rotation_euler=(math.radians(20+45*k),math.radians(10),math.radians(40+80*k))
        E.rotation_euler=(0,0,math.radians(4*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(4*k+2))
elif SHOT=='S6':
    # departure: rock point recedes toward the Moon; Earth + Moon wide
    P=make_point(250,5); objs['P']=P
    TR=[make_point(250*(0.8**i),5*(0.55**i)) for i in range(1,7)]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=5000,segments=64,ring_count=32,location=(55000,70000,27000))
    M=bpy.context.object; bpy.ops.object.shade_smooth()
    mm=bpy.data.materials.new('m'); mm.use_nodes=True; mmn=mm.node_tree.nodes
    mmn['Principled BSDF'].inputs['Base Color'].default_value=(0.42,0.42,0.44,1); mmn['Principled BSDF'].inputs['Roughness'].default_value=0.95
    M.data.materials.append(mm)
    C.data.lens=38; C.data.dof.use_dof=False
    pa=Vector((3000,4000,1500)); pb=Vector((200000,250000,95000))
    def move(f):
        k=(f-1)/359.0
        P.location=pa+(pb-pa)*(k*k)
        for i,tp in enumerate(TR):
            kk=max(0.0,k-(i+1)*0.012)
            tp.location=pa+(pb-pa)*(kk*kk)
        C.location=(-20000,-35000,12000)
        tg.location=(7500,6500,9000)
        E.location=(0,0,0); CL.location=(0,0,0); A.location=(0,0,0)
        E.rotation_euler=(0,0,math.radians(5*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(5*k+2))
for f in range(F0,F1+1):
    sc.frame_set(f); move(f)
    bpy.context.view_layer.update()
    sc.render.filepath=f'{OUT}{f:04d}.png'
    bpy.ops.render.render(write_still=True)
