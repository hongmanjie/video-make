"""Bevelled planar mechanisms and a soft-shadow product stage."""
from math import pi
import numpy as np
import moderngl as gl
from PIL import Image
from shapely import constrained_delaunay_triangles, get_coordinates
from shapely.geometry.polygon import orient
from .mesh import I,T,unit,camera
from .engine import QUAD,setu


def plate(mesh,shape,z,depth,color,k=1,bevel=.018):
    """Extrude a polygon with holes. Preserve the designed side wall at full radius."""
    if not shape.is_valid or shape.geom_type!='Polygon':
        raise ValueError('零件轮廓断开或自交')
    shape=orient(shape,1)
    inset=shape.buffer(-bevel,join_style='mitre',mitre_limit=2)
    if inset.geom_type!='Polygon' or inset.is_empty:
        raise ValueError('倒角过宽')
    triangles=get_coordinates(constrained_delaunay_triangles(inset)).reshape(-1,4,2)[:,:3,:].reshape(-1,2)
    for s in [-1,1]:
        vertices=np.column_stack((triangles,np.full(len(triangles),z+s*depth/2)))
        mesh.add(I(),vertices,np.tile([0,0,s],(len(vertices),1)),triangles,color,k,np.arange(len(vertices)))
    for ring in [shape.exterior,*shape.interiors]:
        v=np.array(ring.coords[:-1])
        edge=unit(np.roll(v,-1,axis=0)-v)
        outward=edge[:,[1,0]]*[1,-1]
        bisector=unit(outward+np.roll(outward,1,axis=0))
        inner=v-bevel*bisector/np.maximum(.45,(bisector*outward).sum(axis=1))[:,None]
        for start,end,low,high in [(inner,v,-depth/2,-depth/2+bevel),
                                   (v,v,-depth/2+bevel,depth/2-bevel),
                                   (v,inner,depth/2-bevel,depth/2)]:
            a=np.column_stack((start,np.full(len(v),z+low)))
            b=np.column_stack((end,np.full(len(v),z+high)))
            parts=np.stack((a,np.roll(a,-1,axis=0),b,np.roll(b,-1,axis=0)),1)
            normal=unit(np.cross(parts[:,1]-a,b-a))
            mesh.add(I(),parts,np.repeat(normal,4,axis=0),parts[:,:,:2],color,k,
                     np.arange(len(v))[:,None]*4+[0,1,2,2,1,3])


VERT="""#version 330
in vec3 p,n; in vec2 tc; in vec4 ink;
uniform mat4 model, vp, lightVP;
out vec3 W,N,origin;out vec4 mat,shadowCoord;out vec2 uv;
void main(){
    vec4 world=model*vec4(p,1);
    W=world.xyz;N=mat3(model)*n;origin=p;mat=ink;uv=tc;
    shadowCoord=lightVP*world; gl_Position=vp*world;
}"""
FRAG="""#version 330
in vec3 W,N,origin;in vec4 mat,shadowCoord;in vec2 uv;
uniform sampler2DShadow shadowMap;
uniform sampler2D film;
uniform vec3 eye;
uniform float focus, travel, warmth;
out vec4 frag;
float sat(float a){return clamp(a,0.,1.);}
float hash(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
float stripe(float d,float w){return 1.-smoothstep(.0,w,abs(d));}
void main(){
    vec3 n=normalize(N),v=normalize(eye-W);
    if(dot(v,n)<0.)n=-n;
    vec3 R=reflect(-v,n), L=normalize(vec3(-3.5,5.,6.));
    float nd=sat(dot(n,L)), f=pow(1.-sat(dot(n,v)),3.);
    vec3 sc=shadowCoord.xyz*.5+.5;
    float sh=0.;
    for(int i=0;i<9;i++){
        float a=float(i)*2.4;
        sh+=texture(shadowMap,vec3(sc.xy+.00062*sqrt(float(i))*vec2(cos(a),sin(a)),sc.z-.00036-.0009*(1.-nd)));
    }
    sh/=9.;
    vec3 c=mat.rgb;
    int k=int(mat.a+.1);
    vec2 panel=vec2(R.x+.24*R.y,R.y-.19*R.x)+W.xy*.105;
    float grain=hash(floor(origin.xy*vec2(750.,1160.)))-.5;
    float brushed=sin(870.*length(origin.xy))*.035/(1.+200.*fwidth(length(origin.xy)));
    float lum=.27+.26*(.5+.5*R.y)+.57*stripe(panel.y-.23,.36)+1.75*stripe(panel.x+.62,.15)
      +2.15*stripe(panel.y+.46,.115)+1.24*stripe(panel.x-.66,.22)+.58*stripe(panel.y-.84,.45);
    vec3 sky=mix(vec3(.55,.76,1.13),vec3(1.14,.92,.69),sat(.52-.59*panel.x+warmth*.42));
    vec3 key=vec3(1.,.91,.73);
    vec3 spec=sky*lum*(.38+.62*sh)+2.2*key*pow(sat(dot(R,L)),55.)*sh;
    vec3 d=(.28+.14*n.y+.065*n.z)*vec3(.7,.84,1.)+nd*sh*key*.86;
    vec3 col=c*d+.08*spec+f*sky*.14;
    if(k==1||k==9)col=c*(spec+.21*d+.08+brushed+grain*.049)+f*.31*sky;
    if(k==3)col=c*d+.15*spec+.25*f*sky;
    if(k==4)col=c*(1.6+focus);
    if(k==9)col+=vec3(1.,.45,.065)*focus;
    if(k==7){
        vec2 grid=abs(fract(W.xy*2.+.5)-.5);
        col=c*(.55+.52*sh)+.013*grain+.024*stripe(min(grid.x,grid.y),.012);
        col+=vec3(.012,.063,.1)*exp(-.16*dot(W.xy,W.xy));
    }
    if(k==5){
        float y=origin.y+travel;
        float row=abs(fract(y/.34952+.5)-.5);
        float edge=abs(origin.z);
        vec2 q=vec2(row-.167,(abs(edge-.787)-.051)/.34952);
        if(length(max(q,0.))<.055)discard;
        col=vec3(.12,.065,.041)*(.62+d)+spec*.08;
        float h=fract(y/1.39808);
        if(edge<.645 && abs(h-.5)<.467){
            vec3 cell=texture(film,vec2(.5-origin.z/1.29,1.-h)).rgb;
            col+=cell*vec3(.78,.64,.52);
        }
        if(edge>.91)col+=vec3(.28,.10,.025);
    }
    frag=vec4(col,1.);
}"""
POST="""#version 330
in vec2 uv;out vec4 frag;
uniform sampler2D rgb;
uniform float warm;
void main(){
    vec2 p=vec2(uv.x,1.-uv.y);
    vec3 c=texture(rgb,p).rgb;
    vec3 g=textureLod(rgb,p,3.).rgb;
    c+=max(g-.68,0.)*.29;
    c*=1.04-.86*dot(p-.5,p-.5);
    c*=1.-.87*smoothstep(.19,.415,abs(p.y-.5));
    c*=mix(vec3(1.),vec3(1.17,.99,.81),warm);
    c=c/(.91+.32*c);
    frag=vec4(pow(max(c,0.),vec3(.92)),1.);
}"""


