import bpy, sys, os, math
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SHOT=argv[0]; FRAMES=int(argv[1]); OUT=argv[2]
W=int(argv[3]) if len(argv)>3 else 1080; H=int(argv[4]) if len(argv)>4 else 1920
SAMPLES=int(argv[5]) if len(argv)>5 else 24
START=int(argv[6]) if len(argv)>6 else 1; END=int(argv[7]) if len(argv)>7 else FRAMES   # optional chunk range; keyframes still span 1..FRAMES
sys.argv=['blender','--','%s'%SHOT,'1','/tmp/_skip',str(W),str(H),'1']
os.environ['SKIP_RENDER']='1'
_here=os.path.dirname(os.path.abspath(__file__))
_cand=[os.path.join(_here,'ocean_lp.py'),'/downloads/ocean_lp.py','/tmp/bl/ocean_lp.py']
_scr=next((c for c in _cand if os.path.exists(c)), None)
if _scr is None: raise SystemExit('ocean_lp.py not found next to ocean_motion.py')
print('scene script:',_scr)
src=open(_scr).read()
g={'__name__':'__main__'}
exec(compile(src,'ocean_lp.py','exec'), g)
sc=bpy.context.scene
cam=sc.camera; tgt=[o for o in bpy.data.objects if o.type=='EMPTY' and o.name.startswith('T')][0]
p0=Vector(cam.location); t1=Vector(tgt.location)
push=(t1-p0).normalized()*( (t1-p0).length*0.10 )   # 10% closer across the shot
sc.frame_start=1; sc.frame_end=FRAMES
# camera push + slight rise
for f,frac in ((1,0.0),(FRAMES,1.0)):
    sc.frame_set(f)
    cam.location = p0 + push*frac + Vector((0,0,0.035*frac))
    cam.keyframe_insert('location', frame=f)
# target drift, so it is not a pure dolly
for f,frac in ((1,0.0),(FRAMES,1.0)):
    tgt.location = t1 + Vector((0.05*frac,0,0.02*frac))
    tgt.keyframe_insert('location', frame=f)
# drifting particles: slide the snow field and add a slow rise
snow=bpy.data.objects.get('snow')
if snow:
    s0=Vector(snow.location)
    for f,frac in ((1,0.0),(FRAMES,1.0)):
        snow.location = s0 + Vector((0.30*frac,0.12*frac,0.55*frac))
        snow.keyframe_insert('location', frame=f)
# pulsing lure: every light whose colour is greenish pulses; shafts breathe slowly
for L in [o for o in bpy.data.objects if o.type=='LIGHT']:
    e=L.data.energy; col=L.data.color
    if col[1] > col[0] and col[1] > 0.8 and col[2] < col[1] and e < 60:   # the lure only
        for f,mult in ((1,0.55),(FRAMES*0.25,1.25),(FRAMES*0.5,0.6),(FRAMES*0.75,1.3),(FRAMES,0.6)):
            L.data.energy=e*mult; L.data.keyframe_insert('energy', frame=f)
    else:                                                          # ambient shafts breathe
        for f,mult in ((1,1.0),(FRAMES*0.5,1.05),(FRAMES,1.0)):
            L.data.energy=e*mult; L.data.keyframe_insert('energy', frame=f)
# idle body motion: everything that is a creature mesh bobs a hair
for ob in list(bpy.data.objects):
    if ob.type=='MESH' and ob.name not in ('snow','water','Plane') and not ob.name.startswith('Plane'):
        b=Vector(ob.location); amp=0.012
        for f,frac in ((1,0.0),(FRAMES*0.5,1.0),(FRAMES,0.0)):
            ob.location = b + Vector((0,0,amp*math.sin(frac*math.pi)))
            ob.keyframe_insert('location', frame=f)
sc.render.resolution_x=W; sc.render.resolution_y=H
sc.cycles.samples=SAMPLES
sc.frame_start=START; sc.frame_end=END
sc.render.filepath=OUT
sc.render.image_settings.file_format='PNG'
bpy.ops.render.render(animation=True)
print('ANIM DONE', OUT)
