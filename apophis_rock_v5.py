import bpy, math, sys, random
from mathutils import Vector, noise
import numpy as np

A = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
OUT = A[0] if A else '/tmp/r5'
SAMP = int(A[1]) if len(A) > 1 else 24
W, H = (int(A[2]), int(A[3])) if len(A) > 3 else (540, 960)

def build_rock():
    """Apophis body: proportions from Brozovic et al. 2018 (long axis >=450 m,
    D_eq 0.34 km, a/b = 1.44, wide tapered ends, at least somewhat bifurcated)."""
    random.seed(11)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7, radius=1.0)
    P = bpy.context.object
    me = P.data
    nv = len(me.vertices)
    co = np.empty(nv*3); me.vertices.foreach_get('co', co); co = co.reshape(nv, 3)
    u = co/np.linalg.norm(co, axis=1, keepdims=True)
    h = np.zeros(nv)

    # low-frequency relief, three octaves
    for amp, sc in ((0.055, 1.1), (0.030, 2.4), (0.014, 5.0)):
        for i in range(nv):
            p = u[i]*sc
            h[i] += amp*noise.noise(Vector((p[0]+3.1, p[1]-1.7, p[2]+5.3)))
    # mid-frequency roughness that breaks the silhouette
    for amp, sc in ((0.014, 7.0), (0.006, 15.0)):
        for i in range(nv):
            p = u[i]*sc
            h[i] += amp*noise.noise(Vector((p[0]-2.2, p[1]+6.4, p[2]-3.3)))

    # craters: flat floor, steep wall, raised rim
    craters = []
    tries = 0
    while len(craters) < 26 and tries < 6000:
        tries += 1
        v = np.random.normal(size=3); v /= np.linalg.norm(v)
        a = random.choice([0.34, 0.28, 0.23, 0.19, 0.16, 0.13])
        a *= random.uniform(0.9, 1.1)
        if any(np.dot(v, c[0]) > math.cos((a+c[1])*0.6) for c in craters):
            continue
        if np.dot(v, np.array([1.0, 0.0, 0.0])) > math.cos(a + 0.42):
            continue
        craters.append((v, a, a*random.uniform(0.14, 0.20)))
    ang_all = np.arccos(np.clip(u @ np.array([c[0] for c in craters]).T, -1, 1))
    for j, (c, a, d) in enumerate(craters):
        ang = ang_all[:, j]
        t = np.clip(ang/a, 0, 1)
        # flat floor inside 0.5a, smooth wall out to the rim
        wall = np.where(t < 1.0, 1.0 - np.clip((t-0.62)/0.38, 0, 1)**1.6, 0.0)
        h -= d*wall
        h += 0.14*d*np.exp(-(((ang-a)/(0.13*a+1e-6))**2))

    # shallow bites: concavities with visible floors, never holes
    for v_, rr, dd in [((0.15, 0.95, 0.28), 0.52, 0.045),
                       ((-0.80, -0.45, 0.40), 0.46, 0.038),
                       ((0.60, -0.55, -0.58), 0.40, 0.030)]:
        vv = np.array(v_)/np.linalg.norm(v_)
        ang = np.arccos(np.clip(u @ vv, -1, 1))
        h -= np.where(ang < rr, dd*(1-(ang/rr)**2)**0.5, 0.0)

    for i in range(nv):
        h[i] += 0.004*noise.noise(Vector((u[i][0]*26+7.0, u[i][1]*26-4.0, u[i][2]*26+1.0)))

    h = np.maximum(h, -0.28)
    co = u*(1.0+h)[:,None]
    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    # wide tapered ends + a pinch near one end (radar: at least somewhat bifurcated)
    waist = (1.0 + 0.055*np.exp(-((x+0.45)/0.36)**2)
                 + 0.045*np.exp(-((x-0.50)/0.30)**2)
                 - 0.120*np.exp(-((x-0.10)/0.24)**2))
    co[:, 0] = x*1.60
    co[:, 1] = y*1.11*waist
    co[:, 2] = z*1.00*waist
    # scale so the volume-equivalent diameter is 0.34 scene units (D_eq 340 m)
    ext = co.max(0) - co.min(0)
    co *= 0.34/np.cbrt(ext[0]*ext[1]*ext[2])
    me.vertices.foreach_set('co', co.reshape(-1))
    me.update()
    bpy.ops.object.shade_smooth()
    return P

def material(P):
    pm = bpy.data.materials.new('rock'); pm.use_nodes = True
    pn = pm.node_tree.nodes; pl = pm.node_tree.links
    pp = pn['Principled BSDF']
    pp.inputs['Roughness'].default_value = 0.95
    if 'Specular IOR Level' in pp.inputs:
        pp.inputs['Specular IOR Level'].default_value = 0.04
    tco = pn.new('ShaderNodeTexCoord')
    # one very low frequency albedo variation only: cannot tile at scene distance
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
    bg.inputs['Color'].default_value = (0.02, 0.03, 0.05, 1); bg.inputs['Strength'].default_value = 0.0
    bpy.ops.object.light_add(type='SUN')
    S = bpy.context.object; S.data.energy = 7.5; S.data.angle = math.radians(2.0)
    S.rotation_euler = Vector((0.85, 0.15, -0.40)).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.object.light_add(type='AREA', location=(-1.1, -1.7, 0.7))
    F = bpy.context.object; F.data.energy = 60.0; F.data.size = 3.0
    F.data.color = (1.0, 1.0, 1.0)
    F.rotation_euler = (Vector((0,0,0)) - F.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.object.camera_add()
    C = bpy.context.object; sc.camera = C
    C.data.lens = 70; C.data.clip_start = 0.01; C.data.clip_end = 900000
    tg = bpy.data.objects.new('tg', None); sc.collection.objects.link(tg)
    cn = C.constraints.new('TRACK_TO'); cn.target = tg
    cn.track_axis = 'TRACK_NEGATIVE_Z'; cn.up_axis = 'UP_Y'
    return C, tg, S, F

if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    P = build_rock()
    material(P)
    C, tg, S, F = setup()
    # S1 frame-1 camera: r=2.0, ang=-7 deg, z=0.10, target origin
    views = [('s1', -7.0, 0.10, 2.0, (20, 10, 40)),
             ('side', 65.0, 0.10, 2.0, (20, 10, 40)),
             ('top', -7.0, 0.55, 2.0, (20, 10, 40))]
    for name, ang, z, r, rot in views:
        a = math.radians(ang)
        # key light kept camera-left so every view is judgeable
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
