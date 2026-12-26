function wave(n,m){
 const caption=(j,y=958)=>{let h=out(0,.47);alpha(h,()=>label(m[j],540,y,45,fg,700,699))};
 if(n===21){
 let a=p(.13,1.05),b=p(1.16,1.22),c=p(2.66,1.38);
 halo(540,472,504,'#1b64ff90');
 let agents2=[];
 seq(54,i=>{
 let j=i%3,h=floor(i/3),ang=h*T/18+.28*t,r=118+1.3*h;
 let mid=PI*(j*.66-.5),x=540+296*cos(mid),y=454+211*sin(mid);
 let vx=lerp(540,lerp(540+cos(i*2.4)*sqrt(i+1)*57,x+r*cos(ang),b),a);
 let vy=lerp(460,lerp(460+sin(i*2.4)*sqrt(i+1)*55,y+r*sin(ang),b),a);
 let col=[C,'#c3b0ff',A][j];
 let k=p(2.73+rand(i)*.43,.84);
 let l=i%9,rw=floor(i/9),fx=201+l*85,fy=238+rw*88;
 vx=lerp(vx,fx,k);vy=lerp(vy,fy,k);
 alpha(b*(1-k)*.48,()=>line([[x,y],[vx,vy]],col,2));
 agents2.push({x:vx,y:vy,c:col,h:43+17*k,j:i})
 });
 agents2.forEach(pt=>{bot(pt.x,pt.y,pt.h,pt.c)});
 seq(3,j=>{let mid=PI*(j*.66-.5);at(540+296*cos(mid),456+226*sin(mid),b*(1-c),0,()=>{ball(0,0,65,[C,'#c3b0ff',A][j]);glyph([1,2,4][j],0,0,43,I)})});
 at(540,459,1-p(.27,.81),0,()=>{bot(0,0,284,C)});
 alpha(c,()=>{box(166,772,746,15,7,'#fff2');box(166,772,746*c,15,7,C);glyph(3,540,832,36,C)});
 caption(t<1.6?0:t<3.28?1:2)
 }
 if(n===22){
 const h=p(.56,1.25),k=p(2.04,1.31),x=540,y=458;
 halo(x,y,521,'#3045f7bd');
 let layers=[],angle=.23+.39*sin(.93*t);
 seq(5,i=>{let q=i===2?1:i===1||i===3?h:k,r=249-24*abs(i-2),cx=x+(i-2)*180*q;
 let points=[];seq(7,j=>{let a=(j-3)/3;points.push([cx+sin(a*PI)*41*angle,y+r*a])});
 layers.push({cx,q,points});
 });
 for(let i=1;i<5;i++){
 let z=layers[i],prev=layers[i-1];
 alpha(min(z.q,prev.q),()=>{seq(7,j=>{seq(7,l=>{
 let [a,b]=prev.points[j],[d,e]=z.points[l],c=i===4?A:C,v=(t*.89+rand(i*100+j*7+l))%1;
 line([[a,b],[d,e]],c+'66',2.2);
 if((j+l+i)%4===0)ball(lerp(a,d,v),lerp(b,e,v),3.5,c)
 })})})
 }
 layers.forEach(({cx,q,points},i)=>{if(q<.01)return;let col=i===4?A:i===2?'#9cadff':C;
 at(cx,y,q,0,()=>{box(-51,-311,102,622,51,lin(0,-300,0,300,col+'22','#4a5fff55'),col+'88',2)});
 points.forEach(([X,Y],j)=>{alpha(q,()=>{halo(X,Y,47,col+'80');token(X,Y,14+6*sin(t*5+j+i),col)})})});
 let level=t<1.18?0:t<2.63?1:2;
 seq(3,i=>{let X=233+i*307;tag(m[i],X,909,247,i===level?W:'#29375b',i===level?B:'#a4badb',39)});
 }
 if(n===23){
 let cols=[B,'#8445e7','#ed8130'];
 let names=['01','02','03'];
 let heights=[744,744,744];
 seq(3,i=>{let X=216+i*324,f=cubic([540,272],[540,465],[X,406],[X,770]);
 save(()=>{g.setLineDash([4,12]);path(f,1,'#7d9bc577',4)});
 let v=p(.21+.32*i,1.11);path(f,v,cols[i],7);
 at(X,heights[i],1,0,()=>{box(-126,-75,252,156,19,cols[i]);box(-126,-105,107,49,17,cols[i])})});
 for(let j=8;j>=0;j--){
 let i=j%3,x=216+324*i,v=raw(.21+.34*i+floor(j/3)*.75,1.27),u=sm(v),k=sin(PI*v);
 let xx=lerp(540,x,u)+k*63*(i-1),yy=199+539*u-54*k;
 let scale=.91+.44*k-.19*u;
 at(xx,yy,scale,(1-u)*(j-4)*.081+.17*k*(i-1),()=>{
 glossy(-104,-122,208,244,17,W,.46);
 glyph([1,2,4][i],0,-39,42,cols[i]);for(let h=0;h<3;h++)box(-64,31+h*22,129-h*14,10,5,'#c6d6ef')
 })
 }
 seq(3,i=>{let X=216+i*324,h=pop(2.88+.34*i,.59),z=1-.047*(sin(PI*raw(1.12+.34*i,.32)));
 at(X,788,z,0,()=>{
 glossy(-129,-62,258,143,25,lin(0,-60,0,60,cols[i],I),.62);
 label(m[i],0,6,43,W,700,208);
 at(100,-53,h,0,()=>{ball(0,0,34,'#07bf90',W,4);glyph(3,0,0,24,W)})
 })});
 }
 if(n===24){
 const u=sat((t-.42)/3.48),v=sat((t-.42)/2.62),shift=p(2.83,.6);
 halo(540,480,539,'#3255ff72');let stop=179,base=852;
 seq(2,i=>{
 let x=314+i*454,k=i?v:u,c=i?A:C,y=lerp(base,stop,k);
 let top=[x-104,stop],bottom=[x-191,base];
 line([top,[x+104,stop],[x+191,base],bottom],c+'14',1,true);
 for(let d of [-1,1])line([[x+104*d,stop],[x+191*d,base]],c+'68',4);
 seq(13,j=>{let a=(j/13+t*.47)%1;line([[x-103-89*a,stop+(base-stop)*a],[x+103+89*a,stop+(base-stop)*a]],c+'45',2)});
 for(let j=0;j<12;j++)for(let l=0;l<2;l++)box(x-102+j*17,stop+l*17,17,17,0,(l+j)%2?'#344473':W);
 let fy=y+51;
 let d=(1-k)*.39+.71;
 if(k>0){line([[x,y+37],[x+85,base+65],[x-85,base+65]],lin(x,y,x,base+65,c+'bd',c+'00'),1,true)}
 if(k>0&&k<1)seq(29,j=>{let rr=rand(j)*146,h=(t*1.71+rand(j+13))%1;alpha(1-h,()=>ball(x+(rr-70)*h,fy+149*h,3,c))});
 at(x,y,d,0,()=>{halo(0,0,162,c+'99');bot(0,0,143,c);});
 alpha(p(0,.36),()=>label(m[i],x,44,46,c,700,324));
 num(floor(100*k)+'%',x,987,72,c);
 if(k===1)at(x,416,pop(i?3.04:3.9,.46),0,()=>{tag(m[i?3:4],0,0,242,c,I,38)})
 });
 alpha(1-p(.41,.56),()=>tag(m[2],540,447,276,W,I,41));
 }
 if(n===32){
 let r=216,x=752,y=494;
 halo(x,y,410,'#1c8bff73');
 function wall(cx,q,z){
 at(cx,y,q,0,()=>{for(let j=-5;j<=5;j++)for(let k=-2;k<=2;k++){
 let a=k*34,b=j*70+(k%2)*35;if(Math.abs(b)>358)continue;
 let L=[];seq(6,h=>L.push([a+21*cos(T*h/6),b+38*sin(T*h/6)]));
 line(L,(j+k)%2?'#006af465':'#03adfa68',2,true);line([...L,L[0]],z,1.6)
 }})}
 wall(512,pop(.87,.9),'#5feeffc5');wall(319,pop(1.85,.98),'#62b8ffab');
 for(let i=0;i<122;i++){
 let s=rand(i)*3.32,k=raw(s,.68),X=s>1.73?229:s>.68?421:654,Y=492+(rand(i+121)-.5)*(s>.68?640:226),u=raw(s+.68,.41);
 if(k>0&&k<1){let a=lerp(-14,X,k);line([[a-54,Y],[a,Y]],'#fb5a5277',7);ball(a,Y,7,R);halo(a,Y,29,'#ff5437c0')}
 if(u>0&&u<1)alpha(1-u,()=>{ball(X,Y,8+35*u,null,A,3);for(let j=-2;j<3;j++)ball(X-75*u*cos(j*.79),Y+75*u*sin(j*.79),4,A)})
 }
 at(x+57,y,1,0,()=>{
 let v=p(3.52,.94);halo(0,0,196,C+'99');
 const poly=[[0,-158],[122,-105],[112,40],[74,116],[0,170],[-74,116],[-112,40],[-122,-105]];
 line(poly,lin(-99,-88,121,152,'#58daff','#2454ff','#172870'),1,true);line([...poly,poly[0]],W,5);
 line([[0,-158],[122,-105],[112,40],[74,116],[0,170]],'#061b5444',1,true);glyph(v>.21?3:8,0,-1,86,W)
 });
 caption(t<1?0:t<3.82?1:2)
 }
}
