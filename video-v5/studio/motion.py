"""Shape-preserving, seekable animation for arbitrary scalar or vector channels."""
import numpy as np


class Path:
    """Hermite interpolation. No overshoot at holds or reversals. Time in seconds."""
    def __init__(self,*keys,rest=True):
        a=np.asarray(keys,dtype=float)
        if a.ndim!=2 or len(a)<2 or a.shape[1]<2 or not np.isfinite(a).all():
            raise ValueError('需要至少两个有效时间点')
        self.time=a[:,0]
        self.values=a[:,1:]
        h=np.diff(self.time)[:,None]
        if np.any(h<=0):raise ValueError('关键帧时间必须递增')
        d=np.diff(self.values,axis=0)/h
        slopes=self.slopes=np.zeros_like(self.values)
        if not rest:slopes[0],slopes[-1]=d[0],d[-1]
        u,v=d[:-1],d[1:]
        a,b=h[:-1]+2*h[1:],2*h[:-1]+h[1:]
        np.divide((a+b)*u*v,a*v+b*u,where=u*v>0,out=slopes[1:-1])

    def __call__(self,t):
        i=max(0,min(len(self.time)-2,self.time.searchsorted(t)-1))
        h=self.time[i+1]-self.time[i]
        x=max(0,min(1,(t-self.time[i])/h))
        p,q=self.values[i:i+2]
        a,b=self.slopes[i:i+2]
        v=p+(q-p)*(x*x*(3-2*x))+h*x*(1-x)*((1-x)*a-x*b)
        return float(v[0]) if len(v)==1 else v


def ease(a,b,t):
    u=min(1,max(0,(t-a)/(b-a)))
    return u*u*u*(10+u*(6*u-15))
