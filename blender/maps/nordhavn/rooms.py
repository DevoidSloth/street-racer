"""Stage (Blender, Cycles): eight cosy Nordic interiors, pre-projected -> work/room_X.png (helpers from blender/city/rooms.py)"""
import bpy, math, os, random, sys
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, 'work'); W, H, D = 4., 3., 4.
argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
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
def person(x, y, z=0, sit=False, c=None):
    c = c or random.choice([(.03, .03, .05), (.25, .24, .22), (.10, .03, .03), (.03, .06, .10)]); b = M(c, .8); sk = M((.45, .28, .2), .6); hr = M((.012, .01, .01), .5); h = .55 if sit else .95
    if not sit: box(x-.14, y-.09, z, x-.01, y+.09, z+.9, M((.02, .02, .03), .8), .04); box(x+.01, y-.09, z, x+.14, y+.09, z+.9, M((.02, .02, .03), .8), .04)
    box(x-.21, y-.12, z+h-.05, x+.21, y+.12, z+h+.55, b, .08); sph(x, y, z+h+.74, .115, sk, (.9, 1, 1.15)); sph(x, y+.02, z+h+.80, .125, hr, (.95, 1, .95))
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
WD = (.42, .24, .12); DK = (.16, .08, .035); PINE = (.62, .40, .20); IRN = (.02, .02, .022); RED = (.42, .03, .02); CRM = (.80, .72, .58)
def candle(x, y, z, h=.16): cyl(x, y, z, .022, h, M((.9, .85, .7), .5)); sph(x, y, z+h+.03, .017, M((1, .62, .22), .5, 60), (1, 1, 1.9))
def lamp(x, y, z, r=.22, e=3, c=(1, .72, .40)): cyl(x, y, z, r, r*.95, M((1, .80, .52), .6, e), r2=r*.55); cyl(x, y, z+r*.9, .008, H-z-r*.9, M(IRN)); pt(x, y, z-.05, (1, .62, .32), e*10, .1)
def table(x, y, w, d, h=.74, c=WD, cloth=None):
    box(x-w/2, y-d/2, h-.05, x+w/2, y+d/2, h, M(cloth or c, .5), .012)
    for a in (-1, 1):
        for b in (-1, 1): cyl(x+a*(w/2-.08), y+b*(d/2-.08), 0, .03, h-.05, M(c, .5))
def chair(x, y, f=1, c=DK):
    m = M(c, .5); box(x-.21, y-.2, .43, x+.21, y+.2, .47, m, .01); [cyl(x+a*.18, y+b*.17, 0, .018, .44, m, v=10) for a in (-1, 1) for b in (-1, 1)]; [cyl(x+a*.18, y+f*.18, .45, .016, .55, m, v=10) for a in (-1, 0, 1)]; box(x-.21, y+f*.18-.015, .93, x+.21, y+f*.18+.015, 1.03, m, .01)
def tree(x, y, h=1.9):
    g = M((.025, .09, .035), .9)
    for i in range(7): z = .2+i/7*(h-.3); r = .62*(1-i/7.5); o = cyl(x, y, z, r, h*.24, g, v=13, r2=r*.25)
    for i in range(70): t = random.random()**1.3; a = random.uniform(0, 6.28); r = .62*(1-t)*1.0+.03; sph(x+r*math.cos(a), y+r*math.sin(a), .28+t*(h-.35), random.choice([.016, .018, .035]), M(*random.choice([((1, .60, .22), .5, 35), ((1, .60, .22), .5, 35), ((.6, .02, .02), .15, 0), ((.8, .5, .12), .2, 0, 1)])))
    sph(x, y, h+.02, .07, M((1, .7, .3), .5, 25))
