import bpy, math, sys, os
from mathutils import Vector, noise
# Usage: blender -b -P apophis_shots.py -- SHOT START END SAMPLES OUTPREFIX WIDTH HEIGHT EARTH_JPG CLOUDS_JPG NIGHT_JPG
# SHOT in S1..S6. Scene 1 of the Apophis long, all shots move.
a=sys.argv[sys.argv.index('--')+1:]
SHOT=a[0]; F0=int(a[1]); F1=int(a[2]); SAMP=int(a[3]); OUT=a[4]
W=int(a[5]); H=int(a[6]); EARTH_TEX=a[7]; CLOUD_TEX=a[8]; NIGHT_TEX=a[9] if len(a)>9 else ''
# ---- single source of truth for the body: set once, used everywhere ----
SEED=int(os.environ.get('SEED','2')); FLOOR=float(os.environ.get('FLOOR','0.0'))
BODY_OBJ=os.environ.get('BODY_OBJ', os.path.join(os.path.dirname(os.path.abspath(__file__)),'apophis_body.obj'))
print('BODYCFG SEED',SEED,'FLOOR',FLOOR,'OBJ',BODY_OBJ)
NFR={'S1':477,'S2':255,'S3':455,'S4':181,'S5':224,'S6':412,'S7':216,'S8':246,'S10':220,'S12':236,'S14':202,'S15':492}.get(SHOT,360)  # frames in this scene on the 4,312 grid; motion parameter k spans exactly 0..1 over them
print('SCENEFRAMES',SHOT,NFR)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.view_settings.exposure=-0.08
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=SAMP
sc.cycles.use_denoising=True; sc.cycles.threads_mode='AUTO'
sc.render.resolution_x=W; sc.render.resolution_y=H
sc.render.fps=24; sc.frame_start=1; sc.frame_end=5000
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
SUNV={'S1':(0.85,0.15,-0.40),'S2':(0.3,-1.0,-0.15),'S3':(0.0,-1.0,-0.25),'S4':(0.85,-0.3,-0.40),'S5':(1.0,0.25,-0.15),'S6':(0.85,0.15,-0.40),'S7':(0.9,0.55,-0.30),'S12':(0.8,-0.35,-0.45),'S14':(0.55,-0.80,-0.12)}.get(SHOT,(0.85,0.15,-0.40))
SUN_E={'S3':1.2,'S4':9.0}.get(SHOT,7.5)
ATM_S={'S3':0.4,'S14':0.7,'S15':1.0}.get(SHOT,1.6)
sq=Vector(SUNV).to_track_quat('-Z','Y'); S.rotation_euler=sq.to_euler()
sundir=-(sq@Vector((0,0,-1))).normalized()
S.data.energy=SUN_E
# ---- Earth (day tex + clouds + atmosphere + night lights emission) ----
def make_earth(night):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=ER,segments=128,ring_count=64)
    E=bpy.context.object; bpy.ops.object.shade_smooth()
    m=bpy.data.materials.new('e'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links
    pb=n['Principled BSDF']; pb.inputs['Roughness'].default_value=(0.8 if SHOT=='S15' else 0.42)
    t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(EARTH_TEX)
    l.new(t.outputs['Color'],pb.inputs['Base Color'])
    if night:
        geo=n.new('ShaderNodeNewGeometry')
        vm=n.new('ShaderNodeVectorMath'); vm.operation='DOT_PRODUCT'; vm.inputs[1].default_value=sundir
        mr=n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=-0.25; mr.inputs['From Max'].default_value=0.25; mr.inputs['To Min'].default_value=1.0; mr.inputs['To Max'].default_value=0.0
        tn=n.new('ShaderNodeTexImage'); tn.image=bpy.data.images.load(NIGHT_TEX)
        ramp=n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=0.12; ramp.color_ramp.elements[0].color=(0,0,0,1); ramp.color_ramp.elements[1].position=0.45; ramp.color_ramp.elements[1].color=(1,1,1,1)
        mul=n.new('ShaderNodeMath'); mul.operation='MULTIPLY'
        em=n.new('ShaderNodeEmission'); em.inputs['Strength'].default_value=6.0
        ads=n.new('ShaderNodeAddShader'); o=n.get('Material Output') or n.new('ShaderNodeOutputMaterial')
        l.new(geo.outputs['Normal'],vm.inputs[0]); l.new(vm.outputs['Value'],mr.inputs['Value'])
        sep=n.new('ShaderNodeSeparateRGB'); l.new(t.outputs['Color'],sep.inputs[0])
        s1=n.new('ShaderNodeMath'); s1.operation='SUBTRACT'; l.new(sep.outputs['R'],s1.inputs[0]); l.new(sep.outputs['B'],s1.inputs[1])
        s2=n.new('ShaderNodeMath'); s2.operation='SUBTRACT'; l.new(sep.outputs['G'],s2.inputs[0]); l.new(sep.outputs['B'],s2.inputs[1])
        sm=n.new('ShaderNodeMath'); sm.operation='ADD'; l.new(s1.outputs[0],sm.inputs[0]); l.new(s2.outputs[0],sm.inputs[1])
        sc2=n.new('ShaderNodeMath'); sc2.operation='MULTIPLY'; sc2.inputs[1].default_value=2.0; sc2.use_clamp=True; l.new(sm.outputs[0],sc2.inputs[0])
        lm=n.new('ShaderNodeMath'); lm.operation='MULTIPLY'; l.new(ramp.outputs[0],lm.inputs[0]); l.new(sc2.outputs[0],lm.inputs[1])
        l.new(mr.outputs['Result'],mul.inputs[0]); l.new(tn.outputs['Color'],ramp.inputs['Fac']); l.new(lm.outputs[0],mul.inputs[1])
        l.new(mul.outputs[0],em.inputs['Color']); l.new(pb.outputs[0],ads.inputs[0]); l.new(em.outputs[0],ads.inputs[1]); dm=n.new('ShaderNodeEmission'); dm.inputs['Strength'].default_value=0.03; l.new(t.outputs['Color'],dm.inputs['Color'])
        ads2=n.new('ShaderNodeAddShader'); l.new(ads.outputs[0],ads2.inputs[0]); l.new(dm.outputs[0],ads2.inputs[1]); l.new(ads2.outputs[0],o.inputs[0])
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
    ag=an.new('ShaderNodeNewGeometry')
    ad=an.new('ShaderNodeVectorMath'); ad.operation='DOT_PRODUCT'; ad.inputs[1].default_value=(-sundir[0],-sundir[1],-sundir[2])
    amr=an.new('ShaderNodeMapRange'); amr.inputs['From Min'].default_value=(-0.35 if SHOT=='S15' else -0.05); amr.inputs['From Max'].default_value=(0.6 if SHOT=='S15' else 0.45)
    amr.inputs['To Min'].default_value=(0.22 if SHOT in ('S14','S15') else 0.0); amr.inputs['To Max'].default_value=1.0
    al.new(ag.outputs['Normal'],ad.inputs[0]); al.new(ad.outputs['Value'],amr.inputs['Value'])
    amul=an.new('ShaderNodeMath'); amul.operation='MULTIPLY'
    al.new(pw.outputs[0],amul.inputs[0]); al.new(amr.outputs['Result'],amul.inputs[1])
    al.new(amul.outputs[0],mx.inputs['Fac']); al.new(tr.outputs[0],mx.inputs[1]); al.new(em.outputs[0],mx.inputs[2]); al.new(mx.outputs[0],o.inputs[0])
    A.data.materials.append(am)
    return E,CL,A
# ---- rock ----
def make_rock():
    import numpy as np, random
    OBJ=BODY_OBJ; VOX=0.007; SMO=40
    bpy.ops.wm.obj_import(filepath=OBJ)
    ob = bpy.context.selected_objects[0]
    for extra in list(bpy.context.selected_objects)[1:]:
        bpy.data.objects.remove(extra, do_unlink=True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=1e-6)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    # centre + scale so D_eq = 0.34
    co = np.empty(len(ob.data.vertices)*3); ob.data.vertices.foreach_get('co', co); co = co.reshape(-1,3)
    co = co - (co.max(0)+co.min(0))/2.0
    ext = co.max(0)-co.min(0); s = 0.34/np.cbrt(ext[0]*ext[1]*ext[2])
    co *= s
    ob.data.vertices.foreach_set('co', co.reshape(-1)); ob.data.update()
    print('imported verts', len(ob.data.vertices), 'ext', (co.max(0)-co.min(0)).round(3))
    m = ob.modifiers.new('rm','REMESH'); m.mode='VOXEL'; m.voxel_size=VOX; m.adaptivity=0.0
    bpy.ops.object.modifier_apply(modifier=m.name)
    print('remeshed faces', len(ob.data.polygons))
    sm = ob.modifiers.new('lp','SMOOTH'); sm.factor=0.5; sm.iterations=SMO
    bpy.ops.object.modifier_apply(modifier=sm.name)
    print('smoothed faces', len(ob.data.polygons))
    # craters along vertex normals
    nv = len(ob.data.vertices)
    co = np.empty(nv*3); ob.data.vertices.foreach_get('co', co); co = co.reshape(-1,3)
    nr = np.empty(nv*3); ob.data.vertex_normals.foreach_get('vector', nr); nr = nr.reshape(-1,3)
    u = co/np.linalg.norm(co, axis=1, keepdims=True)
    random.seed(SEED); np.random.seed(SEED)
    cr=[]; tries=0
    while len(cr)<20 and tries<4000:
        tries+=1
        v = np.random.normal(size=3); v/=np.linalg.norm(v)
        a = random.choice([0.20,0.17,0.15,0.13,0.11])*random.uniform(0.9,1.1)
        if any(np.dot(v,c[0]) > math.cos((a+c[1])*0.8) for c in cr): continue
        cr.append((v,a,a*random.uniform(0.020,0.032)))
    ang_all = np.arccos(np.clip(u @ np.array([c[0] for c in cr]).T, -1, 1))
    disp = np.zeros(nv)
    def ss(e0,e1,x):
        t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
    for j,(c,a,d) in enumerate(cr):
        ang = ang_all[:,j]
        disp -= d*(1.0-ss(0.70,1.0,ang/a))
        disp += 0.025*d*np.exp(-(((ang-a)/(0.20*a+1e-6))**2))
    cm = np.zeros(nv)
    for j,(c,a_,d) in enumerate(cr):
        cm = np.maximum(cm, 1.0-ss(0.35,0.95,ang_all[:,j]/a_))
    disp = np.clip(disp, -0.008, 0.006)
    # fine relief so the surface is rock, not clay: breaks the terminator and the rims
    for amp, sc in ((0.0008, 26.0), (0.0003, 62.0)):
        for i in range(nv):
            p = u[i]*sc
            disp[i] += amp*noise.noise(Vector((p[0]+1.7, p[1]-2.3, p[2]+4.1)))
    co = co + nr*disp[:,None]
    ob.data.vertices.foreach_set('co', co.reshape(-1)); ob.data.update()
    sm2 = ob.modifiers.new('lp2','SMOOTH'); sm2.factor=0.5; sm2.iterations=4
    bpy.ops.object.modifier_apply(modifier=sm2.name)
    bpy.ops.object.shade_smooth()
    # material
    pm = bpy.data.materials.new('rock'); pm.use_nodes=True
    pn = pm.node_tree.nodes; pl = pm.node_tree.links; pp = pn['Principled BSDF']
    pp.inputs['Roughness'].default_value=0.95
    if 'Specular IOR Level' in pp.inputs: pp.inputs['Specular IOR Level'].default_value=0.04
    tco = pn.new('ShaderNodeTexCoord')
    nn = pn.new('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value=1.5; nn.inputs['Detail'].default_value=2
    rr = pn.new('ShaderNodeValToRGB')
    rr.color_ramp.elements[0].position=0.35; rr.color_ramp.elements[0].color=(0.150,0.135,0.115,1)
    rr.color_ramp.elements[1].position=0.65; rr.color_ramp.elements[1].color=(0.230,0.205,0.175,1)
    pl.new(tco.outputs['Object'], nn.inputs['Vector']); pl.new(nn.outputs['Fac'], rr.inputs['Fac'])
    pl.new(rr.outputs[0], pp.inputs['Base Color'])
    n1 = pn.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=70.0; n1.inputs['Detail'].default_value=10.0; n1.inputs['Roughness'].default_value=0.65
    vr = pn.new('ShaderNodeTexVoronoi'); vr.inputs['Scale'].default_value=260.0
    mx = pn.new('ShaderNodeMath'); mx.operation='ADD'; mx.use_clamp=False
    mv = pn.new('ShaderNodeMath'); mv.operation='MULTIPLY'; mv.inputs[1].default_value=0.35
    pl.new(tco.outputs['Object'], n1.inputs['Vector']); pl.new(tco.outputs['Object'], vr.inputs['Vector'])
    pl.new(vr.outputs['Distance'], mv.inputs[0]); pl.new(n1.outputs['Fac'], mx.inputs[0]); pl.new(mv.outputs[0], mx.inputs[1])
    bp = pn.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=0.4; bp.inputs['Distance'].default_value=0.004
    pl.new(mx.outputs[0], bp.inputs['Height']); pl.new(bp.outputs['Normal'], pp.inputs['Normal'])
    at = ob.data.attributes.new('cmask','FLOAT','POINT'); at.data.foreach_set('value', cm.astype(np.float32))
    an = pn.new('ShaderNodeAttribute'); an.attribute_name='cmask'
    em = pn.new('ShaderNodeEmission'); em.inputs['Color'].default_value=(0.62,0.56,0.48,1)
    es = pn.new('ShaderNodeMath'); es.operation='MULTIPLY'; es.inputs[1].default_value=FLOOR
    pl.new(an.outputs['Fac'], es.inputs[0]); pl.new(es.outputs[0], em.inputs['Strength'])
    ad = pn.new('ShaderNodeAddShader'); mo = pn['Material Output']
    pl.new(pp.outputs['BSDF'], ad.inputs[0]); pl.new(em.outputs['Emission'], ad.inputs[1]); pl.new(ad.outputs[0], mo.inputs['Surface'])
    ob.data.materials.append(pm)
    LONG=float(os.environ.get('LONG_AXIS_KM','0.45'))
    if LONG>0:
        _c=np.empty(len(ob.data.vertices)*3); ob.data.vertices.foreach_get('co',_c); _c=_c.reshape(-1,3)
        _ex=(_c.max(0)-_c.min(0))[0]; _sx=LONG/_ex; _sy=1.0/math.sqrt(_sx)
        _c[:,0]*=_sx; _c[:,1]*=_sy; _c[:,2]*=_sy
        ob.data.vertices.foreach_set('co',_c.reshape(-1)); ob.data.update()
    _c=np.empty(len(ob.data.vertices)*3); ob.data.vertices.foreach_get('co',_c); _c=_c.reshape(-1,3); _e=_c.max(0)-_c.min(0)
    ob.data.calc_loop_triangles(); _tv=np.empty(len(ob.data.loop_triangles)*3,dtype=np.int64); ob.data.loop_triangles.foreach_get('vertices',_tv); _tv=_tv.reshape(-1,3)
    _V=abs(np.einsum('ij,ij->i',_c[_tv[:,0]],np.cross(_c[_tv[:,1]],_c[_tv[:,2]])).sum())/6.0
    print('MESHVOL_DEQ_KM', round(float((6*_V/math.pi)**(1/3)),4))
    print('BODYEXT_KM', _e.round(4), 'Deq', round(float(np.cbrt(_e[0]*_e[1]*_e[2])),4), 'LONG_AXIS_KM', LONG)
    return ob

def decorate_old(P):
    import numpy as _n
    me=P.data
    nv=len(me.vertices)
    co=_n.empty(nv*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    nr=_n.empty(nv*3); me.vertex_normals.foreach_get('vector',nr); nr=nr.reshape(-1,3)
    u=co/_n.linalg.norm(co,axis=1,keepdims=True)
    def ss(e0,e1,x):
        t=_n.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
    disp=_n.zeros(nv)
    def cap(d, a, depth, floor=0.55):
        v=_n.array(d); v/=_n.linalg.norm(v)
        ang=_n.arccos(_n.clip(u@v,-1,1))
        return depth*(1.0-ss(floor,1.0,ang/a))
    # three large shallow depressions, deliberately placed
    disp -= cap((0.75,-0.55,0.35), 0.58, 0.0075)
    disp -= cap((-0.45,0.80,-0.40), 0.50, 0.0060)
    disp -= cap((0.10,-0.20,-0.97), 0.62, 0.0050)
    # craters
    import random
    random.seed(27)
    cr=[]; tries=0
    while len(cr)<18 and tries<4000:
        tries+=1
        v=_n.random.normal(size=3); v/=_n.linalg.norm(v)
        a=random.choice([0.26,0.22,0.18,0.15,0.12])*random.uniform(0.9,1.1)
        if any(_n.dot(v,c[0])>math.cos((a+c[1])*0.8) for c in cr): continue
        cr.append((v,a,a*random.uniform(0.035,0.055)))
    ang_all=_n.arccos(_n.clip(u@_n.array([c[0] for c in cr]).T,-1,1))
    for j,(c,a,d) in enumerate(cr):
        ang=ang_all[:,j]
        disp -= d*(1.0-ss(0.70,1.0,ang/a))
        disp += 0.03*d*_n.exp(-(((ang-a)/(0.20*a+1e-6))**2))
    # two smooth dust patches: no relief, slightly concave
    dust=[(0.35,0.60,0.72,0.26),(-0.80,-0.30,0.52,0.22)]
    mask=_n.ones(nv)
    for dx,dy,dz,r in dust:
        v=_n.array((dx,dy,dz)); v/=_n.linalg.norm(v)
        ang=_n.arccos(_n.clip(u@v,-1,1))
        m=1.0-ss(0.45,1.0,ang/r)
        mask*=(1.0-m)
        disp -= 0.0009*m
    # fine relief, suppressed on the dust
    for i in range(nv):
        q=u[i]*3.0
        mod=0.35+0.65*(0.5+0.5*noise.noise(Vector((q[0]+9.1,q[1]+2.7,q[2]-5.4))))
        mask[i]*=mod
    for amp,sc in ((0.0015,26.0),(0.0007,62.0)):
        for i in range(nv):
            p=u[i]*sc
            disp[i]+=amp*noise.noise(Vector((p[0]+1.7,p[1]-2.3,p[2]+4.1)))*mask[i]
    # three boulder clusters
    random.seed(33)
    for cx,cy,cz in ((0.55,-0.70,0.45),(-0.60,0.55,0.58),(0.20,0.90,-0.40)):
        base=_n.array((cx,cy,cz)); base/=_n.linalg.norm(base)
        for _k in range(11):
            off=_n.random.normal(size=3)*0.13
            v=base+off; v/=_n.linalg.norm(v)
            ang=_n.arccos(_n.clip(u@v,-1,1))
            sig=random.uniform(0.018,0.038)
            disp += random.uniform(0.0012,0.0028)*_n.exp(-((ang/sig)**2))
    disp=_n.clip(disp,-0.022,0.010)
    co=co+nr*disp[:,None]
    me.vertices.foreach_set('co',co.reshape(-1)); me.update()
    P.data.polygons.foreach_set('use_smooth',[True]*len(P.data.polygons)); P.data.update()
    print('DECORATED', nv, 'verts, disp range', round(float(disp.min()),4), round(float(disp.max()),4))

def decorate(P):
    print('decorate: no-op, body built in make_rock (seeded)')

def make_point(radius,strength):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius,segments=16,ring_count=8)
    o=bpy.context.object
    m=bpy.data.materials.new('pt'); m.use_nodes=True; mn=m.node_tree.nodes; mn.clear()
    me=mn.new('ShaderNodeEmission'); me.inputs['Color'].default_value=(1.0,0.93,0.78,1); me.inputs['Strength'].default_value=strength
    mo=mn.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(me.outputs[0],mo.inputs[0])
    if SHOT=='S14':  # visible to the camera only, so it does not light the Earth
        lp=mn.new('ShaderNodeLightPath'); mu=mn.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=strength
        m.node_tree.links.new(lp.outputs['Is Camera Ray'],mu.inputs[0]); m.node_tree.links.new(mu.outputs[0],me.inputs['Strength'])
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
if SHOT in ('S1',):
    cn2.links.new(g1.outputs['Image'],g2.inputs['Image']); cn2.links.new(g2.outputs['Image'],ld.inputs['Image'])
else:
    cn2.links.new(g1.outputs['Image'],ld.inputs['Image'])
cn2.links.new(ld.outputs['Image'],cp.inputs['Image'])
# ---- per-shot setup ----
night = SHOT in ('S14','S15')  # night-side lights only for S14 (needs NIGHT_TEX arg)
E,CL,A = make_earth(night)
objs={}
if SHOT=='S1':
    P=make_rock(); decorate(P); objs['P']=P
    E.location=(5200,38000*0.97,-13500); CL.location=E.location; A.location=E.location
    C.data.dof.use_dof=True; C.data.dof.focus_object=P
    C.data.lens=60; C.data.shift_x=0.03; C.data.shift_y=-0.10
    bpy.ops.object.light_add(type='AREA',location=(E.location.x*0.6,E.location.y*0.6,E.location.z*0.6)); F=bpy.context.object
    F.data.energy=0.0; F.data.size=9000; F.data.color=(0.45,0.65,1.0)
    bpy.ops.object.light_add(type='AREA', location=(1.9,0.55,-0.35)); G=bpy.context.object
    G.data.energy=9.0; G.data.size=2.6; G.data.color=(0.45,0.62,1.0)
    G.rotation_euler=(Vector((0,0,0))-G.location).to_track_quat('-Z','Y').to_euler()
    F.rotation_euler=(Vector((0,0,0))-F.location).to_track_quat('-Z','Y').to_euler()
    def move(f):
        k=(f-1)/float(NFR-1)
        ang=math.radians(-7+10*k); r=2.72-0.45*k
        C.location=(r*math.sin(ang),-r*math.cos(ang),0.10+0.08*k)
        tg.location=(0,0,0)
        P.rotation_euler=(math.radians(20+60*k),math.radians(10),math.radians(200+110*k))
        E.rotation_euler=(0,0,math.radians(8*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(8*k+3))
elif SHOT=='S2':
    # naked-eye pass: ground-level dark sky, warm city glow on the horizon, one steady point of light crossing.
    # The path is SCHEMATIC (a straight arc across the sky), not a computed sky track for any city or date.
    import numpy as _np
    E.location=(0,-60000,-50000); CL.location=E.location; A.location=E.location
    S.data.energy=0.0
    C.data.dof.use_dof=False; C.data.lens=26
    # horizon glow is a real emissive band object built below (world-space coords in the world
    # shader were unreliable: elevation mapping flooded the whole sky).
    # ground with low hills, pure dark
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=160,y_subdivisions=160,size=6000)
    GR=bpy.context.object
    n_=len(GR.data.vertices); co=_np.empty(n_*3); GR.data.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    for i in range(n_):
        x,y=co[i,0],co[i,1]; d=math.hypot(x,y)
        h=noise.noise(Vector((x*0.0012,y*0.0012,3.3)))*0.5+0.5
        co[i,2]=max(0.0,(d-400.0)/900.0)*min(1.0,d/1500.0)*70.0*h
    GR.data.vertices.foreach_set('co',co.reshape(-1)); GR.data.update(); bpy.ops.object.shade_smooth()
    gmat=bpy.data.materials.new('gr'); gmat.use_nodes=True; gmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.004,0.004,0.005,1); gmat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1.0
    GR.data.materials.append(gmat)
    # horizon glow band: open cylinder wall, emission only, gradient from the ground up
    bpy.ops.mesh.primitive_cylinder_add(vertices=192,radius=2600.0,depth=240.0,end_fill_type='NOTHING',location=(0,0,120.0))
    HZ=bpy.context.object; HZ.name='HZ'
    try: HZ.visible_shadow=False
    except Exception: pass
    hmat=bpy.data.materials.new('hz'); hmat.use_nodes=True; hnt=hmat.node_tree
    for n in list(hnt.nodes):
        if n.bl_idname!='ShaderNodeOutputMaterial': hnt.nodes.remove(n)
    hout=[n for n in hnt.nodes if n.bl_idname=='ShaderNodeOutputMaterial'][0]
    hem=hnt.nodes.new('ShaderNodeEmission'); hem.inputs['Color'].default_value=(1.0,0.46,0.16,1)
    htc=hnt.nodes.new('ShaderNodeTexCoord'); hsep=hnt.nodes.new('ShaderNodeSeparateXYZ')
    hnt.links.new(htc.outputs['Generated'],hsep.inputs[0])
    hmr=hnt.nodes.new('ShaderNodeMapRange'); hmr.inputs['From Min'].default_value=0.0; hmr.inputs['From Max'].default_value=0.60
    hmr.inputs['To Min'].default_value=1.0; hmr.inputs['To Max'].default_value=0.0; hmr.clamp=True
    hnt.links.new(hsep.outputs['Z'],hmr.inputs['Value'])
    hpw=hnt.nodes.new('ShaderNodeMath'); hpw.operation='POWER'; hpw.inputs[1].default_value=2.0
    hnt.links.new(hmr.outputs['Result'],hpw.inputs[0])
    hmul=hnt.nodes.new('ShaderNodeMath'); hmul.operation='MULTIPLY'; hmul.inputs[1].default_value=0.55
    hnt.links.new(hpw.outputs[0],hmul.inputs[0])
    hnt.links.new(hmul.outputs[0],hem.inputs['Strength'])
    hnt.links.new(hem.outputs[0],hout.inputs['Surface'])
    HZ.data.materials.append(hmat)
    PT=make_point(1.6,60.0)
    TRK=[make_point(1.0*(0.82**i),30.0*(0.7**i)) for i in range(1,5)]
    pa=Vector((-520,820,180)); pb=Vector((430,760,430))
    def ppos(kk): return pa+(pb-pa)*kk
    def move(f):
        k=(f-1)/float(NFR-1)
        PT.location=ppos(k)
        for i,tp in enumerate(TRK): tp.location=ppos(max(0.0,k-(i+1)*0.006))
        C.location=(0,0,1.7)
        tg.location=(-60+120*k,800,240+30*k)
elif SHOT=='S2_OLD':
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
        k=(f-1)/float(NFR-1)
        P.location=pa+(pb-pa)*k
        for i,tp in enumerate(TR):
            tp.location=pa+(pb-pa)*max(0.0,k-(i+1)*0.02)
        dolly=1.0-0.10*k
        C.location=(0,-85000*dolly,30000*dolly)
        tg.location=(0,0,0)
        E.rotation_euler=(0,0,math.radians(6*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(6*k+3))
elif SHOT=='S3':
    # name + designation: the object itself, crescent-lit, stars sliding behind as the camera arcs.
    # (scene list asked for a drifting starfield with the title over it; the drift is the camera arc,
    #  and the body gives the frame a subject instead of a caption plate)
    P=make_rock(); decorate(P); objs['P']=P
    for _o in (E,CL,A): _o.hide_render=True
    C.data.lens=85; C.data.dof.use_dof=True; C.data.dof.focus_object=P; C.data.dof.aperture_fstop=22
    SD=Vector((1.0,-0.40,-0.08)).normalized()
    S.rotation_euler=SD.to_track_quat('-Z','Y').to_euler()
    S.data.energy=7.0; S.data.angle=math.radians(1.2)
    bpy.ops.object.light_add(type='AREA',location=(-2.2,1.2,0.8)); FL=bpy.context.object
    FL.data.energy=1.2; FL.data.size=2.0; FL.data.color=(0.35,0.5,0.85)
    FL.rotation_euler=(Vector((0,0,0))-FL.location).to_track_quat('-Z','Y').to_euler()
    def move(f):
        k=(f-1)/float(NFR-1)
        ang=math.radians(-10+5*k); r=2.15-0.15*k
        C.location=(r*math.sin(ang),-r*math.cos(ang),0.12-0.04*k)
        tg.location=(0.06,0,-0.01)
        P.rotation_euler=(math.radians(8+8*k),math.radians(-6+5*k),math.radians(25+35*k))
elif SHOT in ('S4','S5'):
    # orbit diagram, built once for S4 and S5. SCHEMATIC: real orbit shape (JPL SBDB: a=0.922 AU, e=0.191, i=3.34 deg, w=127 deg),
    # but the meeting geometry and the corridor are illustrative, not a computed 2004 risk map. 1 AU = 10 units.
    for _o in (E,CL,A): _o.hide_render=True
    S.data.energy=0.0
    C.data.dof.use_dof=False; C.data.lens=35
    AA=0.922; EE=0.191; PP=AA*(1-EE*EE); OM=math.radians(127.0); INC=math.radians(3.34)
    def apos(nu):
        r=PP/(1+EE*math.cos(nu))*10.0; an=nu+OM
        x=r*math.cos(an); y=r*math.sin(an)
        return Vector((x,y*math.cos(INC),y*math.sin(INC)))
    NUC=-math.acos((PP-1.0)/EE)
    THC=NUC+OM
    def emat(name,col,st):
        m=bpy.data.materials.new(name); m.use_nodes=True; nn_=m.node_tree.nodes; nn_.clear()
        em_=nn_.new('ShaderNodeEmission'); em_.inputs['Color'].default_value=col; em_.inputs['Strength'].default_value=st
        o_=nn_.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(em_.outputs[0],o_.inputs[0]); return m
    def curve(name,pts,bev,mat,radii=None,cyc=False):
        cd=bpy.data.curves.new(name,'CURVE'); cd.dimensions='3D'; cd.bevel_depth=bev; cd.bevel_resolution=3
        sp=cd.splines.new('POLY'); sp.points.add(len(pts)-1)
        for q,(pt) in enumerate(pts):
            sp.points[q].co=(pt[0],pt[1],pt[2],1.0)
            if radii: sp.points[q].radius=radii[q]
        sp.use_cyclic_u=cyc
        ob_=bpy.data.objects.new(name,cd); sc.collection.objects.link(ob_); cd.materials.append(mat); return ob_
    N_=240
    curve('eo',[(10*math.cos(2*math.pi*q/N_),10*math.sin(2*math.pi*q/N_),0.0) for q in range(N_)],0.045,emat('eo',(0.30,0.55,1.0,1),3.0),cyc=True)
    curve('ao',[apos(2*math.pi*q/N_) for q in range(N_)],0.045,emat('ao',(0.95,0.95,1.0,1),2.4),cyc=True)
    # risk corridor: swells along the Apophis orbit ahead of the meeting point
    CN=60; nus=[NUC-math.radians(52)+math.radians(78)*q/(CN-1) for q in range(CN)]
    rad=[0.5+7.0*math.exp(-((q/(CN-1)-0.70)/0.30)**2) for q in range(CN)]
    COR=curve('cor',[apos(n) for n in nus],0.075,emat('cor',(1.0,0.28,0.12,1),2.6),radii=rad)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.6,segments=32,ring_count=16,location=(0,0,0)); SUNO=bpy.context.object
    SUNO.data.materials.append(emat('sun',(1.0,0.78,0.4,1),5.0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.75,segments=32,ring_count=16); EAO=bpy.context.object
    EAO.data.materials.append(emat('ed',(0.35,0.6,1.0,1),10.0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.58,segments=24,ring_count=12); APO=bpy.context.object
    APO.data.materials.append(emat('ad',(1.0,0.97,0.9,1),12.0))
    def move(f):
        k=(f-1)/float(NFR-1)
        if SHOT=='S4': kk=k*0.85; g=k
        else: kk=0.85+0.40*k; g=1.0+0.2*k
        if kk<=1.0:
            nu=NUC-math.radians(52)*(1-kk); th=THC-math.radians(70)*(1-kk)
        else:
            nu=NUC+math.radians(60)*(kk-1.0); th=THC+math.radians(18)*(kk-1.0)
        APO.location=apos(nu)
        EAO.location=(10*math.cos(th),10*math.sin(th),0.0)
        if SHOT=='S5':
            # corridor collapses: tube thins to nothing and dims. Schematic, not a computed risk map.
            fade=max(0.0,1.0-k)**1.4
            COR.data.bevel_depth=0.075*max(fade,0.001)
            cmat=COR.data.materials[0]; cmat.node_tree.nodes['Emission'].inputs['Strength'].default_value=2.6*max(fade,0.02)
            cmat.node_tree.nodes['Emission'].inputs['Strength'].keyframe_insert('default_value',frame=f)
        az=math.radians(-90+14*g)
        R=57.0-2.0*g
        C.location=(R*math.sin(az)*0.35,-R*math.cos(az)*0.9,R*0.55)
        tg.location=(0.3,-2.4,0.0)
elif SHOT=='S5_OLD':
    # limb silhouette: rock recedes across the sunlit limb
    P=make_rock(); decorate(P); objs['P']=P
    E.location=(1500,20000,-4500); CL.location=E.location; A.location=E.location
    C.data.lens=60; C.data.dof.use_dof=False; C.data.shift_y=-0.04
    def move(f):
        k=(f-1)/float(NFR-1)
        P.location=(1.2+2.0*k, 5.0+20.0*k, -0.4-4.0*k)
        C.location=(0,-2.5,0.15)
        tg.location=P.location
        P.rotation_euler=(math.radians(20+45*k),math.radians(10),math.radians(40+80*k))
        E.rotation_euler=(0,0,math.radians(4*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(4*k+2))
elif SHOT=='S7':
    # altitude ruler: a real-scale ruler from Earth's surface (6371 km mean radius) out to 32,000 km altitude
    # (NASA: "less than 20,000 miles (32,000 km) from our planet's surface"). Units: 1 unit = 1 km. No text in render.
    E.location=(0,0,0); CL.location=(0,0,0); A.location=(0,0,0)
    C.data.lens=42; C.data.dof.use_dof=False
    S.data.energy=6.5
    def emat7(name,col,st):
        m=bpy.data.materials.new(name); m.use_nodes=True; nn_=m.node_tree.nodes; nn_.clear()
        em_=nn_.new('ShaderNodeEmission'); em_.inputs['Color'].default_value=col; em_.inputs['Strength'].default_value=st
        o_=nn_.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(em_.outputs[0],o_.inputs[0]); return m
    AMB=emat7('amb',(1.0,0.62,0.18,1),6.0)
    bpy.ops.mesh.primitive_cube_add(size=1.0); RUL=bpy.context.object; RUL.data.materials.append(AMB)
    TICKS=[]
    for i7 in range(0,9):
        bpy.ops.mesh.primitive_cube_add(size=1.0); T7=bpy.context.object; T7.data.materials.append(AMB)
        big=(i7 in (0,8))
        T7.scale=(130.0,(2600.0 if big else 1500.0),130.0)
        T7.location=(6371.0+4000.0*i7,0,0); TICKS.append(T7)
    PT=make_point(520.0,60.0)
    TRK=[make_point(520.0*(0.82**i),30.0*(0.7**i)) for i in range(1,5)]
    ENDX=6371.0+32000.0
    def move(f):
        k=(f-1)/float(NFR-1)
        g=0.30+0.70*min(1.0,k/0.55)
        L=32000.0*g
        RUL.scale=(max(L,1.0),150.0,150.0); RUL.location=(6371.0+L/2.0,0,0)
        for i7,T7 in enumerate(TICKS):
            T7.hide_render = (4000.0*i7>L+1.0)
        def dpos(kk): return Vector((ENDX,-900.0,-9000.0+12000.0*kk))
        kd=k
        PT.location=dpos(kd)
        for i,tp in enumerate(TRK): tp.location=dpos(max(0.0,kd-(i+1)*0.012))
        E.rotation_euler=(0,0,math.radians(6*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(6*k+3))
        ks=k*k*(3-2*k)
        C.data.lens=56.0-14.0*ks
        cx=9000.0+8500.0*ks
        C.location=(cx,-62000.0+3000.0*k,9000.0)
        tg.location=(cx,0,0)
elif SHOT=='S8':
    # GEO belt: ring of satellite glints at 42,164 km from Earth's centre (35,786 km altitude); the Apophis point passes
    # at 38,371 km from the centre (32,000 km altitude), i.e. inside the ring. 1 unit = 1 km. Schematic crossing line.
    E.location=(0,0,0); CL.location=(0,0,0); A.location=(0,0,0)
    C.data.lens=34; C.data.dof.use_dof=False
    S.data.energy=6.5
    RG8=42164.0; RP8=6371.0+32000.0
    def emat8(name,col,st):
        m=bpy.data.materials.new(name); m.use_nodes=True; nn_=m.node_tree.nodes; nn_.clear()
        em_=nn_.new('ShaderNodeEmission'); em_.inputs['Color'].default_value=col; em_.inputs['Strength'].default_value=st
        o_=nn_.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(em_.outputs[0],o_.inputs[0]); return m
    cd8=bpy.data.curves.new('geo','CURVE'); cd8.dimensions='3D'; cd8.bevel_depth=90.0; cd8.bevel_resolution=2
    sp8=cd8.splines.new('POLY'); sp8.points.add(359)
    for q in range(360):
        a_=2*math.pi*q/360.0; sp8.points[q].co=(RG8*math.cos(a_),RG8*math.sin(a_),0.0,1.0)
    sp8.use_cyclic_u=True
    GEO=bpy.data.objects.new('geo',cd8); sc.collection.objects.link(GEO); cd8.materials.append(emat8('geo',(0.35,0.75,1.0,1),float(os.environ.get('S8_RING_LINE','0.5'))))   # S8 look change: ring line 1.6 -> 0.5 (0.31x)
    gm8=emat8('sat',(0.7,0.95,1.0,1),float(os.environ.get('S8_RING_DOT','4.2')))   # S8 look change: glint strength 14 -> 4.2 (0.30x)
    NG8=int(os.environ.get('S8_RING_N','64')); RD8=float(os.environ.get('S8_RING_R','300'))
    for q in range(NG8):   # S8 look change: 96 -> 64 glints, radius 420 -> 300 km
        a_=2*math.pi*q/float(NG8)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=RD8,segments=8,ring_count=4,location=(RG8*math.cos(a_),RG8*math.sin(a_),0.0))
        bpy.context.object.data.materials.append(gm8)
    # S8 look change: the glowing point is replaced by the real body mesh (lit face + shadowed face, no emission), enlarged to S8_ROCK_KM long axis (0.45 km real).
    sc.cycles.use_adaptive_sampling=False
    S8_ROCK_KM=float(os.environ.get('S8_ROCK_KM','1800'))
    PT=make_rock(); objs['P']=PT; PT.scale=(S8_ROCK_KM/0.45,)*3
    TRK=[make_point(1100.0*(0.82**i),30.0*(0.7**i)) for i in range(1,5)] if os.environ.get('S8_TRAIL','0')=='1' else []
    def dpos(kk): return Vector((RP8,-52000.0+104000.0*kk,0.0))
    def move(f):
        k=(f-1)/float(NFR-1)
        PT.location=dpos(k)
        PT.rotation_euler=(math.radians(20+40*k),math.radians(10),math.radians(150+60*k))
        for i,tp in enumerate(TRK): tp.location=dpos(max(0.0,k-0.016-(i+1)*0.010))
        E.rotation_euler=(0,0,math.radians(6*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(6*k+3))
        el=math.radians(52.0-4.0*k); az=math.radians(8.0+6.0*k); R=150000.0-10000.0*k
        C.location=(R*math.cos(el)*math.sin(az)*-1.0,-R*math.cos(el)*math.cos(az),R*math.sin(el))
        tg.location=(6000.0,0,0)
elif SHOT=='S10':
    # "gravity bends its path, may change spin and surface": Earth to scale, a dashed straight line (path with no Earth
    # gravity) against a bright bent path. The body is drawn about 11,500x too big (5,200 km long instead of 0.45 km) and the
    # bend is EXAGGERATED. Schematic, not a computed trajectory. 1 unit = 1 km.
    E.location=(0,0,0); CL.location=(0,0,0); A.location=(0,0,0)
    C.data.lens=34; C.data.dof.use_dof=False
    S.data.energy=6.5
    def emat10(name,col,st):
        m=bpy.data.materials.new(name); m.use_nodes=True; nn_=m.node_tree.nodes; nn_.clear()
        em_=nn_.new('ShaderNodeEmission'); em_.inputs['Color'].default_value=col; em_.inputs['Strength'].default_value=st
        o_=nn_.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(em_.outputs[0],o_.inputs[0]); return m
    XS=46000.0
    def xa(y): return XS-7600.0*math.exp(-(y/22000.0)**2)-14000.0*max(0.0,y/60000.0)**1.5
    ys=[-60000.0+120000.0*q/160.0 for q in range(161)]
    cdA=bpy.data.curves.new('bent','CURVE'); cdA.dimensions='3D'; cdA.bevel_depth=45.0; cdA.bevel_resolution=2
    spA=cdA.splines.new('POLY'); spA.points.add(len(ys)-1)
    for q,y in enumerate(ys): spA.points[q].co=(xa(y),y,0.0,1.0)
    OA=bpy.data.objects.new('bent',cdA); sc.collection.objects.link(OA); cdA.materials.append(emat10('bent',(1.0,0.62,0.18,1),5.0))
    dm=emat10('dash',(0.7,0.8,1.0,1),2.5)
    for q in range(0,80,2):
        y0=-60000.0+120000.0*q/80.0
        bpy.ops.mesh.primitive_cube_add(size=1.0,location=(XS,y0+750.0,0)); b_=bpy.context.object
        b_.scale=(40.0,1500.0,40.0); b_.data.materials.append(dm)
    P=make_rock(); decorate(P); objs['P']=P
    P.scale=(5200.0/0.45,5200.0/0.45,5200.0/0.45)
    def move(f):
        k=(f-1)/float(NFR-1)
        y=-28000.0+68000.0*k
        P.location=(xa(y),y,0.0)
        P.rotation_euler=(math.radians(20+60*k),math.radians(10),math.radians(200+160*k+420*k*k))
        E.rotation_euler=(0,0,math.radians(6*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(6*k+3))
        el=math.radians(62.0-4.0*k); az=math.radians(4.0+4.0*k); R=118000.0-6000.0*k
        tgp=Vector((16000.0,0.35*y,0.0))
        C.location=tgp+Vector((-R*math.cos(el)*math.sin(az),-R*math.cos(el)*math.cos(az),R*math.sin(el)))
        tg.location=tgp
elif SHOT=='S12':
    # ESA's Ramses stand-in: OUR OWN simple spacecraft (box body, two solar wings, dish), NOT the real design.
    # Label as an illustration. It is drawn about 3x larger than a real craft would look next to the 450 m rock.
    for _o in (E,CL,A): _o.hide_render=True
    P=make_rock(); decorate(P); objs['P']=P
    C.data.lens=55; C.data.dof.use_dof=False
    S.data.energy=7.5
    bpy.ops.object.light_add(type='AREA', location=(-1.2,-1.0,0.6)); FLL=bpy.context.object
    FLL.data.energy=6.0; FLL.data.size=2.0; FLL.data.color=(0.5,0.65,1.0)
    FLL.rotation_euler=(Vector((0,0,0))-FLL.location).to_track_quat('-Z','Y').to_euler()
    def pm12(name,col,metal,rough):
        m=bpy.data.materials.new(name); m.use_nodes=True; b_=m.node_tree.nodes['Principled BSDF']
        b_.inputs['Base Color'].default_value=col; b_.inputs['Metallic'].default_value=metal; b_.inputs['Roughness'].default_value=rough; return m
    gold=pm12('gold',(0.85,0.62,0.22,1),0.9,0.35); panel=pm12('panel',(0.04,0.08,0.22,1),0.6,0.25); white=pm12('wh',(0.8,0.8,0.82,1),0.2,0.5)
    parts=[]
    def box(loc,sc,mat):
        bpy.ops.mesh.primitive_cube_add(size=1.0,location=loc); o=bpy.context.object; o.scale=sc; o.data.materials.append(mat); parts.append(o); return o
    box((0,0,0),(0.05,0.05,0.07),gold)
    box((0.14,0,0),(0.20,0.004,0.06),panel); box((-0.14,0,0),(0.20,0.004,0.06),panel)
    box((0.045,0,0),(0.04,0.006,0.008),white); box((-0.045,0,0),(0.04,0.006,0.008),white)
    bpy.ops.mesh.primitive_cone_add(radius1=0.03,radius2=0.005,depth=0.012,location=(0,0,0.04)); dsh=bpy.context.object; dsh.data.materials.append(white); parts.append(dsh)
    bpy.ops.object.empty_add(); SC=bpy.context.object
    for o in parts: o.parent=SC
    def move(f):
        k=(f-1)/float(NFR-1)
        P.location=(-0.20,0.0,0.0)
        P.rotation_euler=(math.radians(20+30*k),math.radians(10),math.radians(200+60*k))
        SC.scale=(0.55,0.55,0.55)
        SC.location=(0.42-0.14*k,-0.70+0.05*k,0.02+0.02*k)
        SC.rotation_euler=(math.radians(8),math.radians(-10+4*k),math.radians(-20-18*k))
        C.location=(0.10-0.05*k,-2.05+0.10*k,0.12)
        tg.location=(0.12,-0.2,0.0)
elif SHOT=='S14':
    # best viewing: Europe, Africa, Asia on the night side. Real Earth map, city lights from NIGHT_TEX, the Apophis point
    # crosses in front. The crossing is SCHEMATIC, not a computed sky track. 1 unit = 1 km.
    E.location=(0,0,0); CL.location=(0,0,0); A.location=(0,0,0)
    C.data.lens=40; C.data.dof.use_dof=False
    PT=make_point(150.0,5.0)
    TRK=[make_point(150.0*(0.68**i),5.0*(0.55**i)) for i in range(1,5)]
    pa=Vector((-6800.0,-9000.0,-300.0)); pb=Vector((16500.0,-9500.0,4200.0))
    def move(f):
        k=(f-1)/float(NFR-1)
        PT.location=pa+(pb-pa)*k
        for i,tp in enumerate(TRK): tp.location=pa+(pb-pa)*max(0.0,k-(i+1)*0.012)
        rz=math.radians(float(os.environ.get('S14_LON','-130'))+10.0*k)
        E.rotation_euler=(0,0,rz); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,rz+math.radians(2*k+1))
        C.location=(0.0,-26500.0+1200.0*k,3400.0)
        tg.location=(0.0,0.0,0.0)
elif SHOT=='S15':
    # one passage: the rock leaves along a straight line (SCHEMATIC, not a computed path), Earth stays behind. Leading Lines: dotted path converges on a far point.
    # Rock and path beads are enlarged. 1 unit = 1 km. No text in the render.
    E.location=(0,0,0); CL.location=(0,0,0); A.location=(0,0,0)
    C.data.lens=40; C.data.dof.use_dof=False
    P=make_rock(); objs['P']=P; P.scale=(3200.0,3200.0,3200.0)
    for _m in P.data.materials:
        if _m and _m.use_nodes:
            for _n in _m.node_tree.nodes:
                if _n.type=='BSDF_PRINCIPLED':
                    _n.inputs['Emission Color'].default_value=(0.55,0.50,0.45,1.0); _n.inputs['Emission Strength'].default_value=0.35
    pa=Vector((11000.0,2000.0,500.0)); pb=Vector((21000.0,10000.0,3500.0))
    BE=[make_point(110.0,1.6) for i in range(14)]
    def move(f):
        k=(f-1)/float(NFR-1)
        kk=k
        P.location=pa+(pb-pa)*kk
        ps=3200.0+400.0*k; P.scale=(ps,ps,ps)
        P.rotation_euler=(math.radians(20+90*k),math.radians(10),math.radians(150+40*k))
        for i,b in enumerate(BE):
            t=kk+(i+1)*0.07
            b.location=pa+(pb-pa)*t
            sz=1.7-0.9*(i/13.0)
            b.scale=(sz,sz,sz)
        E.rotation_euler=(0,0,math.radians(4*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(4*k+2))
        w=max(0.0,min(1.0,(k-0.62)/0.38)); w=w*w*(3-2*w)
        c0=Vector((0.0,-33000.0,1200.0)); t0=Vector((3500.0,0.0,600.0))
        C.location=c0+(P.location-c0)*(0.55*w)
        tg.location=t0+(P.location-t0)*w
elif SHOT=='S6':
    # size and shape: the body tumbles about its long axis (length stays constant on screen) above a world-space scale bar of 0.45 km.
    # Bar length = the 450 m lower bound in scene units (1 unit = 1 km). Chip text is added at assembly, not here.
    P=make_rock(); objs['P']=P
    E.location=(30000,60000,-30000); CL.location=E.location; A.location=E.location
    C.data.dof.use_dof=True; C.data.dof.focus_object=P
    C.data.lens=70; C.data.shift_x=0.0; C.data.shift_y=-0.06
    def bar_part(name,loc,dim):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.scale=dim; o.name=name
        m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; n.clear()
        em=n.new('ShaderNodeEmission'); em.inputs['Color'].default_value=(0.85,0.92,1.0,1); em.inputs['Strength'].default_value=2.2
        oo=n.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(em.outputs[0],oo.inputs[0]); o.data.materials.append(m); return o
    BARL=0.45; BZ=-0.21
    bar_part('bar',(0,0.0,BZ),(BARL,0.004,0.004))
    bar_part('tl',(-BARL/2,0.0,BZ),(0.004,0.004,0.035))
    bar_part('tr',(BARL/2,0.0,BZ),(0.004,0.004,0.035))
    bpy.ops.object.light_add(type='AREA', location=(1.4,-0.9,0.5)); G=bpy.context.object
    G.data.energy=6.0; G.data.size=2.0; G.data.color=(0.6,0.7,1.0)
    G.rotation_euler=(Vector((0,0,0))-G.location).to_track_quat('-Z','Y').to_euler()
    def move(f):
        k=(f-1)/float(NFR-1)
        r=1.95-0.30*k
        C.location=(0.0,-r,0.02); tg.location=(0,0,0.02)
        P.rotation_euler=(math.radians(15+75*k),math.radians(0),math.radians(6*math.sin(k*math.pi)))
        E.rotation_euler=(0,0,math.radians(5*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(5*k+2))
elif SHOT=='S6_OLD':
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
        k=(f-1)/float(NFR-1)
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
