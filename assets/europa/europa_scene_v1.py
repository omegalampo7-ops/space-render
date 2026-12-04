import bpy, math, sys, os, random
from mathutils import Vector

# Usage: blender -b -P europa_shots.py -- SHOT F0 F1 SAMPLES OUTPREFIX W H EUROPA_JPG [EARTH_JPG]
# SHOT in S1..S12. Europa long, 12 shots aligned to the 17 narration lines.
# 24 fps. Per-shot frame counts below. Every shot moves through its whole length.

a = sys.argv[sys.argv.index('--') + 1:]
SHOT = a[0]; F0 = int(a[1]); F1 = int(a[2]); SAMP = int(a[3]); OUT = a[4]
W = int(a[5]); H = int(a[6]); EUROPA_TEX = a[7]
EARTH_TEX = a[8] if len(a) > 8 else ''
NF = {'S1': 359, 'S2': 286, 'S3': 162, 'S4': 204, 'S5': 224, 'S6': 265,
      'S7': 264, 'S8': 223, 'S9': 209, 'S10': 246, 'S11': 242, 'S12': 289, 'S13': 266}

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMP
sc.cycles.use_denoising = True; sc.cycles.threads_mode = 'AUTO'
sc.render.resolution_x = W; sc.render.resolution_y = H
sc.render.fps = 24; sc.frame_start = 1; sc.frame_end = NF[SHOT]
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.25
try:
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass

ER = 1560.0  # Europa radius, km

# ---------------- world: layered stars ----------------
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
bg = nt.nodes.new('ShaderNodeBackground'); out = nt.nodes.new('ShaderNodeOutputWorld')
tc = nt.nodes.new('ShaderNodeTexCoord')
v1 = nt.nodes.new('ShaderNodeTexVoronoi'); v1.inputs['Scale'].default_value = 70
m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'LESS_THAN'; m1.inputs[1].default_value = 0.035
v2 = nt.nodes.new('ShaderNodeTexVoronoi'); v2.inputs['Scale'].default_value = 260
m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'LESS_THAN'; m2.inputs[1].default_value = 0.012
m2b = nt.nodes.new('ShaderNodeMath'); m2b.operation = 'MULTIPLY'; m2b.inputs[1].default_value = 4.0
ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'
nt.links.new(tc.outputs['Generated'], v1.inputs['Vector'])
nt.links.new(v1.outputs['Distance'], m1.inputs[0])
nt.links.new(tc.outputs['Generated'], v2.inputs['Vector'])
nt.links.new(v2.outputs['Distance'], m2.inputs[0])
nt.links.new(m2.outputs[0], m2b.inputs[0])
nt.links.new(m1.outputs[0], ad.inputs[0]); nt.links.new(m2b.outputs[0], ad.inputs[1])
nt.links.new(ad.outputs[0], bg.inputs['Strength'])
bg.inputs['Color'].default_value = (0.85, 0.9, 1, 1)
nt.links.new(bg.outputs[0], out.inputs[0])

# ---------------- sun ----------------
bpy.ops.object.light_add(type='SUN'); S = bpy.context.object
S.data.angle = math.radians(1.4)
SUNV = {'S1': (0.9, 0.25, -0.35), 'S2': (0.8, -0.45, -0.30), 'S3': (0.95, -0.10, -0.22),
        'S4': (0.6, -0.75, -0.25), 'S5': (0.85, 0.30, -0.35), 'S6': (0.9, -0.20, -0.30),
        'S7': (0.9, -0.20, -0.30), 'S8': (0.75, 0.45, -0.30), 'S9': (0.95, -0.05, -0.18),
        'S10': (0.2, -1.0, -0.15), 'S11': (0.3, -1.0, -0.10), 'S12': (0.95, -0.10, -0.20), 'S13': (0.9, 0.2, -0.25)}[SHOT]
SUN_E = {'S3': 9.0, 'S9': 9.5, 'S12': 9.0}.get(SHOT, 7.5)
sq = Vector(SUNV).to_track_quat('-Z', 'Y'); S.rotation_euler = sq.to_euler()
sundir = -(sq @ Vector((0, 0, -1))).normalized()
S.data.energy = SUN_E

