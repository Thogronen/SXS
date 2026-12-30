import re,glob,sys
A=" tag: need[i] ? 'Next rank' : '',"
T='<em>{{x.tag}}</em>'
def fix(p,live=False):
    s=open(p,encoding='utf8',newline='').read(); o=s
    s=s.replace(A,'').replace(T,'')
    s=re.sub(r"\.ypko>em\{[^}]*\}\n?",'',s)
    if s!=o: open(p,'w',encoding='utf8',newline='').write(s)
    print(p[-28:],len(o)-len(s),s.count('Next rank'),s.count('ypko>em'),s.count('x.tag'))
for p in ['map.js','p_map.py']+glob.glob('out_canvas/live/Map_*.dc.html'): fix(p)
