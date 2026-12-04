# ocean_motion_anim.py - articulated motion pass for the ocean shorts.
# Sits next to ocean_lp.py (exec'd below). Same invocation as ocean_motion.py:
#   blender -b --factory-startup -P ocean_motion_anim.py -- SHOT TOTAL OUTPREFIX W H SAMPLES [START END]
# Phase convention: k=(f-1)/(TOTAL-1). Every animated channel is keyframed on
# every integer frame 1..TOTAL from an analytic function of (k, TOTAL), so any
# [START,END] chunk renders identical pixels to the full pass.
import bpy, sys, os, math
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SHOT=argv[0]; TOTAL=int(argv[1]); OUT=argv[2]
W=int(argv[3]) if len(argv)>3 else 1080; H=int(argv[4]) if len(argv)>4 else 1920
SAMPLES=int(argv[5]) if len(argv)>5 else 24
START=int(argv[6]) if len(argv)>6 else 1; END=int(argv[7]) if len(argv)>7 else TOTAL
sys.argv=['blender','--','%s'%SHOT,'1','/tmp/_skip',str(W),str(H),'1']
os.environ['SKIP_RENDER']='1'
_here=os.path.dirname(os.path.abspath(__file__))
_cand=[os.path.join(_here,'ocean_lp.py'),'/downloads/ocean_lp.py','/tmp/bl/ocean_lp.py']
_scr=next((c for c in _cand if os.path.exists(c)), None)
if _scr is None: raise SystemExit('ocean_lp.py not found next to ocean_motion_anim.py')
print('scene script:',_scr)
src=open(_scr).read()
g={'__name__':'__main__'}
exec(compile(src,'ocean_lp.py','exec'), g)
sc=bpy.context.scene
bpy.context.view_layer.update()

# ---------------- articulation helpers ----------------
def wc(ob):
    c=Vector((0,0,0))
    for v in ob.data.vertices: c += ob.matrix_world @ v.co
    return c/len(ob.data.vertices)

def empty(name, loc):
    e=bpy.data.objects.new(name, None); sc.collection.objects.link(e)
    e.location=loc; e.empty_display_size=0.05; return e

def attach(ob, e):
    bpy.context.view_layer.update()
    ob.parent=e
    ob.matrix_parent_inverse=e.matrix_world.inverted()

def key_rot(e, axis, amp, cycles, phase):
    idx='XYZ'.index(axis); e.rotation_mode='XYZ'
    for f in range(1, TOTAL+1):
        k=(f-1)/(TOTAL-1) if TOTAL>1 else 0.0
        e.rotation_euler[idx]=math.radians(amp)*math.sin(2*math.pi*(cycles*k+phase))
        e.keyframe_insert('rotation_euler', index=idx, frame=f)

def key_axis(e, axis_vec, amp, cycles, phase):
    e.rotation_mode='AXIS_ANGLE'
    ax=Vector(axis_vec).normalized()
    e.rotation_axis_angle=(0.0, ax.x, ax.y, ax.z)
    for f in range(1, TOTAL+1):
        k=(f-1)/(TOTAL-1) if TOTAL>1 else 0.0
        e.rotation_axis_angle[0]=math.radians(amp)*math.sin(2*math.pi*(cycles*k+phase))
        e.keyframe_insert('rotation_axis_angle', index=0, frame=f)

def key_scale(ob, amp, cycles, phase, z_extra=0.0):
    for f in range(1, TOTAL+1):
        k=(f-1)/(TOTAL-1) if TOTAL>1 else 0.0
        s=1.0+amp*math.sin(2*math.pi*(cycles*k+phase))
        ob.scale=(s,s,s*(1.0+z_extra))
        ob.keyframe_insert('scale', frame=f)

def bymat(name):
    out=[]
    for o in bpy.data.objects:
        if o.type=='MESH' and o.data.materials and len(o.data.materials):
            if o.data.materials[0].name.split('.')[0]==name: out.append(o)
    return out

def named(base, n):
    return bpy.data.objects.get(base if n==0 else '%s.%03d'%(base,n))

