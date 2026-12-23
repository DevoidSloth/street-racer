"""Stage (Blender, Cycles): 16 furnished interiors as pre-projected rooms -> work/room_XX.png, and 3D ad objects -> work/ad_*.png"""
import bpy, math, os, random, sys
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, 'work'); W, H, D = 4., 3., 4.
argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
sys.path.append(os.path.join(HERE, '../people')); import figures
ROOM = [0, 0]
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.addons.get('cycles') or bpy.ops.preferences.addon_enable(module='cycles')
    s = bpy.context.scene; s.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = True
    s.cycles.device = 'GPU'; s.cycles.samples = 96; s.cycles.use_denoising = True; s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0; MC.clear(); return s
MC = {}
def M(c, r=.5, e=0, m=0, t=0):
    k = (tuple(c), r, e, m, t)
    if k in MC: return MC[k]
    x = bpy.data.materials.new('m'); x.use_nodes = True; I = x.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (*c, 1); I['Roughness'].default_value = r; I['Metallic'].default_value = m; I['Transmission Weight'].default_value = t
    if e: I['Emission Color'].default_value = (*c, 1); I['Emission Strength'].default_value = e
    MC[k] = x; return x
def box(x0, y0, z0, x1, y1, z1, m, bev=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)); o = bpy.context.object; o.scale = (abs(x1-x0), abs(y1-y0), abs(z1-z0)); o.data.materials.append(m)
    if bev: bpy.ops.object.transform_apply(scale=True); b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 3
    return o
def cyl(x, y, z, r, h, m, rot=None, v=24, r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=v, location=(x, y, z+h/2))
    else: bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, vertices=v, location=(x, y, z+h/2))
    o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth_by_angle(angle=.7)
    if rot: o.rotation_euler = rot
    return o
def sph(x, y, z, r, m, s=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, z), segments=24, ring_count=14); o = bpy.context.object; o.scale = s; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def person(x, y, z=0, sit=False, c=None): # who, how and which way: figures.CAST, by room and order of the calls
    q = random.choice([0, 1, 2, 3]) if c is None else 0; figures.person(sys.modules[__name__], ROOM[0], ROOM[1], x, y, z, c); ROOM[1] += 1
def shell(wall, floor, ceil, back=None, r=.7):
    a = M(wall, r); t = .1
    box(-W/2-t, 0, 0, -W/2, D, H, a); box(W/2, 0, 0, W/2+t, D, H, a); box(-W/2, D, 0, W/2, D+t, H, M(back or wall, r)); box(-W/2, 0, -t, W/2, D, 0, M(floor, .25)); box(-W/2, 0, H, W/2, D, H+t, M(ceil, .8))
def strip(x, y, l, c, e, z=None, w=.12, along='y'):
    z = z or H-.05
    box(x-w/2 if along == 'y' else x-l/2, y-l/2 if along == 'y' else y-w/2, z, x+w/2 if along == 'y' else x+l/2, y+l/2 if along == 'y' else y+w/2, z+.04, M(c, .5, e))
def pt(x, y, z, c, e, r=.15):
    l = bpy.data.lights.new('l', 'POINT'); l.energy = e; l.color = c; l.shadow_soft_size = r; o = bpy.data.objects.new('l', l); o.location = (x, y, z); bpy.context.scene.collection.objects.link(o)
def shelf(x0, x1, y0, y1, rows, h, fill, dens=.09, frame=(.5, .5, .5), sat=.6):
    fm = M(frame, .5)
    for r in range(rows+1): z = r*h/rows; box(x0, y0, z, x1, y1, z+.025, fm)
    box(x0, max(y0, y1)-.02 if x1-x0 > .8 else y0, 0, x1, max(y0, y1), h, fm) if x1-x0 > .8 else None
    import colorsys
    for r in range(rows):
        t = (x0+.02) if x1-x0 > y1-y0 else (y0+.02); e = x1 if x1-x0 > y1-y0 else y1; z = r*h/rows+.025; base = random.random()
        while t < e-.05:
            w = random.uniform(.6, 1.5)*dens; hh = random.uniform(.5, .88)*h/rows; c = M(tuple(q**2*fill for q in colorsys.hsv_to_rgb((base+random.uniform(-.12, .12)) % 1, random.uniform(.2, 1)*sat, random.uniform(.5, 1))), .4)
            if x1-x0 > y1-y0: box(t, y0+.03, z, t+w*.93, y1-.05, z+hh, c)
            else: box(x0+.03, t, z, x1-.03, t+w*.93, z+hh, c)
            t += w
def desk(x, y, mon=(.35, .6, 1), e=2.5, w=1.2):
    box(x-w/2, y, .70, x+w/2, y+.6, .74, M((.55, .5, .45), .4)); box(x-w/2, y+.02, 0, x-w/2+.04, y+.58, .7, M((.1, .1, .1))); box(x+w/2-.04, y+.02, 0, x+w/2, y+.58, .7, M((.1, .1, .1)))
    for dx in (-.28, .28): box(x+dx-.25, y+.4, .86, x+dx+.25, y+.43, 1.17, M((.02, .02, .02))); box(x+dx-.235, y+.392, .875, x+dx+.235, y+.40, 1.155, M(mon, .4, e))
    box(x-.22, y-.45, .42, x+.22, y-.05, .5, M((.03, .03, .035)), .03); box(x-.2, y-.5, .5, x+.2, y-.44, 1.0, M((.03, .03, .035)), .03)
def r_office(): 
    shell((.6, .62, .62), (.12, .13, .15), (.75, .75, .75)); [strip(x, y, 1.1, (.9, .96, 1), 11) for x in (-1, 1) for y in (.9, 2.6)]; [desk(x, y) for x in (-1.15, 1.15) for y in (1., 2.7)]; person(-1.15, .75, 0, True); person(1.1, 2.4, 0, True); person(.1, 2.9); box(-1.6, 3.7, 0, -.4, 3.98, 1.5, M((.45, .47, .5), .4)); box(.3, 3.95, 1.1, 1.8, 3.99, 2.1, M((.85, .87, .9), .3))
def r_office_dark():
    shell((.3, .32, .38), (.05, .05, .07), (.3, .3, .34)); [desk(x, y, (.25, .55, 1), 9) for x in (-1.15, 1.15) for y in (1., 2.7)]; person(1.15, .75, 0, True); strip(0, 3.6, .7, (.1, 1, .4), 6, 2.5, .2, 'x'); pt(1.2, .8, 1.6, (.4, .65, 1), 9)
def r_living():
    shell((.55, .42, .30), (.25, .13, .07), (.6, .52, .42)); box(-1.9, 2.2, 0, -1.1, 3.8, .42, M((.10, .16, .16), .9), .08); box(-1.95, 2.2, .3, -1.7, 3.8, .85, M((.10, .16, .16), .9), .08); box(-.6, 2.3, .3, .5, 3.1, .36, M((.22, .12, .06), .3)); shelf(.7, 1.9, 3.6, 3.95, 4, 1.9, .7, .07, (.3, .18, .1)); cyl(-1.65, 3.85, 0, .02, 1.5, M((.1, .1, .1))); cyl(-1.65, 3.85, 1.4, .24, .3, M((1, .62, .28), .8, 7), r2=.16); cyl(0, 2., 2.2, .3, .25, M((1, .68, .35), .8, 8), r2=.12); pt(0, 2, 2., (1, .66, .35), 70); person(-1.4, 2.8, 0, True); box(-.4, 3.96, 1.2, .4, 3.99, 1.9, M((.4, .1, .08)))
def r_kitchen():
    shell((.62, .60, .50), (.35, .30, .24), (.7, .7, .65), (.55, .62, .60)); box(-1.9, 3.4, 0, 1.2, 3.98, .88, M((.65, .62, .55), .3)); box(-1.9, 3.38, .88, 1.2, 3.98, .92, M((.5, .5, .5), .15, 0, 1)); box(-1.9, 3.6, 1.7, 1.2, 3.98, 2.5, M((.65, .62, .55), .3)); box(1.25, 3.3, 0, 1.95, 3.98, 1.8, M((.7, .72, .74), .25)); strip(-.4, 3.62, 1.6, (.95, 1, .9), 14, 1.66, .08, 'x'); strip(0, 1.7, .5, (.95, 1, .88), 10, None, .5); person(-.5, 3.1, 0, False, (.5, .1, .1)); box(-.7, 1.3, .7, .7, 2.2, .75, M((.4, .25, .13), .3)); [cyl(x, 3.7, .92, .06, .22, M(c, .3)) for x, c in ((-1.5, (.6, .1, .05)), (-1.3, (.1, .4, .1)), (-.1, (.6, .6, .1)))]
