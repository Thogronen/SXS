import json,sys
C={1:(28,30),2:(45,50),3:(58,62),4:(90,110),6:(135,160),7:(180,215),11:(260,299),15:(520,590),20:(820,900),30:(1700,1900),46:(4000,4200),47:(1850,2000),60:(4000,4200),80:(9000,10000),98:(16700,17600),103:(19500,21000)}
for f in sys.argv[1:]:
    p=json.load(open(f))["days"]; print(f)
    for d,(a,b) in C.items():
        if str(d) in p:
            x=p[str(d)]["power"]/1000; print(f"  d{d}: {x:.1f}k chart {a}-{b}k ", "ABOVE" if x>b else "in range" if x>=a else f"BELOW {x/a-1:.0%}")