# ---------------- SHOT 1: anglerfish ----------------
def art_s1():
    rig=empty('rig_body',(0,0,0))
    body=bpy.data.objects.get('body')
    if body: attach(body, rig)
    up=bpy.data.objects.get('upjaw'); lo=bpy.data.objects.get('lojaw')
    hu=empty('hinge_up',(-0.42,0.0,0.20)); hl=empty('hinge_lo',(-0.40,0.0,-0.06))
    if up: attach(up,hu)
    if lo: attach(lo,hl)
    nu=nl=0
    for ob in bymat('tooth'):
        c=wc(ob)
        if c.z>0: attach(ob,hu); nu+=1
        else: attach(ob,hl); nl+=1
    fins=bymat('fin'); tail=[]
    for ob in fins:
        c=wc(ob)
        if c.x>0.9: tail.append(ob); continue
        s=1 if c.y>0 else -1
        h=empty('hinge_pec%d'%s,(0.10,s*0.24,-0.06)); attach(ob,h); attach(h,rig)
        key_rot(h,'Y',9.0,3.0,0.0 if s>0 else 0.5)
    if tail:
        ht=empty('hinge_tail',(1.00,0.0,0.0))
        for ob in tail: attach(ob,ht)
        attach(ht,rig); key_rot(ht,'Z',11.0,2.0,0.0)
    # lure: illicium rod + glowing esca + its point light, swinging from the head
    hlure=empty('hinge_lure',(-0.05,0.0,0.40))
    lure=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('rod')]
    lure+=bymat('lure')
    best=None
    for L in [o for o in bpy.data.objects if o.type=='LIGHT' and o.data.type=='POINT']:
        d=(L.location-Vector((-0.76,0.0,0.72))).length
        if best is None or d<best[0]: best=(d,L)
    if best and best[0]<0.25: lure.append(best[1])
    for ob in lure: attach(ob,hlure)
    attach(hlure,rig); key_rot(hlure,'Y',7.0,1.5,0.0)
    attach(hu,rig); attach(hl,rig)
    key_rot(hu,'X',-7.0,2.0,0.00)
    key_rot(hl,'X', 9.0,2.0,0.12)
    key_rot(rig,'Z',2.2,1.0,0.00)
    key_rot(rig,'Y',1.6,1.0,0.25)
    print('ART S1 teeth upper=%d lower=%d fins=%d tail=%d lure=%d'%(nu,nl,len(fins)-len(tail),len(tail),len(lure)))

# ---------------- SHOT 2: dumbo octopus ----------------
def art_s2():
    mant=bpy.data.objects.get('mantle')
    if mant: key_scale(mant,0.05,2.0,0.0,z_extra=0.02)
    for ob in [o for o in bpy.data.objects if o.type=='MESH' and o.name.split('.')[0]=='ear']:
        c=wc(ob); s=1 if c.x>0 else -1
        h=empty('hinge_ear%d'%s,(s*0.25,0.0,0.30)); attach(ob,h)
        key_rot(h,'Y',12.0*s,2.0,0.0 if s>0 else 0.5)
    na=0
    for i in range(8):
        a=2*math.pi*i/8 + 0.2
        base=Vector((0.18*math.cos(a),0.18*math.sin(a),-0.08))
        mid =Vector((0.28*math.cos(a),0.28*math.sin(a),-0.28))
        axis=(-math.sin(a),math.cos(a),0.0)
        hip=empty('hip_arm%d'%i,base); knee=empty('knee_arm%d'%i,mid)
        a1=named('arm',i); a2=named('arm2',i); web=named('web',i)
        if a1: attach(a1,hip); na+=1
        if a2: attach(a2,knee)
        if web: attach(web,hip)
        attach(knee,hip)
        ph=i/8.0
        key_axis(hip,axis,7.0,2.0,ph)
        key_axis(knee,axis,5.0,2.0,ph+0.15)
    print('ART S2 arms=%d'%na)

# ---------------- SHOT 3: giant isopod ----------------
def art_s3():
    nl=0
    for i in range(7):
        x=-0.72+i*0.235
        for s in (1,-1):
            n=2*i+(0 if s>0 else 1)
            p0=Vector((x,s*0.20,0.02)); p1=Vector((x+0.06,s*0.32,-0.30))
            hip=empty('hip_leg%d_%d'%(i,s),p0); knee=empty('knee_leg%d_%d'%(i,s),p1)
            l1=named('leg',n); l2=named('leg2',n)
            if l1: attach(l1,hip); nl+=1
            if l2: attach(l2,knee)
            attach(knee,hip)
            ph=0.0 if ((i+(0 if s>0 else 1))%2==0) else 0.5
            key_rot(hip,'X',7.0,3.0,ph)
            key_rot(knee,'X',-4.0,3.0,ph)
    rods=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('rod')]
    for ob in rods:
        c=wc(ob); s=1 if c.y>0 else -1
        h=empty('hinge_ant%d'%s,(-1.10,s*0.10,0.06)); attach(ob,h)
        key_rot(h,'Z',6.0,2.0,0.0 if s>0 else 0.5)
    print('ART S3 legs=%d antennae=%d'%(nl,len(rods)))

