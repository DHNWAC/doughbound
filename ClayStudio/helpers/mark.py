import sys,json; sys.path.insert(0,'/home/user/work/pack/ClayStudio/src')
from qa import *
a=read_png(sys.argv[1])[...,:3].copy(); j=json.load(open(sys.argv[2])); h,w=a.shape[:2]
def dot(p,c,r=3): x,y=int(p[0]*w),int(p[1]*h); a[max(y-r,0):y+r+1,max(x-r,0):x+r+1]=c
def line(p,q,c):
    for t in np.linspace(0,1,150): dot((p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t),c,1)
for f in j['frames']+[j['chalkboard']]:
    for i in range(4): line(f[i],f[(i+1)%4],(0,255,120))
    dot(f[0],(255,0,0),5)
for k in('centre','twelve','three'): dot(j['clock'][k],(255,0,255),4)
for k,v in j['stations'].items():
    o=v['outline']
    for i in range(len(o)): line(o[i],o[(i+1)%len(o)],(255,230,0))
    dot(v['label'],(0,220,255),5)
write_png(sys.argv[3],a)
