import pickle, numpy as np, sys
from PIL import Image
D = pickle.load(open(sys.argv[1], 'rb'))
COL = dict(teal=(28,62,72), skin=(222,160,110), black=(25,25,28), gold=(212,168,60), lblue=(120,160,215), red=(200,30,35), white=(235,235,235))
def render(view, W=700):
    tris=[];cols=[]
    for c,(v,f) in D.items():
        tris.append(v[f]); cols.append(np.repeat([COL[c]], len(f), 0))
    T=np.concatenate(tris); C=np.concatenate(cols).astype(float)
    a=np.radians(view)
    R=np.array([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]])
    T=T@R.T
    # camera looks toward +y (front is -y); screen x = x, screen y = z
    n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
    L=np.array([-0.4,-0.8,0.5]);L/=np.linalg.norm(L)
    sh=np.clip(n@L,0,1)*0.7+0.3
    vis=n[:,1]<0
    T=T[vis];C=C[vis]*sh[vis,None]
    xmin,xmax,zmin,zmax=-45,45,-3,185
    s=W/(xmax-xmin); H=int((zmax-zmin)*s)
    img=np.full((H,W,3),245.0); zb=np.full((H,W),1e9)
    P=np.stack([(T[:,:,0]-xmin)*s,(zmax-T[:,:,2])*s,T[:,:,1]],2)
    for p,c in zip(P,C):
        x0=max(int(p[:,0].min()),0);x1=min(int(p[:,0].max())+1,W-1)
        y0=max(int(p[:,1].min()),0);y1=min(int(p[:,1].max())+1,H-1)
        if x1<x0 or y1<y0: continue
        xs,ys=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
        (ax,ay,az),(bx,by,bz),(cx,cy,cz)=p
        d=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
        if abs(d)<1e-9: continue
        w1=((by-cy)*(xs-cx)+(cx-bx)*(ys-cy))/d; w2=((cy-ay)*(xs-cx)+(ax-cx)*(ys-cy))/d; w3=1-w1-w2
        m=(w1>=0)&(w2>=0)&(w3>=0)
        if not m.any(): continue
        z=w1*az+w2*bz+w3*cz
        sub=zb[y0:y1+1,x0:x1+1]; upd=m&(z<sub)
        sub[upd]=z[upd]; img[y0:y1+1,x0:x1+1][upd]=c
    return Image.fromarray(img.astype(np.uint8))
ims=[render(v) for v in (0,180,35)]
W=sum(i.width for i in ims);H=ims[0].height
out=Image.new('RGB',(W,H),'white');x=0
for i in ims: out.paste(i,(x,0));x+=i.width
out.save(sys.argv[2]); print('saved')
