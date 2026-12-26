function space(){
 let a=imageCard(0),b=imageCard(1),c=imageCard(2),d=imageCard(3);
 if(N===25){
 let s=p(.07,1.61);
 at(540,510,.66+.34*s,-.13*(1-s),()=>{shade(1.5,()=>box(-408,-288,816,576,36,K));g.drawImage(b,-420,-300)});
 let sc=1+.061*p(.1,.36);
 at(540,512,sc,0,()=>{seq(24,i=>{let j=i%6,l=floor(i/6),ox=(j-2.5)*140,oy=(l-1.5)*150;
 let u=raw(.34+.072*(j+3-l)+rand(i)*.15,1.28),theta=Math.atan2(oy,ox)+(rand(i+9)-.5)*.8;
 let k=1+u*(rand(102+i)-.42)*2.1,dx=cos(theta)*u*(820+440*u),dy=sin(theta)*u*(660+175*u)+673*u*u;
 let pic=memo('fragment'+i,140,150,()=>g.drawImage(d,140*j,150*l,140,150,0,0,140,150));
 alpha((1-p(.52,.48,u))*(1-p(422,140,abs(oy+dy))),()=>at(ox+dx,oy+dy,k,(rand(i+7)-.5)*u*5,()=>{
 if(u>.08)shade(1,()=>box(-67,-73,134,146,3,'#0e204882'));
 plane(pic,0,u*PI*(rand(i+2)*2-.86),0,1,710)
 }))})});
 lightSweep(120,212,840,600,raw(2.19,.83))
 }
 if(N===26){
 let q=p(.6,1.34),ease=p(2.43,.87),u=q-ease;
 let order=[c,a,d,b];let thumb=i=>[307+(i%2)*467,331+floor(i/2)*402];
 for(let j of [0,2,3]){let [x,y]=thumb(j);
 alpha(1-u,()=>paper(order[j],x+(x-540)*u*1.36,y+(y-520)*u*.78,434-155*u,.05*(j-2)*u))}
 let [x,y]=thumb(1);
 at(lerp(x,540,u),lerp(y,519,u),1,0,()=>{let w=434+500*u,h=w*5/7;
 shade(1,()=>box(-w/2,-h/2,w,h,41,'#1737927d'));g.drawImage(a,-w/2,-h/2,w,h);
 alpha(sin(PI*raw(.13,.57))**2,()=>box(-w/2-9,-h/2-9,w+18,h+18,32,null,B,7));
 lightSweep(-w/2,-h/2,w,h,raw(1.73,.6))})
 }
 if(N===27){
 let prog=p(.48,.95)+p(1.83,1.06),order=[c,d,b];
 for(let i=2;i>=0;i--){
 let z=i-prog,h=max(0,z),v=sat(-z),x=540+32*h-945*v,y=540-95*h+178*v;
 alpha(1-p(.45,.55,v),()=>paper(order[i],x,y,871-60*h,.059*h-.32*v,1.5))
 }
 seq(3,i=>{let x=464+76*i;ball(x,948,10,edge)});box(444+76*prog,937,40,22,11,B)
 }
 if(N===28){
 let e=p(.29,2.31),f=p(1.47,1.61),q=1+.145*e;
 let w=900*q,h=670*q;
 halo(540,519,620,'#157cff90');
 clip(540-w/2,519-h/2,w,h,46,()=>{
 let m=1.28+3.84*e;let blur=(pic,key)=>memo('defocus'+key,840,600,()=>{g.filter='blur(13px)';g.drawImage(pic,0,0)});
 g.drawImage(c,540-420*m,519-300*m,840*m,600*m);
 alpha(p(.49,.96),()=>g.drawImage(blur(c,0),540-420*m,519-300*m,840*m,600*m));box(0,0,1080,1080,0,'#02123a45');
 for(let i=0;i<6;i++){
 let z=(i/6+e*.93)%1;let k=.1+z**3*1.24;
 alpha(sin(z*PI)*(1-f),()=>{box(540-562*k,519-411*k,1124*k,822*k,24*k,null,C,2+5*k);for(let v of [-1,1])line([[540+v*562*k,519-411*k],[540+v*562*k,519-293*k]],W,8*k)})
 }
 let sc=.091+.49*e+.68*f;
 alpha(.23+.77*e,()=>at(540,519,sc,0,()=>{halo(0,0,515,'#0b2a8bdd');g.drawImage(a,-420,-300);alpha(1-p(1.31,.74),()=>g.drawImage(blur(a,1),-420,-300))}));
 });box(540-w/2,519-h/2,w,h,46,null,'#d2ecff',6)
 }
}
function concept(){
 if(N===29){
 let pts=cache.get('pts');
 if(!pts){let cv=temp(174,101,()=>num(P[29].items[0],87,49,117,W,165));let data=cv.getContext('2d').getImageData(0,0,174,101).data;pts=[];
 for(let y=0;y<101;y+=2)for(let x=0;x<174;x+=2)if(data[(y*174+x)*4+3]>128)pts.push([(x-87)*6.4,(y-50)*6.4]);cache.set('pts',pts)}
 let d=p(.29,2.46);halo(540,520,590,'#2857ff9f');
 at(540,519,.92+.13*d,0,()=>{
 seq(pts.length,i=>{let v=rand(i),z=rand(i+15),a=i*2.399+.64*t+2.66*d,r=(.3+.73*v)*484;
 let u=p(.143+.84*z,1.76+v*.45),x=lerp(cos(a)*r,pts[i][0],u),y=lerp(sin(a)*r,pts[i][1],u);
 let gleam=exp(-(((x+450-raw(2.7,.98)*900)/112)**2));
 let c0=i%16===0?A:gleam>.42||v>.64?W:i%3?C:'#6a96ff';
 if(u<1)line([[x+sin(a)*27*(1-u),y-cos(a)*27*(1-u)],[x,y]],c0+'60',1.8);
 ball(x,y,2.35+v*1.35+u*(1.46+gleam*1.43),c0)
 })
 });alpha(sin(PI*raw(2.73,.92)),()=>star(151+raw(2.73,.92)*735,263,53,W))
 }
 if(N===30){
 let data=[['第 1 天','首次实验',8],['第 7 天','原型完成',4],['第 14 天','邀请内测',5],['第 30 天','正式上线',3]];
 let u=p(.15,3.34);
 line([[291,146],[291,886]],edge,10);line([[291,146],[291,146+740*u]],B,10);
 seq(4,i=>{let y=146+247*i,k=pop([0,1.32,2.06,3.08][i],.76);
 alpha(k,()=>{label(data[i][0],244,y,37,dim,700,184,'right');
 ball(291,y,24*k,B,W,7);
 at(656+115*(1-k),y,.85+.15*k,0,()=>{glossy(-292,-83,584,166,42,i===3?B:W,1);app(data[i][2],-191,0,103,i===3?'#36c6ee':B);label(data[i][1],48,-1,52,i===3?W:I)})})});
 orb(291,146+740*u,16)
 }
 if(N===31){
 let v=raw(.22,3.32)*4,stage=min(3,floor(v)),k=sm(sat(((v-stage)-.19)/.68)),n=2**stage;
 let scale=lerp(1/n,1/(n*2),k),unit=lerp(327,410,sat(v))*scale;
 halo(540,538,610,'#2558dcaa');
 at(540,416+52*sat(v),1,0,()=>{for(let y=0;y<n*2;y++)for(let x=0;x<n*2;x++){
 let i=floor(x/2),j=floor(y/2),u=lerp(i-(n-1)/2,x-n+.5,k),w=lerp(j-(n-1)/2,y-n+.5,k);
 let a=(x%2||y%2)?k:1,b=.76*unit;
 if(a>0){let X=(u-w)*unit,Y=(u+w)*unit*.49;
 let col=(X,Y)=>(X+Y)%5===2?C:(X%2&&Y%2)?'#527bff':'#2162eb';alpha(a,()=>cube(X,Y,b,k<.32?col(i,j):col(x,y),.4+.6*a))}
 }});
 num((k>.62?4:1)*n*n+'',540,932,96,W);label(P[31].items[0],540,1021,36,C)
 }
 if(N===32){
 let a=pop(-.06,1),b=pop(1.15,1.03),q=p(3.5,.7);
 halo(540,524,507,'#1665fc80');
 seq(2,i=>{let r=i?341:206,f=i?b:a;
 if(f>0){let c=i?C:'#c5deff';ball(540,524,r*f,'#1262ff13',c+'77',3);seq(6,j=>{let s=j*PI/3+t*(i?.26:-.34);
 arc(540,524,r*f,s,s+.8,c,8)})}});
 seq(66,i=>{
 let k=raw(.01+rand(i)*2.83,.82),angle=T*(rand(i+23)+.025*t),r=i%6&&i%2&&.83+rand(i)*2.83>1.8?341:206;
 let atR=(rho,phi=angle)=>[540+cos(phi)*rho,524+sin(phi)*rho],d=lerp(544,r,k);
 if(k>0&&k<1){let pt=atR(d);line([pt,atR(d+75)],'#ff744799',6);ball(...pt,9,'#ff8249');halo(...pt,37,'#ff653793')}
 let h=raw(.83+rand(i)*2.83,.55);
 if(h>0&&h<1)alpha(1-h,()=>{let pos=atR(r);ball(...pos,8+41*h,null,'#ffba6b',4);
 seq(6,j=>{let phi=angle+(j-2.5)*.52;ball(pos[0]+cos(phi)*85*h,pos[1]+sin(phi)*85*h,5*(1-h),A)})})
 });
 at(540,524,a*(1+.14*q),0,()=>{halo(0,0,194,'#2089ff89');glyph(6,0,0,135,C)});
 alpha(q,()=>tag('防护完成',540,975,254,C,I,40))
 }
}