def frame(x, z, w, h, c, y=D-.02): box(x-w/2, y-.03, z-h/2, x+w/2, y, z+h/2, M(random.choice([DK, (.6, .42, .15), WD]), .4)); box(x-w/2+.05, y-.035, z-h/2+.05, x+w/2-.05, y-.03, z+h/2-.05, M(c, .6))
def wainscot(c, h=1.0):
    m = M(c, .5)
    for i in range(20): x = -W/2+.1+i*.2; box(x-.092, D-.03, 0, x+.092, D, h, m, .008)
    for i in range(20): y = .1+i*.2; [box(s*W/2-(.03 if s > 0 else 0), y-.092, 0, s*W/2+(0 if s > 0 else .03), y+.092, h, m, .008) for s in (-1, 1)]
    box(-W/2, D-.06, h, W/2, D, h+.05, m); [box(s*(W/2)-(.06 if s > 0 else 0), 0, h, s*W/2+(0 if s > 0 else .06), D, h+.05, m) for s in (-1, 1)]
def beams(c=DK): [box(-W/2, y-.09, H-.2, W/2, y+.09, H, M(c, .6), .01) for y in (.6, 1.6, 2.6, 3.6)]
def stove(x, y): cyl(x, y, .12, .26, 1.0, M(IRN, .4)); cyl(x, y, 1.12, .07, 2, M(IRN, .4)); box(x-.13, y-.29, .35, x+.13, y-.25, .62, M((1, .35, .06), .5, 14), .01); pt(x, y-.5, .5, (1, .35, .1), 18, .15)
def rug(x, y, w, d, c): box(x-w/2, y-d/2, 0, x+w/2, y+d/2, .015, M(c, .95)); [box(x-w/2+.1+i*(w-.2)/6, y-d/2, .014, x-w/2+.16+i*(w-.2)/6, y+d/2, .018, M(CRM, .95)) for i in range(7)]
def arm(x, y, c): m = M(c, .9); box(x-.4, y-.38, .12, x+.4, y+.38, .45, m, .08); box(x-.4, y+.24, .3, x+.4, y+.42, 1.02, m, .09); [box(x+s*.4-.08, y-.38, .2, x+s*.4+.08, y+.38, .64, m, .07) for s in (-1, 1)]
def r0(): shell((.30, .10, .07), (.30, .16, .08), CRM); wainscot((.60, .52, .40)); beams(); tree(-1.25, 2.7); stove(1.45, 3.45); arm(.35, 2.5, (.12, .20, .16)); rug(0, 1.9, 2.4, 1.6, RED); frame(.1, 1.9, .8, .6, (.2, .3, .35)); frame(.85, 1.75, .4, .5, (.5, .3, .15)); lamp(.95, 1.2, 1.55, .2, 2.5); shelf(-.55, .0, 3.6, 3.98, 4, 1.5, .8, .06, DK); pt(-1.2, 1.6, 1.4, (1, .6, .3), 14)
def r1(): shell((.55, .42, .22), (.35, .2, .1), CRM); wainscot((.10, .20, .22), .9); table(0, 2.0, 1.9, .95, cloth=(.75, .70, .62)); [chair(x, y, f) for x in (-.55, .1, .7) for y, f in ((2.65, 1), (1.35, -1))]; [candle(x, 2.0, .74, .16+.05*(i % 2)) for i, x in enumerate((-.5, -.25, 0, .25, .5))]; lamp(0, 2.0, 1.75, .30, 4); person(-.6, 2.75, 0, True, (.35, .05, .04)); person(.75, 2.75, 0, True, (.1, .15, .25)); [frame(x, 1.85, .5, .65, c) for x, c in ((-1.3, (.15, .25, .3)), (-.6, (.5, .35, .2)), (.6, (.3, .1, .08)), (1.3, (.2, .3, .2)))]; box(-1.98, 2.6, 0, -1.55, 3.8, 1.0, M(DK, .4), .02); lamp(1.6, 3.4, 1.2, .16, 2)
def r2(): shell((.62, .60, .52), (.42, .28, .16), CRM); beams(PINE); box(-1.9, 3.3, 0, 1.9, 3.95, .9, M((.10, .22, .24), .5), .01); box(-1.95, 3.25, .9, 1.95, 3.98, .95, M(WD, .3)); shelf(-1.8, .5, 3.7, 3.98, 1, .1, .8); [box(-1.8, 3.72, z, .6, 3.98, z+.03, M(WD)) for z in (1.45, 1.85)]; [cyl(random.uniform(-1.7, .5), 3.85, z+.03, .05, random.uniform(.1, .22), M(random.choice([CRM, RED, (.1, .2, .3), (.7, .5, .2)]), .3)) for z in (1.45, 1.85) for _ in range(9)]; stove(1.4, 3.5); [cyl(-1.5+i*.28, 3.96, 1.32-.1*(i % 2), .08+.02*(i % 3), .02, M((.75, .35, .15), .15, 0, 1), (1.57, 0, 0)) for i in range(5)]; table(-.2, 1.7, 1.3, .8, c=PINE); chair(.75, 1.7); [candle(-.2+i*.15, 1.7, .74) for i in (-1, 0, 1)]; lamp(-.2, 1.7, 1.7, .25, 3.5); lamp(-1.3, 3.0, 1.9, .15, 2.5); person(.2, 3.0, 0, False, (.5, .42, .3))
def r3(): shell((.08, .13, .12), (.24, .13, .06), (.6, .52, .4)); beams(); shelf(-1.95, .7, 3.6, 3.98, 6, 2.6, .55, .05, DK); shelf(-1.98, -1.62, .8, 3.5, 6, 2.6, .55, .06, DK); arm(.55, 2.2, (.30, .06, .04)); lamp(1.2, 2.5, 1.45, .2, 4); table(-.5, 1.9, 1.0, .6, .5); candle(-.6, 1.9, .5); candle(-.35, 1.95, .5, .22); rug(0, 2., 2.6, 1.5, (.12, .16, .24)); frame(1.35, 1.7, .7, .9, (.45, .3, .15)); pt(-.8, 1.6, 2.2, (1, .62, .33), 26)
def counter(c=DK): box(-1.9, 1.7, 0, 1.0, 2.2, .95, M(c, .4), .02); box(-1.95, 1.65, .95, 1.05, 2.25, 1.0, M(WD, .25), .01)
def r4(): # bakery
    shell((.66, .52, .34), (.4, .3, .2), CRM); counter((.12, .24, .22)); person(-.6, 2.7, 0, False, (.75, .7, .62)); [box(-1.9, 3.55, z, 1.9, 3.98, z+.04, M(WD)) for z in (1.0, 1.45, 1.9)]; [sph(random.uniform(-1.8, 1.8), 3.7, z+.10, .1, M(random.choice([(.55, .26, .08), (.42, .18, .05), (.68, .40, .16)]), .6), (random.uniform(1, 1.7), .8, .65)) for z in (1.0, 1.45, 1.9) for _ in range(13)]; [sph(-1.75+i*.21, 1.95, 1.05, .08, M((.60, .30, .1), .5), (1.2, 1, .6)) for i in range(13)]; [lamp(x, 1.9, 2.0, .2, 4) for x in (-1.3, -.2, .9)]; box(.2, .6, 0, 1.7, 1.0, .5, M(WD, .5)); [sph(.35+i*.2, .8, .58, .1, M((.55, .26, .08), .6), (1, .9, .7)) for i in range(7)]; pt(0, 2.9, 2.6, (1, .65, .35), 45)
