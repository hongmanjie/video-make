"""Stereo synthesis helpers. The scene decides when each sound lands."""
import numpy as np
import wave
rate=48000
tau=2*np.pi
def axis(length):return np.arange(int(rate*length),dtype='f4')/rate
def tap(freq,rng):
    t=axis(.102)
    body=sum(v*np.sin(tau*freq*t*k)*np.exp(-t*d) for k,v,d in [(1,.84,100),(1.432,.31,140),(3.3,.16,202),(.38,.68,180)])
    return (body+rng.normal(0,.31,len(t))*np.exp(-t*530))*(1-np.exp(-t*3150))
class Mix:
    def __init__(self,length,seed=23):
        self.dry=np.zeros((round(rate*length),2),'f4')
        self.track=np.zeros((round(rate*length),2),'f4')
        self.rng=np.random.default_rng(seed)
    def add(self,at,snd,vol,pan=0,dry=False):
        i=int(at*rate);n=min(len(self.track)-i,len(snd))
        if n<=0 or i<0:return
        out=self.dry if dry else self.track
        out[i:i+n]+=snd[:n,None]*np.sqrt([.5-pan*.49,.5+pan*.49])*vol
    def air(self,at,len_s,gain):
        t=axis(len_s);x=np.convolve(self.rng.normal(0,1,len(t)),np.ones(38)/6,'same')
        self.add(at,x*np.sin(np.pi*t/len_s)**3,gain)
    def save(self,p,gain=1.):
        a=self.track.copy()
        for dt,amount in [(.037,.115),(.073,.093),(.104,.083),(.166,.072),(.241,.062),(.335,.053),(.446,.035),(.602,.029),(.8,.016)]:
            i=int(dt*rate);self.track[i:]+=amount*a[:-i,::-1]
        self.track+=self.dry
        last=min(len(self.track),rate)
        self.track[-last:]*=np.linspace(1,0,last)[:,None]**1.25
        a=np.tanh(self.track*gain)*.855
        with wave.open(str(p),'wb') as fp:
            fp.setnchannels(2);fp.setsampwidth(2);fp.setframerate(rate);fp.writeframes((a*32766).astype('<i2').tobytes())
