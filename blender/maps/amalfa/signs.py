"""Stage 4b (CPU): one painted sign per shop, no two alike -> public sign.webp (6 x 24 cells), work/m_signs.npz"""
import numpy as np, json, os, colorsys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import layout as L
from geo import Mesh, hexc
r = np.random.default_rng(41); SG = json.load(open(L.WORK+'/signs.json')); CW, CH = 340, 84; NC = 6; NR = -(-len(SG)//NC)
T = 'Bar,Caffè,Forno,Gelateria,Trattoria,Osteria,Enoteca,Pescheria,Ceramiche,Limoncello,Fioraio,Libreria,Sartoria,Farmacia,Pasticceria,Locanda,Tabacchi,Orologeria,Cartoleria,Sandali,Antichità,Drogheria,Friggitoria,Pensione,Barbiere,Salumeria,Profumi,Merceria,Ferramenta,Noleggio Barche,Pizzeria,Vini e Oli,Corallo,Cappelli'.split(',')
A = 'del Molo,Santa Rosalba,da Peppino,la Sirena,Tre Fontane,del Faro,Zia Carmela,il Gozzo,Miramare,Belvedere,da Assunta,Sant’Elmo Vecchio,la Lampara,dei Limoni,Punta Rossa,da Gennarino,la Conchiglia,Mezzaluna,del Duomo,Vico Stretto,Onda Blu,Fratelli Scarpa,la Terrazza,da Mimì,Ponte Antico,il Pescatore,Buonasera,delle Rose,Scirocco,Libeccio,la Cisterna,Nonna Titina,del Porto,Sole e Mare,da Ciro,la Ginestra,Vecchia Dogana,il Campanile,San Biagio,Stella Marina,la Botte,Capo Vento,Maestrale,da Filomena,il Cortile,la Rotonda'.split(',')
F = [('Didot.ttc', 0), ('Bodoni 72.ttc', 0), ('SnellRoundhand.ttc', 1), ('Copperplate.ttc', 0), ('Futura.ttc', 0), ('Baskerville.ttc', 1), ('GillSans.ttc', 1), ('Optima.ttc', 1), ('Cochin.ttc', 0), ('Palatino.ttc', 2), ('Rockwell.ttc', 0), ('BigCaslon.ttf', 0), ('Phosphate.ttc', 1), ('Zapfino.ttf', 0)]
def font(i, s):
    n, k = F[i % len(F)]
    for d in ('/System/Library/Fonts/', '/System/Library/Fonts/Supplemental/'):
        if os.path.exists(d+n):
            try: return ImageFont.truetype(d+n, s, index=k)
            except Exception: return ImageFont.truetype(d+n, s)
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/Georgia.ttf', s)
BG = ['#234a3c', '#1f3f5a', '#7a2a22', '#f2e7cc', '#e8d5a4', '#2b2622', '#c89a3a', '#f7f2e6', '#3f6a70', '#8a3f4c', '#efe0d0', '#4c5a34', '#d8cfb8', '#20353f']
sh = Image.new('RGB', (NC*CW, NR*CH)); names = []; ta = r.permutation(len(T)*8) % len(T); aa = np.concatenate([r.permutation(len(A)) for _ in range(5)]); used = set()
for i in range(len(SG)):
    j = i
    while (ta[j % len(ta)], aa[i]) in used: j += 1
    used.add((ta[j % len(ta)], aa[i])); t, a = T[ta[j % len(ta)]], A[aa[i]]; names.append(t+' '+a); bg = hexc(BG[r.integers(len(BG))])/255; h, s, v = colorsys.rgb_to_hsv(*bg); bg = tuple(int(q*255) for q in colorsys.hsv_to_rgb((h+r.normal(0, .02)) % 1, min(1, s*r.uniform(.8, 1.2)), min(1, v*r.uniform(.88, 1.1)))); dark = sum(bg) < 360; fg = [(244, 228, 186), (232, 196, 106), (250, 246, 236), (240, 205, 190)][r.integers(4)] if dark else [(40, 60, 52), (130, 40, 30), (34, 54, 84), (52, 40, 30)][r.integers(4)]
    im = Image.new('RGB', (CW*2, CH*2), bg); d = ImageDraw.Draw(im); b = r.integers(5); fi = int(r.integers(len(F)))
    if b == 1: d.rectangle([10, 10, CW*2-11, CH*2-11], outline=fg, width=4)
    if b == 2: d.rectangle([8, 8, CW*2-9, CH*2-9], outline=fg, width=2); d.rectangle([16, 16, CW*2-17, CH*2-17], outline=fg, width=3)
    if b == 3: d.rectangle([0, 0, CW*2, 12], fill=fg); d.rectangle([0, CH*2-12, CW*2, CH*2], fill=fg)
    if b == 4: [d.pieslice([x-30, y-30, x+30, y+30], 0, 360, outline=fg, width=4) for x in (0, CW*2) for y in (0, CH*2)]
    lay = r.integers(3); up = r.random() < .45; t2 = t.upper() if up else t
    def put(txt, box, f0):
        x0, y0, x1, y1 = box; s = int((y1-y0)*1.0)
        while s > 10:
            f = font(f0, s); q = d.textbbox((0, 0), txt, font=f)
            if q[2]-q[0] < x1-x0 and q[3]-q[1] < y1-y0: break
            s -= 3
        d.text(((x0+x1)/2-(q[0]+q[2])/2, (y0+y1)/2-(q[1]+q[3])/2), txt, font=f, fill=fg)
    X = CW*2; Y = CH*2
    if lay == 0: put(t2+' '+a, (34, 34, X-34, Y-34), fi)
    elif lay == 1: put(t2, (60, 22, X-60, 82), fi); put(a, (40, 88, X-40, Y-22), fi+int(r.integers(1, 5)))
    else: put(a, (40, 20, X-40, 100), fi); put(' · '.join(['dal '+str(int(r.integers(1871, 1968))), t.lower()]), (90, 112, X-90, Y-24), fi+3)
    im = im.resize((CW, CH), Image.LANCZOS); n = np.asarray(im).astype(float); g = np.asarray(Image.fromarray((r.random((9, 30))*255).astype('u1')).resize((CW, CH), Image.BICUBIC))/255.; n = n*(.86+.2*g[..., None])*(.97+.06*r.random((CH, CW, 1))); sh.paste(Image.fromarray(np.clip(n, 0, 255).astype('u1')), (i % NC*CW, i//NC*CH))
# posters under the signs: 12 to a row, every one its own bill
PO = json.load(open(L.WORK+'/posters.json')); PW, PH = 170, 242; PR = -(-len(PO)//12); full = Image.new('RGB', (NC*CW, NR*CH+PR*PH)); full.paste(sh, (0, 0)); SGH = NR*CH; q_ = np.random.default_rng(58)
EV = 'Festa di San Biagio,Regata dei Gozzi,Gran Ballo,Circo Moretti,Fiera del Limone,Concerto in Piazza,Notte di Fuochi,Corsa in Salita,Teatro Aurora,Opera dei Pupi,Mercato del Pesce,Palio del Mare,Cinema Arena,Sagra delle Alici,Banda Civica,Mostra di Ceramica,Traghetto,Cabaret,Gita alle Grotte,Serata Danzante,Lotteria,Torneo di Bocce,Vino Nuovo,Esposizione'.split(','); PL = 'Molo Vecchio,Piazza del Duomo,Porto,Belvedere,Giardini,Teatro Aurora,Cala Rossa,Borgo Alto'.split(','); MO = 'giugno,luglio,agosto,settembre,maggio'.split(','); PC = ['#c8402e', '#1f4f6a', '#e8b83a', '#2f6f5a', '#f2e4c4', '#e88a4a', '#23262e', '#8fb8b8', '#d86a7a', '#f7f0dc', '#4a6fa0', '#7a2a3a']
def bill(i):
    c = [PC[j] for j in q_.permutation(12)[:4]]; w, h = PW*3, PH*3; im = Image.new('RGB', (w, h), c[0]); d = ImageDraw.Draw(im); k = i % 12; hz = int(h*q_.uniform(.42, .62)); cx = int(w*q_.uniform(.3, .7)); R_ = int(w*q_.uniform(.14, .26))
    if k in (0, 5, 9): d.rectangle([0, hz, w, h], fill=c[1]); d.ellipse([cx-R_, hz-R_*1.2, cx+R_, hz+R_*.8], fill=c[2]); d.rectangle([0, hz, w, h], fill=c[1]); [d.line([(cx-R_*s, hz+18*j), (cx+R_*s, hz+18*j)], fill=c[2], width=7) for j, s in enumerate(q_.uniform(.2, 1.1, 8))]; b = int(w*q_.uniform(.25, .7)); d.polygon([(b-70, hz+30), (b+80, hz+30), (b+50, hz+62), (b-45, hz+62)], fill=c[3]); d.polygon([(b, hz+22), (b, hz-150), (b+85, hz+14)], fill=PC[9])
    elif k in (1, 7): [d.polygon([(w/2, h*.45), (w/2+900*np.cos(t), h*.45+900*np.sin(t)), (w/2+900*np.cos(t+.17), h*.45+900*np.sin(t+.17))], fill=c[1]) for t in np.arange(0, 6.28, .35)]; d.ellipse([w/2-120, h*.45-120, w/2+120, h*.45+120], fill=c[2]); d.ellipse([w/2-84, h*.45-84, w/2+84, h*.45+84], fill=c[3])
    elif k in (2, 10): [d.polygon([(0, h*.75-150*j+q_.integers(-40, 40)), (w*.5, h*.52-150*j+q_.integers(-60, 60)), (w, h*.72-150*j+q_.integers(-40, 40)), (w, h), (0, h)], fill=c[1+j]) for j in (2, 1, 0)]
    elif k in (3, 8): [d.ellipse([x-r_, y-r_*1.25, x+r_, y+r_*1.25], fill=c[2]) or d.polygon([(x, y-r_*1.2), (x+r_*.9, y-r_*1.7), (x+r_*.5, y-r_*1.0)], fill=c[3]) for x, y, r_ in ((w*.36, h*.42, 88), (w*.62, h*.52, 100), (w*.48, h*.30, 70))]
    elif k in (4, 11): [d.rectangle([x, h*.25, x+w/9, h*.7], fill=c[1+(j % 3)]) for j, x in enumerate(np.arange(0, w, w/9))]; d.polygon([(w*.1, h*.28), (w*.5, h*.1), (w*.9, h*.28)], fill=c[3])
    else: [d.ellipse([w*.5-r_, h*.44-r_, w*.5+r_, h*.44+r_], fill=c[j % 4]) for j, r_ in enumerate((230, 185, 140, 95, 50))]
    bb = q_.integers(3); top = bb == 0; f1 = font(int(q_.integers(14)), 10)
    def line(txt, y0, y1, col, fi):
        s = int(y1-y0)
        while s > 12:
            f = font(fi, s); b = d.textbbox((0, 0), txt, font=f)
            if b[2]-b[0] < w-60 and b[3]-b[1] < y1-y0: break
            s -= 4
        d.text((w/2-(b[0]+b[2])/2, (y0+y1)/2-(b[1]+b[3])/2), txt, font=f, fill=col)
    lum = lambda x: hexc(x)@[.3, .59, .11]; band = c[3]; ink = PC[6] if lum(band) > 120 else PC[9]; fi = int(q_.integers(13)); e = EV[i % len(EV)]; ys = (0, 170) if top else (h-250, h); d.rectangle([0, ys[0], w, ys[1]], fill=band); sp = e.split(' ', 1) if len(e) > 11 and ' ' in e else [e]; n_ = len(sp); [line(t.upper() if i % 3 else t, ys[0]+12+j*(150/n_), ys[0]+12+(j+1)*(150/n_)-6, ink, fi) for j, t in enumerate(sp)]
    y2 = h-84 if top else h-86; top and d.rectangle([0, y2-10, w, h], fill=band); line(f'{int(q_.integers(1, 31))} {MO[q_.integers(5)]}  ·  {PL[q_.integers(8)]}', y2, h-14, ink, (fi+4) % 13); d.rectangle([5, 5, w-6, h-6], outline=PC[9], width=9 if i % 4 else 2)
    im = np.asarray(im.resize((PW, PH), Image.LANCZOS)).astype(float); g_ = np.asarray(Image.fromarray((q_.random((12, 9))*255).astype('u1')).resize((PW, PH), Image.BICUBIC))/255.; im = im*(.80+.3*g_[..., None])*(.97+.06*q_.random((PH, PW, 1))); age = q_.uniform(0, .45); im = im*(1-age)+np.array([222, 208, 178])*age
    if q_.random() < .35: a_, b_ = q_.uniform(.05, .3), q_.choice([0, 1]); yy, xx = np.mgrid[0:PH, 0:PW]; tr_ = (xx/PW if b_ else 1-xx/PW)+yy/PH < a_+.03*np.sin(xx*.4)+.02*np.sin(yy*.7); im[tr_] = np.array([206, 190, 160])*(.9+.1*q_.random((tr_.sum(), 1)))
    return Image.fromarray(np.clip(im, 0, 255).astype('u1'))
for i in range(len(PO)): full.paste(bill(i), (i % 12*PW, SGH+i//12*PH))
sh = full
sh.save(L.HERE+'/../../../public/assets/maps/amalfa/sign.webp', quality=88); sh.save('/private/tmp/claude-501/s/903620751922/scratchpad/amalfa/sign.jpg'); assert len(set(names)) == len(SG)
M = Mesh(); Y = np.array([0, 1., 0])
for i, (x, y, z, yaw, li) in enumerate(SG):
    n = np.array([np.sin(yaw), 0, np.cos(yaw)]); t = np.array([n[2], 0, -n[0]]); w = r.uniform(1.9, 2.5); h = w*CH/CW; c = np.array([x, y+.05, z]); u0, v0 = i % NC/NC+.002, (i//NC*CH+1.)/sh.size[1]; du, dv = 1/NC-.004, (CH-2.)/sh.size[1]; tl = r.normal(0, .006); M.box(c+n*.02, [t, Y, n], (w/2+.04, h/2+.04, .035), ['#3a2f26', '#d8c9a4', '#6a5a44', '#20302c'][r.integers(4)], 'plain', faces='xXyYZ')
    P = [c-t*w/2-Y*h/2+n*.062, c+t*w/2-Y*h/2+n*.062, c+t*w/2+Y*h/2+n*.062, c-t*w/2+Y*h/2+n*.062]; M.add(P, n, np.array([[u0, v0+dv], [u0+du, v0+dv], [u0+du, v0], [u0, v0]])*100, '#ffffff', 'sign', [[0, 1, 2], [0, 2, 3]])
for i, (x, y, z, yaw, pw, ph) in enumerate(PO):
    n = np.array([np.sin(yaw), 0, np.cos(yaw)]); t = np.array([n[2], 0, -n[0]]); a_ = q_.normal(0, .02); T_, U_ = t*np.cos(a_)+Y*np.sin(a_), Y*np.cos(a_)-t*np.sin(a_); c = np.array([x, y, z])+n*.004; u0, v0, u1, v1 = (i % 12*PW+1.5)/sh.size[0], (SGH+i//12*PH+1.5)/sh.size[1], (i % 12*PW+PW-1.5)/sh.size[0], (SGH+i//12*PH+PH-1.5)/sh.size[1]; M.add([c-T_*pw/2, c+T_*pw/2, c+T_*pw/2+U_*ph, c-T_*pw/2+U_*ph], n, np.array([[u0, v1], [u1, v1], [u1, v0], [u0, v0]])*100, '#ffffff', 'sign', [[0, 1, 2], [0, 2, 3]])
v, t = M.arrays(); np.savez(L.WORK+'/m_signs.npz', v=v, t=t); print(len(SG), 'unique signs')
# which of the 80 interiors stands behind which sign (interiors.py LIST order)
IN = dict(Bar=[14, 15, 16], Forno=[0, 1], Gelateria=[55, 56], Trattoria=[46, 48], Osteria=[47, 48], Enoteca=[50, 51], Pescheria=[8, 9], Ceramiche=[4, 5], Limoncello=[6, 7], Fioraio=[57, 65], Libreria=[10, 11], Sartoria=[12, 13], Farmacia=[19, 20], Pasticceria=[2, 3], Locanda=[32, 33], Tabacchi=[34, 35], Orologeria=[21, 22], Cartoleria=[23, 24], Sandali=[25, 26], Drogheria=[29, 30], Friggitoria=[31], Pensione=[33, 32], Barbiere=[17, 18], Salumeria=[36, 37], Profumi=[38, 39], Merceria=[40, 41], Ferramenta=[42, 43], Pizzeria=[47, 49], Corallo=[52, 53], Cappelli=[54, 64]); IN['Caffè'] = [16, 14]; IN['Antichità'] = [27, 28]; IN['Noleggio Barche'] = [44, 45]; IN['Vini e Oli'] = [51, 50]
SHUTT = [61, 62, 63, 68, 69, 70, 71, 72, 73, 74, 75, 79]; LOOSE = [58, 59, 60, 66, 67, 76, 77, 78, 27, 57, 5, 50]; ids = []; P2 = np.array([[q[0], q[2]] for q in SG]); gw = [e[:3] for e in json.load(open(L.WORK+'/i_houses.json')).get('shopglow', [])]; P2 = np.r_[P2, np.array([[q[0], q[2]] for q in gw]).reshape(-1, 2)]
for i in range(len(P2)):
    nb = [ids[j] for j in range(len(ids)) if np.hypot(*(P2[j]-P2[i])) < 95]; tr_ = next((t for t in sorted(IN, key=len, reverse=True) if i < len(names) and t in names[i]), None); own = IN[tr_] if tr_ else LOOSE+[k for v_ in IN.values() for k in v_]; c = (own if r.random() > .16 else SHUTT) if i < len(names) else [int(k) for k in r.permutation(own)]
    for pool in (c, SHUTT, LOOSE):
        f = [k for k in pool if k not in nb]
        if f: break
    ids.append(int(f[0] if f else min(range(80), key=lambda k: nb.count(k))))
json.dump(ids, open(L.WORK+'/shop_ids.json', 'w')); print('interiors used', len(set(ids)))