# ---------------- materials ----------------
def europa_mat(rough=0.58, tint=(0.92, 0.87, 0.78)):
    m = bpy.data.materials.new('euro'); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links
    pb = n['Principled BSDF']
    pb.inputs['Roughness'].default_value = rough
    t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(EUROPA_TEX)
    mx = n.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 0.85
    mx.inputs['Color2'].default_value = (tint[0], tint[1], tint[2], 1)
    l.new(t.outputs['Color'], mx.inputs['Color1'])
    l.new(mx.outputs[0], pb.inputs['Base Color'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.02
    l.new(t.outputs['Color'], bp.inputs['Height']); l.new(bp.outputs[0], pb.inputs['Normal'])
    return m

def jupiter_mat():
    m = bpy.data.materials.new('jup'); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links
    pb = n['Principled BSDF']; pb.inputs['Roughness'].default_value = 0.85
    co = n.new('ShaderNodeTexCoord')
    wv = n.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 2.2; wv.inputs['Distortion'].default_value = 6.0
    wv.inputs['Detail'].default_value = 8.0
    rr = n.new('ShaderNodeValToRGB')
    rr.color_ramp.elements[0].color = (0.42, 0.30, 0.20, 1)
    rr.color_ramp.elements[1].color = (0.88, 0.80, 0.66, 1)
    e = rr.color_ramp.elements.new(0.5); e.color = (0.72, 0.55, 0.38, 1)
    l.new(co.outputs['Object'], wv.inputs['Vector'])
    l.new(wv.outputs['Fac'], rr.inputs['Fac'])
    l.new(rr.outputs[0], pb.inputs['Base Color'])
    return m

def simple(col, rough=0.9, metal=0.0):
    m = bpy.data.materials.new('s'); m.use_nodes = True
    pb = m.node_tree.nodes['Principled BSDF']
    pb.inputs['Base Color'].default_value = (col[0], col[1], col[2], 1)
    pb.inputs['Roughness'].default_value = rough
    pb.inputs['Metallic'].default_value = metal
    return m

def glow(col, strength=6.0):
    m = bpy.data.materials.new('g'); m.use_nodes = True
    n = m.node_tree.nodes; n.clear()
    e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (col[0], col[1], col[2], 1)
    e.inputs['Strength'].default_value = strength
    o = n.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0], o.inputs[0])
    return m

def ice_shell_mat():
    m = bpy.data.materials.new('ice'); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links; n.clear()
    pb = n.new('ShaderNodeBsdfPrincipled')
    pb.inputs['Base Color'].default_value = (0.86, 0.92, 0.98, 1)
    pb.inputs['Roughness'].default_value = 0.22
    pb.inputs['Transmission Weight'].default_value = 0.55
    pb.inputs['IOR'].default_value = 1.31
    o = n.new('ShaderNodeOutputMaterial'); l.new(pb.outputs[0], o.inputs[0])
    return m

def ocean_mat():
    m = bpy.data.materials.new('oc'); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links; n.clear()
    pb = n.new('ShaderNodeBsdfPrincipled')
    pb.inputs['Base Color'].default_value = (0.05, 0.25, 0.55, 1)
    pb.inputs['Roughness'].default_value = 0.12
    pb.inputs['Emission Color'].default_value = (0.05, 0.28, 0.6, 1)
    pb.inputs['Emission Strength'].default_value = 0.12
    o = n.new('ShaderNodeOutputMaterial'); l.new(pb.outputs[0], o.inputs[0])
    return m

def earth_mat():
    m = bpy.data.materials.new('earth'); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links
    pb = n['Principled BSDF']; pb.inputs['Roughness'].default_value = 0.45
    t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(EARTH_TEX)
    l.new(t.outputs['Color'], pb.inputs['Base Color'])
    return m

# ---------------- geometry helpers ----------------
def sphere(r, seg=96, ring=48, loc=(0, 0, 0), mat=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=ring, location=loc)
    o = bpy.context.object; bpy.ops.object.shade_smooth()
    if mat: o.data.materials.append(mat)
    return o

def europa_body(r=ER, mat=None):
    return sphere(r, 128, 64, mat=mat or europa_mat())

