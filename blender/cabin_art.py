#!/usr/bin/env python3
"""Cabin artwork (python3 + PIL + numpy, no Blender): shared material detail strip, shared label atlas, one dial atlas per car.
usage: python3 blender/cabin_art.py [detail] [labels] [dials:<id>|dials]"""
import sys, os, math, json, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'assets', 'cars', 'cabin'); os.makedirs(OUT, exist_ok=True)
FD = '/System/Library/Fonts/Supplemental/'; FONT = dict(din=FD+'DIN Alternate Bold.ttf', dinc=FD+'DIN Condensed Bold.ttf', fut=FD+'Futura.ttc', gill=FD+'GillSans.ttc', helv='/System/Library/Fonts/HelveticaNeue.ttc')
def font(n, s): return ImageFont.truetype(FONT[n], max(4, int(round(s))))
# ------------------------------------------------------------------ tiling detail layers
N = 512
LAYERS = ['leather', 'plastic', 'knit', 'dots', 'suede', 'carpet', 'webbing', 'brushed', 'twill', 'perf', 'felt', 'smudge', 'wood']
def fb(rng, b0, b1, power=1.):
    """tiling band-passed noise, frequencies b0..b1 cycles per tile"""
    f = np.fft.fft2(rng.normal(size=(N, N))); k = np.hypot(*np.meshgrid(np.fft.fftfreq(N)*N, np.fft.fftfreq(N)*N)); m = (k > b0) & (k < b1); a = np.real(np.fft.ifft2(f*m/np.maximum(k, 1)**power)); return a/a.std()
def cells(rng, n, jit=.85, aniso=1.):
    """tiling worley: F1, F2-F1, id"""
    g = np.stack(np.meshgrid(np.arange(n), np.arange(n), indexing='ij'), -1)+.5+(rng.random((n, n, 2))-.5)*jit; y, x = np.meshgrid((np.arange(N)+.5)/N*n, (np.arange(N)+.5)/N*n, indexing='ij'); iy, ix = y.astype(int), x.astype(int); F = np.full((N, N, 2), 9.); idd = np.zeros((N, N))
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            jy, jx = (iy+dy) % n, (ix+dx) % n; p = g[jy, jx]; d = np.hypot((p[..., 0]-jy+iy+dy-y), (p[..., 1]-jx+ix+dx-x)*aniso); c = d < F[..., 0]; F[..., 1] = np.where(c, F[..., 0], np.minimum(F[..., 1], d)); F[..., 0] = np.where(c, d, F[..., 0]); idd = np.where(c, (jy*n+jx)*.61803 % 1, idd)
    return F[..., 0], F[..., 1]-F[..., 0], idd
