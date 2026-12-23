import numpy as np; from PIL import Image
N=['maple0','maple1','maple2','gold0','sugi0','sugi1','pine0','gold1','grass','susuki','fern','sasa','scat0','scat1','single','scat2','litterA','litterB']; S=Image.new('RGB',(2048,2560))
P=dict(scat=((.42,.03,.02),(.75,.30,.06)),single=((.42,.03,.02),(.75,.30,.06)),litter=((.42,.03,.02),(.65,.30,.06)),maple=((.42,.03,.02),(.75,.20,.04)),gold=((.62,.30,.03),(.75,.52,.08)),sugi=((.03,.07,.02),(.10,.13,.04)),pine=((.04,.09,.04),(.10,.16,.05)),grass=((.12,.16,.04),(.45,.32,.10)),susuki=((.35,.28,.10),(.75,.62,.45)),fern=((.08,.16,.03),(.35,.25,.05)),sasa=((.05,.13,.03),(.25,.30,.08)))
for i,n in enumerate(N):
    c=np.asarray(Image.open(f'work/leaf_{n}_c.png').resize((512,512)))/255.; a=np.asarray(Image.open(f'work/leaf_{n}_a.png').resize((512,512)))[...,:1]/255.; k=[v for q,v in P.items() if n.startswith(q)][0]; A=c[...,3:]; al=np.array(k[0])*(1-c[...,1:2])+np.array(k[1])*c[...,1:2]; al=al*(1-c[...,2:3])+np.array([.10,.07,.05])*c[...,2:3]; x=al*c[...,:1]*1.5*(.4+.6*a); x=x*A+.75*(1-A); S.paste(Image.fromarray((np.clip(x,0,1)**.4545*255).astype('u1')),((i%4)*512,(i//4)*512))
S.save('work/leaf_prev.jpg',quality=90)
