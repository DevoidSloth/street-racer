"""Sign atlas 4096 x 2048 -> signs.webp. Every inn has its own name board, hanging board and curtain."""
import os, subprocess, sys
SW, SH = 4096, 2048; CELLS = {}; R = {}
def cell(n, x, y, w, h): e = 1.5; CELLS[n] = ((x+e)/SW, (y+e)/SH, (x+w-e)/SW, (y+h-e)/SH); R[n] = (x, y, w, h)
NAMES = '銅乃湯 紅葉館 山月楼 霧乃屋 朝霧荘 不老閣 湯の花亭 千石屋 松濤園 翠嵐荘 月見楼 鶴ノ湯 亀屋 雲海閣 古川館 滝見荘 花筏 柏屋 錦秋亭 白雲楼 湯元館 清流荘 金峰閣 梅乃家 竹泉 岩田屋 蓬莱館 望岳荘 石見屋 桂月 三笠屋 若葉亭 銀杏屋 福寿荘 御所乃湯 渓山閣 夕映館 玉泉堂 高砂屋 常盤館 椿屋 黒門亭 寿楼 山吹荘 辰巳屋 藤乃家 雪見亭 萬年屋'.split()
VERT = '源泉掛流 旅館紅葉 温泉饅頭 手打蕎麦 御宿山月 名物団子 地酒処 甘味処 露天風呂 日帰入浴 川魚料理 炭火焼 湯豆腐 郷土料理 薬草湯 貸切風呂 土産物 珈琲 漬物処 民芸品 天然温泉 御休処 創業百年 山菜蕎麦 五平餅 陶器店 薬舗 酒造元 茶舗 射的場 理髪店 写真館 書画骨董 和菓子 豆腐店 味噌醤油 傘提灯 竹細工 鍛冶屋 銅細工 木工所 燻製 湯の花 米穀店 履物店 染物屋 牛鍋 鰻'.split()
for i in range(48): cell(f's{i}', (i % 8)*330, (i//8)*62, 324, 58); cell(f'v{i}', (i % 24)*84, 376+(i//24)*330, 80, 324); cell(f'n{i}', (i % 12)*220, 1040+(i//12)*84, 214, 80)
for i in range(8): cell(f'vend{i}', i*250, 1390, 244, 396)
for i, n in enumerate(('chevR', 'chevL')): cell(n, 2060+i*210, 376, 200, 258)
for i, n in enumerate(('hairL', 'hairR', 'curve', 'rock', 'deer', 'slip')): cell(n, 2060+(i % 3)*236, 650+(i//3)*236, 228, 228) if i < 3 else cell(n, 2800+(i-3)*236, 0, 228, 228)
cell('toge', 2800, 240, 160, 343); cell('plaque', 2970, 240, 130, 200); cell('map', 3110, 240, 600, 375); cell('chaya', 2800, 640, 440, 78); cell('ashiyu', 2800, 730, 440, 78); cell('dir', 2800, 820, 520, 260); cell('shrine', 3330, 640, 90, 400); cell('fire', 3430, 640, 90, 400); cell('banner', 3530, 640, 120, 420)
for i in range(6): cell(f'nobori{i}', 2800+i*130, 1100, 122, 440)
if __name__ == '__main__':
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np, math
    D = os.path.dirname(os.path.abspath(__file__)); im = Image.new('RGB', (SW, SH), (120, 120, 120)); d = ImageDraw.Draw(im); F = '/System/Library/Fonts/'; MIN = F+'ヒラギノ明朝 ProN.ttc'; GO = F+'ヒラギノ角ゴシック W7.ttc'; r = np.random.default_rng(2)
    def text(t, box, font, fill, vert=False, pad=.86):
        x, y, w, h = box; f = lambda s: ImageFont.truetype(font, s, index=2 if font == MIN else 0)
        if vert: s = int(min(w*pad, h*pad/len(t)/1.04)); q = f(s); [d.text((x+w/2, y+h/2+(i-(len(t)-1)/2)*s*1.06*min(1.5, h*pad/len(t)/s/1.04)), c, font=q, fill=fill, anchor='mm') for i, c in enumerate(t)]
        else: q = f(100); s = int(min(h*pad*.9, 100*w*pad/q.getlength(t))); d.text((x+w/2, y+h/2), t, font=f(s), fill=fill, anchor='mm')
    def wood(box, c):
        x, y, w, h = box; g = np.asarray(Image.fromarray((r.random((h, max(2, w//40)))*255).astype('u1')).resize((w, h), Image.BICUBIC)).astype(float)/255-.5; im.paste(Image.fromarray(np.clip(np.array(c)[None, None]*(1+.28*g[..., None]), 0, 255).astype('u1')), (x, y))
    BO = [((58, 40, 32), (236, 200, 120)), ((176, 132, 92), (28, 20, 18)), ((34, 30, 30), (240, 236, 226)), ((120, 34, 26), (246, 226, 170)), ((206, 178, 136), (90, 26, 20)), ((32, 56, 48), (232, 214, 150))]
    for i in range(48):
        c, t = BO[(i*5+i//6) % 6]; wood(R[f's{i}'], c); text(NAMES[i], R[f's{i}'], MIN if i % 4 else GO, t); c, t = BO[(i*7+2+i//5) % 6]; wood(R[f'v{i}'], c); x, y, w, h = R[f'v{i}']; d.rectangle((x+3, y+3, x+w-4, y+h-4), outline=t, width=2) if i % 3 == 0 else None; text(VERT[i], R[f'v{i}'], MIN if i % 3 else GO, t, True)
        h_ = [(24, 44, 88), (128, 26, 24), (58, 50, 74), (30, 70, 60), (150, 92, 30), (44, 40, 40), (206, 196, 176), (90, 40, 66)][(i*3+i//8) % 8]; x, y, w, h = R[f'n{i}']; d.rectangle((x, y, x+w, y+h), fill=h_); fg = (240, 236, 224) if sum(h_) < 480 else (60, 40, 34); k = i % 5
        text(['湯', 'ゆ', NAMES[i], '温泉', NAMES[i][0]][k], (x, y, w, h), MIN, fg, pad=.8)
        if i % 2: [d.line((x, y+h-q*6-5, x+w, y+h-q*6-5), fill=fg, width=1+(i % 3)) for q in range(1+i % 3)]
        if i % 4 == 3: d.ellipse((x+8, y+20, x+48, y+60), outline=fg, width=4); d.ellipse((x+w-48, y+20, x+w-8, y+60), outline=fg, width=4)
    pal = [(210, 40, 34), (240, 240, 236), (28, 92, 164), (24, 110, 84), (236, 180, 30), (40, 42, 48), (222, 226, 230), (170, 60, 90)]; tx = ['つめた～い', 'あったか～い', '天然水', 'お茶', '珈琲', '炭酸', '峠牛乳', 'おしるこ']
    for i in range(8):
        x, y, w, h = R[f'vend{i}']; d.rectangle((x, y, x+w, y+h), fill=pal[i]); d.rectangle((x+10, y+10, x+w-10, y+int(h*.60)), fill=(236, 244, 255)); nc = 7+i % 3; cw = (w-30)/nc
        for row in range(3):
            yy = y+18+row*int(h*.185); d.rectangle((x+12, yy+int(h*.145), x+w-12, yy+int(h*.175)), fill=(60, 64, 70))
            for c in range(nc): q = tuple(int(v) for v in r.integers(30, 235, 3)); xx = x+15+c*cw; d.rounded_rectangle((xx+2, yy+(5 if (row+i) % 3 else 0), xx+cw-3, yy+int(h*.14)), 3, fill=q); d.rectangle((xx+3, yy+int(h*.05), xx+cw-4, yy+int(h*.09)), fill=(250, 250, 250)); d.rectangle((xx+4, yy+int(h*.152), xx+cw-5, yy+int(h*.168)), fill=(210, 40, 40) if row == i % 3 else (50, 120, 220))
        text(tx[i], (x+16, y+int(h*.62), w-32, 34), GO, (255, 255, 255) if sum(pal[i]) < 520 else (40, 40, 44)); d.rectangle((x+w-54, y+int(h*.73), x+w-20, y+int(h*.80)), fill=(30, 30, 34)); d.rectangle((x+26, y+int(h*.83), x+w-26, y+int(h*.93)), fill=(24, 24, 28))
    for n, sg in (('chevR', 1), ('chevL', -1)): x, y, w, h = R[n]; d.rectangle((x, y, x+w, y+h), fill=(250, 250, 246)); c = x+w/2; t = 46; d.polygon([(c+sg*a, y+b) for a, b in [(-60, 14), (-60+t, 14), (60, h/2), (-60+t, h-14), (-60, h-14), (60-t, h/2)]], fill=(206, 26, 22))
    for n in ('hairL', 'hairR', 'curve', 'rock', 'deer', 'slip'):
        q = Image.new('RGB', (456, 456), (250, 206, 20)); e = ImageDraw.Draw(q); e.rounded_rectangle((14, 14, 441, 441), 26, outline=(20, 20, 20), width=12); g = Image.new('L', (456, 456), 0); e = ImageDraw.Draw(g)
        if n in ('curve', 'slip'): pts = [(228+50*math.sin(t*5.2), 330-t*200) for t in np.linspace(0, 1, 30)]; e.line(pts, fill=255, width=34 if n == 'curve' else 16, joint='curve'); hx, hy = pts[-1]; e.polygon([(hx-44, hy+8), (hx+44, hy+8), (hx, hy-52)], fill=255) if n == 'curve' else (e.line([(a+54, b) for a, b in pts], fill=255, width=16), e.rounded_rectangle((200, 90, 290, 150), 14, fill=255))
        elif n == 'rock': e.polygon([(120, 340), (120, 160), (200, 200), (250, 340)], fill=255); [e.ellipse((a-s, b-s, a+s, b+s), fill=255) for a, b, s in ((250, 190, 20), (300, 250, 26), (330, 320, 18), (280, 140, 13))]
        elif n == 'deer': e.polygon([(150, 250), (290, 220), (320, 150), (350, 170), (330, 250), (300, 280), (310, 350), (290, 350), (270, 285), (190, 290), (170, 350), (150, 350), (160, 290)], fill=255); e.line([(325, 155), (300, 100), (275, 90)], fill=255, width=9); e.line([(335, 155), (345, 95), (370, 80)], fill=255, width=9)
        else: s_ = -1 if n == 'hairL' else 1; e.line([(228-s_*50, 340), (228-s_*50, 190)], fill=255, width=34); e.arc((161, 123, 295, 257), 180, 360, fill=255, width=34); e.line([(228+s_*50, 190), (228+s_*50, 262)], fill=255, width=34); hx = 228+s_*50; e.polygon([(hx-44, 256), (hx+44, 256), (hx, 322)], fill=255)
        g = g.rotate(45, resample=Image.BICUBIC); q.paste((20, 20, 20), (0, 0), g); x, y, w, h = R[n]; im.paste(q.resize((w, h), Image.LANCZOS), (x, y))
    x, y, w, h = R['toge']; d.rectangle((x, y, x+w, y+h), fill=(92, 88, 82)); text('銅峠', (x, y, w, int(h*.72)), MIN, (240, 238, 230), True); text('標高九八二米', (x+4, y+int(h*.76), w-8, 50), MIN, (240, 238, 230)); x, y, w, h = R['plaque']; d.rectangle((x, y, x+w, y+h), fill=(26, 20, 20)); d.rectangle((x+6, y+6, x+w-6, y+h-6), outline=(214, 168, 70), width=4); text('銅神社', (x, y, w, h), MIN, (230, 186, 84), True)
    wood(R['chaya'], (176, 132, 92)); text('峠の茶屋', R['chaya'], MIN, (28, 20, 18)); wood(R['ashiyu'], (176, 132, 92)); text('足湯', R['ashiyu'], MIN, (28, 20, 18)); x, y, w, h = R['dir']; d.rectangle((x, y, x+w, y+h), fill=(16, 72, 150)); d.rectangle((x+6, y+6, x+w-6, y+h-6), outline=(255, 255, 255), width=5); text('銅峠　4km', (x+90, y+24, w-110, 90), GO, (255, 255, 255)); text('温泉街　300m', (x+90, y+140, w-110, 90), GO, (255, 255, 255)); d.polygon([(x+50, y+30), (x+80, y+74), (x+20, y+74)], fill=(255, 255, 255)); d.rectangle((x+42, y+70, x+58, y+110), fill=(255, 255, 255)); d.polygon([(x+20, y+186), (x+60, y+156), (x+60, y+216)], fill=(255, 255, 255)); d.rectangle((x+56, y+178, x+84, y+194), fill=(255, 255, 255))
    for n, t, bg, fg in (('shrine', '銅神社参道', (196, 188, 172), (40, 34, 30)), ('fire', '火の用心', (236, 232, 220), (180, 30, 24)), ('banner', '紅葉まつり', (190, 40, 28), (252, 236, 190))): x, y, w, h = R[n]; d.rectangle((x, y, x+w, y+h), fill=bg); text(t, R[n], MIN, fg, True)
    for i, (t, bg, fg) in enumerate((('奉納稲荷', (180, 30, 26), (255, 255, 255)), ('温泉まつり', (30, 60, 130), (255, 250, 230)), ('新そば', (240, 236, 220), (40, 30, 26)), ('地鶏焼', (226, 150, 30), (50, 20, 14)), ('湯上がりに', (40, 100, 80), (250, 246, 226)), ('峠だんご', (244, 214, 220), (130, 30, 40)))): x, y, w, h = R[f'nobori{i}']; d.rectangle((x, y, x+w, y+h), fill=bg); text(t, R[f'nobori{i}'], MIN, fg, True)
    from layout import R as RD
    x, y, w, h = R['map']; d.rectangle((x, y, x+w, y+h), fill=(226, 214, 184)); d.rectangle((x+6, y+6, x+w-6, y+h-6), outline=(90, 66, 44), width=5); sc = .36; d.line([(x+w*.62+a*sc, y+h*.5+b*sc) for a, b in RD.C[::5]]+[(x+w*.62+RD.C[0, 0]*sc, y+h*.5+RD.C[0, 1]*sc)], fill=(176, 50, 30), width=6, joint='curve'); text('銅峠案内図', (x+16, y+14, 190, 50), GO, (60, 44, 34)); text('温泉街', (x+int(w*.55), y+h-52, 110, 34), GO, (40, 80, 120)); text('展望台', (x+w-118, y+16, 104, 30), GO, (40, 80, 120)); text('銅神社', (x+int(w*.40), y+160, 90, 28), GO, (160, 40, 30))
    im.save(D+'/work/signs.png'); subprocess.run(['cwebp', '-quiet', '-q', '86', '-sharp_yuv', D+'/work/signs.png', '-o', D+'/../../../public/assets/maps/akagane/signs.webp'], check=True)
