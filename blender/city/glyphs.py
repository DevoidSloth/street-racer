"""Distance-field glyph atlas + neon tube outlines. Everything a sign can say or draw is one entry here; entries are made on demand.
work/glyphs.webp: RGB = three 4096 pages. SDF range is +-R_PX texels, 64 texels per em."""
import sys, os, glob, math, json, numpy as np
from PIL import Image, ImageFont, ImageDraw
from scipy.ndimage import distance_transform_edt as edt, zoom
from multiprocessing import Pool
S_, SS, AS = '/System/Library/Fonts/', '/System/Library/Fonts/Supplemental/', {}
for f in glob.glob('/System/Library/AssetsV2/**/*.*t[cft]', recursive=True): AS.setdefault(os.path.basename(f), f)
HG = lambda w: S_+f'ヒラギノ角ゴシック W{w}.ttc'
def A(n, i, alt): return (AS[n], i) if n in AS else alt
g8, mi, hsgb = (HG(8), 0), (S_+'ヒラギノ明朝 ProN.ttc', 2), (S_+'Hiragino Sans GB.ttc', 2); kr = (S_+'AppleSDGothicNeo.ttc', 16)
FONTS = dict(  # key: (file, index), shear, squeeze
 g9=(HG(9), 0), g8=g8, g6=(HG(6), 0), g3=(HG(3), 0), g1=(HG(1), 0), mi=mi, ml=(mi[0], 0), mr=(S_+'ヒラギノ丸ゴ ProN W4.ttc', 0), mg=A('ToppanBunkyuMidashiGothicStdN-ExtraBold.otf', 0, g8), mm=A('ToppanBunkyuMidashiMinchoStdN-ExtraBold.otf', 0, mi), kl=A('Klee.ttc', 0, mi), tm=A('TsukushiAMaruGothic.ttc', 0, g8), tb=A('TsukushiBMaruGothic.ttc', 0, g8), os=A('Osaka.ttf', 0, g8), yb=A('YuGothic-Bold.otf', 0, g8), ym=A('YuMincho.ttc', 0, mi),
 st=(SS+'Songti.ttc', 2), cg=hsgb, lb=A('Libian.ttc', 0, hsgb), xk=A('Xingkai.ttc', 0, hsgb), wb=A('WeibeiTC-Bold.otf', 0, hsgb), bl=A('Baoli.ttc', 0, hsgb), kt=A('Kaiti.ttc', 0, hsgb), yt=A('Yuanti.ttc', 0, hsgb), hn=A('Hannotate.ttc', 0, hsgb),
 k9=kr, k4=(kr[0], 4), kd=A('BMDoHyeon-Regular.otf', 0, kr), kj=A('BMJua-Regular.otf', 0, kr), kh=A('BMKirangHaerang-Regular.otf', 0, kr), ky=A('BMYeongSung-Regular.otf', 0, kr), kx=A('HeadlineA.ttf', 0, kr), kp=A('Pilgiche.ttf', 0, kr), kg=A('Gungseouche.ttf', 0, kr), kb=A('BMHanna11yrs-Regular.otf', 0, kr),
 fu=(SS+'Futura.ttc', 2), fm=(SS+'Futura.ttc', 0), fc=(SS+'Futura.ttc', 4), im=(SS+'Impact.ttf', 0), di=(SS+'DIN Condensed Bold.ttf', 0), rk=(SS+'Rockwell.ttc', 2), cp=(SS+'Copperplate.ttc', 2), bo=(SS+'Bodoni 72.ttc', 2), dd=(SS+'Didot.ttc', 2), sc=(SS+'SuperClarendon.ttc', 7), av=(S_+'Avenir Next Condensed.ttc', 8), at=(SS+'AmericanTypewriter.ttc', 2), mf=(S_+'MarkerFelt.ttc', 1), gu=(SS+'GillSans.ttc', 6), ph=(SS+'Phosphate.ttc', 1), kc=(SS+'Krungthep.ttf', 0), bb=A('BebasNeue.otf', 0, (SS+'Impact.ttf', 0)), dk=A('Druk.ttc', 0, (SS+'Impact.ttf', 0)), bg=A('BankGothic.ttc', 0, (SS+'Futura.ttc', 0)), hc=(SS+'Herculanum.ttf', 0),
 brush=(SS+'Brush Script.ttf', 0), spt=(SS+'SignPainter.ttc', 1), snell=(SS+'SnellRoundhand.ttc', 2), savoye=(SS+'Savoye LET.ttc', 0), party=(SS+'PartyLET-plain.ttf', 0),
 th=(SS+'SukhumvitSet.ttc', 5), tk=(SS+'Krungthep.ttf', 0), ts=(SS+'Silom.ttf', 0), tz=A('Charmonman.ttc', 0, (SS+'Silom.ttf', 0)), ta=(SS+'Ayuthaya.ttf', 0))