def r_bed():
    shell((.4, .25, .35), (.1, .05, .06), (.35, .25, .32)); box(-1.6, 1.8, 0, .4, 3.9, .5, M((.6, .5, .55), .9), .1); box(-1.4, 3.5, .5, -.2, 3.9, .7, M((.75, .7, .75), .9), .08); strip(0, 3.93, 3.6, (1, .10, .55), 14, 2.5, .06, 'x'); strip(1.93, 2, 3.4, (.35, .15, 1), 12, 2.6, .06); shelf(1.1, 1.95, 3.6, 3.95, 5, 2., .5, .07, (.1, .08, .1)); box(-.9, 3.96, 1.2, .1, 3.99, 2.1, M((.1, .5, .9), .4, 1.5)); pt(.8, 2, 1.8, (1, .25, .6), 14)
def r_meeting():
    shell((.42, .45, .5), (.08, .09, .11), (.6, .6, .62), (.35, .22, .12)); box(-1.2, 1.2, .7, 1.2, 3., .76, M((.18, .1, .06), .15), .02); [person(x, y, 0, True) for x, y in ((-1.4, 1.6), (-1.4, 2.5), (1.4, 1.7), (1.4, 2.6))]; box(-1, 3.93, 1.0, 1, 3.98, 2.15, M((.55, .8, 1), .4, 4)); strip(-.7, 2, 2.4, (1, .9, .75), 11); strip(.7, 2, 2.4, (1, .9, .75), 11)
def r_server():
    shell((.1, .12, .14), (.05, .06, .07), (.1, .1, .12))
    for s in (-1, 1):
        for y in (.3, 1.2, 2.1, 3.0):
            box(s*1.95, y, 0, s*1.15, y+.8, 2.3, M((.012, .012, .015), .3))
            for k in range(26): box(s*1.149, y+.1+.02*random.random(), .1+k*.083, s*1.14, y+.12+random.uniform(.05, .55), .125+k*.083, M(random.choice([(.05, 1, .75), (.1, .5, 1), (.05, 1, .75), (1, .3, .1)]), .5, 5))
    strip(0, 2, 3.6, (.25, .9, 1), 9, None, .1); box(-.6, 3.95, .2, .6, 3.99, 2.2, M((.1, .6, .75), .4, 1.2))
def r_gym():
    shell((.5, .5, .52), (.09, .07, .06), (.2, .2, .22), (.55, .55, .6), .15); [strip(x, 2, 3.4, (.9, .95, 1), 12) for x in (-1.2, 0, 1.2)]
    for x in (-1.2, 0., 1.2): box(x-.3, 1.4, .1, x+.3, 2.9, .22, M((.03, .03, .03))); box(x-.3, 2.8, .2, x+.3, 2.9, 1.25, M((.03, .03, .03))); box(x-.2, 2.78, 1.1, x+.2, 2.8, 1.35, M((.9, .3, .05), .4, 5)); person(x, 1.9, .22) if x < 1 else None
def r_ramen():
    shell((.38, .20, .10), (.12, .07, .05), (.18, .10, .06), (.42, .30, .18)); box(-1.9, 1.7, 0, 1.9, 2.2, 1.0, M((.28, .11, .05), .35)); box(-1.95, 1.62, 1., 1.95, 2.28, 1.06, M((.45, .24, .1), .2)); [cyl(x, 1.25, 0, .16, .62, M((.5, .05, .03), .4)) for x in (-1.4, -.7, 0, .7, 1.4)]; [person(x, 1.25, .1, True) for x in (-1.4, 0, .7)]; person(-.3, 2.9, 0, False, (.75, .75, .72)); person(1., 3., 0, False, (.75, .75, .72))
    [sph(x, 1.55, 2.35, .2, M((1, .20, .05), .8, 3.4), (1, 1, 1.3)) for x in (-1.5, -.5, .5, 1.5)]; box(-1.8, 3.5, .9, 1.8, 3.95, .95, M((.5, .5, .5), .2, 0, 1)); shelf(-1.8, 1.8, 3.65, 3.95, 5, 2.4, .8, .1, (.3, .18, .1)); strip(0, 2.8, 3.2, (1, .72, .38), 14, 2.6, .1, 'x'); [box(-1.7+i*.5, 3.6, 2.45, -1.35+i*.5, 3.62, 2.95, M((.9, .8, .55), .6, .8)) for i in range(7)]; pt(0, 1.2, 2.5, (1, .65, .35), 40)
def r_konbini():
    shell((.8, .82, .82), (.6, .62, .62), (.85, .85, .85)); [strip(x, 2, 3.6, (.95, 1, 1), 13) for x in (-1.3, 0, 1.3)]; shelf(-1.95, -1.5, .3, 3.6, 5, 1.8, .9, .1); shelf(-.35, .35, .8, 3.0, 4, 1.35, .9, .1); shelf(1.5, 1.95, .3, 3.6, 5, 1.8, .9, .1); shelf(-1.8, 1.8, 3.6, 3.98, 5, 2.1, 1., .09, (.8, .9, .95)); box(-1.9, 3.5, 2.15, 1.9, 3.55, 2.45, M((.1, .75, .45), .4, 2)); person(-.9, 2.2); person(.95, 1.5, 0, False, (.35, .05, .05))
def r_arcade():
    shell((.06, .04, .1), (.03, .02, .05), (.03, .03, .05)); C = [(1, .05, .6), (.05, .7, 1), (.6, .1, 1), (.1, 1, .7)]
    for s in (-1, 1):
        for i, y in enumerate((.4, 1.3, 2.2, 3.1)):
            c = random.choice(C); box(s*1.95, y, 0, s*1.25, y+.7, 1.0, M((.02, .02, .03), .3)); box(s*1.95, y, 1., s*1.45, y+.7, 1.85, M((.02, .02, .03), .3)); box(s*1.448, y+.06, 1.08, s*1.44, y+.64, 1.55, M(c, .4, 6)); box(s*1.44, y+.03, 1.62, s*1.42, y+.67, 1.82, M(random.choice(C), .4, 9)); box(s*1.25, y+.02, .2, s*1.24, y+.05, .95, M(c, .5, 12))
    for i in range(3): box(-1.1+i*.75, 3.6, 0, -.5+i*.75, 3.95, 1.9, M((.02, .02, .03), .3)); box(-1.05+i*.75, 3.58, 1.0, -.55+i*.75, 3.59, 1.6, M(C[i], .4, 7))
    strip(-.5, 2, 3.8, (1, .1, .6), 14, None, .05); strip(.5, 2, 3.8, (.1, .6, 1), 14, None, .05); person(-1.0, 1.7); person(.9, 2.5); person(0, 3.1)
def r_bar():
    shell((.10, .05, .04), (.05, .03, .02), (.05, .03, .03)); box(-1.9, 1.9, 0, 1.6, 2.4, 1.05, M((.09, .04, .02), .2)); box(-1.95, 1.8, 1.05, 1.65, 2.45, 1.1, M((.05, .02, .015), .08)); strip(-.15, 1.84, 3.4, (1, .45, .1), 14, .98, .04, 'x')
    for r in range(4):
        z = 1.05+r*.42; box(-1.7, 3.6, z, 1.7, 3.95, z+.03, M((.1, .06, .04), .3)); strip(0, 3.9, 3.3, (1, .52, .14), 11, z+.04, .03, 'x'); x = -1.65
        while x < 1.6: h = random.uniform(.2, .3); cyl(x, 3.75, z+.03, .035, h*.7, M(random.choice([(.5, .15, .02), (.05, .25, .1), (.5, .4, .3), (.3, .02, .02)]), .1, 0, 0, .5), v=10); cyl(x, 3.75, z+.03+h*.7, .013, h*.3, M((.05, .05, .05)), v=8); x += random.uniform(.08, .13)
    [person(x, 1.45, .25, True) for x in (-1.3, -.8, .6)]; person(.1, 2.95, 0, False, (.02, .02, .02)); [cyl(x, 2.1, 2.0, .11, .16, M((1, .55, .2), .6, 12), r2=.05) for x in (-1.3, -.3, .7)]; pt(0, 1.4, 2.3, (1, .5, .25), 16)
