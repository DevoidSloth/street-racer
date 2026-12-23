"""Stage (python3): 256 different painted signs (all names invented) as one coverage atlas -> signs.webp + work/signs.json"""
import random, json, math
from PIL import Image, ImageDraw, ImageFont
from net import WORK, OUT
r = random.Random(77); F = '/System/Library/Fonts/Supplemental/'; SF = '/System/Library/Fonts/'
FONTS = [(F+'Didot.ttc', 2), (F+'Baskerville.ttc', 1), (F+'BigCaslon.ttf', 0), (F+'Bodoni 72.ttc', 2), (F+'Bodoni 72 Smallcaps Book.ttf', 0), (F+'Cochin.ttc', 1), (F+'Copperplate.ttc', 1), (F+'Copperplate.ttc', 0), (F+'Georgia Bold.ttf', 0), (F+'Georgia Bold Italic.ttf', 0), (F+'Hoefler Text.ttc', 1), (F+'Luminari.ttf', 0), (F+'Rockwell.ttc', 2), (F+'SnellRoundhand.ttc', 1), (F+'Trattatello.ttf', 0), (F+'Futura.ttc', 2), (F+'AmericanTypewriter.ttc', 1), (F+'Charter.ttc', 1), (F+'Brush Script.ttf', 0), (F+'Phosphate.ttc', 1), (SF+'Palatino.ttc', 1), (SF+'Optima.ttc', 1), (SF+'NewYork.ttf', 0), (F+'Apple Chancery.ttf', 0)]
SUR = 'Falkvik Lundeby Torsnes Solhavn Bratteng Ekerud Myrvoll Skogly Havgard Isdal Kvernes Nystrand Ravnås Sørlie Tangvald Ulvestad Vindheim Østmark Åsheim Dalgard Elvestrøm Fjellro Granli Hestvold Iversnes Kaldbekk Lyngvær Morkved Nordbø Orrestad Paulsrud Rimstad Snøfjell Tindholt Urdal Varhaug Ytrebø Bjørkedal Drangsholt Engeset'.split()
TR = 'Bakeri|Konditori|Urmaker|Bokhandel|Garn & Ull|Lyktemaker|Seilmaker|Tauverk|Fiskehandel|Kaffebrenneri|Te & Krydder|Leketøy|Glassblåser|Sølvsmed|Skomaker|Hattemaker|Apotek|Blomster|Osteri|Vertshus|Antikvariat|Kart & Kompass|Skredder|Pottemaker|Såpekokeri|Honning|Røykeri|Jernvare|Skipshandel|Trykkeri|Pelsvarer|Felemaker|Lysstøperi|Kobberslager|Barberer|Korgmaker|Vinkjeller|Kolonial|Ovner & Ved|Snekkeri'.split('|')
GOODS = 'Ferske boller|Rugbrød & smør|Varm sjokolade|Glødende gløgg|Pepperkaker|Saltet torsk|Røkt laks|Rømme & vafler|Tranlamper|Ullvotter|Strikkede luer|Tørket multe|Lune sokker|Håndlagde ski|Kjelker til leie|Skøyteslip|Gamle sjøkart|Kikkerter|Barometre|Messinghorn|Tobakk & piper|Rosiner|Marsipan|Kandis & lakris|Brune oster|Julestjerner|Bivokslys|Tinnsoldater|Trehester|Dukkehus|Notehefter|Blekk & penn|Brevpapir|Vinterstøvler|Regntøy|Silkebånd|Knapper & tråd|Lin & damask|Eikefat|Ankerkjetting|Sjømannskister|Potteplanter|Granbar|Kaffe & kake|Fiskesuppe|Erter & flesk|Eplemost|Bjørkeved|Kull & koks|Takstein|Malte skilt|Nye briller|Lommeur|Spilledåser|Trekkspill|Reiseeventyr|Værmelding|Rom til leie|Losstue|Havnekontor|Tollbod|Byens badstue|Telegraf|Brennevin|Syltetøy|Krumkaker|Lefser|Mandelstang|Kransekake|Sirup & mel'.split('|')
ST = 'Nissens Bakst|Den Gylne Kringle|Stjerneboden|Mor Åses Vafler|Isbjørnens Gløgg|Lyktekroken|Ullstua|Den Lille Trehest|Kongler & Kranser|Sukkergutten|Ostekjelleren|Tre Tomter|Snøkrystallen|Bestefars Leker|Honningkrukka|Julekula|Varme Hender|Granstua|Det Røde Eplet|Kanelhjørnet|Reveboden|Fyrstikka|Sølvbjella|Bamses Bod|Polarkoppen|Nøtteknekkeren|Lakrisbåten|Den Blå Hane'.split('|')
INN = 'Den Forgylte Hval|Nordstjernen Kro|Kaptein Ravns Kjeller|Tre Kroner & en Torsk|Fyrvokterens Hvile|Hvite Hjort Gjestgiveri|Drukne Måke|Isbryteren|Ulv & Måne|Sankt Olavs Bønner|Siste Ankerplass|Hyttene ved Havet'.split('|')
T = [f'{r.choice(TR)}' for _ in ()]; S_ = SUR[:]; r.shuffle(S_); main = []
for k, t in enumerate(TR*3): s = S_[(k*7+k//40*3) % 40]; main.append([f'{s} {t}', f'{t} {s}', f'{s} & Sønn · {t}', f'{t} · {1700+((k*37) % 190)}', f'Enke {s}s {t}', f'Brødrene {s}'][(k+k//40*2) % 6])
main = list(dict.fromkeys(main+INN))[:158]; ALL = main+GOODS[:70]+ST; ALL = ALL[:256]; assert len(set(ALL)) == len(ALL)
CW, CH = 512, 64; A = Image.new('L', (4096, 2048)); 
for i, t in enumerate(ALL):
    im = Image.new('L', (CW*2, CH*2)); d = ImageDraw.Draw(im); f, k = FONTS[(i*5+i//24) % len(FONTS)]; t2 = t.upper() if r.random() < .3 and 'Snell' not in f and 'Brush' not in f and 'Chanc' not in f else t; sz = 92
    while True:
        ft = ImageFont.truetype(f, sz, index=k); b = d.textbbox((0, 0), t2, font=ft)
        if b[2]-b[0] < CW*2-110 and b[3]-b[1] < 92: break
        sz -= 3
    w = b[2]-b[0]; x = CW-w/2-b[0]; y = CH-(b[3]+b[1])/2; d.text((x, y), t2, font=ft, fill=255); o = r.randrange(7); g = CW-w/2-24
    if o in (1, 2): d.rectangle((6, 6, CW*2-7, CH*2-7), outline=255, width=3); o == 2 and d.rectangle((13, 13, CW*2-14, CH*2-14), outline=200, width=1)
    if o in (0, 3, 5) and g > 70:
        for s in (-1, 1):
            q = lambda u: CW+s*(w/2+24+u*(g-34))
            if o == 0: d.line((q(0), CH, q(1), CH), fill=230, width=4); d.ellipse((q(.5)-10, CH-10, q(.5)+10, CH+10), fill=255)
            elif o == 3: [d.regular_polygon((q(u), CH, 15), 4, rotation=0, fill=255) for u in (.25, .75)]
            else: P = [(q(u/20), CH+14*math.sin(u/20*6.283)*(1-u/22)) for u in range(21)]; d.line(P, fill=235, width=4)
    if o == 4: d.line((60, CH*2-10, CW*2-60, CH*2-10), fill=230, width=3)
    A.paste(im.resize((CW, CH), Image.LANCZOS), ((i % 8)*CW, (i//8)*CH))
A.convert('RGB').save(OUT+'signs.webp', quality=82, method=5); json.dump(dict(main=len(main), goods=len(GOODS[:70]), stalls=len(ST), text=ALL), open(WORK+'signs.json', 'w'), ensure_ascii=False); print(len(main), len(ALL))