# ---------------- SHOT 4: three points of light ----------------
def art_s4():
    Ls=[o for o in bpy.data.objects if o.type=='LIGHT' and o.data.type=='POINT']
    gl=[o for o in bpy.data.objects if o.type=='MESH' and o.data.materials and o.data.materials[0].name.split('.')[0] in ('gl','gl2')]
    gl.sort(key=lambda o:o.location.x)
    for n,ob in enumerate(gl):
        near=None
        for L in Ls:
            d=(L.location-ob.location).length
            if near is None or d<near[0]: near=(d,L)
        L=near[1] if near else None
        ob.scale=ob.scale*1.8
        b=Vector(ob.location); bl=Vector(L.location) if L else None
        e0=L.data.energy if L else 0.0
        for f in range(1, TOTAL+1):
            k=(f-1)/(TOTAL-1) if TOTAL>1 else 0.0
            off=Vector((0.10*math.sin(2*math.pi*(0.6*k+n/3.0)),0.05*math.sin(2*math.pi*(0.45*k+n/2.0)),0.04*math.sin(2*math.pi*(0.8*k+n/4.0))))
            ob.location=b+off; ob.keyframe_insert('location', frame=f)
            if L:
                L.location=bl+off; L.keyframe_insert('location', frame=f)
                L.data.energy=e0*(0.85+0.35*(0.5+0.5*math.sin(2*math.pi*(1.5*k+n/3.0))))
                L.data.keyframe_insert('energy', frame=f)
    print('ART S4 lights=%d escas=%d'%(len(Ls),len(gl)))

# ---------------- look: particles stop reading as stars, water stops washing grey-blue ----------------
def look_fix():
    sn=bpy.data.objects.get('snow')
    if sn:
        vs=sn.data.vertices
        for i in range(0,len(vs)-5,6):
            grp=[vs[i+j].co.copy() for j in range(6)]
            c=Vector((0,0,0))
            for q in grp: c+=q
            c=c/6.0
            for j in range(6): vs[i+j].co=c+(grp[j]-c)*0.45
        sn.data.update()
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        base=m.name.split('.')[0]
        if base=='snowm':
            b=m.node_tree.nodes.get('Principled BSDF')
            if b:
                b.inputs['Emission Strength'].default_value=0.22
                b.inputs['Emission Color'].default_value=(0.55,0.70,0.85,1)
                b.inputs['Base Color'].default_value=(0.55,0.65,0.72,1)
        if base=='water':
            for n in m.node_tree.nodes:
                if n.type=='PRINCIPLED_VOLUME':
                    n.inputs['Density'].default_value*=0.75
                    col=n.inputs['Color'].default_value
                    n.inputs['Color'].default_value=(col[0]*0.45,col[1]*0.45,col[2]*0.45,1)
    w=sc.world
    if w is None:
        w=bpy.data.worlds.new('World'); sc.world=w
    w.use_nodes=True
    bg=w.node_tree.nodes.get('Background')
    if bg:
        bg.inputs['Color'].default_value=(0.004,0.007,0.012,1)
        bg.inputs['Strength'].default_value=1.0
    for L in [o for o in bpy.data.objects if o.type=='LIGHT' and o.data.type=='SPOT']:
        L.data.energy*=0.55
        ad=L.data.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                if fc.data_path=='energy':
                    for kp in fc.keyframe_points:
                        kp.co[1]*=0.55; kp.handle_left[1]*=0.55; kp.handle_right[1]*=0.55
    print('LOOK particles 0.45 size / emission 0.22, water 0.45 colour / 0.75 density, shafts 0.55, world 0.004')
{'S1':art_s1,'S2':art_s2,'S3':art_s3,'S4':art_s4}[SHOT]()
look_fix()

# ---------------- camera: push + rise + slow lateral drift ----------------
cam=sc.camera
tgt=[o for o in bpy.data.objects if o.type=='EMPTY' and o.name.startswith('T')][0]
p0=Vector(cam.location); t1=Vector(tgt.location)
push=(t1-p0).normalized()*((t1-p0).length*0.10)
for f in range(1, TOTAL+1):
    k=(f-1)/(TOTAL-1) if TOTAL>1 else 0.0
    cam.location = p0 + push*k + Vector((0.06*math.sin(2*math.pi*0.5*k),0,0.035*k))
    cam.keyframe_insert('location', frame=f)
for f,frac in ((1,0.0),(TOTAL,1.0)):
    tgt.location = t1 + Vector((0.05*frac,0,0.02*frac))
    tgt.keyframe_insert('location', frame=f)

sc.render.resolution_x=W; sc.render.resolution_y=H
sc.cycles.samples=SAMPLES
sc.frame_start=START; sc.frame_end=END
sc.render.filepath=OUT
sc.render.image_settings.file_format='PNG'
bpy.ops.render.render(animation=True)
print('ANIM DONE', OUT)