def jupiter_body(r=69911.0, loc=(0, 0, 0)):
    o = sphere(r, 128, 64, loc=loc, mat=jupiter_mat())
    o.rotation_euler = (math.radians(3.0), 0, math.radians(20))
    return o

def spacecraft(scale=1.0, loc=(0, 0, 0), clipper=False):
    objs = []
    bpy.ops.mesh.primitive_cylinder_add(radius=1.5 * scale, depth=2.6 * scale, vertices=12, location=loc)
    bus = bpy.context.object
    bus.data.materials.append(simple((0.62, 0.60, 0.56), 0.45, 0.75)); objs.append(bus)
    bpy.ops.mesh.primitive_cylinder_add(radius=1.9 * scale, depth=0.35 * scale,
                                        location=(loc[0], loc[1], loc[2] + 1.5 * scale))
    rim = bpy.context.object; rim.data.materials.append(simple((0.75, 0.75, 0.72), 0.4, 0.85)); objs.append(rim)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.75 * scale, segments=48, ring_count=24,
                                        location=(loc[0], loc[1], loc[2] + 2.1 * scale))
    dish = bpy.context.object; bpy.ops.object.shade_smooth()
    dish.scale = (1, 1, 0.28)
    dish.data.materials.append(simple((0.86, 0.86, 0.84), 0.3, 0.9)); objs.append(dish)
    npan = 5 if clipper else 1
    for sgn in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.14 * scale, depth=3.4 * scale,
                                            location=(loc[0] + sgn * 2.0 * scale, loc[1], loc[2]),
                                            rotation=(0, math.radians(90), 0))
        boom = bpy.context.object; boom.data.materials.append(simple((0.55, 0.55, 0.53), 0.5, 0.8)); objs.append(boom)
        for i in range(npan):
            px = loc[0] + sgn * (3.6 + i * 3.0) * scale
            bpy.ops.mesh.primitive_cube_add(size=1, location=(px, loc[1], loc[2]))
            panel = bpy.context.object
            panel.scale = (2.9 * scale, 0.06 * scale, 2.2 * scale)
            panel.data.materials.append(simple((0.07, 0.11, 0.26), 0.28, 0.35)); objs.append(panel)
    return objs

def field_lines(center, R, mat, count=6):
    objs = []
    for i in range(count):
        cu = bpy.data.curves.new('fl', 'CURVE'); cu.dimensions = '3D'
        cu.bevel_depth = R * 0.007; cu.bevel_resolution = 2
        sp = cu.splines.new('POLY')
        npts = 120
        sp.points.add(npts - 1)
        tilt = math.radians(18 + i * 22)
        for j in range(npts):
            u = -1.0 + 2.0 * j / (npts - 1)
            rad = R * (1.25 + 0.95 * (1 - u * u))
            ang = u * math.pi * 0.98
            x = rad * math.sin(ang)
            y = rad * math.cos(ang) * math.sin(tilt)
            z = rad * math.cos(ang) * math.cos(tilt)
            sp.points[j].co = (x, y, z, 1)
        o = bpy.data.objects.new('fl%d' % i, cu); sc.collection.objects.link(o)
        o.data.materials.append(mat); o.location = center; objs.append(o)
    return objs

# ---------------- camera + compositor ----------------
bpy.ops.object.camera_add(); C = bpy.context.object; sc.camera = C
C.data.lens = 70; C.data.clip_start = 0.01; C.data.clip_end = 9000000
tg = bpy.data.objects.new('tg', None); sc.collection.objects.link(tg)
cn = C.constraints.new('TRACK_TO'); cn.target = tg; cn.track_axis = 'TRACK_NEGATIVE_Z'; cn.up_axis = 'UP_Y'
sc.use_nodes = True
cn2 = sc.node_tree; cn2.nodes.clear()
rl = cn2.nodes.new('CompositorNodeRLayers')
g1 = cn2.nodes.new('CompositorNodeGlare'); g1.glare_type = 'FOG_GLOW'; g1.quality = 'HIGH'
g1.threshold = 1.2; g1.size = 7; g1.mix = 0
ld = cn2.nodes.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value = 0.006
cp = cn2.nodes.new('CompositorNodeComposite')
cn2.links.new(rl.outputs['Image'], g1.inputs['Image'])
cn2.links.new(g1.outputs['Image'], ld.inputs['Image'])
cn2.links.new(ld.outputs['Image'], cp.inputs['Image'])

