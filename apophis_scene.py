import bpy, math, random, sys
from mathutils import Vector
# Usage: blender -b -P scene3.py -- START END SAMPLES OUTPREFIX WIDTH HEIGHT EARTH_JPG CLOUDS_JPG
args=sys.argv[sys.argv.index('--')+1:]
F0=int(args[0]); F1=int(args[1]); SAMP=int(args[2]); OUT=args[3]
WIDTH=int(args[4]); HEIGHT=int(args[5]); EARTH_TEX=args[6]; CLOUD_TEX=args[7]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=SAMP
sc.cycles.use_denoising=True; sc.cycles.threads_mode='AUTO'
sc.render.resolution_x=WIDTH; sc.render.resolution_y=HEIGHT
sc.render.fps=24; sc.frame_start=1; sc.frame_end=360
sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=0.25
try:
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
except Exception: pass
ER=6371.0
D=38000.0
# ---- world: layered star field ----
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
# ---- Earth with clouds ----
bpy.ops.mesh.primitive_uv_sphere_add(radius=ER,segments=128,ring_count=64,location=(0,0,0))
E=bpy.context.object; bpy.ops.object.shade_smooth()
m=bpy.data.materials.new('e'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links
pb=n['Principled BSDF']; pb.inputs['Roughness'].default_value=0.42
t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(EARTH_TEX)
l.new(t.outputs['Color'],pb.inputs['Base Color'])
E.data.materials.append(m)
# cloud layer
bpy.ops.mesh.primitive_uv_sphere_add(radius=ER*1.004,segments=96,ring_count=48,location=(0,0,0))
CL=bpy.context.object; bpy.ops.object.shade_smooth()
cm=bpy.data.materials.new('c'); cm.use_nodes=True; cn=cm.node_tree.nodes; cl=cm.node_tree.links; cn.clear()
ct=cn.new('ShaderNodeTexImage'); ct.image=bpy.data.images.load(CLOUD_TEX)
cpb=cn.new('ShaderNodeBsdfPrincipled'); cpb.inputs['Roughness'].default_value=0.9; cpb.inputs['Base Color'].default_value=(0.82,0.84,0.88,1)
ctr=cn.new('ShaderNodeBsdfTransparent'); cmx=cn.new('ShaderNodeMixShader'); co=cn.new('ShaderNodeOutputMaterial')
cl.new(ct.outputs['Color'],cmx.inputs['Fac']); cl.new(ctr.outputs[0],cmx.inputs[1]); cl.new(cpb.outputs[0],cmx.inputs[2]); cl.new(cmx.outputs[0],co.inputs[0])
CL.data.materials.append(cm)
# atmosphere shell: thinner, brighter rim
bpy.ops.mesh.primitive_uv_sphere_add(radius=ER*1.014,segments=96,ring_count=48,location=(0,0,0))
A=bpy.context.object; bpy.ops.object.shade_smooth()
am=bpy.data.materials.new('a'); am.use_nodes=True; an=am.node_tree.nodes; al=am.node_tree.links; an.clear()
lw=an.new('ShaderNodeFresnel'); lw.inputs['IOR'].default_value=1.45
pw=an.new('ShaderNodeMath'); pw.operation='POWER'; pw.inputs[1].default_value=3.2
em=an.new('ShaderNodeEmission'); em.inputs['Color'].default_value=(0.25,0.55,1,1); em.inputs['Strength'].default_value=3.0
tr=an.new('ShaderNodeBsdfTransparent'); mx=an.new('ShaderNodeMixShader'); o=an.new('ShaderNodeOutputMaterial')
al.new(lw.outputs[0],pw.inputs[0]); al.new(pw.outputs[0],mx.inputs['Fac']); al.new(tr.outputs[0],mx.inputs[1]); al.new(em.outputs[0],mx.inputs[2]); al.new(mx.outputs[0],o.inputs[0])
A.data.materials.append(am)
# ---- Apophis: cratered elongated rock ~450 x 340 m ----
random.seed(4)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7,radius=0.17,location=(0,0,0))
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
bp=pn.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=1.0; bp.inputs['Distance'].default_value=0.1
vf=pn.new('ShaderNodeTexVoronoi'); vf.feature='F1'; vf.inputs['Scale'].default_value=3.2
cr1=pn.new('ShaderNodeValToRGB'); cr1.color_ramp.elements[0].position=0.24; cr1.color_ramp.elements[0].color=(0.05,0.05,0.05,1); cr1.color_ramp.elements[1].position=0.55; cr1.color_ramp.elements[1].color=(0.85,0.85,0.85,1); cr1.color_ramp.interpolation='EASE'
bp2=pn.new('ShaderNodeBump'); bp2.inputs['Strength'].default_value=0.75; bp2.inputs['Distance'].default_value=0.06
vf2=pn.new('ShaderNodeTexVoronoi'); vf2.feature='F1'; vf2.inputs['Scale'].default_value=12
cr2=pn.new('ShaderNodeValToRGB'); cr2.color_ramp.elements[0].position=0.33; cr2.color_ramp.elements[0].color=(0.1,0.1,0.1,1); cr2.color_ramp.elements[1].position=0.46; cr2.color_ramp.elements[1].color=(1,1,1,1); cr2.color_ramp.interpolation='EASE'
bp3=pn.new('ShaderNodeBump'); bp3.inputs['Strength'].default_value=0.9; bp3.inputs['Distance'].default_value=0.03
nn2=pn.new('ShaderNodeTexNoise'); nn2.inputs['Scale'].default_value=60; nn2.inputs['Detail'].default_value=8; nn2.inputs['Roughness'].default_value=0.8
bp4=pn.new('ShaderNodeBump'); bp4.inputs['Strength'].default_value=0.8; bp4.inputs['Distance'].default_value=0.015
vf3=pn.new('ShaderNodeTexVoronoi'); vf3.feature='F1'; vf3.inputs['Scale'].default_value=2.2
cr3=pn.new('ShaderNodeValToRGB'); cr3.color_ramp.elements[0].position=0.18; cr3.color_ramp.elements[0].color=(0.05,0.05,0.05,1); cr3.color_ramp.elements[1].position=0.60; cr3.color_ramp.elements[1].color=(0.85,0.85,0.85,1); cr3.color_ramp.interpolation='EASE'
bp5=pn.new('ShaderNodeBump'); bp5.inputs['Strength'].default_value=0.85; bp5.inputs['Distance'].default_value=0.10
pl.new(tco.outputs['Object'],nn.inputs['Vector']); pl.new(nn.outputs['Fac'],rr.inputs['Fac']); pl.new(rr.outputs[0],pp.inputs['Base Color'])
pl.new(nn.outputs['Fac'],bp.inputs['Height']); pl.new(bp.outputs[0],bp2.inputs['Normal'])
pl.new(tco.outputs['Object'],vf.inputs['Vector']); pl.new(vf.outputs['Distance'],cr1.inputs['Fac']); pl.new(cr1.outputs[0],bp2.inputs['Height'])
pl.new(tco.outputs['Object'],vf2.inputs['Vector']); pl.new(vf2.outputs['Distance'],cr2.inputs['Fac']); pl.new(cr2.outputs[0],bp3.inputs['Height'])
pl.new(tco.outputs['Object'],nn2.inputs['Vector']); pl.new(nn2.outputs['Fac'],bp4.inputs['Height']); pl.new(bp3.outputs[0],bp4.inputs['Normal']); pl.new(tco.outputs['Object'],vf3.inputs['Vector']); pl.new(vf3.outputs['Distance'],cr3.inputs['Fac']); pl.new(cr3.outputs[0],bp5.inputs['Height']); pl.new(bp4.outputs[0],bp5.inputs['Normal']); pl.new(bp5.outputs[0],pp.inputs['Normal']); P.data.materials.append(pm)
# ---- layout ----
E.location=(4200,D*0.97,-11800); A.location=E.location; CL.location=E.location
bpy.ops.object.light_add(type='SUN',location=(0,0,0)); S=bpy.context.object
S.data.energy=7.5; S.data.angle=math.radians(2.0)
sq=Vector((0.85,0.15,-0.40)).to_track_quat('-Z','Y'); S.rotation_euler=sq.to_euler()
sundir=-(sq@Vector((0,0,-1)))
# visible sun disc
bpy.ops.mesh.primitive_uv_sphere_add(radius=900,segments=32,ring_count=16,location=sundir*160000)
SD=bpy.context.object
sm=bpy.data.materials.new('s'); sm.use_nodes=True; sn=sm.node_tree.nodes; sn.clear()
se=sn.new('ShaderNodeEmission'); se.inputs['Color'].default_value=(1,0.98,0.94,1); se.inputs['Strength'].default_value=20000
so=sn.new('ShaderNodeOutputMaterial'); sm.node_tree.links.new(se.outputs[0],so.inputs[0])
SD.data.materials.append(sm)
# earthshine fill
bpy.ops.object.light_add(type='AREA',location=(E.location.x*0.6,E.location.y*0.6,E.location.z*0.6)); F=bpy.context.object
F.data.energy=2.5e10; F.data.size=9000; F.data.color=(0.45,0.65,1.0)
F.rotation_euler=(Vector((0,0,0))-F.location).to_track_quat('-Z','Y').to_euler()
# ---- camera ----
bpy.ops.object.camera_add(); C=bpy.context.object; sc.camera=C
C.data.lens=70; C.data.shift_x=0.02; C.data.shift_y=-0.03; C.data.dof.use_dof=True; C.data.dof.focus_object=P; C.data.dof.aperture_fstop=20; C.data.clip_start=0.01; C.data.clip_end=400000
tg=bpy.data.objects.new('tg',None); sc.collection.objects.link(tg)
cn=C.constraints.new('TRACK_TO'); cn.target=tg; cn.track_axis='TRACK_NEGATIVE_Z'; cn.up_axis='UP_Y'
def cam(f):
    k=(f-1)/359.0
    ang=math.radians(-7+10*k); r=2.0-0.5*k
    C.location=(r*math.sin(ang), -r*math.cos(ang), 0.10+0.08*k)
    tg.location=(0.0,0,0.0)