sst = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
def blur(a, s): k = np.hypot(*np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N))); return np.real(np.fft.ifft2(np.fft.fft2(a)*np.exp(-2*(math.pi*k*s)**2)))
def layer(n):
    r = np.random.default_rng(abs(hash(n)) % 1000 if False else LAYERS.index(n)+11); y, x = np.meshgrid(np.arange(N)/N, np.arange(N)/N, indexing='ij'); tp = 2*math.pi
    if n == 'leather':   # irregular pebbles with creases and pores
        w = fb(r, 2, 9)*.010; a, b, i = cells(r, 26, .95); a2, b2, _ = cells(r, 61, .95); h = sst(0, .30, blur(b, 1.0))*.75+sst(0, .25, b2)*.22+.10*(i-.5)+fb(r, 30, 160)*.028; c = .55+.45*sst(0, .22, b); return h*3.2, c
    if n == 'plastic': a, b, i = cells(r, 74, .9); h = sst(.02, .32, blur(b, .8))*.5+fb(r, 40, 200)*.10+fb(r, 5, 20)*.05; return h*1.9, .72+.28*sst(0, .25, b)
    if n == 'knit':   # warp knit: columns of leaning loops
        u, v = x*48, y*64; c = np.floor(u); s = np.where(c % 2 > 0, 1, -1); uu = u-c-.5; q = v+uu*s*1.1; h = (1-np.abs(uu)*1.75)*.9+.45*np.cos(q*tp); h = np.maximum(h, -.4)+fb(r, 60, 220)*.13+fb(r, 3, 12)*.05; return h*1.25, .62+.38*sst(-.4, .9, h)
    if n == 'dots':   # sport cloth: raised lozenges in a fine weave
        u, v = x*10, y*20; c = np.floor(v); uu = (u+.5*(c % 2)) % 1-.5; vv = v-c-.5; d = np.hypot(uu*1.05, vv*.62); m = 1-sst(.20, .30, d); f = .5*np.sin(x*tp*112)*np.sin(y*tp*112)+fb(r, 70, 230)*.12; h = f*(1-m*.75)*.55-m*1.0; h = blur(h, .6); return h*1.7, np.where(m > .5, .50, 1.)*0+(1-.52*blur(m, 1.2))*(.82+.18*f)
    if n == 'suede': h = fb(r, 25, 230, .3)*.35+fb(r, 3, 14)*.35; return h*.9, np.clip(.80+.16*fb(r, 3, 16)+.09*fb(r, 60, 240, 0), .4, 1.2)
    if n == 'carpet': a, b, i = cells(r, 44, .95, .7); h = (1-a*1.2)*1.2+.5*i+fb(r, 60, 230)*.25; return h*2.4, np.clip(.45+.55*(1-a*1.3)+.25*(i-.5)+fb(r, 80, 240)*.10, .1, 1.3)
    if n == 'webbing': u = x*16; v = y*32; hb = np.abs(((v+np.where((u % 4) < 2, u, -u)*1.0) % 1)-.5)*2; h = hb*.8+.35*np.sin(x*tp*64)+fb(r, 90, 240)*.10; return h*1.5, .66+.34*hb
    if n == 'brushed': a = fb(r, 30, 250, 0); k = np.exp(-np.linspace(-3, 3, 121)**2); q = np.fft.ifft2(np.fft.fft2(a)*np.fft.fft2(np.pad(np.ones((1, 190))/190, ((0, N-1), (0, N-190))))).real; q /= q.std(); return q*.20, .90+.055*q
    if n == 'twill': c = 32; u, v = x*c, y*c; iu, iv = np.floor(u).astype(int), np.floor(v).astype(int); o = ((iu+iv) % 4) < 2; fu, fv = u-iu-.5, v-iv-.5; h = np.where(o, .5-fv**2*1.6, .5-fu**2*1.6)+np.where(o, .05*np.sin(v*tp*7), .05*np.sin(u*tp*7)); return h*1.2, np.where(o, 1., .55)+.0*h
    if n == 'perf': q = 20; v = y*q*1.1547*0+y*q; c = np.floor(v); u = x*q+.5*(c % 2); d = np.hypot(u-np.floor(u)-.5, (v-c-.5)*.9); m = sst(.24, .32, d); return blur(m, .8)*2.2, .06+.94*m
    if n == 'felt': h = fb(r, 18, 200, .4)*.5+fb(r, 2, 8)*.12; return h*.8, np.clip(.90+.07*fb(r, 30, 220, .2), .5, 1.2)
    if n == 'smudge':   # finger marks, wipe arcs and settled dust: used as a mask
        im = Image.new('L', (N, N), 0); g = ImageDraw.Draw(im)
        for _ in range(26):
            cx, cy, s, a = r.random()*N, r.random()*N, r.uniform(20, 34), r.uniform(0, 3.1); t = Image.new('L', (96, 96), 0); q = np.stack(np.meshgrid(np.arange(96)-48, np.arange(96)-48), -1).astype(float); X = q[..., 0]*math.cos(a)+q[..., 1]*math.sin(a); Y = (q[..., 1]*math.cos(a)-q[..., 0]*math.sin(a))/1.35; d = np.hypot(X, Y); wv = .5+.5*np.sin(np.hypot(X-6, Y+9)*1.9+2*np.sin(Y*.11)); z = (1-sst(s*.55, s*.8, d))*wv*r.uniform(70, 190); t = Image.fromarray(z.astype(np.uint8)); im.paste(Image.new('L', (96, 96), 255), (int(cx)-48, int(cy)-48), t)
        m = np.asarray(im)/255.; m = np.maximum(m, np.maximum(np.roll(m, N//2, 0), np.roll(m, N//2+37, 1))*.5); st = fb(r, 2, 10)*.12+.25; dst = (fb(r, 90, 250, 0) > 3.0)*.9; return fb(r, 3, 12)*.05, np.clip(m*.7+st+blur(dst, .7)*1.6, 0, 1)
    if n == 'wood': g = y*7+.55*fb(r, 1, 4)*.35+.05*fb(r, 4, 20); q = np.abs((g % 1)-.5)*2; pores = np.maximum(0, fb(r, 40, 250, 0)); k = np.fft.fft2(np.pad(np.ones((1, 40))/40, ((0, N-1), (0, N-40)))); pores = np.fft.ifft2(np.fft.fft2(pores)*k).real; return -pores*.4, np.clip(.45+.55*q**.7-.25*(pores-pores.mean())/pores.std()*.3, .1, 1.2)
def detail():
    ims = []
    for n in LAYERS:
        h, c = layer(n); gx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*.5; gy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*.5; k = 1/np.sqrt(gx*gx+gy*gy+1); ims.append(np.stack([-gx*k*.5+.5, gy*k*.5+.5, np.clip(c, 0, 1.3)/1.3], -1))
    a = (np.clip(np.concatenate(ims), 0, 1)*255+.5).astype(np.uint8); Image.fromarray(a).save(OUT+'/detail.webp', quality=93, method=6); Image.fromarray(a).save(os.environ.get('CABIN_SCRATCH', '/private/tmp/claude-501/s/903620751922/scratchpad/cabin')+'/detail.png'); print('detail', a.shape, os.path.getsize(OUT+'/detail.webp')//1000, 'KB')
# ------------------------------------------------------------------ labels (white on transparent, tinted by the shader)
def labels():
    S = 2; W = 1024; im = Image.new('L', (W*S, W*S), 0); rects = {}; x = y = 6; rowh = 0
    def put(name, img):
        nonlocal x, y, rowh
        w, h = img.size
        if x+w+10 > W*S: x = 6; y += rowh+12; rowh = 0
        im.paste(img, (x, y)); rects[name] = (x/(W*S), 1-(y+h)/(W*S), (x+w)/(W*S), 1-y/(W*S), round(w/h, 4)); x += w+12; rowh = max(rowh, h)
    def text(name, s, size=44, f='din', sp=0):
        F = font(f, size*S/2*1.6); wd = sum(F.getlength(c)+sp*S for c in s); t = Image.new('L', (int(wd)+8, int(size*S/2*1.75)), 0); d = ImageDraw.Draw(t); q = 4
        for c in s: d.text((q, t.size[1]/2), c, 255, F, anchor='lm'); q += F.getlength(c)+sp*S
        b = t.getbbox(); put(name, t.crop((b[0]-2, b[1]-2, b[2]+2, b[3]+2)))
    def icon(name, fn, w=96, h=96):
        k = 4; t = Image.new('L', (w*k, h*k), 0); fn(ImageDraw.Draw(t), k, t); put(name, t.resize((w, h), Image.LANCZOS))
    for n, s in dict(ac_auto='AUTO', ac_off='OFF', ac_mode='MODE', ac_ac='A/C', mode='MODE', disp='DISP', src='SRC', band='BAND', mute='MUTE', press='PRESS', hazard2='HAZARD', sw_attesa='AWD', brand1='KUROSHIO  DSP-9', mfd='DISPLAY', sill='GT-34', engine='ENGINE', eject='EJECT', am='AM', fm='FM', rear='REAR', cool='COOL', hot='HOT', lo='LO', hi='HI', pull='PULL', fan='FAN', push='PUSH', lights='LIGHTS', wiper='WIPER', wash='WASH', fuel='FUEL', oil='OIL', boost='BOOST').items(): text(n, s, sp=3 if n in ('sill', 'brand1') else 1)
    for i in range(1, 7): text(f'r{i}', str(i))
    tri = lambda d, k, c, r, a0=-90, w=0: d.polygon([(c[0]*k+r*k*math.cos(math.radians(a0+120*i)), c[1]*k+r*k*math.sin(math.radians(a0+120*i))) for i in range(3)], outline=255, width=w*k) if w else d.polygon([(c[0]*k+r*k*math.cos(math.radians(a0+120*i)), c[1]*k+r*k*math.sin(math.radians(a0+120*i))) for i in range(3)], fill=255)
    icon('hazard', lambda d, k, t: (tri(d, k, (48, 56), 44, w=5), tri(d, k, (48, 56), 23, w=5)))
    icon('temp_up', lambda d, k, t: tri(d, k, (48, 54), 30)); icon('temp_dn', lambda d, k, t: tri(d, k, (48, 42), 30, 90))
    def fan(d, k, t, r=30, c=(48, 48)):
        for i in range(3): a = math.radians(i*120); q = [(c[0]+r*.55*math.cos(a+s)*1, c[1]+r*.55*math.sin(a+s)) for s in (0,)][0]; d.ellipse([(q[0]-r*.42)*k, (q[1]-r*.42)*k, (q[0]+r*.42)*k, (q[1]+r*.42)*k], fill=255)
        d.ellipse([(c[0]-7)*k, (c[1]-7)*k, (c[0]+7)*k, (c[1]+7)*k], fill=0)
    icon('fan_up', lambda d, k, t: (fan(d, k, t, 34, (40, 48)), tri(d, k, (112, 52), 20)), 140); icon('fan_dn', lambda d, k, t: (fan(d, k, t, 26, (40, 48)), tri(d, k, (112, 44), 20, 90)), 140)
    def demist(d, k, t, rear):
        d.rounded_rectangle([12*k, 26*k, 84*k, 70*k], 6*k, outline=255, width=5*k) if rear else d.polygon([(18*k, 70*k), (6*k, 34*k), (48*k, 24*k), (90*k, 34*k), (78*k, 70*k)], outline=255, width=5*k)
        for x_ in (32, 48, 64): d.line([(x_*k+5*k*math.sin(v*.35), (88-v)*k) for v in range(0, 48)], fill=255, width=4*k)
    icon('ac_front', lambda d, k, t: demist(d, k, t, 0)); icon('ac_rear', lambda d, k, t: demist(d, k, t, 1))
    icon('ac_rec', lambda d, k, t: (d.arc([24*k, 28*k, 76*k, 70*k], -200, 110, 255, 5*k), tri(d, k, (30, 62), 13, 150), d.arc([4*k, 16*k, 92*k, 82*k], 190, 350, 255, 5*k)), 96)
    icon('socket', lambda d, k, t: (d.arc([28*k, 40*k, 68*k, 86*k], 0, 180, 255, 6*k), d.rectangle([44*k, 34*k, 52*k, 62*k], fill=255), d.arc([34*k, 8*k, 54*k, 28*k], 90, 270, 255, 4*k), d.arc([42*k, 8*k, 62*k, 28*k], -90, 90, 255, 4*k)))
    icon('sw_fog', lambda d, k, t: (d.pieslice([26*k, 24*k, 86*k, 72*k], -90, 90, fill=255), [d.line([(44*k, (32+i*12)*k), (12*k, (38+i*12)*k)], fill=255, width=4*k) for i in range(3)], d.line([(28*k+4*k*math.sin(v*.3), (24+v)*k) for v in range(50)], fill=255, width=4*k)))
    icon('sw_mir', lambda d, k, t: (d.rounded_rectangle([20*k, 28*k, 76*k, 66*k], 14*k, outline=255, width=5*k), [d.line([(x_*k+4*k*math.sin(v*.35), (84-v)*k) for v in range(0, 44)], fill=255, width=4*k) for x_ in (36, 48, 60)]))
    icon('bonnet', lambda d, k, t: (d.line([(8*k, 66*k), (24*k, 52*k), (100*k, 52*k), (112*k, 66*k), (8*k, 66*k)], fill=255, width=5*k), d.line([(26*k, 50*k), (84*k, 18*k)], fill=255, width=5*k)), 120)
    icon('win', lambda d, k, t: (d.polygon([(14*k, 78*k), (14*k, 46*k), (44*k, 18*k), (82*k, 18*k), (82*k, 78*k)], outline=255, width=5*k), d.line([(48*k, 36*k), (48*k, 66*k)], fill=255, width=4*k), tri(d, k, (48, 38), 9), tri(d, k, (48, 64), 9, 90))); icon('win_lock', lambda d, k, t: (d.rounded_rectangle([24*k, 44*k, 72*k, 80*k], 5*k, fill=255), d.arc([32*k, 16*k, 64*k, 66*k], 180, 360, 255, 6*k)))
    text('mir_lr', 'L  R'); icon('vent_o', lambda d, k, t: d.ellipse([20*k, 20*k, 76*k, 76*k], outline=255, width=8*k)); icon('vent_c', lambda d, k, t: d.ellipse([20*k, 20*k, 76*k, 76*k], fill=255))
    icon('stalk_l', lambda d, k, t: (d.pieslice([8*k, 26*k, 60*k, 70*k], 90, 270, fill=255), [d.line([(42*k, (30+i*12)*k), (66*k, (30+i*12)*k)], fill=255, width=4*k) for i in range(4)], [d.line([((84+30*j)*k, 30*k), ((84+30*j)*k, 66*k)], fill=255, width=5*k) for j in range(2)]), 130); icon('stalk_w', lambda d, k, t: (d.arc([10*k, 20*k, 86*k, 100*k], 200, 340, 255, 5*k), d.line([(48*k, 78*k), (70*k, 30*k)], fill=255, width=5*k), [d.line([((100+22*j)*k, 34*k), ((100+22*j)*k, 66*k)], fill=255, width=5*k) for j in range(3)]), 156)
    def gate(rows, n):
        def g(d, k, t):
            m = (n+1)//2; xs = [18+i*(60/(m-1)) for i in range(m)]; [d.line([(q*k, 26*k), (q*k, (70 if (i*2+2) <= n else 48)*k)], fill=255, width=4*k) for i, q in enumerate(xs)]; d.line([(xs[0]*k, 48*k), (xs[-1]*k, 48*k)], fill=255, width=4*k)
            for i in range(n): d.text((xs[i//2]*k, (14 if i % 2 == 0 else 83)*k), str(i+1), 255, font('din', 17*k), anchor='mm')
            if n == 6: d.line([(xs[-1]*k, 48*k), (92*k, 48*k), (92*k, 66*k)], fill=255, width=4*k); d.text((91*k, 80*k), 'R', 255, font('din', 17*k), anchor='mm')
            else: d.text((xs[-1]*k, 83*k), 'R' if n % 2 else '', 255, font('din', 17*k), anchor='mm')
        return g
    icon('gate6', gate(3, 6), 100, 96); icon('gate5', gate(3, 5)); icon('gate4', gate(2, 4))
    def dragon(d, k, t):   # house crest: a wave-backed serpent ring
        c = 96
        for i in range(260): a = -.6+i/260*5.6; r = 58+9*math.sin(i*.19); w = 9*(1-i/300)+2; x_, y_ = c+r*math.cos(a), c+r*math.sin(a); d.ellipse([(x_-w)*k, (y_-w)*k, (x_+w)*k, (y_+w)*k], fill=255)
        d.polygon([(140*k, 48*k), (178*k, 34*k), (168*k, 58*k), (184*k, 70*k), (150*k, 78*k)], fill=255); d.text((c*k, (c+3)*k), '34', 255, font('dinc', 78*k), anchor='mm')
    icon('emb_dragon', dragon, 192, 192); icon('horn', lambda d, k, t: (d.polygon([(20*k, 40*k), (34*k, 40*k), (62*k, 22*k), (62*k, 74*k), (34*k, 56*k), (20*k, 56*k)], fill=255), d.arc([54*k, 28*k, 84*k, 68*k], -60, 60, 255, 5*k)))
    # append only below this line: baked cabins keep their label coordinates
    for n, s in dict(toro_='TORO', corsa_='CORSA QUARANTA', stop='STOP', start='START', strada='STRADA', sport_='SPORT', corsam='CORSA', choke='CHOKE', heat='HEAT', ign='IGNITION', pump1='PUMP 1', pump2='PUMP 2', on='ON', off='OFF', brand2='TSUBAME', brand3='HALCYON  SOUND', brand4='NORDWIND', brand5='TANUKI  FM-AM', p_='P', d_='D', n_='N', rev='R', launch='LAUNCH', vol='VOL', tune='TUNE', set_='SET', menu='MENU', nav='NAV', media='MEDIA', phone='PHONE', trac='TRAC', def_='DEFROST', four='4WD', lock='LOCK', airbag='AIR BAG', turbo='TURBO', v8='V8', vtx='24 VALVE').items(): text(n, s, sp=1)
    icon('emb_bull', lambda d, k, t: (d.polygon([(x*k,y*k) for x,y in [(96,6),(174,51),(174,141),(96,186),(18,141),(18,51)]], outline=255, width=7*k), d.polygon([(x*k,y*k) for x,y in [(38,54),(62,84),(130,84),(154,54),(150,92),(124,108),(108,156),(84,156),(68,108),(42,92)]], fill=255)), 192, 192)
    icon('emb_forty', lambda d, k, t: (d.rounded_rectangle([12*k,12*k,180*k,180*k],30*k,outline=255,width=7*k), d.text((96*k,100*k),'40',255,font('dinc',130*k),anchor='mm')), 192, 192)
    icon('emb_nine', lambda d, k, t: (d.ellipse([8*k,8*k,184*k,184*k],outline=255,width=8*k), d.text((96*k,102*k),'9',255,font('fut',140*k),anchor='mm')), 192, 192)
    icon('emb_rotor', lambda d, k, t: ([d.arc([(96+34*math.cos(a)-92)*k,(96+34*math.sin(a)-92)*k,(96+34*math.cos(a)+92)*k,(96+34*math.sin(a)+92)*k],math.degrees(a)+138,math.degrees(a)+222,255,9*k) for a in (.52,2.62,4.71)], d.ellipse([64*k,64*k,128*k,128*k],outline=255,width=9*k)), 192, 192)
    icon('emb_mount', lambda d, k, t: (d.polygon([(x*k,y*k) for x,y in [(12,150),(70,46),(98,92),(120,60),(180,150)]], outline=255, width=9*k), d.line([(12*k,166*k),(180*k,166*k)],fill=255,width=8*k)), 192, 192)
    icon('emb_bird', lambda d, k, t: (d.polygon([(x*k,y*k) for x,y in [(6,60),(70,84),(96,40),(122,84),(186,60),(120,124),(96,160),(72,124)]], fill=255)), 192, 192)
    icon('emb_star', lambda d, k, t: (d.polygon([((96+(84 if i%2==0 else 36)*math.sin(i*math.pi/5))*k,(96-(84 if i%2==0 else 36)*math.cos(i*math.pi/5))*k) for i in range(10)], outline=255, width=8*k)), 192, 192)
    icon('emb_bolt', lambda d, k, t: (d.ellipse([10*k,10*k,182*k,182*k],outline=255,width=7*k), d.polygon([(x*k,y*k) for x,y in [(112,26),(56,106),(92,106),(78,166),(138,82),(100,82)]], fill=255)), 192, 192)
    icon('emb_wave', lambda d, k, t: ([d.arc([(x-32)*k,(y-32)*k,(x+32)*k,(y+32)*k],180,360,255,9*k) for y in (84,124) for x in (32,96,160)], d.ellipse([4*k,4*k,188*k,188*k],outline=255,width=7*k)), 192, 192)
    icon('emb_m', lambda d, k, t: (d.polygon([((96+86*math.sin(i*math.pi/3))*k,(96-86*math.cos(i*math.pi/3))*k) for i in range(6)], outline=255, width=9*k), d.line([(x*k,y*k) for x,y in [(50,112),(96,66),(142,112)]], fill=255, width=13*k, joint='curve'), d.line([(66*k,134*k),(126*k,134*k)], fill=255, width=11*k)), 192, 192)
    icon('emb_k', lambda d, k, t: (d.rounded_rectangle([10*k,40*k,182*k,152*k],54*k,outline=255,width=8*k), d.text((96*k,98*k),'660',255,font('dinc',84*k),anchor='mm')), 192, 192)
    for n, s in dict(twin16='TWIN CAM 16', kage_='KAGE', hydro='HYDRO', cut='CUT-OFF', fire='FIRE', hayate_='HAYATE', bavar_='BAVAR', six='3.2', hold='HOLD', snow='SNOW', shiden_='SHIDEN', raijin_='RAIJIN VI', boxa_='BOXA', stallion_='STALLION', kei='KEITORA 660', highlow='H   L', diff='DIFF', b440='440', trip='TRIP', zero='ZERO', lamps='LAMPS', antilag='ALS', wd='AWD', tour='TOURER JZ', flat6='FLAT SIX', d4='D', kei6='660', bed='CARGO').items(): text(n, s, sp=1)
    im = im.resize((W, W), Image.LANCZOS); Image.merge('LA', (Image.new('L', im.size, 255), im)).save(OUT+'/labels.png', optimize=True); json.dump({k: [round(q, 5) for q in v] for k, v in rects.items()}, open(OUT+'/labels.json', 'w')); print('labels', len(rects), 'used height', round((y+rowh)/(W*S), 2))
# ------------------------------------------------------------------ dials: RGB = printed colour, alpha = share that is back-lit
# g: optional layout {cell: gauge}; cells A B (large) s0..s3 (small, upper row) t0 (tiny). a gauge is dict(k=kind, n divisions, sub, arc, names, title, unit, red, face, ink, sz, skip); kinds without n take the defaults in KIND
DIALS = dict(seiryu=dict(font='din', ink=(236, 238, 240), face=(17, 18, 20), lit=(255, 168, 92), red=(235, 38, 20), rpm=11, redline=8, speed=300, sub='x1000 r/min', style='sport', boost=2))
CELLS = dict(A=(.25, .25, .25), B=(.75, .25, .25), s0=(.125, .625, .125), s1=(.375, .625, .125), s2=(.625, .625, .125), s3=(.875, .625, .125))
KIND = dict(temp=dict(n=2, sub=2, arc=60, names=['C', '', 'H'], red=.92, sz=.20, small=True, pic='temp'), fuel=dict(n=2, sub=2, arc=60, names=['E', '', 'F'], sz=.20, small=True, pic='fuel'), boost=dict(n=6, sub=5, arc=135, names=['-1', '', '0', '.5', '1', '1.5', '2'], title='BOOST', unit='x100kPa', red=.84, sz=.115, small=True), oil=dict(n=6, sub=5, arc=135, names=['50', '', '90', '', '130', '', '170'], title='OIL', unit='\u00b0C', red=.84, sz=.11, small=True),
  oilp=dict(n=5, sub=2, arc=60, names=['0', '', '', '', '', '10'], title='', unit='', sz=.17, small=True, pic='oil'), volt=dict(n=4, sub=2, arc=60, names=['8', '', '12', '', '16'], unit='VOLT', sz=.17, small=True), clock=dict(n=12, sub=5, arc=180, names=['', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12'], sz=.15, small=True, hands=True), amp=dict(n=2, sub=4, arc=60, names=['-', '', '+'], unit='AMP', sz=.24, small=True))
def cardials():
    """per-car dial designs live beside the cabin that uses them: cabin_<id>.py has DIAL = dict(...)"""
    import glob, ast
    for f in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cabin_*.py')):
        t = ast.parse(open(f).read())
        for n in t.body:
            if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'DIAL': DIALS[os.path.basename(f)[6:-3]] = eval(compile(ast.Expression(n.value), f, 'eval'))
cardials()
def dials(cid):
    D = DIALS[cid]; K = 2; W = 2048*K//2; im = Image.new('RGB', (W, W), D['face']); al = Image.new('L', (W, W), 0); d, e = ImageDraw.Draw(im), ImageDraw.Draw(al); px = lambda u, v: (u*W, (1-v)*W); ink = D['ink']; rng = np.random.default_rng(3)
    def pol(c, r, a): return c[0]+r*math.sin(math.radians(a)), c[1]-r*math.cos(math.radians(a))   # angle clockwise from up
    def gauge(cu, cv, ru, a0, a1, n, sub, names, title='', red=None, unit='', skip=1, sz=.17, minor=True, small=False, face=None, ink=None, tk=1., turned=True, rn=None, ring=None):
        nonlocal_ink = ink or D['ink']; ink = nonlocal_ink; FC = face or D['face']
        c = px(cu, cv); R = ru*W; col = lambda f: D['red'] if red is not None and f >= red-1e-6 else ink
        d.ellipse([c[0]-R*1.02, c[1]-R*1.02, c[0]+R*1.02, c[1]+R*1.02], fill=FC)
        for q in range(90 if turned else 0): r = R*(1-q/90); s = 1+.55*(1-abs(q/90-.35)*1.3 if q > 0 else 0)*.35; d.ellipse([c[0]-r, c[1]-r, c[0]+r, c[1]+r], fill=tuple(min(255, int(x*s)) for x in FC))   # turned face
        if ring: d.arc([c[0]-R*ring[1], c[1]-R*ring[1], c[0]+R*ring[1], c[1]+R*ring[1]], 0, 360, fill=ring[0], width=max(1, int(R*ring[2])))
        def tick(f, r0, r1, w, cc):
            a = a0+(a1-a0)*f; p, q = pol(c, R*r0, a), pol(c, R*r1, a); 
            for g, v in ((d, cc), (e, 255)): g.line([p, q], fill=v, width=max(1, int(w*R*tk)))
        if red is not None:
            for g, v in ((d, D['red']), (e, 200)): g.arc([c[0]-R*.945, c[1]-R*.945, c[0]+R*.945, c[1]+R*.945], a0+(a1-a0)*red-90, a1-90, fill=v, width=int(R*.035))
        for i in range(n*sub+1): f = i/(n*sub); mj = i % sub == 0; hf = sub % 2 == 0 and i % sub == sub//2; (tick(f, .80 if mj else .855 if hf else .885, .945, .020 if mj else .010, col(f)) if mj or minor else 0)
        F = font(D['font'], R*sz*2.0)
        for i in range(0, n+1, skip):
            f = i/n; p = pol(c, R*(rn or (.655 if not small else .60)), a0+(a1-a0)*f); s = names(i)
            for g, v in ((d, col(f)), (e, 255)): g.text(p, s, v, F, anchor='mm')
        for s, yy, z in ((title, -.28, .10), (unit, .30, .072)):
            if s:
                for g, v in ((d, ink), (e, 235)): g.text((c[0], c[1]+R*yy), s, v, font(D['font'], R*z*2), anchor='mm')
    def both(fn, col=ink): fn(d, col); fn(e, 255)
    def pic(kind, cu, cv, col, up=False):
        x0, y0 = px(cu, cv); q = W*.0125; y0 = y0-q*7.6 if up else y0
        if kind == 'temp': both(lambda g, c: (g.line([(x0, y0+q*2.2), (x0, y0+q*4.4)], fill=c, width=int(q*.5)), g.ellipse([x0-q*.7, y0+q*3.9, x0+q*.7, y0+q*5.3], fill=c), [g.line([(x0+q*.2, y0+q*(2.5+i*.6)), (x0+q*1.1, y0+q*(2.5+i*.6))], fill=c, width=int(q*.25)) for i in range(3)]), col)
        if kind == 'fuel': both(lambda g, c: (g.rectangle([x0-q*1.1, y0+q*2.2, x0+q*.5, y0+q*5], fill=c), g.line([(x0+q*.5, y0+q*3), (x0+q*1.3, y0+q*3.4), (x0+q*1.3, y0+q*4.8)], fill=c, width=int(q*.35))), col)
        if kind == 'oil': both(lambda g, c: (g.polygon([(x0-q*1.8, y0+q*3.2), (x0-q*.9, y0+q*3.2), (x0-q*.5, y0+q*2.8), (x0+q*.5, y0+q*2.8), (x0+q*.5, y0+q*3.2), (x0+q*1.8, y0+q*2.9), (x0+q*.9, y0+q*4.6), (x0-q*.9, y0+q*4.6), (x0-q*1.8, y0+q*3.7)], fill=c), g.ellipse([x0+q*1.7, y0+q*3.8, x0+q*2.1, y0+q*4.5], fill=c)), col)
    m = D['rpm']; v = D['speed']; st_ = 20 if v > 120 else 10; mph = D.get('mph'); base = dict(A=dict(n=int(m), sub=5, arc=125, names=[str(i) for i in range(int(m)+1)], red=D['redline']/m, unit=D['sub'], sz=.125), B=dict(n=v//st_, sub=2, arc=125, names=[str(i*st_) for i in range(v//st_+1)], unit='mph' if mph else 'km/h', skip=1 if v <= 200 else 2, sz=.098), s0=dict(k='temp'), s1=dict(k='fuel'), s2=dict(k='boost'), s3=dict(k='oil')); G = {**base, **D.get('g', {})}
    for cl, q in G.items():
        q = {**(base[cl] if cl in 'AB' and 'k' not in q else {}), **KIND.get(q.get('k'), {}), **q}; [q.pop(z, None) for z in ('k',)]; arc = q.pop('arc'); a0, a1 = arc if isinstance(arc, tuple) else (-arc, arc); nm = q.pop('names'); pc = q.pop('pic', None); hands = q.pop('hands', False); col = q.get('ink') or ink; cu, cv, r_ = CELLS[cl]
        q = {**{z: D[z] for z in ('tk', 'turned', 'rn', 'ring') if z in D and not q.get('small')}, **{z: D[z] for z in ('tk', 'turned') if z in D}, **q}; gauge(cu, cv, r_, a0, a1, q.pop('n'), q.pop('sub'), (lambda i, nm=nm: nm[i]), **q)
        if pc: pic(pc, cu, cv, col, D.get('picup', False))
        if hands:
            c = px(cu, cv); R = r_*W
            for a, L_, w in ((305, .42, .045), (62, .62, .03)):
                for g, v_ in ((d, col), (e, 255)): g.line([pol(c, R*.1, a+180), pol(c, R*L_, a)], fill=v_, width=int(R*w))
            for g, v_ in ((d, col), (e, 120)): g.ellipse([c[0]-R*.06, c[1]-R*.06, c[0]+R*.06, c[1]+R*.06], fill=v_)
        if D.get('maker') and cl == D.get('makercell', 'A'):
            c = px(cu, cv)
            for g, v_ in ((d, col), (e, 200)): g.text((c[0], c[1]-r_*W*.33), D['maker'], v_, font(D['font'], r_*W*.085), anchor='mm')
    # telltales: 12 cells along the top
    cw = W/12; WC = [(255, 40, 20), (255, 150, 20), (255, 40, 20), (255, 40, 20), (255, 150, 20), (255, 40, 20), (255, 150, 20), (60, 130, 255), (255, 150, 20), (40, 255, 90), (40, 255, 90), (255, 255, 255)]
    def cell(i, fn):
        o = (i*cw, 0); k = cw/96; g_ = lambda *p: [(o[0]+a*k, o[1]+b*k) for a, b in p]; d.rectangle([o[0], 0, o[0]+cw, cw], fill=(0, 0, 0)); e.rectangle([o[0], 0, o[0]+cw, cw], fill=0)
        for g, v in ((d, WC[i]), (e, 255)): fn(g, v, g_, k)
    T = lambda s, z=40: (lambda g, v, p, k: g.text(p((48, 48))[0], s, v, font('din', z*k*1.4), anchor='mm')); ring = lambda s: (lambda g, v, p, k: (g.ellipse(p((22, 22))+p((74, 74)), outline=v, width=int(6*k)), g.arc(p((8, 12))+p((88, 84)), 130, 230, v, int(5*k)), g.arc(p((8, 12))+p((88, 84)), -50, 50, v, int(5*k)), g.text(p((48, 49))[0], s, v, font('din', 40*k), anchor='mm')))
    cell(0, ring('!')); cell(1, ring('ABS') if 0 else T('ABS', 26)); cell(2, lambda g, v, p, k: (g.rounded_rectangle(p((14, 32))+p((82, 76)), 4*k, outline=v, width=int(6*k)), g.rectangle(p((22, 22))+p((36, 32)), fill=v), g.rectangle(p((60, 22))+p((74, 32)), fill=v), g.line(p((24, 54), (40, 54)), fill=v, width=int(5*k)), g.line(p((56, 54), (72, 54)), fill=v, width=int(5*k)), g.line(p((64, 46), (64, 62)), fill=v, width=int(5*k)))); cell(3, lambda g, v, p, k: (g.polygon(p((12, 40), (30, 40), (38, 32), (58, 32), (58, 40), (84, 34), (86, 42), (66, 66), (30, 66), (12, 48)), outline=v, width=int(6*k)), g.ellipse(p((82, 52))+p((90, 64)), fill=v)))
    cell(4, lambda g, v, p, k: g.polygon(p((14, 60), (14, 40), (24, 40), (24, 30), (40, 30), (40, 22), (60, 22), (60, 30), (72, 30), (80, 42), (88, 42), (88, 66), (76, 72), (30, 72), (22, 60)), outline=v, width=int(7*k))); cell(5, lambda g, v, p, k: (g.ellipse(p((50, 14))+p((66, 30)), fill=v), g.line(p((56, 34), (44, 62), (20, 66)), fill=v, width=int(13*k)), g.line(p((66, 34), (32, 60)), fill=v, width=int(5*k)), g.ellipse(p((16, 36))+p((38, 58)), outline=v, width=int(5*k)))); cell(6, lambda g, v, p, k: (g.rectangle(p((26, 22))+p((56, 76)), fill=v), g.line(p((56, 38), (72, 46), (72, 70)), fill=v, width=int(6*k))))
    cell(7, lambda g, v, p, k: (g.pieslice(p((36, 22))+p((88, 74)), -90, 90, fill=v), [g.line(p((56, 28+i*13), (12, 28+i*13)), fill=v, width=int(6*k)) for i in range(4)])); cell(8, T('AWD', 24)); arrow = lambda s: (lambda g, v, p, k: g.polygon(p(*[(48+s*(a-48), b) for a, b in ((8, 48), (44, 16), (44, 36), (88, 36), (88, 60), (44, 60), (44, 80))]), fill=v)); cell(9, arrow(1)); cell(10, arrow(-1)); cell(11, lambda g, v, p, k: g.ellipse(p((10, 10))+p((86, 86)), fill=v))
    # what glows: ink tinted by lamp colour is done in the shader, alpha marks it
    if min(D['face']) > 150:   # pale faces: the whole face lights up and the figures stay dark (electroluminescent)
        cw_ = W//12; low = al.crop((0, cw_, W, W)).point(lambda v: int(max(0, 150-v*.75))); al.paste(low, (0, cw_))
    im.putalpha(al); im = im.resize((2048*K//4, 2048*K//4), Image.LANCZOS) if K > 2 else im; im.save(OUT+f'/{cid}_dials.webp', quality=90, method=6, exact=True); im.save(os.environ.get('CABIN_SCRATCH', '/private/tmp/claude-501/s/903620751922/scratchpad/cabin')+f'/{cid}_dials.png'); print('dials', cid, im.size, os.path.getsize(OUT+f'/{cid}_dials.webp')//1000, 'KB')
def screen():
    im = Image.new('RGB', (1024, 1024), (2, 3, 5)); d = ImageDraw.Draw(im); F = lambda s, f='din': font(f, s)
    d.rectangle([0, 512, 512, 1023], fill=(3, 6, 14)); B, O, W = (90, 170, 255), (255, 150, 60), (225, 235, 255)
    for i, (n, v, f) in enumerate((('BOOST', '1.18', .72), ('OIL TEMP', '104', .55), ('THROTTLE', '86', .86))):
        cx, cy, r = 90+i*166, 660, 70; d.arc([cx-r, cy-r, cx+r, cy+r], 135, 405, (30, 45, 70), 11); d.arc([cx-r, cy-r, cx+r, cy+r], 135, 135+270*f, O if f > .8 else B, 11); d.text((cx, cy), v, W, F(40), anchor='mm'); d.text((cx, cy+62), n, (130, 150, 180), F(17), anchor='mm')
    d.line([(16, 770), (496, 770)], fill=(40, 60, 90), width=2); y = [900-60*math.sin(i*.09)*math.exp(-((i-60)/60)**2)-abs(30*math.sin(i*.23)) for i in range(120)]; d.line([(16+i*4, v) for i, v in enumerate(y)], fill=O, width=4); d.text((20, 790), 'BOOST 20s', (130, 150, 180), F(20)); d.text((20, 530), 'MULTI DISPLAY', B, F(24)); d.text((492, 530), '23:47', W, F(24), anchor='ra')
    d.text((540, 1024-60), '24.5', (120, 255, 190), F(58), anchor='lm'); d.text((760, 1024-60), 'AUTO', (120, 255, 190), F(34), anchor='lm'); d.text((900, 1024-60), 'FAN 3', (120, 255, 190), F(34), anchor='lm'); d.text((760, 1024-157), 'FM 80.7', (255, 170, 70), F(58), anchor='mm'); d.text((640, 1024-293), '3', (255, 120, 40), F(120), anchor='mm')
    im.save(os.environ.get('CABIN_SCRATCH', '/private/tmp/claude-501/s/903620751922/scratchpad/cabin')+'/screen.png')
if __name__ == '__main__':
    a = sys.argv[1:] or ['detail', 'labels', 'dials']
    for q in a:
        if q == 'detail': detail()
        elif q == 'labels': labels()
        elif q == 'screen': screen()
        elif q.startswith('dials'): [dials(c) for c in (q[6:].split(',') if ':' in q else DIALS)]
