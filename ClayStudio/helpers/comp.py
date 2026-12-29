import sys; sys.path.insert(0,'/home/user/work/pack/ClayStudio/src')
from qa import *
src,dst=sys.argv[1:3]; a=read_png(src).astype(np.float32); h,w=a.shape[:2]; t=np.linspace(0,1,h)[:,None,None]; bg=lin_bytes('#120a2e')*(1-t)+lin_bytes('#2a1a4a')*t; bg=np.broadcast_to(bg,(h,w,3)); al=a[...,3:]/255
write_png(dst,(a[...,:3]*al+bg*(1-al)).round())