def r_boutique():
    shell((.78, .76, .74), (.55, .52, .5), (.8, .8, .8), (.6, .58, .62)); [strip(x, 2, 3.4, (1, .93, .85), 10) for x in (-1.5, 0, 1.5)]
    for s in (-1, 1):
        box(s*1.75-.01, .5, 1.6, s*1.75+.01, 3.5, 1.63, M((.05, .05, .05), .3)); y = .6
        while y < 3.4: box(s*1.75-.2, y, .75, s*1.75+.2, y+.03, 1.6, M(random.choice([(.02, .02, .03), (.6, .05, .08), (.6, .58, .5), (.08, .12, .25), (.7, .3, .4)]), .9)); y += .085
    [person(x, 3.0, .15, False, c) for x, c in ((-1.0, (.6, .03, .06)), (1.0, (.02, .02, .02)))]; box(-1.4, 2.7, 0, -.6, 3.3, .15, M((.9, .9, .9), .2)); box(.6, 2.7, 0, 1.4, 3.3, .15, M((.9, .9, .9), .2)); box(-.7, 3.92, 1.1, .7, 3.96, 2.3, M((1, .8, .85), .4, 2.2)); person(0, 2.6)
def r_laundry():
    shell((.55, .65, .68), (.45, .5, .5), (.7, .75, .75), (.5, .62, .66)); [strip(x, 2, 3.4, (.85, 1, 1), 13) for x in (-.9, .9)]
    for r in range(2):
        for i in range(4): x = -1.5+i*1.; z = r*1.0; box(x-.48, 3.2, z, x+.48, 3.95, z+.98, M((.8, .83, .85), .25)); cyl(x, 3.2, z+.5, .3, .06, M((.35, .37, .4), .15, 0, 1), (math.pi/2, 0, 0), 32); o = cyl(x, 3.17, z+.5, .23, .06, M((.02, .05, .07), .05), (math.pi/2, 0, 0), 32); box(x-.4, 3.19, z+.86, x+.1, 3.2, z+.93, M((.1, 1, .7), .4, 2))
    box(-.9, 1.7, .4, .9, 2.1, .46, M((.9, .35, .05), .3)); person(-.4, 1.9, -.05, True)
def r_books():
    shell((.45, .33, .22), (.2, .11, .06), (.5, .42, .33)); shelf(-1.95, -1.6, .2, 3.6, 7, 2.6, .8, .045, (.25, .14, .07)); shelf(1.6, 1.95, .2, 3.6, 7, 2.6, .8, .045, (.25, .14, .07)); shelf(-1.6, 1.6, 3.6, 3.96, 7, 2.6, .8, .045, (.25, .14, .07)); box(-.6, 1.2, 0, .6, 2.6, .8, M((.25, .14, .07), .5)); [box(-.5+i*.28, 1.3, .8, -.26+i*.28, 2.5, .86+.04*(i % 3), M(c, .5)) for i, c in enumerate(((.6, .1, .08), (.1, .3, .5), (.7, .6, .3), (.2, .4, .2)))]; [cyl(x, 2, 2.35, .2, .2, M((1, .8, .5), .6, 9), r2=.07) for x in (-.8, .8)]; pt(0, 2, 2.3, (1, .75, .45), 60); person(.9, 2.6)
def r_pachinko():
    shell((.5, .1, .12), (.35, .05, .06), (.5, .45, .3), (.7, .5, .15)); C = [(1, .8, .1), (1, .1, .2), (.1, .8, 1), (1, .2, .8), (.3, 1, .3)]
    for s in (-1, 1):
        for i in range(8):
            y = .15+i*.46; box(s*1.95, y, .6, s*1.4, y+.44, 1.6, M((.5, .45, .4), .15, 0, .8)); box(s*1.399, y+.05, .85, s*1.39, y+.39, 1.5, M(random.choice(C), .4, 5)); box(s*1.39, y+.12, 1., s*1.38, y+.32, 1.3, M(random.choice(C), .4, 9)); box(s*1.95, y, 1.62, s*1.4, y+.44, 1.8, M(random.choice(C), .4, 7)); cyl(s*.95, y+.22, 0, .15, .5, M((.6, .05, .05), .4), v=14)
            if random.random() < .6: person(s*.95, y+.22, 0, True)
    [strip(x, 2, 3.8, (1, .9, .7), 12) for x in (-.6, .6)]; box(-1.2, 3.93, .3, 1.2, 3.98, 2.5, M((1, .55, .05), .4, 3))

def r_yakitori():
    shell((.16, .08, .04), (.08, .04, .02), (.10, .05, .03), (.24, .13, .06)); box(-1.9, 1.5, 0, 1.9, 2.0, 1.02, M((.20, .08, .03), .3)); box(-1.95, 1.42, 1.02, 1.95, 2.06, 1.08, M((.50, .28, .12), .2)); [person(x, 1.05, .12, True) for x in (-1.45, -.85, .35, 1.0)]; person(0, 2.8, 0, False, (.05, .05, .08)); box(-1.2, 2.3, .9, 1.2, 2.6, 1.0, M((1, .28, .04), .5, 9)); strip(0, 2.3, 3., (1, .62, .28), 12, 2.5, .08, 'x'); [box(-1.85+i*.42, 3.9, 1.3+(i % 2)*.5, -1.55+i*.42, 3.95, 1.75+(i % 2)*.5, M(random.choice([(.9, .82, .6), (.85, .2, .1), (.9, .9, .85)]), .6, .5)) for i in range(9)]; [sph(x, 1.3, 2.45, .17, M((1, .72, .30), .8, 3.2), (1, 1, 1.25)) for x in (-1.6, -.8, 0, .8, 1.6)]; pt(0, 1, 2.4, (1, .6, .28), 34)
def r_mahjong():
    shell((.20, .30, .24), (.16, .09, .05), (.42, .40, .34), (.26, .36, .28)); 
    for x, y in ((-1., 1.1), (1., 1.4), (-.9, 2.8), (1.05, 3.0)):
        box(x-.42, y-.42, .68, x+.42, y+.42, .74, M((.02, .28, .14), .8)); box(x-.46, y-.46, .66, x+.46, y+.46, .72, M((.3, .16, .07), .3)); [box(x-.3+k*.05, y-.3, .74, x-.26+k*.05, y-.26, .79, M((.92, .9, .82), .3)) for k in range(12)]; [person(x+dx, y+dy, 0, True) for dx, dy in ((-.72, 0), (.72, 0), (0, .7)) if random.random() < .8]; cyl(x, y, 2.0, .26, .16, M((1, .92, .7), .6, 7), r2=.1)
    pt(0, 2, 2.6, (1, .9, .7), 26)
def r_fish():
    shell((.55, .62, .65), (.22, .26, .28), (.6, .66, .68), (.40, .52, .58), .25); [strip(x, 1.8, 3.2, (.85, .96, 1), 12) for x in (-1., 1.)]
    for s in (-1, 1):
        for r in range(3): 
            y = .4+r*1.05; o = box(s*1.9, y, .55, s*.75, y+.9, .72, M((.8, .84, .86), .3)); 
            for k in range(34): sph(s*random.uniform(.8, 1.85), y+random.uniform(.06, .84), .74, random.uniform(.03, .07), M((.85, .92, .95), .15), (1, 1, .5))
            for k in range(9): c = random.choice([(.55, .6, .66), (.7, .18, .10), (.3, .36, .42), (.85, .4, .25)]); o = sph(s*random.uniform(.9, 1.75), y+.1+k*.085, .79, .05, M(c, .18, 0, .3), (3.2, .8, .7)); o.rotation_euler = (0, 0, random.uniform(-.3, .3))
            box(s*1.0, y+.86, .8, s*1.35, y+.88, 1.05, M((1, .92, .3), .5, .6))
    person(.1, 2.9, 0, False, (.02, .10, .25)); box(-1.6, 3.93, 1.6, 1.6, 3.98, 2.5, M((.02, .12, .38), .4, .8)); [cyl(x, 1.2, 1.75, .15, .16, M((1, .85, .5), .6, 10), r2=.05) for x in (-1.3, 1.3)]
def r_bakery():
    shell((.72, .58, .42), (.40, .26, .15), (.75, .66, .54), (.62, .42, .26)); [cyl(x, y, 2.3, .22, .2, M((1, .78, .48), .6, 8), r2=.06) for x in (-1.1, 0, 1.1) for y in (1., 2.6)]; box(-1.3, 1.3, 0, 1.5, 1.9, .82, M((.42, .24, .12), .4)); box(-1.28, 1.32, .82, 1.48, 1.88, 1.25, M((.9, .95, 1), .02, 0, 0, .95))
    for k in range(40): c = random.choice([(.62, .32, .10), (.75, .46, .18), (.88, .72, .5), (.8, .25, .3), (.35, .18, .08)]); sph(random.uniform(-1.2, 1.4), random.uniform(1.4, 1.8), .9, .055, M(c, .5), (1.3, 1, .7))
    for r in range(4): z = .7+r*.5; box(-1.7, 3.6, z, 1.7, 3.95, z+.03, M((.4, .24, .12), .4)); [sph(-1.6+k*.2, 3.75, z+.09, .08, M(random.choice([(.62, .32, .10), (.72, .42, .16), (.5, .25, .08)]), .6), (1, 1.2, .7)) for k in range(17)]
    person(.3, 2.8, 0, False, (.85, .82, .78)); person(-.9, 1.02, 0, False, (.5, .1, .15)); pt(0, 1.6, 2.2, (1, .74, .44), 50)