def r5(): # toys
    shell((.42, .06, .05), (.4, .26, .14), CRM); shelf(-1.95, 1.95, 3.5, 3.98, 5, 2.5, .95, .14, WD, 1.1); shelf(-1.98, -1.6, .6, 3.4, 5, 2.5, .95, .16, WD, 1.1); tree(1.1, 2.0, 2.1); table(-.4, 1.4, 1.3, .7, .6, PINE); [box(-.95+i*.24, 1.25, .6, -.79+i*.24, 1.42, .6+random.uniform(.1, .3), M(random.choice([RED, (.05, .2, .3), (.7, .5, .1), (.1, .3, .12)]), .4), .01) for i in range(5)]; [lamp(x, 1.8, 2.1, .18, 4, ) for x in (-1.1, .1)]; [sph(-1.7+i*.31, .5, 2.6-.12*((i % 5)-2)**2*.2, .06, M((1, .6, .2), .5, 14)) for i in range(12)]; pt(-.3, 2.4, 2.5, (1, .66, .36), 50)
def r6(): # cafe
    shell((.10, .20, .19), (.26, .15, .08), (.55, .45, .33)); wainscot(DK, 1.1); beams(); [(table(x, y, .7, .7), chair(x+.0, y+.5), chair(x, y-.5, -1), candle(x, y, .74, .1)) for x, y in ((-1.2, 1.2), (.2, 1.5), (1.3, 2.4))]; person(-1.2, 1.75, 0, True, (.45, .1, .06)); person(.2, 2.05, 0, True, (.1, .15, .22)); person(1.3, 2.95, 0, True, (.35, .3, .22)); counter(); [cyl(-1.8+i*.13, 3.85, z, .035, .24, M(random.choice([(.1, .25, .1), (.4, .15, .03), (.5, .4, .2)]), .1)) for z in (1.3, 1.75) for i in range(28)]; [box(-1.9, 3.75, z-.03, 1.9, 3.98, z, M(WD)) for z in (1.3, 1.75)]; [lamp(x, y, 1.9, .17, 4) for x, y in ((-1.2, 1.2), (.2, 1.5), (1.3, 2.4), (-.8, 2.9))]; pt(0, 3.3, 2.4, (1, .6, .3), 26)
