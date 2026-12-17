import re,os,glob
src=open('gen.py',encoding='utf-8').read()
A=eval('dict('+src.split('A = dict(')[1].split(')\ndef u')[0]+')')
cls=dict(Duelist='Doushi',Mage='Fashi',Knight='Huwei',Sorcerer='Shushi',Sage='Xianzhe',Warrior='Zhanshi')
gear=dict(Wand='20535',Helmet='22035',Clothes='22535',Boot='23035',Book='24455',Ball='24955')
pets=dict(Falko='1600',Boaro='1601',Mandragora='1602')
def f(k):
    if k.startswith('cls_'): return 'class_'+cls[k[4:]]+'.png'
    if k.startswith('g_'): return 'gear_'+gear[k[2:]]+'.png'
    if k.startswith('r6'): return 'relic_'+k[1:]+'.png'
    if k in pets: return 'pet_'+pets[k]+'.png'
    if k in ('Dark','Fire','Light','Water','Wind'): return 'el_'+k+'.png'
    if k=='Physical': return 'el_KongFu.png'
    if k[0]=='i' and k[1:].isdigit(): return 'item_'+k[1:]+'.png'
    return 'partner_'+k+'.png'
m={v:f(k) for k,v in A.items()}
out='C:/Github/SXS/site/dist/_board'
for p in glob.glob('root/project/*.dc.html'):
    t=open(p,encoding='utf-8').read().replace('<script src="./support.js"></script>','')
    t=re.sub(r'/_blob/([0-9a-f]{32})',lambda x:m[x.group(1)],t)
    open(os.path.join(out,os.path.basename(p).replace('.dc','')),'w',encoding='utf-8').write(t)