def r_barber():
    shell((.72, .75, .74), (.10, .10, .11), (.8, .8, .8), (.60, .68, .68), .3); [strip(x, 2, 3.4, (.95, 1, 1), 9) for x in (-1.2, 1.2)]
    for y in (.8, 2.0, 3.2): box(1.93, y-.42, .95, 1.95, y+.42, 2.0, M((.75, .85, .9), .05, .9)); strip(1.9, y, .8, (1, .9, .75), 14, 2.05, .05); box(.7, y-.3, .42, 1.25, y+.3, .56, M((.42, .03, .03), .25), .06); box(.7, y-.28, .56, .82, y+.28, 1.15, M((.42, .03, .03), .25), .06); cyl(.98, y, 0, .06, .42, M((.7, .7, .7), .1, 0, 1)); cyl(.98, y, 0, .28, .04, M((.7, .7, .7), .1, 0, 1)); box(1.6, y-.42, .85, 1.95, y+.42, .9, M((.9, .9, .9), .2))
    person(.98, .8, .1, True); person(.45, 1.0, 0, False, (.8, .8, .8)); person(-1.4, 2.4, 0, True); box(-1.9, 1.6, 0, -1.3, 3.4, .45, M((.05, .16, .2), .5), .05); [box(-1.95, 1.+k*.7, 1.5, -1.93, 1.5+k*.7, 2.2, M(random.choice([(.8, .2, .2), (.15, .3, .6), (.9, .85, .7)]), .5, .3)) for k in range(4)]
def r_guitars():
    shell((.12, .11, .13), (.18, .10, .06), (.08, .08, .09), (.20, .12, .10)); [strip(x, 2, 3.2, (1, .86, .66), 8, None, .06) for x in (-1.2, 0, 1.2)]
    for s in (-1, 1):
        for r in range(2):
            for k in range(7): y = .5+k*.48; z = .55+r*1.15; c = random.choice([(.7, .05, .03), (.02, .15, .4), (.8, .5, .1), (.03, .03, .03), (.85, .82, .7), (.1, .4, .25)]); cyl(s*1.88, y, z, .15, .05, M(c, .12), (0, math.pi/2, 0)); cyl(s*1.88, y, z+.2, .11, .05, M(c, .12), (0, math.pi/2, 0)); box(s*1.88-.02, y-.025, z+.25, s*1.88+.02, y+.025, z+.9, M((.25, .13, .06), .4))
    for k in range(5): box(-1.6+k*.66, 3.3, 0, -1.05+k*.66, 3.75, .6+.25*(k % 3), M((.02, .02, .02), .5), .03); box(-1.55+k*.66, 3.29, .08, -1.1+k*.66, 3.3, .45+.25*(k % 3), M((.12, .10, .08), .9)); box(-1.5+k*.66, 3.285, .5+.25*(k % 3), -1.45+k*.66, 3.29, .54+.25*(k % 3), M((1, .1, .05), .4, 12))
    person(.2, 2.3, 0, True); pt(0, 2, 2.4, (1, .72, .42), 30)
def r_flowers():
    shell((.45, .52, .44), (.22, .20, .17), (.6, .62, .58), (.32, .42, .34)); [strip(x, 1.8, 3., (1, .95, .88), 9) for x in (-.8, .8)]
    for k in range(26):
        s = random.choice([-1, 1]); x, y = s*random.uniform(.55, 1.75), random.uniform(.4, 3.6); z = .0 if abs(x) < 1.1 else random.choice([.0, .55, 1.0]); cyl(x, y, z, .12, .32, M(random.choice([(.5, .55, .58), (.12, .2, .16), (.6, .5, .38)]), .3), v=14, r2=.15); c = random.choice([(.9, .08, .2), (1, .55, .7), (1, .75, .1), (.95, .95, .9), (.45, .15, .7), (1, .3, .05), (.2, .35, .9)])
        for q in range(12): a = random.uniform(0, 6.28); r = random.uniform(0, .19); sph(x+r*math.cos(a), y+r*math.sin(a), z+.55+random.uniform(-.06, .12), .05, M(c, .6)); 
        for q in range(7): a = random.uniform(0, 6.28); sph(x+.14*math.cos(a), y+.14*math.sin(a), z+.42, .06, M((.06, .26, .06), .6), (1, .5, 1.6))
    for k in range(16): sph(random.uniform(-1.8, 1.8), random.uniform(1., 3.6), 2.75, random.uniform(.12, .25), M((.05, .22, .05), .7), (1, 1, .7))
    person(.1, 2.6, 0, False, (.1, .25, .14))
def r_garage():
    shell((.42, .43, .44), (.13, .13, .14), (.3, .3, .32), (.46, .20, .06)); [strip(x, 2, 3.4, (.85, .95, 1), 12) for x in (-1.3, 1.3)]; cm = M((.55, .02, .03), .12, 0, .2); box(-.95, .9, .5, .95, 3.4, 1.0, cm, .16); box(-.78, 1.5, .95, .78, 2.9, 1.42, M((.01, .01, .012), .05), .2); box(-.8, .86, .62, .8, .9, .72, M((.02, .02, .02), .4)); [box(s*.55-.2, .85, .72, s*.55+.2, .9, .84, M((1, .95, .8), .3, 9)) for s in (-1, 1)]; [cyl(s*.88, y, .34, .32, .2, M((.012, .012, .012), .7), (0, math.pi/2, 0)) for s in (-1, 1) for y in (1.35, 2.9)]; [cyl(s*1.0, y, .34, .2, .03, M((.7, .7, .72), .15, 0, 1), (0, math.pi/2, 0)) for s in (-1, 1) for y in (1.35, 2.9)]
    [cyl(1.6, 3.6, k*.24, .32, .22, M((.012, .012, .012), .7)) for k in range(5)]; box(-1.95, 3.0, 0, -1.3, 3.9, .95, M((.6, .03, .02), .25), .02); shelf(-1.8, 1.2, 3.75, 3.97, 3, 2.6, .6, .09); person(-1.4, 1.6, 0, False, (.05, .12, .35)); strip(0, 3.9, 2.4, (1, .25, .05), 9, 2.65, .06, 'x')
def r_office_warm():
    shell((.62, .56, .48), (.18, .15, .13), (.6, .58, .54), (.40, .28, .18)); [cyl(x, y, 2.3, .24, .14, M((1, .82, .56), .5, 9), r2=.12) for x in (-1, 1) for y in (1, 2.7)]; box(-1.6, 1.5, .70, 1.6, 2.5, .75, M((.45, .28, .15), .3)); [person(x, y, 0, True) for x, y in ((-1.1, 1.2), (.9, 1.25), (.1, 2.8))]; [box(x-.2, 1.9, .75, x+.2, 1.92, 1.02, M((.5, .7, 1), .4, 3)) for x in (-1.0, .2, 1.0)]; shelf(-1.9, 1.9, 3.65, 3.96, 5, 2.4, .6, .06, (.3, .18, .1)); box(-1.92, .8, 1., -1.9, 2.2, 2.1, M((.9, .9, .88), .3)); pt(0, 2, 2.2, (1, .8, .55), 40)
def r_drafting():
    shell((.70, .70, .68), (.35, .33, .30), (.85, .85, .85)); [strip(x, 2, 3.2, (1, .97, .9), 9) for x in (-1, 1)]; [desk(x, y, (.9, .7, .4), 2.5) for x in (-1.15, 1.15) for y in (1., 2.6)]; [box(-1.8+k*.62, 3.95, 1.0+.3*(k % 2), -1.3+k*.62, 3.98, 1.7+.3*(k % 2), M(random.choice([(.1, .25, .5), (.9, .88, .8), (.8, .3, .15), (.2, .5, .4)]), .6, .3)) for k in range(6)]; person(-1.15, .75, 0, True); person(.1, 3.0); [sph(1.7, 3.3, .9+k*.2, .3, M((.05, .2, .06), .7)) for k in range(3)]
