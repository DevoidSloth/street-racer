import json,sys,os,re,subprocess,urllib.request,urllib.parse
D=os.path.abspath('dl')
W={
'sfzinstruments/SalamanderGrandPiano':r'^Samples/|LICENSE|\.sfz$',
'sgossner/VSCO-2-CE':r'^Strings/|^Brass/(F Horn|Tenor Trombone|Trumpet/|OldTrombone/Fall/|Tuba)|^Percussion/Timpani|^VSCO 1 Percussion/(drums/(bass|other|tenor)|varMetal/(Cymbals|Gong))|^Woodwinds/(Flute|Oboe|Clarinet)|LICENSE|README',
'sgossner/VCSL':r'Tenor Saxophone/|Dan Tranh/|Concert Harp/|Upright Piano, Knight/|Tubular Bells 1/|Hand Chimes/|/Glockenspiel/|Vibraphone/(Bowed|Soft)|Suspended Cymbal|Gong 1|Frame Drum|Darbuka/|Conga/|Shaker|Tambourine [12]|/Claps/|Cajon/|Bass Drum [123]|Triangles/|Mark Trees|Bell Tree|Tom [12]/|Timpani 1/|Wine Glasses|Claves/|Bongos/|Psaltery|Sleigh|Tubular Glock|LICENSE$|README',
'fannshinnmiinndexi-hub/knifty-guitar':r'^bank/(steel|nylon|strat-neck|strat-bridge|emily)/|LICENSE|README.md$',
'sfzinstruments/karoryfer.black-and-green-guitars':r'^Samples/(green|black)/(ord|stac|rel|btb|hammer)/|LICENSE|Programs/',
'sfzinstruments/karoryfer.black-and-blue-basses':r'^Samples/darkblack/(reg|rel|stac)/|LICENSE|Programs/',
'sfzinstruments/karoryfer.meatbass':r'pizz|LICENSE|Programs/',
'sfzinstruments/karoryfer.swirly-drums':r'^Samples/(ride|snare_main|snare_edge|snare_stir|snare_flutter|hat_foot|hat_closed|hat_half|marching_kick|crash|tom_floor|tom_mhi)/|license|Guide',
'sfzinstruments/virtuosity_drums':r'^Samples/(oh|mid)/(crash|flatride|hh|kick|ltom|htom|ride|snare)/|LICENSE|README',
'sfzinstruments/DrumGizmo.DRSKit':r'Samples/|LICENSE|README|Full.*\.sfz',
'sfzinstruments/karoryfer-bigcat.cello':r'Samples/|LICENSE|Programs/',
'sfzinstruments/legato_vocal_tutorial':r'Samples/|LICENSE|Programs/',
'sfzinstruments/jlearman.jRhodes3d':r'jRhodes3d-(st|mono)/|LICENSE|README',
'sfzinstruments/ganjo':r'.',
'freepats/button-accordion-HN':r'.',
'freepats/world-percussion':r'.',
'NeoSoundFonts/pattingthestar-instruments':r'Accord|Bansuri|Beixiao-Raw|Qudi|Taisho|LICENSE|README',
'NeoSoundFonts/SP-Bamboo-Flute':r'.',
'NeoSoundFonts/SimonePiervergili-VoiceOohs':r'.',
}
sel=sys.argv[1:]
for r,rx in W.items():
    if sel and not any(s in r for s in sel): continue
    t=json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.github.com/repos/{r}/git/trees/HEAD?recursive=1',headers={'User-Agent':'fetch'})))['tree']
    out=os.path.join(D,r.split('/')[1]);n=0;b=0;cfg=[]
    for f in t:
        p=f['path']
        if f['type']!='blob' or not re.search(rx,p): continue
        q=os.path.normpath(os.path.join(out,p))
        if not q.startswith(out+os.sep) or '"' in p or '\n' in p: print('skip',p); continue
        if os.path.exists(q) and os.path.getsize(q)==f['size']: continue
        os.makedirs(os.path.dirname(q),exist_ok=True)
        cfg.append(f'url = "https://raw.githubusercontent.com/{r}/HEAD/{urllib.parse.quote(p)}"\noutput = "{q}"\n');n+=1;b+=f['size']
    print(r,n,'files',round(b/1e6),'MB',flush=True)
    if cfg:
        c=os.path.join('bin',r.split('/')[1]+'.cfg');open(c,'w').writelines(cfg)
        subprocess.run(['curl','-sS','-Z','--parallel-max','24','--retry','4','--fail','-K',c])
