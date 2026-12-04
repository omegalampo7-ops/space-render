import bpy, math, sys, random
from mathutils import Vector, noise
import numpy as np

A = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
OUT = A[0] if A else '/tmp/b1'
SAMP = int(A[1]) if len(A) > 1 else 24
W, H = (int(A[2]), int(A[3])) if len(A) > 3 else (540, 960)
random.seed(11)

def ellipsoid(name, centre, semi, subdiv=5):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=1.0, location=centre)
    o = bpy.context.object; o.name = name
    o.scale = semi
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return o

def boolean(target, cutter, op):
    m = target.modifiers.new('bool', 'BOOLEAN')
    m.operation = op; m.object = cutter; m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

def build_body():
    # two ellipsoids in contact: the bifurcated model the radar supports
    # overall proportions 450 x 312 x 281 -> lobes along x
    l1 = ellipsoid('lobe1', (0.30, 0, 0), (0.62, 0.42, 0.38))
    l2 = ellipsoid('lobe2', (-0.32, 0, 0), (0.58, 0.40, 0.36))
    boolean(l1, l2, 'UNION')
    body = l1
    body.name = 'apophis_body'

    # silhouette only: low frequency displacement, small amplitude
    for i, (amp, sc) in enumerate(((0.030, 1.4), (0.016, 3.0), (0.008, 6.5))):
        t = bpy.data.textures.new(f'd{i}', 'CLOUDS')
        t.noise_scale = sc*0.35; t.noise_depth = 3
        d = body.modifiers.new(f'disp{i}', 'DISPLACE')
        d.texture = t; d.strength = amp; d.mid_level = 0.5
    bpy.context.view_layer.objects.active = body
    for m in [m.name for m in body.modifiers]:
        bpy.ops.object.modifier_apply(modifier=m)

    # craters by boolean subtraction: sphere centre slightly above the surface
    # so the cut leaves a rim of real thickness
    cutters = []
    n_craters = 11
    placed = []
    tries = 0
    dims = np.array([1.0, 0.67, 0.60])
    while len(placed) < n_craters and tries < 800:
        tries += 1
        v = np.random.normal(size=3); v /= np.linalg.norm(v)
        # keep craters off the very ends where the lobes meet
        if abs(v[0]) > 0.93:
            continue
        r = random.choice([0.30, 0.26, 0.22, 0.19, 0.16, 0.14])
        if any(np.dot(v, p[0]) > (r + p[1])*0.75 for p in placed):
            continue
        placed.append((v, r))
        surf = Vector((v[0]*dims[0], v[1]*dims[1], v[2]*dims[2]))*0.62
        centre = surf*(1.0 - 0.55*r/0.62)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=centre)
        cutters.append(bpy.context.object)
    bpy.ops.object.select_all(action='DESELECT')
    for c in cutters:
        c.select_set(True)
    bpy.context.view_layer.objects.active = cutters[0]
    bpy.ops.object.join()
    cutter = bpy.context.object
    boolean(body, cutter, 'DIFFERENCE')

    # smooth shading with an angle threshold so boolean rims stay sharp
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.shade_smooth()
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
    except Exception as e:
        print('angle smooth unavailable:', e)

    # scale so the volume-equivalent diameter is 0.34 scene units
    bpy.context.view_layer.update()
    co = np.empty(len(body.data.vertices)*3)
    body.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    ext = co.max(0) - co.min(0)
    s = 0.34/np.cbrt(ext[0]*ext[1]*ext[2])
    body.scale = (s, s, s)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return body

def material(P):
    pm = bpy.data.materials.new('rock'); pm.use_nodes = True
    pn = pm.node_tree.nodes; pl = pm.node_tree.links
    pp = pn['Principled BSDF']
    pp.inputs['Roughness'].default_value = 0.95
    if 'Specular IOR Level' in pp.inputs:
        pp.inputs['Specular IOR Level'].default_value = 0.04
    tco = pn.new('ShaderNodeTexCoord')
    nn = pn.new('ShaderNodeTexNoise')
    nn.inputs['Scale'].default_value = 1.5
    nn.inputs['Detail'].default_value = 2
    rr = pn.new('ShaderNodeValToRGB')
    rr.color_ramp.elements[0].position = 0.35
    rr.color_ramp.elements[0].color = (0.150, 0.135, 0.115, 1)
    rr.color_ramp.elements[1].position = 0.65
    rr.color_ramp.elements[1].color = (0.230, 0.205, 0.175, 1)
    pl.new(tco.outputs['Object'], nn.inputs['Vector'])
    pl.new(nn.outputs['Fac'], rr.inputs['Fac'])
    pl.new(rr.outputs[0], pp.inputs['Base Color'])
    P.data.materials.append(pm)

def setup():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMP
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.film_transparent = True
    sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.55, 0.57, 0.62, 1)
    bg.inputs['Strength'].default_value = 0.06
    bpy.ops.object.light_add(type='SUN')
    S = bpy.context.object; S.data.energy = 7.5; S.data.angle = math.radians(2.0)
    bpy.ops.object.light_add(type='AREA', location=(-1.1, -1.7, 0.7))
    F = bpy.context.object; F.data.energy = 40.0; F.data.size = 3.0
    F.data.color = (1.0, 1.0, 1.0)
    bpy.ops.object.camera_add()
    C = bpy.context.object; sc.camera = C
    C.data.lens = 70; C.data.clip_start = 0.01; C.data.clip_end = 900000
    tg = bpy.data.objects.new('tg', None); sc.collection.objects.link(tg)
    cn = C.constraints.new('TRACK_TO'); cn.target = tg
    cn.track_axis = 'TRACK_NEGATIVE_Z'; cn.up_axis = 'UP_Y'
    return C, tg, S, F

if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    P = build_body()
    print('body verts', len(P.data.vertices), 'faces', len(P.data.polygons))
    material(P)
    C, tg, S, F = setup()
    views = [('s1', -7.0, 0.10, 2.0, (20, 10, 40)),
             ('side', 65.0, 0.10, 2.0, (20, 10, 40)),
             ('top', -7.0, 0.55, 2.0, (20, 10, 40))]
    for name, ang, z, r, rot in views:
        a = math.radians(ang)
        sv = Vector((0.85, 0.15, -0.40))
        sv = Vector((sv.x*math.cos(a)-sv.y*math.sin(a), sv.x*math.sin(a)+sv.y*math.cos(a), sv.z))
        S.rotation_euler = sv.to_track_quat('-Z', 'Y').to_euler()
        F.location = (-1.1*math.cos(a) - 1.7*math.sin(a), -1.1*math.sin(a) + 1.7*math.cos(a), 0.7)
        F.rotation_euler = (Vector((0,0,0)) - F.location).to_track_quat('-Z', 'Y').to_euler()
        C.location = (r*math.sin(a), -r*math.cos(a), z)
        tg.location = (0, 0, 0)
        P.rotation_euler = (math.radians(rot[0]), math.radians(rot[1]), math.radians(rot[2]))
        bpy.context.scene.render.filepath = f'{OUT}_{name}.png'
        bpy.ops.render.render(write_still=True)
    print('DONE')
