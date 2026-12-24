import os,json
from PIL import Image,ImageChops
H=os.path.dirname(os.path.abspath(__file__)); S='C:/Github/SXS/'; SP=S+'scripts/hub_design/sprites/'
o=lambda n:Image.open(f'{H}/raw/orb/{n}.png').convert('RGBA'); l=lambda n:Image.open(f'{H}/raw/leaf/{n}.png').convert('RGBA')
def tint(im,c): t=Image.new('RGBA',im.size,c); t.putalpha(im.getchannel('A')); return t
C=128; cells={}
for k,(gl,ring,core) in {'b':('#3d7fd6','#8fb4ff','Fx_GuangYun_21'),'p':('#a35ff5','#caa0ff','Fx_GuangYun_22'),'o':('#ffbf4d','#ffdc90','Fx_GuangYun_20_3')}.items():
    cells.update({k+'g':tint(o('Fx_Glow_0001'),gl),k+'b':tint(o('Fx_GuangQuan_0002'),ring),k+'c':o(core),k+'r':tint(o('Fx_GuangQuan_139'),ring),k+'q':tint(o('Fx_GuangQuan_51'),ring),k+'s':tint(o('Fx_GuangQuan_0006'),ring)})
cells.update(hit=l('Fx_GuangYun_21_4_F'),ring=l('Fx_GuangQuan_0001'),boom=l('Fx_BaoDian_65_F'),dust=l('Fx_Yan_163'),leaf=l('Fx_HuaBan_0001'))
# prizes as the game shows them (ItemIcon / ItemIconPetPiece prefabs): rarity disc, picture, and for shards the puzzle-piece cut with its frame
q=lambda n:Image.open(f'{H}/raw/pc/{n}.png').convert('RGBA')
def disc(d,i,k,piece):
    out=Image.new('RGBA',(184,184)); out.alpha_composite(q('ImgQuality_'+k),(2,0)); im=Image.open(f'{S}data/icons/{d}/{i}.png').convert('RGBA'); f=.7*252/256 if piece else .64; im=im.resize((round(im.width*f),round(im.height*f)),Image.LANCZOS)
    m=q('ImgMask_Piece') if piece else q('ImgMask').resize((155,155),Image.LANCZOS); lay=Image.new('RGBA',(184,184)); lay.alpha_composite(im,((184-im.width)//2,(184-im.height)//2-2)); a=Image.new('L',(184,184)); a.paste(m.getchannel('A'),((184-m.width)//2,(184-m.height)//2-2)); lay.putalpha(ImageChops.multiply(lay.getchannel('A'),a))
    out.alpha_composite(lay)
    if piece: out.alpha_composite(q('ImgMask_PieceTop'),(27,28))
    return out
for d,k,ids,pc in (('items','Orange',[1603,1604,1605,1607,1608,25],0),('items','Purple',[1600,1601,1602,1541,1551,1531],0),('items','Blue',[1540,1550,1530],0),('items','Orange',[1703,1704,1705,1707,1708],1),('items','Purple',[1700,1701,1702],1)):
    for i in ids: cells[str(i)]=disc(d if i<1600 or i>1699 else 'companions/pets',i,k,pc)
n=len(cells); out=Image.new('RGBA',(C*8,C*(-(-n//8)))); ix={}
for i,(k,im) in enumerate(cells.items()):
    z=(C-4)/max(im.size); im=im.resize((max(1,round(im.width*z)),max(1,round(im.height*z))),Image.LANCZOS); x,y=i%8*C,i//8*C; out.paste(im,(x+(C-im.width)//2,y+(C-im.height)//2)); ix[k]=[x,y]
out.save(SP+'summon_fx.webp',quality=90,method=6)
h=Image.open(H+'/hero.png'); h.save(SP+'summon_hero.webp',quality=86,method=6)
Image.open(H+'/raw/sc/ImgBg_PetsDrawCards.png').convert('RGB').save(SP+'summon_scene.jpg',quality=88)
sh=Image.open(H+'/raw/sc/shadow.png'); print(sh.size)
j=json.load(open(H+'/hero.json')); j['fx']=ix; json.dump(j,open(S+'scripts/hub_design/summon.json','w'),separators=(',',':'))
for f in('summon_fx.webp','summon_hero.webp','summon_scene.jpg'): print(f,os.path.getsize(SP+f)//1024,'KB',Image.open(SP+f).size)
out.save(H+'/fx.png')
