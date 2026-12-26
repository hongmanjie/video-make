function cube(x,y,r,c,k=1){
 at(x,y,k,0,()=>{
 let H=.49*r;
 line([[-r,0],[0,H],[0,H*3],[-r,H*2]],c,1,true);
 line([[r,0],[0,H],[0,H*3],[r,H*2]],c,1,true);line([[r,0],[0,H],[0,H*3],[r,H*2]],'#04113266',1,true);
 line([[-r,0],[0,-H],[r,0],[0,H]],c,1,true);line([[-r,0],[0,-H],[r,0],[0,H]],'#ffffff66',1,true);
 line([[-r,0],[0,H],[r,0]],'#ffffff8a',1.7);line([[0,H],[0,H*3]],'#ffffff66',1)
 })
}
function agents(){
 if(N===21){
 const a=p(.16,1.45),b=p(2.75,1.23),x=540,y=518;
 halo(x,y,530,'#1653ff95');
 let points=[];
 for(let ring=0;ring<3;ring++){
 let r=195+125*ring,n=[6,11,17][ring];
 arc(x,y,r,0,T,edge,2);
 seq(n,j=>{let i=j+ring*23,theta=j*T/n+(ring%2?-1:1)*(.27*t+.8*a)+ring*2;
 let m=pop(.02+ring*.28+j*.025,1.02),vx=x+r*cos(theta)*m,vy=y+r*sin(theta)*m;
 let active=raw(1.27+rand(i)*1.16,1.36),c=[C,'#afabff',A][ring];points.push([vx,vy,m*([90,77,61][ring]),c,active]);
 alpha(.35*m,()=>line([[x,y],[vx,vy]],c,1.7));
 if(active>0&&active<1){let k=sin(active*PI);halo(lerp(x,vx,k),lerp(y,vy,k),22,c+'ad');ball(lerp(x,vx,k),lerp(y,vy,k),6,W)}
 })
 }
 for(let [vx,vy,z,c,h] of points){if(z<1)continue;
 at(vx,vy,z/80,0,()=>{box(-39,-39,78,78,24,h>.54?c:'#122a5c',c,2);glyph(h>.77?3:5,0,0,29,h>.54?I:W)})}
 at(x,y,1+.045*sin(t*5),0,()=>{halo(0,0,183,'#0076efdd');app(5,0,0,198,'#3497fe');alpha(b,()=>{ball(70,-70,39,A,W,3);glyph(3,70,-70,26,I)})})
 }
 if(N===22){
 let k=p(.34,1.28),z=p(1.79,1.4),spin=k*PI*.5+z*PI*.5;
 let r=114-27*k-17*z,pts=[];
 at(540,503,1,0,()=>{halo(0,0,495,'#1952ffa0');
 seq(3,i=>at(0,180,1,0,()=>{g.scale(1,.44);arc(0,0,261+i*68,0,T,i===2?edge:'#5195ff75',3)}));
 for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(let h=-1;h<=1;h++){
 let level=(i===0&&j===0&&h===0)?0:(h===0?1:2),m=level===0?1:level===1?pop(.34+.07*(i+j+2),1.16):pop(1.76+(h+1)*.16+.04*(j+i+2),1.04);
 if(!m)continue;
 let s=r+7+22*sin(PI*(h===0?k:z)),a=i*cos(spin)-j*sin(spin),b=i*sin(spin)+j*cos(spin);
 pts.push({x:(a-b)*s,y:(a+b)*s*.49-h*1.08*s-42-(1-m)*h*215,z:(a+b)*.48+h,m,col:level===0?A:h===1?'#488ffb':h===-1?'#574bfb':'#275dfa'})
 }
 pts.sort((a,b)=>a.z-b.z).forEach(q=>cube(q.x,q.y,r,q.col,q.m))
 });
 seq(3,j=>{let x=271+269*j,m=[1,k,z][j];box(x-116,898,232,82,27,m>.65?C:'#ffffff13',edge,2);num(['1','9','27'][j],x-39,942,41,m>.65?K:W);label('模块',x+39,939,31,m>.65?K:W)})
 }
 if(N===23){
 let names=['检索','分析','编写'],cols=[C,'#b4a4ff','#ffca5f'];
 halo(540,355,490,'#143fff96');
 seq(3,i=>{
 let x=207+i*333,f=cubic([540,266],[540,510],[x,385],[x,701]),c=cols[i],v=p(.26+i*.27,1.12);
 path(f,1,edge,4);path(f,v,c,6);
 for(let j=0;j<3;j++){let k=raw(.42+.25*i+j*.61,1.34),[X,Y]=f(k);
 alpha(sin(PI*k)**.42,()=>at(X,Y,.91+.07*sin(k*PI),.2*sin(k*T),()=>{halo(0,0,89,c+'7d');box(-39,-45,78,90,18,c,W);glyph([1,2,4][i],0,0,30,I)}))}
 let h=pop(.18+i*.2,.8);at(x,799,h,0,()=>{glossy(-127,-113,254,226,46,'#142c5c',.58);glyph([1,2,4][i],0,-23,49,c);label(names[i],0,62,42,W);
 let a=pop(3.04+.25*i,.58);at(101,-86,a,0,()=>{ball(0,0,37,c);glyph(3,0,0,24,K)})})
 });
 at(540,197,pop(-.1,.86),0,()=>{app(5,0,0,205,'#378dff');tag('任务调度',0,-152,218,W,I,32)})
 }
 if(N===24){
 let sp=p(.28,2.85),ap=p(.12,3.7);
 let ca=C,cb='#ffa35d';
 halo(231,550,468,'#005aff8d');halo(845,566,446,'#f6612050');
 for(let i of [0,1]){
 let x=i?781:299,c=i?cb:ca,k=i?sp:ap;
 at(x,202,pop(0,.74),0,()=>{app(i?8:5,0,-35,178,i?'#ff8b36':'#288cff');label('模型 '+(i?'B':'A'),0,123,49,W)});
 let y=610;
 for(let j=0;j<70;j++){let a=-PI*.5+T*j/70,r=181;line([[x+r*cos(a),y+r*sin(a)],[x+(r+13)*cos(a),y+(r+13)*sin(a)]],j<70*k?c:edge,6)}
 let a=-PI*.5+T*k;
 arc(x,y,157,-PI*.5,a,c,12);orb(x+157*cos(a),y+157*sin(a),15,i?A:C);
 num(floor(100*k)+'%',x,y+2,80,c,256);
 let h=pop(i?3.06:3.8,.56);at(x,911,h,0,()=>{tag(i?'率先完成':'已完成',0,0,236,i?A:W,I,39)})
 }
 num('VS',540,310,39,dim)
 }
}
