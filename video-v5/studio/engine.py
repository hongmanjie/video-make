"""A small off-screen OpenGL stage. Scenes own their geometry, camera and motion."""
import moderngl as gl
from .mesh import *
from pathlib import Path

QUAD="""#version 330
out vec2 uv;
void main(){
 vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
 uv=p;gl_Position=vec4(p*2.-1.,0,1);
}"""
VERT="""#version 330
in vec3 p,n; in vec2 tc; in vec4 ink;
uniform mat4 vp,model;
out vec3 w,N;out vec2 uv;out vec4 base;
void main(){
 w=(model*vec4(p,1.)).xyz;N=mat3(model)*n;uv=tc;base=ink;gl_Position=vp*vec4(w,1.);
}"""
COMMON="""#version 330
in vec2 uv;out vec4 frag;
uniform float time,warm,aspect;
float sat(float x){return clamp(x,0.,1.);}
float hsh(vec2 v){vec3 p=fract(v.xyx*vec3(.1031,.103,.0973));p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
float noise(vec2 v){vec2 i=floor(v),f=fract(v);f=f*f*(3.-2.*f);
return mix(mix(hsh(i),hsh(i+vec2(1,0)),f.x),mix(hsh(i+vec2(0,1)),hsh(i+vec2(1,1)),f.x),f.y);}
"""
SCENE=COMMON+"""
uniform float room;uniform vec3 eye; uniform sampler2D sheet;uniform float hit;
in vec3 w,N;in vec4 base;
void main(){
 int k=int(base.a+.1);vec3 c=base.rgb;
 vec3 n=normalize(N),v=normalize(eye-w);
 if(dot(n,v)<0.)n=-n;
 vec3 r=reflect(-v,n);
 float fres=pow(1.-sat(dot(n,v)),3.);
 vec3 L=normalize(vec3(-.53,.73,.43));
 vec3 key=mix(vec3(1,.95,.84),vec3(1,.79,.55),warm);
 vec3 rim=mix(vec3(.36,.72,1),vec3(1,.6,.29),warm);
 float spec=pow(sat(dot(r,L)),38.);
 float d=sat(dot(n,L)); float ambient=.32+.24*n.y+.10*n.z;
 vec3 l=c*(vec3(.82,.9,1.)*ambient+key*.79*d+rim*.55*sat(dot(n,normalize(vec3(1,.3,-.6)))));
 vec2 b=vec2(r.x+r.y*.37+r.z*.27,r.y-.18*r.x)+w.xy*.056;
 float bands=.11+.55*smoothstep(.15,.35,b.y)+1.4*smoothstep(.73,.9,b.y)
 +1.02*exp(-abs(b.y+.28)*13.)+1.65*exp(-abs(b.x+.46)*19.)+.86*exp(-abs(b.x-.7)*11.);
 vec3 sky=mix(vec3(.52,.72,1.),vec3(1,.9,.74),sat(.48+b.x+warm*.4));
 if(k==1 || k==9){
    float grain=hsh(floor(w.xy*vec2(700,3700))) * .1;
    l=c*(.22+sky*(bands+grain)+d*.24+fres*.65)+key*spec*1.8;
    if(k==9) l+=c*(.6+hit*2.);
 }else if(k==2){
    vec2 a=vec2(w.x+w.z*.8,w.y+w.z*.2);
    float g=noise(a*vec2(2.6,3.2));float g2=noise(a*vec2(4.,47.)+g*3.);
    float grain=sin(g*22.+a.y*210.+g2*4.)*.09;
    l=l*(.62+g2*.42+grain+g*.35)+sky*(.045*bands+fres*.28)+spec*.45;
 }else if(k==3){l=l*.73+sky*(.067*bands+.26*fres)+spec*.3;}
 else if(k==4){l=c*(1.4+hit*1.7);}
 else if(k==5){
    vec2 q=abs(uv-.5)-vec2(.414,.459);
    if(length(max(q*vec2(1.,2.09),0.))>.086)discard;
    l=pow(texture(sheet,uv).rgb,vec3(1.18))*.90+sky*bands*.009;
 }else if(k==6){l=l*(.84+.22*hsh(floor(w.xy*420.)))+fres*.11;}
 else if(k==7){
    float dist=length(w.xz);
    float m=.013*noise(w.xz*7.)+.015*hsh(w.xz);
    vec2 g=abs(fract(w.xz*2.)-.5);
    float grid=1.-smoothstep(.001,.013,min(g.x,g.y));
    l=mix(c,vec3(.16,.072,.025),warm)*(.9+.6*exp(-dist*.33))+rim*(.05*grid+m+.08*bands)+.15*spec;
    l*=1.-.84*exp(-pow(abs(w.x)/2.5,4.)-pow(abs(w.z)/.95,2.));
    l*=1.-.72*exp(-pow(abs(abs(w.x)-1.58)/.34,2.)-pow(abs(w.z)/.9,4.));
    l*=1.-.6*smoothstep(3.,7.,dist);
 }else if(k==8){l=c;}
 else l+=sky*(.026*bands+.07*fres)+spec*.09;
 if(room>0. && k!=5 && k!=4){
   vec2 u=w.xy+vec2(.46,-.18)*w.z;
   float light=.22+.92*exp(-.28*abs(u.x-.9*u.y-1.));
   float band=smoothstep(.26,.65,sin(u.y*8.3-u.x*2.2+.23*w.z));
   float shaft=smoothstep(.13,.5,sin((u.x-u.y*.58)*2.6));
   float sun=sat(1.-abs(u.x-.1*u.y-1.05)*.35)*(.30+.41*band+.32*shaft);
   l=l*vec3(.54,.73,.82)*light+sun*(l+vec3(.15,.13,.07))*vec3(1.57,.83,.22)*room;
   if(k==0 || k==6)l+=vec3(.039,.034,.032)*noise(w.xy*41.);
   if(w.y<.01) l*=.25+.75*smoothstep(.15,1.4,abs(w.z));
   if(w.z<-.6) l*=.41+.59*smoothstep(.1,1.8,w.y);
 }
 frag=vec4(l,k==7?1.-smoothstep(3.,9.,length(w.xz)):1.);
}"""
BG=COMMON+"""
void main(){
 vec2 p=(uv-.5)*vec2(aspect,1.);
 vec3 a=mix(vec3(.005,.016,.043),vec3(.087,.037,.05),warm);
 vec3 b=mix(vec3(.075,.247,.422),vec3(.73,.34,.12),warm);
 float r=length(p-vec2(.03,.041));
 float f=exp(-r*r*6.)*(.84+noise(p*4.+time*.051)*.24);
 float k=atan(p.y-.72,p.x-.18)*26.+time*.23;
 float rays=pow(noise(vec2(k,.5)),4.)*.44*sat(uv.y);
 vec3 l=a+b*(f+rays);
 float ring=abs(fract(r*10.-time*.022)-.5);
 l+=b*(1.-smoothstep(.0,.012,ring))*.19*(1.-warm);
 for(int i=0;i<3;i++){
 float id=float(i);
 vec2 g=p*(12.+6.*id)+time*vec2(.064,-.127+.036*id);
 vec2 q=floor(g);float rnd=hsh(q+id);float z=length(fract(g)-vec2(.19+.63*rnd,.19+.63*hsh(q+.53)));
 l+=mix(b,vec3(1.,.88,.63),.53)*smoothstep(.74,.98,rnd)*exp(-z*z*(1700.-id*798.))*(.5-.17*id)*(.5+.5*sin(time*1.6+rnd*56.));
 }
 frag=vec4(l,1.);
}"""
POST=COMMON+"""
uniform sampler2D image,glow;uniform float fade,blur,grain,shadeTop,shadeBottom;
void main(){
 vec2 st=vec2(uv.x,1.-uv.y);
 vec3 c=texture(image,st).rgb;
 vec3 g=texture(glow,st).rgb;
 c=mix(c,g,blur);
 c+=max(g-vec3(.55),vec3(0.))*.65;
 c*=1.02-.9*dot(st-.5,st-.5);
 c=mix(c,c/(.81+.24*c),.59);
 c*=1.-shadeBottom*smoothstep(.65,.8,uv.y)-shadeTop*(1.-smoothstep(.13,.255,uv.y));
 c+=(hsh(gl_FragCoord.xy+fract(time)*151.)-.5)*grain;
 frag=vec4(c*fade,1.);
}"""
BLUR=COMMON+"""
uniform sampler2D image;
void main(){
 vec2 d=1./vec2(textureSize(image,0));
 vec3 c=textureLod(image,uv,3.).rgb*.4;
 for(int i=0;i<6;i++){
 float a=float(i)*1.047198;
 c+=textureLod(image,uv+vec2(cos(a),sin(a))*d*10.,3.).rgb*.10;
 }frag=vec4(c,1.);
}"""
def setu(p,**kw):
    for k,v in kw.items():
        if k not in p:continue
        if isinstance(v,np.ndarray):p[k].write(v.T.astype('f4').tobytes())
        else:p[k].value=v