E = europa_body()
objs = {'E': E}

# ---------------- per-shot setup ----------------
if SHOT == 'S1':
    # establishing: Europa sunlit half, slow dolly in, Jupiter small in the dark behind
    J = jupiter_body(loc=(150000, 150000, 40000))
    objs['J'] = J
    C.data.lens = 65
    def move(f):
        k = (f - 1) / (NF[SHOT] - 1.0)
        r = 5.6 * ER - 3.0 * ER * k
        ang = math.radians(-24 + 30 * k)
        C.location = (r * math.sin(ang), -r * math.cos(ang), 0.18 * r + 0.10 * ER)
        tg.location = (0, 0, 0)
        E.rotation_euler = (0, 0, math.radians(14 * k))
        J.rotation_euler = (math.radians(3), 0, math.radians(20 + 6 * k))

elif SHOT == 'S2':
    # the four Galilean moons: Europa near, Ganymede/Callisto/Io out at their true-ish spread
    J = jupiter_body(loc=(230000, 260000, -30000))
    objs['J'] = J
    Io = sphere(ER * 0.91, 48, 24, loc=(180000, 320000, 60000), mat=simple((0.85, 0.75, 0.35), 0.8))
    Gan = sphere(ER * 1.34, 48, 24, loc=(-260000, 300000, -70000), mat=simple((0.62, 0.58, 0.52), 0.85))
    Cal = sphere(ER * 1.23, 48, 24, loc=(42000, 380000, 120000), mat=simple((0.35, 0.32, 0.30), 0.9))
    C.data.lens = 45
    def move(f):
        k = (f - 1) / (NF[SHOT] - 1.0)
        C.location = (-2.2 * ER + 1.1 * ER * k, -5.4 * ER + 0.9 * ER * k, 0.55 * ER - 0.15 * ER * k)
        tg.location = (0.35 * ER, 0.6 * ER, 0.15 * ER)
        E.rotation_euler = (0, 0, math.radians(-8 + 12 * k))
        J.rotation_euler = (math.radians(3), 0, math.radians(20 + 4 * k))

elif SHOT == 'S3':
    # low glide over the cracked ice, raking terminator light
    bpy.ops.mesh.primitive_plane_add(size=90000, location=(0, 0, -ER))
    T = bpy.context.object
    tm = europa_mat(rough=0.5, tint=(0.90, 0.85, 0.76))
    T.data.materials.append(tm)
    bpy.ops.object.modifier_add(type='SUBSURF'); T.modifiers[-1].levels = 2
    d1 = bpy.data.textures.new('t1', 'CLOUDS'); d1.noise_scale = 900; d1.noise_depth = 5
    md = T.modifiers.new('d', 'DISPLACE'); md.texture = d1; md.strength = 260.0
    E.hide_render = True
    C.data.lens = 32; C.data.dof.use_dof = True; C.data.dof.aperture_fstop = 11
    C.data.dof.focus_distance = 2600
    def move(f):
        k = (f - 1) / (NF[SHOT] - 1.0)
        y = -34000 + 46000 * k
        C.location = (2400 * math.sin(k * 2.4), y, -ER + 1900 + 260 * k)
        tg.location = (900 * math.sin(k * 1.6), y + 9000, -ER + 1500)
        E.rotation_euler = (0, 0, 0)

elif SHOT == 'S4':
    # Galileo: spacecraft in orbit, Europa limb behind
    SC = spacecraft(1.6, (0, 0, 0)); objs['SC'] = SC
    C.data.lens = 55; C.data.dof.use_dof = True; C.data.dof.aperture_fstop = 16
    C.data.dof.focus_object = SC[0]
    E.location = (0, 9000, -4200)
    bpy.ops.object.light_add(type='AREA', location=(0, -30, 12)); F = bpy.context.object
    F.data.energy = 3.0e5; F.data.size = 26; F.data.color = (0.9, 0.94, 1.0)
    F.rotation_euler = (Vector((0, 0, 0)) - F.location).to_track_quat('-Z', 'Y').to_euler()
    def move(f):
        k = (f - 1) / (NF[SHOT] - 1.0)
        ang = math.radians(-40 + 55 * k); r = 62.0 - 10.0 * k
        C.location = (r * math.sin(ang), -r * math.cos(ang), 14.0 + 3.0 * k)
        tg.location = (0, 0, 0)
        for o in SC:
            o.rotation_euler = (0, 0, math.radians(6 * k))
        E.rotation_euler = (0, 0, math.radians(4 * k))

