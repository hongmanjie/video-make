#version 330
in vec2 uv;
out vec4 color;
uniform float phase;
float touch,shift;
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
float hash(vec2 x){return fract(52.982*fract(dot(x,vec2(.06711,.005837))));}
float blend(float a,float b,float k){return min(a,b)-sq(max(k-abs(a-b),0.))*.25/k;}
float tube(vec3 p,vec3 a,vec3 b,float r){
    vec3 v=b-a;return length(p-a-v*sat(dot(p-a,v)/dot(v,v)))-r;
}
float box(vec3 p,vec3 d,float r){
    vec3 q=abs(p)-d;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r;
}
vec2 choose(vec2 a,float d,float m){return a.x<d?a:vec2(d,m);}
vec2 scene(vec3 p){
    vec3 v=p-vec3(shift,0.,0.);
    float r=length(v.xz);
    // Revolved porcelain shell, rolled rim, coffee and a swept D handle
    float wall=length(vec2(r-.95-.05*v.y,max(abs(v.y-1.11)-.78,0.)))-.068;
    float foot=length(vec2(max(r-.71,0.),v.y-.305))-.30;
    float h=length(vec2(length((v.xy-vec2(1.1,1.04))*vec2(1.,.88))-.51,v.z))-.126;
    float cup=blend(min(wall,foot),h,.064);
    vec2 hit=vec2(cup,1.);
    hit=choose(hit,max(r-.996,abs(v.y-1.)-.701),2.);
    // Articulated toy hand, rounded fingertips, thumb and ribbed cuff
    vec3 a=p-vec3(shift-1.024-(1.-touch)*3.55,1.24,.13);
    {
        float hand=tube(a,vec3(-.166,0,0),vec3(-1.52,-.083,.12),.165);
        hand=blend(hand,box(a+vec3(1.89,.14,-.19),vec3(.25,.091,.245),.31),.14);
        for(int i=1;i<4;i++){
            float j=float(i);
            hand=blend(hand,tube(a,vec3(-1.56,-.04,.124-.306*j),vec3(-.83-.118*j,-.27,.124-.306*j),.184),.079);
        }
        hand=blend(hand,tube(a,vec3(-1.95,-.142,.216),vec3(-1.36,-.28,.62),.216),.15);
        hit=choose(hit,hand,3.);
        hit=choose(hit,box(a+vec3(2.55,.12,.18),vec3(.081,.15,.275),.33),4.);
        hit=choose(hit,box(a+vec3(4.,.12,.18),vec3(1.24,.22,.32),.38),5.);
        vec3 nail=a+vec3(.286,-.146,-.005);
        hit=choose(hit,(length(nail*vec3(.84,3.,1.))- .116)/3.,6.);
    }
    // Notebook, paper and a pencil on the desk in the corner
    vec2 b=mat2(.928,.372,-.372,.928)*(p.xz-vec2(4.,-2.8));
    vec3 q=vec3(b.x,p.y,b.y);
    hit=choose(hit,box(q-vec3(0,.115,0),vec3(1.632,.065,2.15),.045),7.);
    hit=choose(hit,box(q-vec3(0,.245,0),vec3(1.675,.008,2.18),.024),8.);
    hit=choose(hit,tube(q,vec3(-1.25,.39,1.95),vec3(-.81,.39,-1.3),.108),q.z>1.65?9.:5.);
    return choose(hit,p.y,0.);
}
vec3 normal(vec3 p){
    vec2 e=vec2(.001,0.);
    return normalize(vec3(scene(p+e.xyy).x-scene(p-e.xyy).x,scene(p+e.yxy).x-scene(p-e.yxy).x,scene(p+e.yyx).x-scene(p-e.yyx).x));
}
float shadow(vec3 p,vec3 l){
    float t=.024,s=1.;
    for(int i=0;i<32;i++){
        float d=scene(p+l*t).x;
        s=min(s,7.*d/t);
        t+=clamp(d,.019,.65);
        if(t>6.||s<.01)break;
    }
    return sat(s);
}
void main(){
    float act=1.-abs(2.*phase-1.);
    touch=smoothstep(.0,.55,act);shift=-.14+.65*smoothstep(.51,1.,act);
    vec3 rd=normalize(vec3(0,-.73,-1.));
    vec3 p=vec3(uv.x*3.96,1.03,0)+vec3(0,-rd.z,rd.y)*uv.y*2.475-rd*6.;
    vec2 hit;
    for(int i=0;i<92;i++){hit=scene(p);if(hit.x<.0008)break;p+=rd*hit.x*.91;}
    int m=int(hit.y);
    vec3 n=normal(p),l=normalize(vec3(-.68,1.,-.68)),refl=reflect(rd,n);
    float s=shadow(p+.006*n,l);
    float occ=0.;
    for(int j=1;j<6;j++){
        float d=float(j)*.079;
        occ+=max(0.,d-scene(p+n*d).x)/d*.155;
    }
    float window=.53+.47*smoothstep(-.25,.36,sin((p.x*.77+p.z*.86+p.y*1.1)*1.29+2.28)+.33);
    vec3 v=p-vec3(shift,0,0);
    vec3 albedo=vec3(.23,.46,.47);
    float gloss=0.;
    if(m==0){
        albedo*=.99+.032*sin(15.*p.z+sin(.6*p.x)+1.3*sin(58.*p.z))+.027*hash(p.xz*420.);
        occ+=.21*exp(-dot(v.xz,v.xz)*.54);
    }
    if(m==1){
        albedo=mix(vec3(.99,.124,.008),vec3(1.15,.41,.019),sat(p.y*.6));
        if(p.y>1.9||dot(n.xz,v.xz)<-.86)albedo=vec3(.99,.865,.667);
        gloss=.9;
    }
    if(m==2){
        float r=length(v.xz);
        float crema=smoothstep(.79,.969,r+.024*sin(23.*v.x)*sin(v.z*19.));
        albedo=mix(vec3(.06,.018,.007),vec3(.61,.269,.072),crema);
        n=normalize(n+vec3(v.x,0,v.z)*sin(r*27.-phase*12.)*shift*.09);
        gloss=.36;
    }
    if(m==3)albedo=vec3(.996,.495,.281);
    if(m==4)albedo=vec3(.033,.077,.164)*(.9+.13*cos(73.*p.z));
    if(m==5)albedo=vec3(.041,.146,.37);
    if(m==6)albedo=vec3(1.,.722,.49);
    if(m==7||m==8)albedo=vec3(.985,.924,.763);
    if(m==9)albedo=vec3(.99,.51,.1);
    float sun=max(dot(n,l),0.)*s*window;
    vec3 ambient=vec3(.367,.49,.598)*(.8+.236*n.y+.18*n.z)+vec3(.24,.111,.037)*max(0.,-n.y);
    vec3 rgb=albedo*(ambient+vec3(1.38,1.14,.89)*sun)*max(.13,1.-occ);
    float fres=pow(1.-sat(dot(n,-rd)),3.);
    float spec=pow(sat(dot(refl,l)),33.)+.45*pow(sat(dot(refl,normalize(vec3(-.8,.47,.66)))),19.);
    rgb+=gloss*(vec3(.19,.28,.35)*fres+vec3(1.,.98,.86)*spec*.72);
    rgb+=gloss*vec3(.36,.37,.39)*smoothstep(.958,.977,abs(refl.x))*smoothstep(-.23,.05,refl.y);
    rgb*=1.-.099*dot(uv,uv);
    color=vec4(pow(rgb,vec3(.4545))+(hash(gl_FragCoord.xy)-.5)*.023,1.);
}