class Stage:
    def __init__(self,size,aa=4):
        self.size=size;self.aspect=size[0]/size[1]
        self.ctx=c=gl.create_standalone_context(require=330)
        self.prog=c.program(vertex_shader=VERT,fragment_shader=SCENE)
        def quad(s):
            p=c.program(vertex_shader=QUAD,fragment_shader=s)
            return p,c.vertex_array(p,[])
        self.bg=quad(BG); self.post=quad(POST);self.blur=quad(BLUR)
        self.ms=c.framebuffer(c.renderbuffer(size,4,samples=aa,dtype='f2'),c.depth_renderbuffer(size,samples=aa))
        self.tex=c.texture(size,4,dtype='f2');self.base=c.framebuffer(self.tex)
        self.glow=c.texture(tuple(x//5 for x in size),4,dtype='f2');self.halo=c.framebuffer(self.glow)
        self.out=c.framebuffer(c.texture(size,3))
        for tex in [self.tex,self.glow]:tex.repeat_x=tex.repeat_y=False
    def begin(self,t,pos,look,fov=34,warm=0,roll=0,room=0):
        self.t=t;self.ms.use();self.ms.clear();self.ctx.disable(gl.DEPTH_TEST)
        p,q=self.bg;setu(p,time=t,warm=warm,aspect=self.aspect);q.render(vertices=3)
        self.ctx.enable(gl.DEPTH_TEST | gl.BLEND);self.ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
        self.vp=camera(pos,look,fov,self.aspect,roll)
        setu(self.prog,vp=self.vp,eye=tuple(pos),warm=warm,sheet=3,room=room)
    def bake(self,m):return m.upload(self.ctx,self.prog)
    def draw(self,vao,m=None,hit=0):
        setu(self.prog,model=I() if m is None else m,hit=hit)
        vao.render()
    def end(self,fade=1.,blur=0.,top=0.,bottom=0.):
        c=self.ctx;c.disable(gl.DEPTH_TEST | gl.BLEND)
        c.copy_framebuffer(self.base,self.ms)
        self.tex.use(0);self.tex.build_mipmaps(0,3);self.halo.use()
        p,q=self.blur;setu(p,image=0);q.render(vertices=3)
        self.out.use();self.glow.use(1)
        p,q=self.post;setu(p,image=0,glow=1,fade=fade,blur=blur,shadeBottom=bottom,shadeTop=top,time=self.t,grain=.021);q.render(vertices=3)
        from PIL import Image
        return Image.frombytes('RGB',self.size,self.out.read(components=3,alignment=1))
