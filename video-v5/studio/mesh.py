"""World units in metres or model units. +Y up, +Z toward camera."""
import numpy as np
from math import sin,cos,pi
def I(): return np.eye(4,dtype='f4')
def T(x=0,y=0,z=0):
    m=I();m[:3,3]=[x,y,z];return m
def S(x,y=None,z=None):
    return np.diag([x,y if y is not None else x,z if z is not None else x,1]).astype('f4')
def R(a,i=0,j=1):
    m=I();m[i,i]=m[j,j]=cos(a);m[j,i]=sin(a);m[i,j]=-sin(a);return m
def Rx(a):return R(a,1,2)
def Ry(a):return R(a,2,0)
def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-9)
def camera(pos,target,field,aspect,roll=0):
    f=unit(np.array(target,'f4')-pos);r=unit(np.cross(f,[0,1,0]));u=np.cross(r,f)
    v=I();v[:3,:3]=np.array([r,u,-f]);v=R(roll)@v@T(*(-np.array(pos)))
    a=1/np.tan(np.deg2rad(field)*.5);n=.05;b=130
    return np.array([[a/aspect,0,0,0],[0,a,0,0],[0,0,(b+n)/(n-b),2*b*n/(n-b)],[0,0,-1,0]],'f4')@v
def col(rgb):
    return [v/255 for v in bytes.fromhex(rgb.lstrip('#'))] if isinstance(rgb,str) else rgb
class Mesh:
    def __init__(self): self.v=[];self.f=[];self.n=0
    def add(self,m,p,n,uv,c,k,f):
        p=p.reshape(-1,3);n=n.reshape(-1,3)
        self.v.append(np.column_stack((p@m[:3,:3].T+m[:3,3],unit(n@np.linalg.inv(m[:3,:3])),uv.reshape(-1,2),np.tile([*col(c),k],(len(p),1)))).astype('f4'))
        self.f.append(np.asarray(f,dtype='i4').reshape(-1)+self.n);self.n+=len(p)
    def grid(self,m,p,c,k,n=None,uv=None):
        h,w=p.shape[:2]
        if n is None:n=unit(np.cross(np.gradient(p,axis=1),np.gradient(p,axis=0)))
        if uv is None:uv=np.stack(np.meshgrid(np.linspace(0,1,w),np.linspace(1,0,h)),axis=-1)
        q=(np.arange(h-1)[:,None]*w+np.arange(w-1)).reshape(-1,1)
        self.add(m,p,n,uv,c,k,q+np.array([0,1,w+1,0,w+1,w]))
    def quad(self,m,w,h,c,k=0):
        self.grid(m,np.array([[[-w/2,-h/2,0],[w/2,-h/2,0]],[[-w/2,h/2,0],[w/2,h/2,0]]]),c,k)
    def box(self,m,w,h,d,c,k=0,b=.01,taper=1):
        # Rounded rectangular solid, normals smoothed only across bevels.
        size=np.array([w,h,d])*.5;b=max(.00001,min(b,min(size)*.99))
        for i,j,l in [(0,1,2),(1,2,0),(2,0,1)]:
            def axis(a):return [-a,-a+b,a-b,a]
            for sign in [-1,1]:
                p=np.zeros((4,4,3));p[:,:,i],p[:,:,j]=np.meshgrid(axis(size[i]),axis(size[j]))
                p[:,:,l]=size[l]*sign
                core=np.clip(p,-size+b,size-b);n=unit(p-core);p=core+n*b
                if taper!=1:
                    p[:,:,0]*=1-(1-taper)*(p[:,:,1]/h+.5)
                    n[:,:,1]+=n[:,:,0]*p[:,:,0]/(size[0]*(1-(1-taper)*(p[:,:,1]/h+.5)))*(1-taper)*size[0]/h
                self.grid(m,p,c,k,n)
    def lathe(self,m,profile,c,k=1,seg=48,frac=1):
        # Revolve a radius/height profile about Y.
        a=np.linspace(0,2*pi*frac,seg+1);rad,y=np.array(profile).T[:,:,None]
        p=np.stack([rad*np.sin(a),y+0*a,rad*np.cos(a)],-1)
        self.grid(m,p,c,k)
    def wheel(self,m,r,d,c,k=1,b=.01,seg=48):
        h=d/2;b=min(b,r*.35,h*.95)
        self.lathe(m@Rx(pi/2),[(0,-h),(r-b,-h),(r-.3*b,-h+b*.28),(r,-h+b),(r,h-b),(r-.3*b,h-b*.28),(r-b,h),(0,h)],c,k,seg)
    def line(self,a,b,r,c,k=1,seg=12):
        a=np.array(a);b=np.array(b);v=b-a;L=np.linalg.norm(v);v=unit(v)
        x=unit(np.cross(v,[0,1,0] if abs(v[1])<.95 else [1,0,0]));m=T(*a)
        m[:3,:3]=np.array([x,v,np.cross(x,v)]).T
        self.lathe(m,[(.001,0),(r,0),(r,L),(.001,L)],c,k,seg)
    def upload(self,ctx,pr):
        return ctx.vertex_array(pr,[(ctx.buffer(np.concatenate(self.v).tobytes()),'3f 3f 2f 4f','p','n','tc','ink')],ctx.buffer(np.concatenate(self.f).tobytes()))