class ProductStage:
    """Cache geometry once. Pass (mesh, transform, highlight) draws for each frame."""
    def __init__(self,size,samples=4,*,compositor=POST):
        self.size=size
        self.ctx=c=gl.create_standalone_context(require=330)
        self.prog=c.program(vertex_shader=VERT,fragment_shader=FRAG)
        self.depth=c.program(vertex_shader="""#version 330
        in vec3 p;uniform mat4 m; void main(){gl_Position=m*vec4(p,1.);}""",
            fragment_shader='#version 330\nvoid main(){}')
        self.post=c.program(vertex_shader=QUAD,fragment_shader=compositor)
        self.quad=c.vertex_array(self.post,[])
        self.map=c.depth_texture((2048,2048))
        self.map.repeat_x=self.map.repeat_y=False
        self.map.filter=(gl.LINEAR,gl.LINEAR)
        self.shadow=c.framebuffer(depth_attachment=self.map)
        self.main=c.framebuffer(c.renderbuffer(size,4,samples=samples,dtype='f2'),
                                c.depth_renderbuffer(size,samples=samples))
        self.texture=c.texture(size,4,dtype='f2')
        self.texture.repeat_x=self.texture.repeat_y=False
        self.base=c.framebuffer(self.texture)
        self.out=c.framebuffer(c.texture(size,3))
        self.set_film(Image.new('RGB',(1,1),'#ac7138'))
        z=unit(np.array([3.5,-5.,-6.]))
        x=unit(np.cross(z,[0,1,0]))
        self.light=I()
        self.light[:3,:3]=np.array([x,np.cross(x,z),z])/5.8

    def set_film(self,image):
        if hasattr(self,'film'):self.film.release()
        self.film=self.ctx.texture(image.size,3,image.convert('RGB').tobytes())
        self.film.build_mipmaps()

    def bake(self,mesh):
        c=self.ctx
        v=c.buffer(np.concatenate(mesh.v).tobytes())
        idx=c.buffer(np.concatenate(mesh.f).tobytes())
        return (c.vertex_array(self.prog,[(v,'3f 3f 8x 4f','p','n','ink')],idx),
                c.vertex_array(self.depth,[(v,'3f 36x','p')],idx))

    def frame(self,draws,eye,target,fov,travel=0,warm=0,roll=0,*,overlay=None):
        c=self.ctx
        self.shadow.use()
        c.enable(gl.DEPTH_TEST)
        self.shadow.clear()
        for (vao,shadow),model,_ in draws:
            setu(self.depth,m=self.light@model)
            shadow.render()
        self.main.use()
        self.main.clear(.007,.014,.026)
        self.map.use(1)
        self.film.use(2)
        vp=camera(eye,target,fov,self.size[0]/self.size[1],roll)
        setu(self.prog,eye=tuple(eye),vp=vp,
             lightVP=self.light,travel=travel,warmth=warm,shadowMap=1,film=2)
        for (vao,_),model,highlight in draws:
            setu(self.prog,model=model,focus=highlight)
            vao.render()
        c.disable(gl.DEPTH_TEST)
        c.copy_framebuffer(self.base,self.main)
        self.texture.use(0)
        self.texture.build_mipmaps(0,3)
        self.out.use()
        setu(self.post,rgb=0,warm=warm)
        if overlay is not None:
            setu(self.post,invVP=np.linalg.inv(vp),viewPos=tuple(eye),**overlay)
        self.quad.render(vertices=3)
        return Image.frombytes('RGB',self.size,self.out.read(components=3,alignment=1))