elif SHOT == 'S5':
    # induced magnetic field: emissive field lines sweeping past Europa
    FL = field_lines((0, 0, 0), ER, glow((0.35, 0.75, 1.0), 5.0), 7)
    objs['FL'] = FL
    C.data.lens = 50
    def move(f):
        k = (f - 1) / (NF[SHOT] - 1.0)
        ang = math.radians(-30 + 42 * k); r = 4.3 * ER - 0.7 * ER * k
        C.location = (r * math.sin(ang), -r * math.cos(ang), 0.55 * ER)
        tg.location = (0, 0, 0)
        for i, o in enumerate(FL):
            o.rotation_euler = (0, math.radians(6 * k + i * 3), math.radians(40 * k))
        E.rotation_euler = (0, 0, math.radians(6 * k))

elif SHOT == 'S6':
    # cross-section diagram: ice shell / ocean / rock as a cut wedge, side lit
    def wedge(r, mat, seg=192, ring=96):
        o = sphere(r, seg, ring, mat=mat)
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.bisect(plane_co=(0, 0, 0), plane_no=(-1, 0, 0), clear_inner=True, use_fill=True)
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.bisect(plane_co=(0, 0, 0), plane_no=(0, -1, 0), clear_inner=True, use_fill=True)
        bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.shade_smooth(); o.select_set(False)
        return o
    rock = wedge(ER * 0.84, simple((0.66, 0.54, 0.44), 0.9))
    ocean = wedge(ER * 0.95, ocean_mat())
    ice = wedge(ER * 1.0, ice_shell_mat())
    E.hide_render = True
    bpy.ops.object.light_add(type='AREA', location=(-1.4 * ER, 1.2 * ER, 1.1 * ER)); L2 = bpy.context.object
    L2.data.energy = 6.0e8; L2.data.size = 1200; L2.data.color = (1.0, 0.97, 0.9)
    L2.rotation_euler = (Vector((0, 0, 0)) - L2.location).to_track_quat('-Z', 'Y').to_euler()
    C.data.lens = 62
    def move(f):
        k = (f - 1) / (NF[SHOT] - 1.0)
        ang = math.radians(-208 + 16 * k)
        r = 7.8 * ER - 1.4 * ER * k
        C.location = (r * math.cos(ang), r * math.sin(ang), 0.95 * ER - 0.18 * ER * k)
        tg.location = (0, 0, 0)

elif SHOT == 'S7':
    # measurement: Earth ocean column vs Europa ocean column on a common baseline
    E.hide_render = True
    bpy.ops.mesh.primitive_plane_add(size=90000, location=(0, 0, -12000))
    base = bpy.context.object; base.data.materials.append(simple((0.16, 0.17, 0.20), 0.9))
    def column(x, depth, radius, col):
        bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, vertices=64,
                                            location=(x, 0, -12000 + depth / 2))
        o = bpy.context.object; o.data.materials.append(col); return o
    c_earth = column(-9000, 3700, 1900, ocean_mat())
    c_euro = column(4000, 92500, 1900, ocean_mat())
    Ea = sphere(3200.0, 96, 48, loc=(-20000, 0, -8800), mat=earth_mat())
    objs['Ea'] = Ea
    C.data.lens = 45
    def move(f):
        k = (f - 1) / (NF[SHOT] - 1.0)
        C.location = (-78000 + 16000 * k, -270000 + 24000 * k, 30000 + 26000 * k)
        tg.location = (-6000, 0, 18000 + 18000 * k)
        Ea.rotation_euler = (0, 0, math.radians(12 * k))

