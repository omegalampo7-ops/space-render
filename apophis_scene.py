import bpy, math, random, sys
from mathutils import Vector
# Usage: blender -b -P apophis_scene.py -- START END SAMPLES OUTPREFIX WIDTH HEIGHT EARTH_JPG
args=sys.argv[sys.argv.index('--')+1:]
F0=int(args[0]); F1=int(args[1]); SAMP=int(args[2]); OUT=args[3]
WIDTH=int(args[4]); HEIGHT=int(args[5]); EARTH_TEX=args[6]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=SAMP
sc.cycles.use_denoising=True; sc.cycles.threads_mode='AUTO'
sc.render.resolution_x=WIDTH; sc.render.resolution_y=HEIGHT
sc.render.fps=24; sc.frame_start=1; sc.frame_end=360
sc.view_settings.view_transform='Filmic' if 'Filmic' in [v.identifier for v in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'AgX'
# units: 1 unit = 1 km
ER=6371.0
D=38000.0   # Apophis to Earth centre at closest approach (JPL/NASA)
# world: stars
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
nt=w.node_tree; nt.nodes.clear()
bg=nt.nodes.new('ShaderNodeBackground'); out=nt.nodes.new('ShaderNodeOutputWorld')
tc=nt.nodes.new('ShaderNodeTexCoord'); vo=nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=70
lt=nt.nodes.new('ShaderNodeMath'); lt.operation='LESS_THAN'; lt.inputs[1].default_value=0.03
nt.links.new(tc.outputs['Generated'],vo.inputs['Vector']); nt.links.new(vo.outputs['Distance'],lt.inputs[0])
nt.links.new(lt.outputs[0],bg.inputs['Strength']); bg.inputs['Color'].default_value=(0.85,0.9,1,1)
nt.links.new(bg.outputs[0],out.inputs[0])
# Earth
bpy.ops.mesh.primitive_uv_sphere_add(radius=ER,segments=128,ring_count=64,location=(0,0,0))
E=bpy.context.object; bpy.ops.object.shade_smooth()
m=bpy.data.materials.new('e'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links
pb=n['Principled BSDF']; t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(EARTH_TEX)
l.new(t.outputs['Color'],pb.inputs['Base Color']); pb.inputs['Roughness'].default_value=0.55
# gloss on ocean: use inverse of green-ish? keep simple
E.data.materials.append(m)
# atmosphere shell
bpy.ops.mesh.primitive_uv_sphere_add(radius=ER*1.012,segments=96,ring_count=48,location=(0,0,0))
A=bpy.context.object; bpy.ops.object.shade_smooth()
am=bpy.data.materials.new('a'); am.use_nodes=True; an=am.node_tree.nodes; al=am.node_tree.links; an.clear()
lw=an.new('ShaderNodeFresnel'); lw.inputs['IOR'].default_value=1.6
pw=an.new('ShaderNodeMath'); pw.operation='POWER'; pw.inputs[1].default_value=2.2
em=an.new('ShaderNodeEmission'); em.inputs['Color'].default_value=(0.3,0.6,1,1); em.inputs['Strength'].default_value=2.5
tr=an.new('ShaderNodeBsdfTransparent'); mx=an.new('ShaderNodeMixShader'); o=an.new('ShaderNodeOutputMaterial')
al.new(lw.outputs[0],pw.inputs[0]); al.new(pw.outputs[0],mx.inputs['Fac']); al.new(tr.outputs[0],mx.inputs[1]); al.new(em.outputs[0],mx.inputs[2]); al.new(mx.outputs[0],o.inputs[0])
A.data.materials.append(am)
# Apophis: elongated bilobed, ~450 x 340 m
random.seed(4)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7,radius=0.17,location=(0,0,0))
P=bpy.context.object; bpy.ops.object.shade_smooth()
P.scale=(1.75,0.8,0.85)
tx=bpy.data.textures.new('d1','CLOUDS'); tx.noise_scale=0.9; tx.noise_depth=4
d1=P.modifiers.new('d1','DISPLACE'); d1.texture=tx; d1.strength=0.05
tx2=bpy.data.textures.new('d2','VORONOI'); tx2.noise_scale=0.55
d2=P.modifiers.new('d2','DISPLACE'); d2.texture=tx2; d2.strength=-0.02
pm=bpy.data.materials.new('p'); pm.use_nodes=True; pn=pm.node_tree.nodes; pl=pm.node_tree.links
pp=pn['Principled BSDF']; pp.inputs['Roughness'].default_value=0.95
tco=pn.new('ShaderNodeTexCoord'); nn=pn.new('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value=14; nn.inputs['Detail'].default_value=12
rr=pn.new('ShaderNodeValToRGB'); rr.color_ramp.elements[0].color=(0.06,0.05,0.045,1); rr.color_ramp.elements[1].color=(0.30,0.26,0.21,1)
bp=pn.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=1.0
pl.new(tco.outputs['Object'],nn.inputs['Vector']); pl.new(nn.outputs['Fac'],rr.inputs['Fac']); pl.new(rr.outputs[0],pp.inputs['Base Color'])
pl.new(nn.outputs['Fac'],bp.inputs['Height']); pl.new(bp.outputs[0],pp.inputs['Normal'])
P.data.materials.append(pm)
# Earth placed relative: asteroid at origin, Earth far in -Y/-Z so it fills lower background
E.location=(3500,D*0.97,-8200); A.location=E.location
Ctr=Vector(E.location)
# sun
bpy.ops.object.light_add(type='SUN',location=(0,0,0)); S=bpy.context.object
S.data.energy=4.0; S.data.angle=math.radians(4)
S.rotation_euler=Vector((0.8,0.5,-0.3)).to_track_quat('-Z','Y').to_euler()
# earthshine fill from Earth direction
bpy.ops.object.light_add(type='AREA',location=(E.location.x*0.6,E.location.y*0.6,E.location.z*0.6)); F=bpy.context.object
F.data.energy=2.5e10; F.data.size=9000; F.data.color=(0.45,0.65,1.0)
F.rotation_euler=(Vector((0,0,0))-F.location).to_track_quat('-Z','Y').to_euler()
# camera orbit around asteroid at ~0.9 km
bpy.ops.object.camera_add(); C=bpy.context.object; sc.camera=C
C.data.lens=70; C.data.shift_x=0.1; C.data.shift_y=-0.06; C.data.dof.use_dof=True; C.data.dof.focus_object=P; C.data.dof.aperture_fstop=9; C.data.clip_start=0.01; C.data.clip_end=200000
tg=bpy.data.objects.new('tg',None); sc.collection.objects.link(tg)
cn=C.constraints.new('TRACK_TO'); cn.target=tg; cn.track_axis='TRACK_NEGATIVE_Z'; cn.up_axis='UP_Y'
def cam(f):
    k=(f-1)/359.0
    ang=math.radians(-7+10*k); r=2.4-0.6*k
    C.location=(r*math.sin(ang), -r*math.cos(ang), 0.10+0.08*k)
    tg.location=(0.0,0,0.0)
def rot(f):
    k=(f-1)/359.0
    P.rotation_euler=(math.radians(20+60*k),math.radians(10),math.radians(40+110*k))
    E.rotation_euler=(0,0,math.radians(8*k)); A.rotation_euler=E.rotation_euler
frames=range(F0,F1+1)
for f in frames:
    sc.frame_set(f); cam(f); rot(f)
    bpy.context.view_layer.update()
    sc.render.filepath=f'{OUT}{f:04d}.png'
    bpy.ops.render.render(write_still=True)
