import sys,os,json
sys.path.insert(0,'C:/Github/SXS/scripts/hub_design'); os.chdir('C:/Github/SXS/scripts/hub_design')
from p_pets2 import *; from p_one import SKY_DAY; from PIL import Image
O=os.environ['TEMP']+'/kick/raw/'
k=.8; w,h=round(W/k),round(H/k); tx0,ty0,tx1,ty1=LAYOUT['pieces']['FruitTree']['box']; x0,y0=round((tx0+tx1)/2-240/k),ty1+round(190/k)-h
pan=Image.open(os.path.join(HS,'panorama_bare.png')).convert('RGBA').crop((x0,y0,x0+w,y0+h)); bg=Image.new('RGBA',pan.size)
for y in range(h):
    t=min(1,y/(h*.8)); bg.paste(tuple(int(a+(b-a)*t) for a,b in zip(*SKY_DAY))+(255,),(0,y,w,y+1))
bg.alpha_composite(pan); bg.crop((0,250,760,h)).save(O+'bg.png')
tr=Image.open(os.path.join(HS,'pieces','FruitTree.png')).convert('RGBA').resize((tx1-tx0,ty1-ty0),Image.LANCZOS); tr.save(O+'tree.png'); print('tree at',tx0-x0,ty0-y0-250,tr.size,'h',h-250)