SETS = dict(jp=dict(bold=['g9', 'g8', 'mg', 'yb', 'os'], serif=['mm', 'mi', 'ym'], round=['tm', 'tb', 'mr'], thin=['g3', 'g1', 'ml', 'mr'], hand=['kl', 'mm']), cn=dict(bold=['cg', 'cg', 'yt'], serif=['st', 'wb', 'st'], round=['yt', 'hn'], thin=['cg', 'kt'], hand=['xk', 'lb', 'bl', 'wb', 'kt']), kr=dict(bold=['k9', 'kd', 'kx', 'kb'], serif=['kp', 'kg'], round=['kj', 'k9'], thin=['k4', 'ky'], hand=['kh', 'ky', 'kg']),
 en=dict(bold=['fu', 'fc', 'im', 'di', 'av', 'bb', 'dk', 'gu', 'ph'], serif=['rk', 'cp', 'bo', 'dd', 'sc'], round=['kc', 'mf', 'at'], thin=['fm', 'bg', 'di', 'dd'], hand=['brush', 'spt', 'snell', 'savoye', 'party']), th=dict(bold=['th', 'tk'], serif=['ts', 'tz'], round=['tk', 'th'], thin=['th', 'ts'], hand=['tz', 'ta']))
WORD = {'brush', 'spt', 'snell', 'savoye', 'party', 'th', 'tk', 'ts', 'tz', 'ta'}      # joined scripts are stored word by word
EM, R_PX, UP, PAGE = 64, 7, 4, 4096
FT = {}
def ft(k, px=EM*UP):
    if (k, px) not in FT: FT[k, px] = ImageFont.truetype(FONTS[k][0], px, index=FONTS[k][1])
    return FT[k, px]