def rot(f):
    k=(f-1)/359.0
    P.rotation_euler=(math.radians(20+60*k),math.radians(10),math.radians(40+110*k))
    E.rotation_euler=(0,0,math.radians(8*k)); A.rotation_euler=E.rotation_euler; CL.rotation_euler=(0,0,math.radians(8*k+3))
# ---- compositor: glare + dispersion ----
sc.use_nodes=True
cn2=sc.node_tree; cn2.nodes.clear()
rl=cn2.nodes.new('CompositorNodeRLayers')
g1=cn2.nodes.new('CompositorNodeGlare'); g1.glare_type='FOG_GLOW'; g1.quality='HIGH'; g1.threshold=1.2; g1.size=7; g1.mix=0
g2=cn2.nodes.new('CompositorNodeGlare'); g2.glare_type='STREAKS'; g2.quality='HIGH'; g2.threshold=3.0; g2.streaks=6; g2.angle_offset=0.4; g2.fade=0.93; g2.mix=0
ld=cn2.nodes.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value=0.008
cp=cn2.nodes.new('CompositorNodeComposite')
cn2.links.new(rl.outputs['Image'],g1.inputs['Image']); cn2.links.new(g1.outputs['Image'],g2.inputs['Image'])
cn2.links.new(g2.outputs['Image'],ld.inputs['Image']); cn2.links.new(ld.outputs['Image'],cp.inputs['Image'])
for f in range(F0,F1+1):
    sc.frame_set(f); cam(f); rot(f)
    bpy.context.view_layer.update()
    sc.render.filepath=f'{OUT}{f:04d}.png'
    bpy.ops.render.render(write_still=True)