elif SHOT == 'S8':
    # tidal flexing: Europa squashed and stretched by Jupiter's pull
    J = jupiter_body(r=69911.0, loc=(176000, 106000, -70000))
    objs['J'] = J
    C.data.lens = 60
    def move(f):
        k = (f - 1) / (NF[SHOT] - 1.0)
        s = math.sin(k * math.pi * 3.0)
        E.scale = (1.0 + 0.055 * s, 1.0 + 0.055 * s, 1.0 - 0.070 * s)
        r = 4.0 * ER
        ang = math.radians(-18 + 16 * k)
        C.location = (r * math.sin(ang), -r * math.cos(ang), 0.30 * ER)
        tg.location = (0, 0, 0)
        E.rotation_euler = (0, 0, math.radians(4 * k))
        J.rotation_euler = (math.radians(3), 0, math.radians(20 + 3 * k))

elif SHOT == 'S9':
    # ingredients: subsurface ocean glow under cracked ice, vent plume
    bpy.ops.mesh.primitive_plane_add(size=60000, location=(0, 0, -ER))
    T = bpy.context.object
    T.data.materials.append(europa_mat(rough=0.35, tint=(0.88, 0.84, 0.76)))
    d1 = bpy.data.textures.new('t1', 'CLOUDS'); d1.noise_scale = 700; d1.noise_depth = 4
    md = T.modifiers.new('d', 'DISPLACE'); md.texture = d1; md.strength = 180.0
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2600, segments=32, ring_count=16, location=(0, 6000, -ER - 1800))
    gl = bpy.context.object; gl.data.materials.append(glow((0.10, 0.45, 0.95), 3.5))
    bpy.ops.mesh.primitive_cone_add(radius1=900, radius2=2600, depth=9000, location=(0, 6000, -ER + 3800))
    plume = bpy.context.object
    pm = bpy.data.materials.new('pl'); pm.use_nodes = True
    pn = pm.node_tree.nodes; pl_ = pm.node_tree.links; pn.clear()
    pb = pn.new('ShaderNodeBsdfPrincipled')
    pb.inputs['Base Color'].default_value = (0.85, 0.92, 1.0, 1)
    pb.inputs['Alpha'].default_value = 0.18
    pb.inputs['Emission Color'].default_value = (0.5, 0.75, 1.0, 1)
    pb.inputs['Emission Strength'].default_value = 0.6
    po = pn.new('ShaderNodeOutputMaterial'); pl_.new(pb.outputs[0], po.inputs[0])
    plume.data.materials.append(pm)
    E.hide_render = True
    C.data.lens = 35
    def move(f):
        k = (f - 1) / (NF[SHOT] - 1.0)
        C.location = (-3200 + 5200 * k, -9000 + 3000 * k, -ER + 700 + 2400 * k)
        tg.location = (0, 5000, -ER + 500 + 900 * k)
        pass

elif SHOT == 'S10':
    # Europa Clipper: big arrays, heading for Jupiter
    E.hide_render = True
    bpy.ops.object.light_add(type='AREA', location=(0, -40, 12)); F = bpy.context.object
    F.data.energy = 1.6e5; F.data.size = 30; F.data.color = (0.85, 0.9, 1.0)
    F.rotation_euler = (Vector((0, 0, 0)) - F.location).to_track_quat('-Z', 'Y').to_euler()
    SC = spacecraft(1.4, (0, 0, 0), clipper=True); objs['SC'] = SC
    J = jupiter_body(loc=(120000, 260000, 60000)); objs['J'] = J
    C.data.lens = 45
    def move(f):
        k = (f - 1) / (NF[SHOT] - 1.0)
        ang = math.radians(-55 + 70 * k)
        r = 46.0 - 8.0 * k
        C.location = (r * math.sin(ang), -r * math.cos(ang), 5.0 + 3.0 * k)
        tg.location = (0, 0, 0)
        for o in SC:
            o.rotation_euler = (0, math.radians(8 * k), math.radians(3 * k))