def r_tatami():
    shell((.62, .52, .36), (.52, .48, .26), (.42, .30, .18), (.70, .62, .46)); [box(x, 0, 0, x+.02, 4, .005, M((.05, .08, .05))) for x in (-1, 0, 1)]; [box(-1.96, .4+k*.85, .1, -1.93, 1.2+k*.85, 2.2, M((.92, .86, .72), .8, .5)) for k in range(4)]; box(-.7, 1.7, .32, .7, 2.6, .37, M((.22, .10, .05), .2)); [box(x-.3, y-.3, 0, x+.3, y+.3, .08, M((.35, .06, .08), .9), .03) for x, y in ((-1.05, 2.1), (1.05, 2.1), (0, 3.0))]; person(1.05, 2.1, -.35, True); box(.4, 3.7, 0, 1.8, 3.98, 2.3, M((.30, .19, .10), .5)); box(.75, 3.66, .5, 1.45, 3.7, 2.0, M((.9, .86, .74), .8, .3)); cyl(0, 2.1, 2.1, .34, .22, M((1, .80, .5), .8, 6), r2=.3); pt(0, 2.1, 1.9, (1, .76, .45), 60)
def r_teen():
    shell((.20, .28, .42), (.22, .15, .10), (.4, .42, .5)); box(-1.9, 1.8, .3, -.7, 3.8, .7, M((.7, .2, .3), .9), .08); desk(1.2, 3.0, (.9, .3, .9), 8); person(1.2, 2.75, 0, True); [box(-1.94, .6+k*.8, 1.2, -1.92, 1.2+k*.8, 2.1, M(random.choice([(.9, .3, .1), (.1, .7, .8), (.95, .85, .2), (.7, .1, .5)]), .5, .5)) for k in range(4)]; [box(-1.6+k*.75, 3.95, 1.3, -1.05+k*.75, 3.98, 2.2, M(random.choice([(.9, .3, .1), (.1, .7, .8), (.95, .85, .2), (.4, .1, .8)]), .5, .5)) for k in range(3)]; strip(0, 3.9, 3.8, (.25, .4, 1), 12, 2.7, .05, 'x'); pt(-1.3, 2.2, 1.6, (1, .55, .3), 18)
def r_dining():
    shell((.68, .60, .48), (.38, .24, .13), (.72, .68, .6), (.55, .30, .22)); box(-.9, 1.5, .70, .9, 2.6, .75, M((.55, .34, .18), .3)); [person(x, y, 0, True) for x, y in ((-1.2, 1.8), (-1.2, 2.4), (1.2, 2.0))]; person(.2, 3.1, 0, False, (.7, .5, .2)); [cyl(random.uniform(-.7, .7), random.uniform(1.6, 2.5), .75, .09, .04, M((.9, .88, .82), .2)) for _ in range(9)]; cyl(0, 2.05, 1.75, .34, .22, M((1, .52, .20), .6, 7), r2=.1); box(-1.9, 3.5, 0, -.6, 3.95, .9, M((.35, .2, .1), .4)); box(.6, 3.95, 1.1, 1.6, 3.98, 1.9, M((.2, .4, .5), .4, .4)); pt(0, 2.05, 1.7, (1, .68, .4), 52)
def r_boxes():
    shell((.60, .60, .58), (.42, .30, .20), (.7, .7, .68)); cyl(0, 2, 2.8, .05, .12, M((1, .9, .7), .5, 40)); pt(0, 2, 2.6, (1, .88, .66), 60)
    for k in range(18): x, y = random.uniform(-1.7, 1.7), random.uniform(1.2, 3.8); z = random.choice([0, 0, .42]); s_ = random.uniform(.3, .5); box(x, y, z, x+s_, y+s_*.8, z+.42, M((.50, .34, .18), .9)); box(x, y-.002, z+.18, x+s_, y, z+.23, M((.75, .65, .45), .4))
    person(-1.3, .9); box(1.3, 3.0, 0, 1.8, 3.9, 1.9, M((.3, .3, .32), .5))
def r_dance():
    shell((.55, .50, .58), (.45, .28, .15), (.2, .2, .24), (.30, .30, .40), .12); [strip(x, 2, 3.6, (1, .55, .85) if x < 0 else (.45, .75, 1), 11, None, .08) for x in (-1.5, -.5, .5, 1.5)]; [person(x, y, 0, False, random.choice([(.9, .2, .3), (.1, .5, .6), (.9, .7, .1), (.05, .05, .06)])) for x, y in ((-1.1, 1.3), (0, 1.0), (1.1, 1.4), (-.6, 2.3), (.6, 2.4))]; box(-1.9, 3.95, .9, 1.9, 3.97, .95, M((.6, .5, .35), .3))
def r_atelier():
    shell((.66, .64, .60), (.30, .26, .22), (.7, .7, .7)); [strip(x, 1.8, 3., (1, .93, .84), 9) for x in (-1.1, 1.1)]
    for k in range(9): s = random.choice([-1, 1]); y = random.uniform(.6, 3.6); w = random.uniform(.5, 1.1); h = random.uniform(.6, 1.3); z = random.uniform(.1, .9); c = random.choice([(.85, .2, .1), (.1, .25, .6), (.9, .7, .2), (.1, .45, .35), (.85, .8, .75), (.5, .1, .4)]); box(s*1.94, y, z, s*1.9, y+w, z+h, M(c, .6)); box(s*1.895, y+w*.2, z+h*.2, s*1.89, y+w*.6, z+h*.7, M(random.choice([(.95, .9, .8), (.05, .05, .08), (.9, .4, .2), (.2, .6, .7)]), .6))
    [box(-1.5+k*1.05, 3.9, .8, -.65+k*1.05, 3.96, 2.1, M(random.choice([(.9, .85, .75), (.75, .2, .15), (.15, .3, .5)]), .6)) for k in range(3)]; person(.3, 1.9); box(-.5, 2.2, .7, .3, 2.7, .74, M((.4, .3, .2), .5)); cyl(-.3, 2.4, .74, .05, .15, M((.8, .3, .1), .4))
ROOMS = [r_office, r_office_dark, r_living, r_kitchen, r_bed, r_meeting, r_server, r_gym, r_ramen, r_konbini, r_arcade, r_bar, r_boutique, r_laundry, r_books, r_pachinko,
         r_yakitori, r_mahjong, r_fish, r_bakery, r_barber, r_guitars, r_flowers, r_garage, r_office_warm, r_drafting, r_tatami, r_teen, r_dining, r_boxes, r_dance, r_atelier]
def render_room(i):
    random.seed(i+1); s = reset(); ROOM[:] = [i, 0]; ROOMS[i]()
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); s.collection.objects.link(o); s.camera = o; o.location = (0, -D, H/2); o.rotation_euler = (math.pi/2, 0, 0); c.sensor_fit = 'HORIZONTAL'; c.angle_x = 2*math.atan(W/2/D); c.clip_start = D+.002
    s.render.resolution_x = s.render.resolution_y = 512; s.render.pixel_aspect_x = W/H; s.render.filepath = f'{WORK}/room_{i:02d}.png'; bpy.ops.render.render(write_still=True)
# ---- advert objects
def adcam(s, loc, tgt, lens, w, h):
    c = bpy.data.cameras.new('c'); c.lens = lens; o = bpy.data.objects.new('c', c); s.collection.objects.link(o); s.camera = o; o.location = loc; o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); s.render.resolution_x, s.render.resolution_y = w, h; s.render.film_transparent = True; s.cycles.samples = 160
def area(loc, tgt, sx, sy, e, c):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color = sx, sy, e, c; o = bpy.data.objects.new('a', l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
def spin(prof, m, seg=96):
    import bmesh
    me = bpy.data.meshes.new('l'); bm = bmesh.new(); vs = [bm.verts.new((r, 0, z)) for r, z in prof]; es = [bm.edges.new(q) for q in zip(vs, vs[1:])]; bmesh.ops.spin(bm, geom=vs+es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2*math.pi, steps=seg); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); o = bpy.data.objects.new('l', me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=.6); return o
def ad_can():
    s = reset(); m = M((.02, .5, .62), .16, 0, .85); al = M((.8, .8, .82), .15, 0, 1)
    spin([(0, .02), (.23, .02), (.26, 0), (.33, .1), (.33, 1.12), (.265, 1.24), (.265, 1.27), (.25, 1.27), (.24, 1.22), (0, 1.22)], al); spin([(.3305, .11), (.3305, 1.11)], m)
    for t, z, sz in (('電', .62, .5), ('DENKI', .30, .16)):
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = t; cu.size = sz; cu.extrude = .002; cu.align_x = 'CENTER'
        cu.font = bpy.data.fonts.load('/System/Library/Fonts/ヒラギノ角ゴシック W8.ttc'); o = bpy.data.objects.new('t', cu); s.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target='MESH')
        for v in o.data.vertices: a = v.co.x/.333; r = .333+v.co.z; v.co = (math.sin(a)*r, -math.cos(a)*r, v.co.y+z)
        o.data.materials.clear(); o.data.materials.append(M((.95, 1, .3), .3, .7)); o.select_set(False)
    random.seed(4); dm = M((1, 1, 1), .0, 0, 0, 1)
    for _ in range(420): a = random.uniform(-1.6, 1.6); r = random.choice([.004, .006, .009, .013]); sph(math.sin(a)*.332, -math.cos(a)*.332, random.uniform(.12, 1.1), r, dm, (1, 1, 1.2))
    area((-2, -1, 1.2), (0, 0, .6), .6, 3, 120, (1, .15, .6)); area((2, -1, 1), (0, 0, .6), .6, 3, 120, (.1, .8, 1)); area((0, -3, 2.5), (0, 0, .6), 1, 1, 60, (1, 1, 1)); adcam(s, (.0, -3.2, .85), (0, 0, .64), 70, 768, 1024)