def r7(): # wool and lanterns
    shell((.58, .46, .32), (.36, .22, .12), CRM); shelf(-1.95, 1.95, 3.45, 3.98, 6, 2.6, .8, .22, PINE, .8); shelf(1.6, 1.98, .7, 3.3, 6, 2.6, .8, .22, PINE, .8); table(-.5, 1.6, 1.5, .8, .7); [box(-1.1+i*.3, 1.35, .7, -.86+i*.3, 1.8, .7+random.uniform(.08, .28), M(random.choice([RED, CRM, (.08, .16, .24), (.45, .28, .1)]), .95), .03) for i in range(4)]; [(sph(x, y, z, .13, M((1, .55, .2), .5, 9)), cyl(x, y, z+.1, .006, H-z-.1, M(IRN))) for x, y, z in ((-1.4, 1.2, 2.2), (-.7, 2.2, 2.4), (.2, 1.3, 2.15), (.9, 2.4, 2.35), (1.3, 1.1, 2.3))]; pt(-.3, 2.3, 2.3, (1, .65, .35), 50); person(.8, 2.8, 0, False, (.4, .3, .2))
for i, f in enumerate((r0, r1, r2, r3, r4, r5, r6, r7)):
    if argv and str(i) not in argv: continue
    random.seed(30+i); s = reset(); f(); c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); s.collection.objects.link(o); s.camera = o; o.location = (0, -D, H/2); o.rotation_euler = (math.pi/2, 0, 0); c.sensor_width = 36; c.lens = 36*D/W; c.clip_start = D*.999
    s.render.resolution_x, s.render.resolution_y = 512, 384; s.render.filepath = f'{WORK}/room_{i}.png'; bpy.ops.render.render(write_still=True)
if not argv: 
    import numpy as np; A = np.zeros((1024, 2048, 4), np.float32)
    for i in range(8): im = bpy.data.images.load(f'{WORK}/room_{i}.png'); a = np.array(im.pixels[:], np.float32).reshape(384, 512, 4); a = a[np.minimum((np.arange(512)*.75).astype(int), 383)]; r, c = 1-(i>>2), i & 3; A[r*512:r*512+512, c*512:c*512+512] = a
    o = bpy.data.images.new('a', 2048, 1024); o.pixels.foreach_set(A.ravel()); o.filepath_raw = WORK+'/rooms.png'; o.file_format = 'PNG'; o.save()