elif SHOT == 'S11':
    # trajectory: Earth to Jupiter, loops at Europa
    cu = bpy.data.curves.new('tr', 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 5200.0; cu.bevel_resolution = 4
    sp = cu.splines.new('POLY'); NPT = 600; sp.points.add(NPT - 1)
    for j in range(NPT):
        u = j / (NPT - 1.0)
        base = Vector((-260000 + 300000 * u, -180000 + 420000 * u, -40000 + 60000 * u))
        loop = 0.0
        if u > 0.72:
            loop = math.sin((u - 0.72) / 0.28 * math.pi * 9) * 34000 * ((u - 0.72) / 0.28)
        base += Vector((loop, loop * 0.4, loop * 0.25))
        sp.points[j].co = (base.x, base.y, base.z, 1)
    TR = bpy.data.objects.new('tr', cu); sc.collection.objects.link(TR)
    TR.data.materials.append(glow((0.6, 0.88, 1.0), 6.0))
    Ea = sphere(6371.0, 64, 32, loc=(-260000, -180000, -40000), mat=earth_mat())
    J = jupiter_body(loc=(40000, 240000, 20000)); objs['J'] = J
    E.location = (0, 0, 0); E.scale = (0.2, 0.2, 0.2)
    C.data.lens = 38
    def move(f):
        k = (f - 1) / (NF[SHOT] - 1.0)
        C.location = (20000 - 20000 * k, -620000 + 40000 * k, 560000 - 60000 * k)
        tg.location = (-60000, -40000, 0)
        J.rotation_euler = (math.radians(3), 0, math.radians(20 + 4 * k))

elif SHOT == 'S12':
    # closest pass at 25 km, radar cone, then pull up and away
    bpy.ops.mesh.primitive_plane_add(size=80000, location=(0, 0, -ER))
    T = bpy.context.object
    T.data.materials.append(europa_mat(rough=0.45, tint=(0.90, 0.85, 0.76)))
    d1 = bpy.data.textures.new('t1', 'CLOUDS'); d1.noise_scale = 800; d1.noise_depth = 5
    md = T.modifiers.new('d', 'DISPLACE'); md.texture = d1; md.strength = 220.0
    SC = spacecraft(0.06, (0, 0, -ER + 900))
    objs['SC'] = SC
    bpy.ops.mesh.primitive_cone_add(radius1=2600, radius2=40, depth=1400, location=(0, 0, -ER + 260))
    beam = bpy.context.object
    bm = bpy.data.materials.new('bm'); bm.use_nodes = True
    bn = bm.node_tree.nodes; bl = bm.node_tree.links; bn.clear()
    be = bn.new('ShaderNodeEmission'); be.inputs['Color'].default_value = (0.45, 0.9, 1.0, 1)
    be.inputs['Strength'].default_value = 1.2
    bo = bn.new('ShaderNodeOutputMaterial'); bl.new(be.outputs[0], bo.inputs[0])
    beam.data.materials.append(bm)
    C.data.lens = 30
    def move(f):
        k = (f - 1) / (NF[SHOT] - 1.0)
        y = -16000 + 30000 * k
        lift = 2600 * (max(0.0, k - 0.62) / 0.38) ** 1.6
        C.location = (600, y, -ER + 1500 + lift * 6.0)
        tg.location = (0, y + 7000, -ER + 400 + lift * 2.0)
        for o in SC:
            o.location.z = -ER + 900 + lift
        beam.location.z = -ER + 260 + lift

elif SHOT == 'S13':
    # not a life-detection mission: Europa receding, Clipper small, quiet end
    SC = spacecraft(0.02, (26000, 34000, -ER + 9000))
    objs['SC'] = SC
    J = jupiter_body(loc=(160000, 220000, 70000)); objs['J'] = J
    C.data.lens = 40
    def move(f):
        k = (f - 1) / (NF[SHOT] - 1.0)
        r = 3.2 * ER + 2.6 * ER * k
        ang = math.radians(-12 + 20 * k)
        C.location = (r * math.sin(ang), -r * math.cos(ang), 0.45 * ER + 0.25 * ER * k)
        tg.location = (0.15 * ER, 0.2 * ER, 0.05 * ER)
        E.rotation_euler = (0, 0, math.radians(5 * k))
        J.rotation_euler = (math.radians(3), 0, math.radians(20 + 3 * k))

# ---------------- render ----------------
for f in range(F0, F1 + 1):
    sc.frame_set(f)
    move(f)
    bpy.context.view_layer.update()
    sc.render.filepath = '%s%04d.png' % (OUT, f)
    bpy.ops.render.render(write_still=True)