def ad_ramen():
    s = reset(); spin([(0, 0), (.28, 0), (.3, .07), (.62, .34), (.70, .44), (.72, .44), (.735, .43), (.64, .31), (.34, .04)], M((.55, .02, .015), .1)); spin([(0, .36), (.64, .36)], M((.42, .16, .03), .06))
    random.seed(2); nm = M((.85, .62, .25), .3)
    for k in range(46):
        cu = bpy.data.curves.new('n', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .011; sp = cu.splines.new('NURBS'); sp.points.add(7); a = random.uniform(0, 6.28); cx, cy = random.uniform(-.2, .2), random.uniform(-.2, .2)
        for i, p in enumerate(sp.points): t = a+i*.8; R = random.uniform(.12, .34); p.co = (cx+R*math.cos(t), cy+R*math.sin(t), .37+random.uniform(0, .07), 1)
        sp.use_endpoint_u = True; o = bpy.data.objects.new('n', cu); s.collection.objects.link(o); cu.materials.append(nm)
    for x, y in ((-.28, -.2), (-.05, -.33)): sph(x, y, .42, .14, M((.9, .88, .8), .3), (1.25, 1, .5)); sph(x, y, .455, .085, M((.95, .42, .03), .2), (1, 1, .55))
    for i in range(3): cyl(.3-.03*i, -.05+.2*i, .4+.03*i, .19, .04, M((.42, .16, .09), .3), (.25, .2, 0)); cyl(.3-.03*i, -.05+.2*i, .412+.03*i, .14, .04, M((.62, .34, .24), .3), (.25, .2, 0))
    for i in range(60): a = random.uniform(0, 6.28); r = random.uniform(0, .28); o = cyl(-.15+r*math.cos(a), .25+r*.6*math.sin(a), .43+random.uniform(0, .04), .025, .02, M((.15, .5, .06), .4), (random.uniform(-.6, .6), random.uniform(-.6, .6), 0), 10)
    box(.0, .32, .36, .3, .36, .85, M((.01, .025, .015), .5)); o = cyl(.55, .1, .5, .016, 1.6, M((.12, .02, .01), .2), (0, 1.25, .3)); o = cyl(.55, .18, .5, .016, 1.6, M((.12, .02, .01), .2), (0, 1.22, .34))
    area((0, 2, 2.2), (0, 0, .3), 2, .8, 90, (1, .8, .55)); area((-2, -1.5, 1.6), (0, 0, .3), 1, 1, 40, (1, .7, .4)); area((2, -1, 1), (0, 0, .3), .5, 2, 30, (1, .2, .1)); adcam(s, (0, -2.6, 1.75), (0, 0, .34), 58, 1280, 1024)
def ad_perfume():
    s = reset(); box(-.4, -.16, 0, .4, .16, .9, M((1, .5, .72), .02, 0, 0, 1), .06); box(-.33, -.1, .06, .33, .1, .68, M((1, .12, .4), .02, 0, 0, .9), .04); cyl(0, 0, .9, .12, .1, M((.95, .75, .4), .12, 0, 1), v=48); sph(0, 0, 1.17, .2, M((1, .8, .85), .0, 0, 0, 1)); sph(0, 0, 1.17, .1, M((1, .1, .4), .1, 1.5))
    bpy.ops.mesh.primitive_torus_add(major_radius=.72, minor_radius=.02, location=(0, .3, .6), rotation=(math.pi/2, 0, 0), major_segments=96); bpy.context.object.data.materials.append(M((1, .3, .55), .3, 9)); box(-1.5, -1, -.05, 1.5, 1, 0, M((.05, .01, .03), .04))
    area((-2, -1, 1.5), (0, 0, .5), .5, 3, 110, (1, .6, .75)); area((2, .5, 1), (0, 0, .5), .5, 3, 110, (.6, .5, 1)); area((0, 3, 1.5), (0, 0, .5), 3, 2, 90, (1, .4, .6)); adcam(s, (.55, -3.2, .85), (0, 0, .6), 62, 768, 1024)
def ad_orb():
    s = reset(); random.seed(8); ch = M((.9, .9, .95), .03, 0, 1); sph(0, 0, 0, .5, ch)
    for i, c in enumerate(((.1, .7, 1), (1, .1, .6), (.5, .2, 1))): bpy.ops.mesh.primitive_torus_add(major_radius=.72+i*.13, minor_radius=.016, rotation=(1.2+i*.35, .3*i-.3, i), major_segments=128); bpy.context.object.data.materials.append(M(c, .3, 11))
    for i in range(60): a = random.uniform(0, 6.28); r = random.uniform(.8, 1.3); sph(r*math.cos(a), r*math.sin(a)*.6, random.uniform(-.7, .7), random.uniform(.01, .05), ch)
    area((-2, -2, 2), (0, 0, 0), 1, 3, 120, (.2, .6, 1)); area((2, -2, -1), (0, 0, 0), 1, 3, 120, (1, .2, .6)); adcam(s, (0, -4, .3), (0, 0, 0), 62, 1024, 1024)

# ---- the advert prop table: one lit studio, many objects
def studio(k1, k2, back, w=768, h=768, loc=(0, -3.4, .9), tgt=(0, 0, .5), lens=62):
    s = bpy.context.scene; area((-2.2, -1.2, 1.6), (0, 0, .5), .6, 3, 120, k1); area((2.2, -1, 1.2), (0, 0, .5), .6, 3, 110, k2); area((0, 2.6, 2.4), (0, 0, .5), 2.4, .8, 110, back); area((0, -3, 3), (0, 0, .5), 1.2, 1.2, 40, (1, 1, 1)); adcam(s, loc, tgt, lens, w, h); s.cycles.samples = 110
def ad_burger():
    reset(); random.seed(3); bun = M((.62, .28, .07), .32); sph(0, 0, .62, .62, bun, (1, 1, .62)); cyl(0, 0, 0, .6, .2, bun, v=64); [sph(.6*math.sin(a)*math.sin(t), -.6*math.cos(a)*math.sin(t), .62+.385*math.cos(t), .022, M((.95, .85, .6), .4), (1, 1, 1.4)) for a, t in ((random.uniform(0, 6.28), random.uniform(.1, 1.1)) for _ in range(90))]; cyl(0, 0, .2, .63, .16, M((.12, .045, .02), .5), v=64); cyl(0, 0, .37, .6, .06, M((.75, .06, .03), .15), v=48); box(-.56, -.56, .36, .56, .56, .385, M((1, .55, .05), .25), .02)
    for k in range(46): a = k*.137; sph(.62*math.cos(a), .62*math.sin(a), .47+.03*math.sin(k*2.1), .085, M((.22, .5, .06), .35), (1, 1, .4))
    studio((1, .7, .4), (1, .3, .15), (1, .8, .5))
def ad_sneaker():
    reset(); w = M((.92, .92, .9), .35); r = M((1, .12, .30), .3); d = M((.03, .03, .05), .4)
    import bmesh
    P = [(-.95, .12), (-.98, .62), (-.86, .78), (-.55, .74), (-.3, .52), (.25, .36), (.72, .30), (.95, .20), (1.0, .10)]; me = bpy.data.meshes.new('u'); bm = bmesh.new(); n = len(P); rows = []
    for j in range(13): t = j/12*2-1; k = math.sqrt(max(0, 1-t*t*.92)); rows.append([bm.verts.new((x*(.96+.04*k), t*.30*(1 if x < .3 else 1.08), .10+(z-.10)*(k*.9+.1))) for x, z in P])
    for a, b in zip(rows, rows[1:]): [bm.faces.new((a[i], a[i+1], b[i+1], b[i])) for i in range(n-1)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); o = bpy.data.objects.new('u', me); bpy.context.scene.collection.objects.link(o); me.materials.append(w); m = o.modifiers.new('s', 'SUBSURF'); m.render_levels = 2; bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth()
    box(-1.02, -.33, -.06, 1.04, .33, .12, w, .1); box(-1.0, -.335, -.09, 1.02, .335, -.03, r, .05)
    import numpy as np
    def top(x): return float(np.interp(x, [p[0] for p in P[2:-1]], [p[1] for p in P[2:-1]]))
    def skin(x, z): k = max(0., min(1., ((z-.10)/(top(x)-.10)-.1)/.9)); return math.sqrt((1-k*k)/.92)*.30*(1 if x < .3 else 1.08)
    def band(q, r_, m_, s):
        c = bpy.data.curves.new('c', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r_; sp = c.splines.new('POLY'); X = np.linspace(0, len(q)-1, 24); sp.points.add(23)
        for p, u in zip(sp.points, X): x = float(np.interp(u, range(len(q)), [a[0] for a in q])); z = float(np.interp(u, range(len(q)), [a[1] for a in q])); p.co = (x, s*(skin(x, z)+.004), z, 1)
        o = bpy.data.objects.new('c', c); bpy.context.scene.collection.objects.link(o); c.materials.append(m_)
    for s in (-1, 1): [band([(-.62+k*.24, .16), (-.46+k*.24, .30+.02*k), (-.34+k*.24, .50-.05*k)], .026, r, s) for k in range(3)]
    for i in range(6): x = -.22+i*.105; z = top(x); band([(x, z-.10), (x+.03, z-.02), (x+.04, z-.003)], .015, d, 1); band([(x, z-.10), (x+.03, z-.02), (x+.04, z-.003)], .015, d, -1)
    sph(-.62, 0, .755, .22, M((.05, .05, .07), .7), (1.15, .8, .10))
    studio((.4, .7, 1), (1, .3, .6), (.8, .9, 1), 1024, 768, (-1.5, -3.2, 1.3), (0, 0, .3), 60)
def ad_watch():
    reset(); g = M((.95, .72, .32), .12, 0, 1); k = M((.012, .016, .035), .55)
    cyl(0, 0, 0, .62, .16, g, v=96); bpy.ops.mesh.primitive_torus_add(major_radius=.57, minor_radius=.05, location=(0, 0, .17), major_segments=96); bpy.context.object.data.materials.append(g); cyl(0, 0, .15, .55, .03, k, v=96); [box(math.cos(a)*.44-.014, math.sin(a)*.44-.014, .185, math.cos(a)*.44+.014, math.sin(a)*.44+.014, .2, M((1, .9, .7), .3, 3)) for a in [i*math.pi/6 for i in range(12)]]; o = box(-.014, -.05, .2, .014, .36, .21, M((1, .95, .85), .3, 2)); o = box(-.018, -.04, .21, .018, .26, .22, M((1, .95, .85), .3, 2)); o.rotation_euler = (0, 0, -1.9); [box(-.24, s*.55, .02, .24, s*1.9, .1, M((.06, .025, .015), .5), .03) for s in (-1, 1)]; cyl(.66, 0, .08, .06, .1, g, (0, math.pi/2, 0)); studio((1, .8, .5), (.5, .7, 1), (1, .9, .7), 768, 768, (.7, -1.7, 2.9), (0, 0, .05), 66)
def ad_phones():
    reset(); b = M((.02, .02, .025), .22); a = M((.1, .85, 1), .3, 5); bpy.ops.mesh.primitive_torus_add(major_radius=.62, minor_radius=.055, rotation=(math.pi/2, 0, 0), location=(0, 0, .75), major_segments=96); bpy.context.object.data.materials.append(M((.7, .7, .75), .12, 0, 1))
    for s in (-1, 1): cyl(s*.66, 0, .48, .30, .22, b, (0, math.pi/2, 0), 64); cyl(s*.80, 0, .48, .20, .02, a, (0, math.pi/2, 0), 64); cyl(s*.81, 0, .48, .15, .03, b, (0, math.pi/2, 0), 64); bpy.ops.mesh.primitive_torus_add(major_radius=.22, minor_radius=.09, rotation=(0, math.pi/2, 0), location=(s*.5, 0, .59)); bpy.context.object.data.materials.append(M((.03, .03, .03), .8))
    box(-.9, -.6, -.06, .9, .6, 0, M((.02, .02, .03), .05)); studio((.1, .7, 1), (1, .1, .6), (.5, .4, 1), 768, 768, (1.3, -3.1, 1.2), (0, 0, .65), 58)
def ad_cocktail():
    reset(); gl = M((1, 1, 1), .0, 0, 0, 1); spin([(0, .04), (.34, .02), (.34, 0), (0, 0)], gl); cyl(0, 0, .03, .022, .55, gl); spin([(.02, .56), (.52, 1.06), (.535, 1.06), (.03, .54)], gl); spin([(0, .60), (.40, .985), (0, .985)], M((1, .08, .28), .02, .25, 0, .8)); sph(.46, 0, 1.1, .12, M((.95, .75, .05), .3), (1, .3, 1)); sph(-.1, 0, .98, .07, M((.7, .01, .03), .1)); box(-1.4, -1, -.04, 1.4, 1, 0, M((.02, .005, .03), .04)); studio((1, .1, .5), (.1, .8, 1), (.7, .2, 1), 768, 1024, (0, -3.3, .75), (0, 0, .58), 68)
def ad_sushi():
    reset(); random.seed(5); box(-1.15, -.55, -.1, 1.15, .55, 0, M((.02, .02, .022), .15), .03)
    for i, (x, c) in enumerate(((-.75, (1, .22, .08)), (-.25, (.72, .03, .04)), (.25, (1, .82, .68)), (.75, (.95, .55, .08)))):
        for k in range(60): sph(x+random.uniform(-.15, .15), random.uniform(-.32, .32), random.uniform(.04, .2), .05, M((.95, .94, .9), .4), (1.5, .8, .8))
        o = box(x-.2, -.4, .2, x+.2, .4, .3, M(c, .12), .06); [box(x-.2, -.3+q*.16, .296, x+.2, -.285+q*.16, .304, M(tuple(min(1, v*1.5+.1) for v in c), .2)) for q in range(5)] if i != 3 else [sph(x+random.uniform(-.16, .16), random.uniform(-.34, .34), .33, .055, M((1, .25, .02), .03, .3, 0, .4)) for _ in range(46)]
    studio((1, .85, .65), (.6, .75, 1), (1, .7, .5), 1024, 640, (-.9, -2.5, 1.7), (0, 0, .1), 58)
def ad_coffee():
    reset(); c = M((.9, .88, .84), .12); spin([(0, .02), (.3, .02), (.34, .05), (.52, .55), (.5, .56), (.32, .08), (0, .06)], c); spin([(0, .5), (.49, .5)], M((.10, .035, .012), .08)); spin([(0, 0), (.62, 0), (.85, .09), (.83, .11), (.6, .03), (0, .03)], c); bpy.ops.mesh.primitive_torus_add(major_radius=.17, minor_radius=.045, rotation=(math.pi/2, 0, 0), location=(.56, 0, .33)); bpy.context.object.data.materials.append(c); random.seed(1); [sph(random.uniform(-1.3, 1.3), random.uniform(-.9, .6), .05, .07, M((.09, .035, .015), .3), (1.4, 1, .7)) for _ in range(50)]; sph(0, 0, .505, .2, M((.75, .5, .3), .3), (1, .8, .02)); studio((1, .72, .42), (1, .5, .3), (1, .85, .6), 768, 768, (0, -2.7, 1.7), (0, 0, .22), 60)
def ad_robot():
    reset(); w = M((.9, .92, .95), .15); k = M((.01, .012, .02), .05); sph(0, 0, 1.2, .42, w, (1.1, 1, .9)); sph(0, -.12, 1.2, .36, k, (1, .95, .72)); [sph(s*.13, -.44, 1.22, .05, M((.1, .9, 1), .3, 9), (1, .4, 1.4)) for s in (-1, 1)]; sph(0, 0, .5, .4, w, (1, .8, 1)); cyl(0, -.32, .5, .12, .03, M((1, .2, .5), .3, 6), (math.pi/2, 0, 0)); [sph(s*.52, 0, .55, .12, w, (.8, .8, 2.4)) for s in (-1, 1)]; [cyl(s*.44, 0, 1.2, .1, .1, M((1, .2, .5), .3), (0, math.pi/2, 0)) for s in (-1, 1)]; cyl(0, 0, 1.55, .015, .22, w); sph(0, 0, 1.8, .05, M((1, .2, .5), .3, 8)); studio((.2, .7, 1), (1, .3, .7), (.7, .8, 1), 768, 1024, (.5, -4, 1.1), (0, 0, .9), 60)
def ad_cat():
    reset(); g = M((.95, .93, .88), .14); r = M((.8, .02, .02), .2); y = M((1, .72, .2), .1, 0, 1); k = M((.01, .01, .01), .1); sph(0, 0, .5, .5, g, (1, .85, 1)); sph(0, -.06, 1.12, .4, g, (1.1, .95, .9)); [cyl(s*.27, -.02, 1.36, .13, .22, g, r2=.01) for s in (-1, 1)]; [cyl(s*.27, -.06, 1.38, .08, .15, r, r2=.01) for s in (-1, 1)]; [sph(s*.15, -.42, 1.17, .045, k, (1, .5, 1.5)) for s in (-1, 1)]; sph(0, -.45, 1.07, .03, r); bpy.ops.mesh.primitive_torus_add(major_radius=.34, minor_radius=.05, location=(0, -.03, .82)); bpy.context.object.data.materials.append(r); sph(0, -.38, .75, .09, y); sph(.46, -.16, 1.18, .13, g, (1, 1, 1.9)); sph(-.4, -.32, .5, .12, g, (1, 1, 1.4)); cyl(-.05, -.46, .18, .24, .05, y, (math.pi/2-.2, 0, 0), 48); [sph(s*.24, -.36, .08, .15, g, (1, 1.2, .7)) for s in (-1, 1)]; studio((1, .8, .4), (1, .3, .2), (1, .9, .6), 768, 1024, (0, -4., 1.1), (0, 0, .78), 66)
def ad_camera():
    reset(); k = M((.02, .02, .022), .45); s_ = M((.75, .76, .78), .2, 0, 1); box(-.7, -.2, 0, .7, .2, .75, k, .06); box(-.7, -.2, .62, .7, .2, .86, s_, .05); box(-.22, -.18, .84, .22, .18, 1.05, s_, .05); cyl(0, -.42, .36, .34, .26, k, (math.pi/2, 0, 0), 64); cyl(0, -.62, .36, .32, .16, s_, (math.pi/2, 0, 0), 64); cyl(0, -.71, .36, .27, .03, M((.05, .02, .12), .0, 0, .4), (math.pi/2, 0, 0), 64); sph(0, -.6, .36+.0, .2, M((.1, .03, .25), .0, .3), (1, .5, 1)); cyl(.45, 0, .86, .1, .06, s_); cyl(-.45, 0, .86, .13, .08, s_); box(.42, -.21, .55, .6, -.19, .62, M((1, .2, .05), .3, 3)); studio((1, .75, .5), (.3, .6, 1), (1, 1, 1), 1024, 768, (1.2, -3.1, 1.1), (0, -.1, .45), 62)
def ad_flower():
    reset(); 
    for q in range(3):
        for i in range(6+q*3): a = i*6.283/(6+q*3)+q*.3; r = .22+q*.2; o = sph(r*math.cos(a), r*.8*math.sin(a), .42-q*.1, .26, M((1, .32-q*.08, .55), .3, .05, 0, .2), (1.2, .7, .12)); o.rotation_euler = (0, .5-q*.35 if False else -.9+q*.35, a)
    sph(0, 0, .42, .11, M((1, .75, .1), .4, 1)); [sph(.05+.6*math.cos(a), .5*math.sin(a), .12, .3, M((.02, .16, .08), .3), (1.2, .5, .08)) for a in (.4, 2.2, 3.9, 5.4)]; box(-2, -2, -.06, 2, 2, 0, M((.005, .012, .03), .02)); studio((1, .5, .8), (.4, .6, 1), (1, .6, .8), 1024, 768, (0, -2.7, 1.5), (0, 0, .3), 60)
def ad_moto():
    reset(); r = M((.9, .03, .06), .12); k = M((.015, .015, .018), .4); c = M((.8, .8, .82), .12, 0, 1)
    for x in (-.85, .85): bpy.ops.mesh.primitive_torus_add(major_radius=.40, minor_radius=.10, rotation=(math.pi/2, 0, 0), location=(x, 0, .5), major_segments=64); bpy.context.object.data.materials.append(k); cyl(x, 0, .5, .30, .05, M((.1, .9, 1), .3, 3), (math.pi/2, 0, 0), 48); cyl(x, 0, .5, .26, .08, k, (math.pi/2, 0, 0), 48)
    sph(.12, 0, 1.0, .34, r, (1.5, .62, .72)); sph(.78, 0, 1.0, .27, r, (1.1, .62, 1)); sph(-.72, 0, 1.08, .2, r, (1.9, .5, .55)); box(-.55, -.14, .95, -.02, .14, 1.06, k, .05); box(-.4, -.17, .42, .42, .17, .85, k, .08); cyl(-.35, .2, .4, .07, .7, c, (0, math.pi/2-.15, 0)); box(1.0, -.12, 1.0, 1.05, .12, 1.08, M((1, 1, .9), .2, 14)); o = cyl(.72, .1, .8, .03, .7, c, (0, -.4, 0)); o = cyl(.72, -.1, .8, .03, .7, c, (0, -.4, 0)); studio((1, .2, .3), (.2, .6, 1), (1, .9, .8), 1280, 800, (1.5, -4.2, 1.1), (0, 0, .68), 58)
def ad_helmet():
    reset(); w = M((.92, .92, .94), .12); sph(0, 0, .7, .6, w); sph(0, -.13, .72, .50, M((.9, .55, .12), .02, 0, 1), (1, 1, .78)); bpy.ops.mesh.primitive_torus_add(major_radius=.42, minor_radius=.08, location=(0, 0, .16)); bpy.context.object.data.materials.append(M((.6, .6, .62), .2, 0, 1)); sph(0, .1, -.35, .62, w, (1.15, .8, .75)); [cyl(s*.58, 0, .72, .14, .14, M((.8, .1, .1), .3), (0, math.pi/2, 0)) for s in (-1, 1)]; [box(-.3+k*.16, -.47, -.4, -.18+k*.16, -.42, -.3, M(c, .4, 2)) for k, c in enumerate(((1, .1, .1), (.1, 1, .4), (.1, .5, 1), (1, .7, .1)))]; studio((.3, .5, 1), (1, .5, .3), (.8, .8, 1), 768, 1024, (.4, -3.8, .7), (0, 0, .4), 58)
def ad_koi():
    reset(); random.seed(6)
    def fish(x, y, z, a, s, c1, c2):
        P = [(math.cos(a)*u*s, math.sin(a)*u*s) for u in (0,)]; e = bpy.data.objects.new('e', None); bpy.context.scene.collection.objects.link(e); L = []
        for i in range(16): t = i/15; r = .26*s*math.sin(math.pi*min(1, t*.86+.13))**.8*(1-.45*t); bx = (t-.5)*2*s; by = .22*s*math.sin(t*4.2); o = sph(bx, by, 0, r, M(c1 if (i*7) % 5 < 3 else c2, .12), (1.3, .8, 1)); L.append(o)
        ty = .22*s*math.sin(4.2); [L.append(sph(1.12*s, ty-.02*s+k*.10*s, 0, .20*s, M(c2, .25), (1.3, .38, .10))) for k in (-1, 1)]; fy = .22*s*math.sin(.3*4.2); [L.append(sph(-.42*s, fy+k*.30*s, -.03, .15*s, M(c2, .25), (.75, 1.15, .08))) for k in (-1, 1)]
        for o in L: o.parent = e
        e.location = (x, y, z); e.rotation_euler = (random.uniform(-.2, .2), 0, a)
    fish(-.3, 0, .2, .3, .85, (.95, .93, .9), (1, .16, .03)); fish(.5, .5, -.2, 2.4, .7, (1, .2, .04), (.95, .93, .9)); fish(-.1, -.7, -.3, -2.8, .6, (.02, .02, .03), (.95, .75, .3)); studio((1, .8, .6), (.3, .7, 1), (1, 1, 1), 1024, 1024, (0, -.6, 4.6), (0, -.1, 0), 58)
ADS = dict(can=ad_can, ramen=ad_ramen, perfume=ad_perfume, orb=ad_orb, burger=ad_burger, sneaker=ad_sneaker, watch=ad_watch, phones=ad_phones, cocktail=ad_cocktail, sushi=ad_sushi, coffee=ad_coffee, robot=ad_robot, cat=ad_cat, camera=ad_camera, flower=ad_flower, moto=ad_moto, helmet=ad_helmet, koi=ad_koi)
for i in range(len(ROOMS)):
    if not argv or f'r{i}' in argv or 'rooms' in argv: render_room(i)
for k, f in ADS.items():
    if not argv or k in argv or 'ads' in argv: f(); bpy.context.scene.render.filepath = f'{WORK}/ad_{k}.png'; bpy.ops.render.render(write_still=True)