# -------------------------------------------------- pictograms: polylines in a [-1,1] box, (points, closed, fill?)
c_ = lambda x, y, r, a=0, b=360, n=26, ry=None: [(x+r*math.cos(math.radians(a+(b-a)*i/n)), y+(ry or r)*math.sin(math.radians(a+(b-a)*i/n))) for i in range(n+1)]
def star(x, y, r, k=5, q=.42, a0=90): return [(x+(r if i % 2 == 0 else r*q)*math.cos(math.radians(a0+i*180/k)), y+(r if i % 2 == 0 else r*q)*math.sin(math.radians(a0+i*180/k))) for i in range(2*k)]
m_ = lambda P: [(-x, y) for x, y in P]
wv = lambda y, a=.12, f=7, x0=-.9, x1=.9, n=24, p=0: [(x0+(x1-x0)*i/n, y+a*math.sin((x0+(x1-x0)*i/n)*f+p)) for i in range(n+1)]
rc = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
o, c = False, True
ICON = dict(
 bowl=[(c_(0, .05, .85, 180, 360), c), ([(-.35, -.82), (.35, -.82)], o), (wv(.4, .13, 6, -.1, .8), o), ([(-.5, .2), (.65, .95)], o), ([(-.3, .15), (.8, .8)], o)],
 chop=[([(-.8, -.8), (.55, .9)], o), ([(-.55, -.9), (.85, .75)], o), (c_(-.15, -.05, .55, 200, 340), o)], steam=[(([(x+.12*math.sin(z*6), z) for z in np.linspace(-.8, .8, 14)]), o) for x in (-.5, 0, .5)],
 sake=[([(-.22, .85), (.22, .85), (.18, .45), (.5, .1), (.5, -.85), (-.5, -.85), (-.5, .1), (-.18, .45)], c), (c_(0, -.38, .26), c)], lantern=[(c_(0, 0, .62, n=30, ry=.72), c), (wv(.25, 0, 1, -.58, .58, 2), o), (wv(-.02, 0, 1, -.62, .62, 2), o), (wv(-.28, 0, 1, -.57, .57, 2), o), (rc(-.25, .72, .25, .86), c), ([(0, -.72), (0, -1)], o)],
 skewer=[([(-.9, -.9), (.95, .95)], o), (c_(-.35, -.35, .26), c), (c_(.05, .05, .26), c), (c_(.45, .45, .26), c)], fish=[(c_(-.1, 0, .7, 25, 335, 26, .42)+[(.95, -.42), (.8, 0), (.95, .42)], c), (c_(-.48, .08, .07), c), (c_(-.18, 0, .3, -50, 50), o), (c_(.12, 0, .28, -45, 45), o)],
 shrimp=[(c_(0, 0, .75, 100, 330), o), (c_(0, 0, .38, 90, 330), o), ([(-.13, .74), (.1, .9), (.4, .95)], o), ([(-.13, .74), (0, .38)], o), ([(.65, -.38), (.95, -.3), (.9, -.7), (.62, -.6)], c)]+[([(.55*math.cos(a), .55*math.sin(a)), (.25*math.cos(a), .25*math.sin(a))], o) for a in (2.6, 3.4, 4.2)], crab=[(c_(0, -.1, .55, ry=.38), c)]+[([(s*.5, -.2-k*.12), (s*.8, -.1-k*.2), (s*.95, -.5-k*.15)], o) for s in (-1, 1) for k in (0, 1)]+[([(s*.45, .15), (s*.7, .4)]+c_(s*.7, .65, .24, -90, 230 if s > 0 else -410, 14), o) for s in (-1, 1)]+[([(s*.15, .25), (s*.18, .45)], o) for s in (-1, 1)],
 flame=[([(0, -.9), (-.5, -.75), (-.65, -.3), (-.45, .15), (-.3, -.05), (-.2, .5), (.1, .95), (.2, .45), (.4, .55), (.62, .05), (.62, -.4), (.42, -.78)], c), ([(0, -.85), (-.24, -.6), (-.1, -.2), (.05, .05), (.25, -.35), (.22, -.7)], c)], cow=[(c_(0, -.1, .52, n=24, ry=.6), c), (c_(0, -.42, .33, ry=.22), c), ([(-.45, .25), (-.85, .3), (-.6, .02)], c), ([(.45, .25), (.85, .3), (.6, .02)], c), ([(-.28, .42), (-.4, .85)], o), ([(.28, .42), (.4, .85)], o)],
 hen=[([(-.75, .35), (-.55, .62), (-.3, .6), (-.15, .2), (.35, .1), (.8, .55), (.7, -.2), (.35, -.6), (-.2, -.6), (-.5, -.2), (-.55, .25)], c), ([(-.5, .62), (-.45, .9), (-.32, .72), (-.2, .85), (-.25, .6)], o), ([(0, -.6), (-.05, -.95)], o), ([(.2, -.6), (.2, -.95)], o)], pig=[(c_(0, -.05, .7, ry=.62), c), (c_(0, -.2, .26, ry=.19), c), (c_(-.09, -.2, .04), c), (c_(.09, -.2, .04), c), ([(-.6, .3), (-.65, .75), (-.25, .52)], c), ([(.6, .3), (.65, .75), (.25, .52)], c)],
 leaf=[([(-.75, -.75), (-.6, .1), (-.1, .65), (.8, .8), (.65, -.1), (.1, -.6)], c), ([(-.9, -.95), (.5, .5)], o), ([(-.2, -.2), (-.25, .3)], o), ([(.1, .1), (.5, .05)], o)], cake=[(rc(-.75, -.7, .75, -.05), c), (wv(-.05, .1, 13, -.75, .75), o), ([(-.75, -.05), (-.6, .3), (.6, .3), (.75, -.05)], o), (c_(0, .52, .17), c), ([(0, .68), (.12, .95)], o)],
 icecream=[(c_(0, .35, .5, -20, 200), o), ([(-.48, .15), (.48, .15), (0, -.95)], c), ([(-.25, .15), (.12, -.7)], o), ([(.25, .15), (-.12, -.7)], o)], dango=[([(-.7, -.9), (.75, .95)], o)]+[(c_(x, x*1.27, .24), c) for x in (-.2, .18, .56)], cherry=[(c_(-.4, -.45, .33), c), (c_(.42, -.55, .33), c), ([(-.35, -.12), (-.1, .45), (.25, .9), (.35, .3), (.42, -.22)], o), ([(.25, .9), (.8, .85), (.55, .6)], c)],
 cup=[([(-.65, .3), (.45, .3), (.35, -.65), (-.55, -.65)], c), (c_(.45, -.1, .28, -80, 90), o), ([(-.8, -.82), (.65, -.82)], o)]+[([(x+.07*math.sin(z*9), z) for z in np.linspace(.45, .95, 8)], o) for x in (-.35, -.05, .25)], rose=[([(.0, .35), (.1, .45), (.0, .55), (-.15, .4), (0, .2), (.25, .4), (.1, .7), (-.25, .65), (-.35, .3), (-.05, .02), (.35, .15), (.42, .55), (.15, .9), (-.3, .85), (-.52, .45), (-.4, .05), (0, -.12)], o), ([(0, -.12), (-.02, -.95)], o), ([(0, -.5), (.4, -.25), (.45, -.55)], c), ([(-.02, -.7), (-.4, -.45), (-.45, -.75)], c)],
 cat=[(c_(0, -.12, .7, 130, 410, 26, .6)+[(.46, .34), (.55, .8), (.2, .47), (-.2, .47), (-.55, .8), (-.46, .34)], c), (c_(-.27, -.05, .08, ry=.14), c), (c_(.27, -.05, .08, ry=.14), c), ([(-.12, -.32), (0, -.4), (.12, -.32)], o)]+[([(s*.4, -.3+d*.1), (s*.98, -.3+d*.24)], o) for s in (-1, 1) for d in (-1, 0, 1)],
 glass=[([(-.75, .75), (.75, .75), (0, -.1)], c), ([(0, -.1), (0, -.85)], o), ([(-.4, -.85), (.4, -.85)], o), (c_(.5, .85, .17), c), ([(-.2, .3), (.4, .95)], o)], moon=[(c_(0, 0, .85, 55, 305)+c_(.3, 0, .7, 262, 98, 18), c), (star(.62, .25, .26), c)], star=[(star(0, -.05, .95), c), (star(0, -.05, .55), c)], bottle=[([(-.12, .9), (.12, .9), (.12, .4), (.32, .1), (.32, -.9), (-.32, -.9), (-.32, .1), (-.12, .4)], c), (rc(-.32, -.55, .32, -.05), c)],
 mic=[(c_(-.35, .4, .4), c), ([(-.15, .06), (.7, -.9), (.88, -.72), (-.02, .2)], c), (c_(-.35, .4, .4, 20, 200, 8), o), ([(.3, .7), (.5, .85)], o), ([(.35, .4), (.62, .45)], o)], note=[(c_(-.45, -.6, .24, ry=.18), c), (c_(.4, -.45, .24, ry=.18), c), ([(-.22, -.6), (-.22, .65), (.63, .85), (.63, -.45)], o), ([(-.22, .4), (.63, .6)], o)],
 pad=[([(-.5, .4), (.5, .4), (.85, .1), (.92, -.55), (.65, -.65), (.35, -.25), (-.35, -.25), (-.65, -.65), (-.92, -.55), (-.85, .1)], c), ([(-.5, .22), (-.5, -.08)], o), ([(-.65, .07), (-.35, .07)], o), (c_(.4, .15, .06), c), (c_(.58, 0, .06), c)], ghost=[(c_(0, .15, .65, 180, 0)+[(.65, -.8), (.43, -.6), (.22, -.8), (0, -.6), (-.22, -.8), (-.43, -.6), (-.65, -.8)], c), (c_(-.24, .2, .12), c), (c_(.24, .2, .12), c)],
 die=[(rc(-.7, -.7, .7, .7), c)]+[(c_(x, y, .1), c) for x, y in ((-.36, .36), (.36, .36), (0, 0), (-.36, -.36), (.36, -.36))], coin=[(c_(0, 0, .85), c), (c_(0, 0, .66), c), (rc(-.2, -.2, .2, .2), c)], key=[(c_(-.45, .4, .36), c), ([(-.2, .15), (.75, -.8), (.9, -.65)], o), ([(.4, -.45), (.58, -.28)], o)], bed=[([(-.9, .6), (-.9, -.7)], o), ([(.9, -.7), (.9, -.05), (-.9, -.05)], o), ([(-.9, -.4), (.9, -.4)], o), (c_(-.6, .15, .16), c), ([(-.35, -.05), (-.3, .25), (.7, .25), (.9, -.05)], o)],
 bath=[([(-.85, -.05), (.85, -.05), (.7, -.8), (-.7, -.8)], c)]+[([(x+.12*math.sin(z*7), z) for z in np.linspace(.12, .95, 10)], o) for x in (-.4, 0, .4)], drop=[([(0, .95), (.45, .2), (.55, -.25), (.35, -.7), (0, -.85), (-.35, -.7), (-.55, -.25), (-.45, .2)], c), (c_(0, -.25, .32, 200, 280, 8), o)], wave=[(wv(.4, .2, 6), o), (wv(0, .2, 6, p=1), o), (wv(-.4, .2, 6, p=2), o)], cross=[([(-.28, .85), (.28, .85), (.28, .28), (.85, .28), (.85, -.28), (.28, -.28), (.28, -.85), (-.28, -.85), (-.28, -.28), (-.85, -.28), (-.85, .28), (-.28, .28)], c)],
 pill=[(c_(-.35, -.35, .4, 135, 315, 12)+c_(.35, .35, .4, -45, 135, 12), c), ([(-.28, .28), (.28, -.28)], o)], tooth=[([(-.55, .6), (-.25, .8), (0, .68), (.25, .8), (.55, .6), (.6, .15), (.42, -.3), (.35, -.85), (.15, -.8), (0, -.2), (-.15, -.8), (-.35, -.85), (-.42, -.3), (-.6, .15)], c)], eye=[(c_(0, -.42, 1, 25, 155, 16, .9)+c_(0, .42, 1, 205, 335, 16, .9), c), (c_(0, 0, .32), c), (c_(0, 0, .11), c)]+[([(math.cos(a)*.75, .22+math.sin(a)*.42), (math.cos(a)*.98, .3+math.sin(a)*.65)], o) for a in np.linspace(.6, 2.54, 5)],
 scissors=[(c_(-.45, -.6, .26), c), (c_(.45, -.6, .26), c), ([(-.32, -.38), (.38, .9)], o), ([(.32, -.38), (-.38, .9)], o)], comb=[([(-.85, .3), (.85, .3), (.85, .05), (-.85, .05)], c)]+[([(x, .05), (x, -.6)], o) for x in np.linspace(-.8, .8, 9)], pole=[(rc(-.28, -.7, .28, .7), c), (rc(-.38, .7, .38, .9), c), (rc(-.38, -.9, .38, -.7), c)]+[([(-.28, y), (.28, y+.35)], o) for y in (-.6, -.25, .1, .35)], bubble=[(c_(-.3, -.2, .5), c), (c_(.5, .3, .3), c), (c_(-.1, .7, .18), c), (c_(-.3, -.2, .32, 110, 170, 8), o)],
 shirt=[([(-.3, .7), (0, .5), (.3, .7), (.9, .35), (.7, 0), (.48, .12), (.48, -.8), (-.48, -.8), (-.48, .12), (-.7, 0), (-.9, .35)], c)], hanger=[([(0, .3), (.95, -.35), (.9, -.5), (-.9, -.5), (-.95, -.35)], c), ([(0, .3), (0, .5)]+c_(0, .68, .18, -90, 160, 10), o)], book=[([(0, .55), (-.4, .72), (-.9, .6), (-.9, -.6), (-.4, -.48), (0, -.65), (.4, -.48), (.9, -.6), (.9, .6), (.4, .72)], c), ([(0, .55), (0, -.65)], o), ([(-.7, .3), (-.25, .35)], o), ([(.25, .35), (.7, .3)], o)],
 owl=[([(-.6, .8), (-.3, .6), (.3, .6), (.6, .8), (.62, -.3), (.35, -.8), (-.35, -.8), (-.62, -.3)], c), (c_(-.27, .25, .22), c), (c_(.27, .25, .22), c), ([(-.08, .02), (.08, .02), (0, -.15)], c), ([(-.2, -.4), (0, -.52), (.2, -.4)], o)], record=[(c_(0, 0, .9), c), (c_(0, 0, .3), c), (c_(0, 0, .07), c), (c_(0, 0, .62, 20, 80, 8), o), (c_(0, 0, .62, 200, 260, 8), o)], guitar=[(c_(-.35, -.45, .42), c), (c_(-.35, -.45, .13), c), ([(-.05, -.15), (.7, .75)], o), ([(.6, .85), (.85, .65)], o), ([(.68, .95), (.95, .73)], o)],
 bolt=[([(.2, .95), (-.5, -.1), (-.05, -.1), (-.2, -.95), (.5, .2), (.05, .2)], c)], chip=[(rc(-.5, -.5, .5, .5), c), (rc(-.22, -.22, .22, .22), c)]+[([(x, s*.5), (x, s*.85)], o) for x in (-.3, 0, .3) for s in (-1, 1)]+[([(s*.5, x), (s*.85, x)], o) for x in (-.3, 0, .3) for s in (-1, 1)], radio=[(rc(-.85, -.6, .85, .3), c), (c_(-.35, -.15, .28), c), ([(.1, .1), (.7, .1)], o), (c_(.55, -.25, .13), c), ([(-.6, .3), (.6, .95)], o)], bulb=[(c_(0, .25, .55, -55, 235), o), ([(.32, -.2), (.25, -.5), (-.25, -.5), (-.32, -.2)], o), ([(-.22, -.66), (.22, -.66)], o), ([(-.14, -.82), (.14, -.82)], o), ([(-.18, .15), (-.08, .35), (.02, .15), (.12, .35), (.2, .15)], o)],
 glasses=[(c_(-.45, 0, .36), c), (c_(.45, 0, .36), c), ([(-.09, .05), (0, .12), (.09, .05)], o), ([(-.8, .1), (-.95, .3)], o), ([(.8, .1), (.95, .3)], o)], shoe=[([(-.8, .5), (-.35, .5), (-.1, .1), (.5, -.1), (.85, -.3), (.85, -.5), (-.8, -.5)], c), ([(-.8, -.32), (.85, -.32)], o), ([(-.15, .3), (.05, .42)], o), ([(.02, .12), (.2, .24)], o)], cart=[([(-.95, .6), (-.65, .6), (-.4, -.25), (.6, -.25), (.8, .35), (-.55, .35)], o), (c_(-.25, -.6, .15), c), (c_(.45, -.6, .15), c)], apple=[([(0, .4), (-.4, .55), (-.7, .2), (-.6, -.4), (-.25, -.85), (0, -.72), (.25, -.85), (.6, -.4), (.7, .2), (.4, .55)], c), ([(0, .4), (.05, .8)], o), ([(.08, .6), (.4, .95), (.42, .65)], c)],
 fishbone=[([(-.55, 0), (.7, 0)], o), (c_(-.7, 0, .22), c), ([(.7, 0), (.95, .3), (.95, -.3)], c)]+[([(x, .4-.3*abs(x)), (x+.12, 0), (x, -.4+.3*abs(x))], o) for x in (-.25, .05, .35)], clock24=[(c_(0, 0, .85), c), ([(0, .55), (0, 0), (.4, -.2)], o)]+[([(.7*math.cos(a), .7*math.sin(a)), (.8*math.cos(a), .8*math.sin(a))], o) for a in np.arange(0, 6.2, math.pi/2)], tulip=[([(-.4, .85), (-.2, .5), (0, .9), (.2, .5), (.4, .85), (.4, .3), (0, .05), (-.4, .3)], c), ([(0, .05), (0, -.95)], o), ([(0, -.6), (.5, -.1), (.35, -.55)], c), ([(0, -.8), (-.5, -.3), (-.35, -.7)], c)], yen=[([(-.55, .8), (0, .05), (.55, .8)], o), ([(0, .05), (0, -.85)], o), ([(-.45, -.05), (.45, -.05)], o), ([(-.45, -.35), (.45, -.35)], o)], ring=[(c_(0, -.25, .6), c), (c_(0, -.25, .45), c), ([(-.25, .6), (.25, .6), (.35, .78), (.2, .95), (-.2, .95), (-.35, .78)], c), ([(-.25, .6), (0, .32), (.25, .6)], o)],
 pen=[([(-.8, -.85), (-.62, -.35), (.55, .85), (.85, .55), (-.35, -.65)], c), ([(.35, .65), (.65, .35)], o)], globe=[(c_(0, 0, .85), c), (c_(0, 0, .38, ry=.85), c), ([(-.85, 0), (.85, 0)], o), ([(-.72, .42), (.72, .42)], o), ([(-.72, -.42), (.72, -.42)], o)], scale=[([(0, .9), (0, -.8)], o), ([(-.75, .6), (.75, .6)], o), ([(-.4, -.8), (.4, -.8)], o), ([(-1, -.05), (-.75, .6), (-.5, -.05)], o), (c_(-.75, -.05, .25, 180, 360, 10), c), ([(.5, -.05), (.75, .6), (1, -.05)], o), (c_(.75, -.05, .25, 180, 360, 10), c)],
 hand=[([(-.45, -.9), (-.5, -.1), (-.85, .25), (-.7, .42), (-.38, .15), (-.35, .8), (-.18, .82), (-.13, .25), (-.05, .95), (.13, .95), (.13, .25), (.25, .85), (.42, .8), (.35, .15), (.6, .5), (.75, .4), (.5, -.15), (.4, -.9)], c), (c_(0, -.3, .2), c)], crystal=[(c_(0, .1, .62), c), ([(-.5, -.8), (.5, -.8), (.35, -.45), (-.35, -.45)], c), (star(.1, .15, .25, 4, .3), c)], wrench=[(c_(-.5, .5, .4, 160, 470, 18)+[(-.35, .1), (.55, -.85), (.85, -.55), (-.1, .35)], c), (c_(.62, -.62, .08), c)], gear=[([((.88 if (i//2) % 2 else .66)*math.cos(math.radians(i*11.25)), (.88 if (i//2) % 2 else .66)*math.sin(math.radians(i*11.25))) for i in range(32)], c), (c_(0, 0, .28), c)], tyre=[(c_(0, 0, .9), c), (c_(0, 0, .55), c), (c_(0, 0, .15), c)]+[([(.15*math.cos(a), .15*math.sin(a)), (.55*math.cos(a), .55*math.sin(a))], o) for a in np.arange(.3, 6.4, 1.2566)], piston=[(rc(-.45, .1, .45, .85), c), ([(-.45, .62), (.45, .62)], o), ([(-.45, .45), (.45, .45)], o), ([(-.12, .1), (-.18, -.5)], o), ([(.12, .1), (.18, -.5)], o), (c_(0, -.65, .26), c)],
 film=[(rc(-.85, -.65, .85, .3), c), ([(-.85, .3), (.75, .62), (.8, .82), (-.8, .5)], c), ([(-.4, .4), (-.3, .6)], o), ([(.05, .48), (.15, .7)], o), ([(-.25, -.45), (-.25, .1), (.3, -.17)], c)], mask=[(c_(0, .1, .7, 180, 360, 20, .95)+[(.7, .7), (.3, .6), (0, .68), (-.3, .6), (-.7, .7)], c), (c_(-.3, .25, .15, 0, 180, 8), c), (c_(.3, .25, .15, 0, 180, 8), c), (c_(0, -.2, .32, 190, 350, 10), c)], anchor=[(c_(0, .7, .18), c), ([(0, .52), (0, -.85)], o), ([(-.4, .3), (.4, .3)], o), (c_(0, -.15, .7, 190, 350), o), ([(-.88, -.1), (-.69, -.28), (-.5, -.12)], o), ([(.88, -.1), (.69, -.28), (.5, -.12)], o)], crane=[([(-.3, -.9), (-.3, .8), (0, .8), (0, -.9)], c), ([(-.8, .8), (.95, .8)], o), ([(-.3, .8), (-.15, 1), (.95, .8)], o), ([(.7, .8), (.7, .1)], o), (rc(.5, -.15, .9, .1), c), ([(-.3, 0), (0, .4)], o), ([(-.3, -.5), (0, -.1)], o)],
 dragon=[([(-.9, -.3), (-.6, -.6), (-.2, -.5), (-.1, -.1), (-.4, .15), (-.35, .5), (.05, .6), (.3, .3), (.2, -.2), (.45, -.55), (.8, -.45), (.95, -.1)], o), ([(.05, .6), (.35, .85), (.75, .8), (.95, .55), (.6, .5), (.3, .3)], c), (c_(.6, .68, .04), c), ([(.4, .85), (.25, 1)], o), ([(-.35, .5), (-.55, .75)], o), ([(-.4, .15), (-.7, .2)], o), ([(.2, -.2), (.5, -.15)], o)], koi=[([(-.8, .6), (-.4, .75), (.1, .5), (.35, .05), (.3, -.4), (.55, -.9), (.1, -.65), (-.35, -.8), (-.1, -.4), (-.2, -.05), (-.6, .2)], c), (c_(-.52, .5, .05), c), ([(.1, .5), (.5, .55), (.32, .2)], o), ([(-.2, -.05), (-.5, -.25), (-.18, -.25)], o), (c_(-.1, .25, .2, -30, 100, 6), o), (c_(0, 0, .2, -50, 80, 6), o)],
 palm=[([(-.1, -.95), (0, -.3), (.1, .3)], o)]+[([(.1, .3), (.1+math.cos(a)*.45, .35+math.sin(a)*.4+.15), (.1+math.cos(a)*.85, .25+math.sin(a)*.5)], o) for a in (.1, .8, 1.6, 2.4, 3.1)], sun=[(c_(0, 0, .42), c)]+[([(.58*math.cos(a), .58*math.sin(a)), (.92*math.cos(a), .92*math.sin(a))], o) for a in np.arange(0, 6.2, math.pi/5)], umbrella=[(c_(0, 0, .9, 0, 180), c), ([(0, 0), (0, -.75)]+c_(.17, -.75, .17, 180, 350, 8), o), (c_(0, 0, .35, 0, 180, 10, .9), o)], heart=[([(0, -.8), (-.75, 0), (-.8, .4), (-.5, .7), (-.15, .62), (0, .35), (.15, .62), (.5, .7), (.8, .4), (.75, 0)], c)], sakura=[(sum([[(math.cos(math.radians(90+i*72+d))*r, math.sin(math.radians(90+i*72+d))*r) for d, r in ((-34, .35), (-22, .75), (-7, .92), (0, .75), (7, .92), (22, .75))] for i in range(5)], []), c), (c_(0, 0, .12), c)], rocket=[([(0, .95), (.28, .5), (.3, -.35), (-.3, -.35), (-.28, .5)], c), (c_(0, .3, .13), c), ([(.3, 0), (.6, -.4), (.3, -.35)], c), ([(-.3, 0), (-.6, -.4), (-.3, -.35)], c), ([(-.15, -.45), (0, -.95), (.15, -.45)], o)], arrow=[([(-.9, .2), (.2, .2), (.2, .6), (.95, 0), (.2, -.6), (.2, -.2), (-.9, -.2)], c)], fuji=[([(-.95, -.6), (-.25, .6), (.25, .6), (.95, -.6)], c), ([(-.45, .25), (-.2, .05), (0, .25), (.2, .05), (.45, .25)], o), (c_(.55, .65, .2), c)], torii=[([(-.95, .75), (-.5, .65), (.5, .65), (.95, .75)], o), ([(-.8, .4), (.8, .4)], o), ([(-.5, .65), (-.58, -.9)], o), ([(.5, .65), (.58, -.9)], o)], crown=[([(-.8, -.6), (-.9, .5), (-.4, 0), (0, .7), (.4, 0), (.9, .5), (.8, -.6)], c), ([(-.75, -.35), (.75, -.35)], o)], spiral=[([(.08*t*math.cos(t), .08*t*math.sin(t)) for t in np.linspace(0, 11, 46)], o)], lips=[([(-.9, 0), (-.35, .45), (0, .28), (.35, .45), (.9, 0), (.35, -.5), (-.35, -.5)], c), (wv(0, .06, 5, -.85, .85, 12), o)], hat=[([(-.95, -.35), (-.5, -.5), (.5, -.5), (.95, -.35)], o), ([(-.55, -.42), (-.45, .5), (0, .38), (.45, .5), (.55, -.42)], o), ([(-.52, -.15), (.52, -.15)], o)], octopus=[(c_(0, .3, .5, -30, 210), o), (c_(-.18, .25, .08), c), (c_(.18, .25, .08), c)]+[([(x*.4, .02), (x*.7+.1, -.4), (x*.8-.08, -.8)], o) for x in (-1.1, -.55, 0, .55, 1.1)], bird=[([(-.95, .2), (-.4, .5), (0, .05), (.4, .5), (.95, .2)], o), ([(-.2, .2), (0, -.35), (.2, .2)], o)])
ICONS = list(ICON)
def raster(key):
    """-> (coverage at UP x, origin_px (x0,y0 of the image in em-space px, y up from baseline), advance em)"""
    k, t = key; E = EM*UP; pad = R_PX*UP+2
    if k == 'icon':
        W = int(E*1.12)+2*pad; im = Image.new('L', (W, W), 0); d = ImageDraw.Draw(im); r = E*.030; q = lambda p: (W/2+p[0]*E*.5, W/2-p[1]*E*.5)
        for P, cl in ICON[t]:
            Q = [q(p) for p in P]; Q = Q+Q[:1] if cl else Q; d.line(Q, 255, int(2*r), 'curve'); [d.ellipse((x-r, y-r, x+r, y+r), 255) for x, y in Q]
        return np.asarray(im), -.56*E-pad, -.18*E-pad+0, 1.12
    if k == 'fill':     # solid silhouette of the closed outer shape
        W = int(E*1.12)+2*pad; im = Image.new('L', (W, W), 0); d = ImageDraw.Draw(im); r = E*.022; q = lambda p: (W/2+p[0]*E*.5, W/2-p[1]*E*.5)
        for i, (P, cl) in enumerate(ICON[t]):
            Q = [q(p) for p in P]; big = max(x for x, _ in P)-min(x for x, _ in P)
            if cl and i == 0: d.polygon(Q, 255)
            else: d.line(Q+Q[:1] if cl else Q, 255 if not cl and i == 0 else 0 if i and ICON[t][0][1] else 255, int(2*r), 'curve')
        return np.asarray(im), -.56*E-pad, -.18*E-pad, 1.12
    f = ft(k); x0, y0, x1, y1 = f.getbbox(t, anchor='ls'); w, h = max(1, x1-x0), max(1, y1-y0); im = Image.new('L', (w+2*pad, h+2*pad), 0); ImageDraw.Draw(im).text((pad-x0, pad-y0), t, 255, f, anchor='ls'); return np.asarray(im), x0-pad, -y1-pad, f.getlength(t)/E
def rdp(P, e):
    if len(P) < 3: return P
    a, b = P[0], P[-1]; d = b-a; l = np.hypot(*d); q = np.hypot(*(P-a).T) if l < 1e-6 else np.abs(d[0]*(P[:, 1]-a[1])-d[1]*(P[:, 0]-a[0]))/l; i = int(q.argmax())
    return np.vstack([rdp(P[:i+1], e)[:-1], rdp(P[i:], e)]) if q[i] > e else np.array([a, b])
def work(a):
    key, want_tube = a; m, ox, oy, adv = raster(key); H, W = m.shape; m = np.pad(m, ((0, -H % UP), (0, -W % UP))); H2, W2 = m.shape; b = m > 127; d = np.where(b, edt(b)-.5, .5-edt(~b))/UP
    s = d.reshape(H2//UP, UP, W2//UP, UP).mean((1, 3)); s = np.clip(.5+s/(2*R_PX), 0, 1); E = EM*UP; tubes = []
    if want_tube:
        if key[0] == 'icon': tubes = [(np.array(P)*.5+[0, .38], cl) for P, cl in ICON[key[1]]]
        else:
            import contourpy
            for c in contourpy.contour_generator(z=m.astype(float)).lines(127.):
                P = np.stack([(c[:, 0]+ox)/E, (H-c[:, 1]+oy)/E], 1)
                if len(P) < 12: continue
                P = rdp(P, .012); 
                if len(P) > 3: tubes.append((P[:-1], True))
    return key, np.round(s*255).astype(np.uint8), (ox/E, (oy-(H2-H))/E, W2/E, H2/E), adv, tubes
class Atlas:
    """two passes: first() collects the glyphs a build asks for, bake() renders and packs them"""
    def __init__(s): s.want = {}; s.g = {}
    def need(s, k, t, tube=False): s.want[k, t] = s.want.get((k, t), False) or tube
    def adv(s, k, t):
        if k in ('icon', 'fill'): return 1.12
        return ft(k).getlength(t)/(EM*UP)
    def box(s, k, t):
        """ink box in em: x0, y0, x1, y1 (y up from the baseline)"""
        if k in ('icon', 'fill'): return (-.5, -.12, .5, .88)
        x0, y0, x1, y1 = ft(k).getbbox(t, anchor='ls'); E = EM*UP; return x0/E, -y1/E, x1/E, -y0/E
    def bake(s, out, procs=3):
        # rendered in a process of its own (workers must not re-import the caller) and cached: a rebuild only draws glyphs it has not seen
        import pickle, subprocess; W_ = os.path.dirname(os.path.abspath(__file__))+'/work/glyph_want.pkl'; pickle.dump(sorted(s.want.items(), key=str), open(W_, 'wb')); subprocess.run([sys.executable, os.path.abspath(__file__), 'render', W_, str(procs)], check=True); res = pickle.load(open(W_+'.out', 'rb'))
        res.sort(key=lambda r: (-r[1].shape[0], -r[1].shape[1])); P = [np.zeros((PAGE, PAGE), np.uint8)]; x = y = h = 0; s.g = {}
        for key, im, rect, adv, tubes in res:
            H, W = im.shape
            if x+W > PAGE: x, y, h = 0, y+h, 0
            if y+H > PAGE: P.append(np.zeros((PAGE, PAGE), np.uint8)); x = y = h = 0
            P[-1][y:y+H, x:x+W] = im; s.g[key] = dict(page=len(P)-1, uv=(x/PAGE, y/PAGE, W/PAGE, H/PAGE), rect=rect, adv=adv, tubes=tubes); x += W; h = max(h, H)
        assert len(P) <= 4, f'{len(P)} pages'; 
        while len(P) < 4: P.append(P[0]*0)
        Image.fromarray(((np.stack(P, -1).astype(np.int16)+1)//4*4).clip(0, 255).astype(np.uint8)).save(out, lossless=True, quality=60, method=4, exact=True); print('glyphs', len(res), 'pages', len([p for p in P if p.any()]), 'fill of last', round(y/PAGE, 2), os.path.getsize(out)//1024, 'KB')
if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'render':
    import pickle; W_ = sys.argv[2]; items = pickle.load(open(W_, 'rb')); CF = os.path.dirname(os.path.abspath(__file__))+'/work/glyph_cache.pkl'; cache = pickle.load(open(CF, 'rb')) if os.path.exists(CF) else {}; todo = [i for i in items if i not in cache]
    with Pool(int(sys.argv[3])) as p: cache.update(zip(todo, p.map(work, todo, 32)))
    if todo: pickle.dump(cache, open(CF, 'wb'))
    pickle.dump([cache[i] for i in items], open(W_+'.out', 'wb')); print('glyphs drawn', len(todo), 'cached', len(items)-len(todo))
elif __name__ == '__main__':
    a = Atlas(); R = Image.new('L', (2000, 1700), 0); x = y = 0; i = 0
    for t in ICONS:
        for k in ('icon', 'fill'): m = Image.fromarray(raster((k, t))[0]).resize((110, 110)); R.paste(m, (i % 18*110, i//18*110)); i += 1
    y = (i//18+1)*110; f = ImageDraw.Draw(R); y += 10
    for n, (l, t) in enumerate((('jp', '月の階段ラーメン'), ('cn', '龍門客棧金源'), ('kr', '푸른 고래 별빛'), ('en', 'Velvet Heron'), ('th', 'แสงดาว'))):
        for m, k in enumerate(sorted({q for v in SETS[l].values() for q in v})): f.text((10+(m % 6)*330, y+(m//6)*44), t, 255, ft(k, 34)); f.text((10+(m % 6)*330+280, y+(m//6)*44), k, 160, ft('fm', 16))
        y += (m//6+1)*46
    R.save('work/glyph_test.png')
