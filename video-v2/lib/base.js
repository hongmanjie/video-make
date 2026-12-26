const {createCanvas,loadImage}=require('@napi-rs/canvas'),{spawn}=require('child_process'),fs=require('fs'),{once}=require('events'),list=require('./list.cjs');
const P=require('./params.json');const canvas=createCanvas(1080,1920),cache=new Map(),PI=Math.PI,T=PI*2,{sin,cos,abs,sqrt,floor,round,pow,min,max,exp}=Math;
let g=canvas.getContext('2d'),photos,post,reply,D,N,t,dark,fg,dim,edge,main;
const B='#174ff3',A='#ffbe28',I='#102141',W='#ffffff',C='#6be8ff',V='#8654ff',R='#ff604b',S='#12c6ae',K='#0b1632';
const sat=v=>min(1,max(0,v)),lerp=(a,b,k)=>a+(b-a)*k,rand=n=>{let x=sin(n*137.26+78.82)*32665.23;return x-floor(x)};
const raw=(s,l,z=t)=>sat((z-s)/l),sm=x=>x*x*x*(10+x*(-15+6*x)),p=(s,l,z=t)=>sm(raw(s,l,z)),out=(s,l,z=t)=>1-(1-raw(s,l,z))**4;
function pop(s,l,z=t){let u=raw(s,l,z);return 1-(1-u)**3*cos(5.8*u)}
const two=i=>('0'+i).slice(-2),seq=(n,fn)=>{for(let j=0;j<n;j++)fn(j)};
function save(fn){g.save();fn();g.restore()}
function at(x,y,k,a,fn){if(k<.0001)return;save(()=>{g.translate(x,y);g.rotate(a);g.scale(k,k);fn()})}
function alpha(k,fn){if(k>0)save(()=>{g.globalAlpha*=sat(k);fn()})}
function shade(z,fn,col='#0a215048'){save(()=>{g.shadowOffsetY=18*z;g.shadowBlur=32*z;g.shadowColor=col;fn()})}
function lin(x,y,w,h,...c){let a=g.createLinearGradient(x,y,w,h);c.forEach((v,i)=>a.addColorStop(i/(c.length-1),v));return a}
function rad(x,y,r,...c){let a=g.createRadialGradient(x,y,0,x,y,r);c.forEach((v,i)=>a.addColorStop(i/(c.length-1),v));return a}
function finish(f,e,l=1){if(f){g.fillStyle=f;g.fill()}if(e){g.strokeStyle=e;g.lineWidth=l;g.stroke()}}
function box(x,y,w,h,r,f,e,l){g.beginPath();g.roundRect(x,y,w,h,r);finish(f,e,l)}
function clip(x,y,w,h,r,fn){save(()=>{box(x,y,w,h,r);g.clip();fn()})}
function ball(x,y,r,f,e,l){if(r<=0)return;g.beginPath();g.arc(x,y,r,0,T);finish(f,e,l)}
function halo(x,y,r,col){ball(x,y,r,rad(x,y,r,col,col.slice(0,7)+'00'))}
function line(v,c,w=3,fill=false){g.lineJoin='round';g.lineCap='round';g.beginPath();v.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));if(fill)g.closePath();finish(fill?c:null,fill?null:c,w)}
function arc(x,y,r,a,b,col,w=4){g.beginPath();g.arc(x,y,r,a,b);g.lineCap='round';finish(null,col,w)}
function label(s,x,y,size,col=fg,bold=700,lim=1024,align='center',font='Microsoft YaHei'){
 g.font=bold+' '+size+'px "'+font+'"';g.fillStyle=col;g.textAlign=align;g.textBaseline='middle';g.fillText(''+s,x,y,lim)}
const num=(s,x,y,z,c=fg,l=1000,align='center')=>label(s,x,y,z,c,700,l,align,'Arial');
function glossy(x,y,w,h,r,f=W,z=1){shade(z,()=>box(x,y+3,w,h,r,'#0c205221'));box(x,y,w,h,r,f,'#ffffffbc',2);box(x+2,y+2,w-4,h-4,r-2,null,'#ffffff40',2)}
function tag(s,x,y,w,col=I,tc=W,sz=32){box(x-w/2,y-32,w,64,32,col);label(s,x,y-2,sz,tc,700,w-27)}
function temp(w,h,fn){let old=g,cv=createCanvas(w,h);g=cv.getContext('2d');fn();g=old;return cv}
function memo(id,w,h,fn){if(!cache.has(id))cache.set(id,temp(w,h,fn));return cache.get(id)}
function bg(){
 const bg=memo('bg'+dark,1080,1920,()=>{
 box(0,0,1080,1920,0,dark?lin(0,0,800,1920,'#071225','#121f4d','#071026'):lin(0,0,650,1920,'#d8eaff','#f8fbff','#e8f1ff'));
 halo(84,756,1010,dark?'#174adfaa':'#ffffffee');halo(1030,1350,690,dark?'#3f23bd70':'#bddbffb0');
 for(let j=-1;j<33;j++){let a=j*66+12;line([[a,0],[a,1920]],dark?'#b5d4ff0b':'#3063a50f',1);line([[0,a],[1080,a]],dark?'#b5d4ff0b':'#3063a50f',1)}
 seq(43000,i=>{g.fillStyle=i%2?'#fff1':'#00225811';g.fillRect(rand(i)*1080,rand(i+5)*1920,1.2,1.2)});
 });g.drawImage(bg,0,0)
}
function chrome(m){
 const a=out(0,.45),b=1-p(D-.25,.25),k=main;
 at(540,179,1,0,()=>{let ix=(N-1)%4;
 for(let i=0;i<4;i++)box(-159+i*17,-12,10,24,4,i<=ix?k:edge);
 label(m.group,-73,-2,34,k,700,180,'left');num(two(N),105,1,36,fg);num('/ 32',167,2,28,dim)});
 alpha(.3+.7*a,()=>{label(m.name,540,302+22*(1-a),98,fg,800,878);});
 let w=min(950,Math.max(520,Array.from(m.caption).length*47+86));
 alpha(min(a,b),()=>at(540,1588+(1-a)*32,1,0,()=>{glossy(-w/2,-53,w,106,30,dark?'#f6faff':I,.55);
 label(m.caption,0,-2,46,dark?I:W,700,w-60)}));
 for(let j=0;j<32;j++){let x=106+j*27.4;box(x,1711,21,6,3,edge);if(j<N-1)box(x,1711,21,6,3,k);if(j===N-1)box(x,1706,21,16,7,k)}
 let foot=N>=13&&N<=24||N>=29?'动画示意  /  非实测数据':N>=9&&N<=12?'截图来源  /  用户提供的原片':N>=5&&N<=8||N>=25&&N<=28?'画面素材  /  AI 生成':'动效试映  /  数字示意';
 label(foot,540,1784,26,dim,500)
}
function imageCard(i,w=840,h=600,frame=12){
 return memo('pic'+[i,w,h,frame],w,h,()=>{box(0,0,w,h,42,W);clip(frame,frame,w-2*frame,h-2*frame,42-frame,()=>{let k=max((w-2*frame)/761,(h-2*frame)/506);
 const a=768*(i%2)+384,b=512*floor(i/2)+256;
 g.drawImage(photos,a-(w-2*frame)/2/k,b-(h-2*frame)/2/k,(w-2*frame)/k,(h-2*frame)/k,frame,frame,w-2*frame,h-2*frame)})})
}
function paper(pic,x,y,w,ang=0,z=1){let k=w/pic.width;at(x,y,k,ang,()=>{
 let a=pic.width/2,b=pic.height/2;shade(z,()=>box(-a+3,-b+5,2*a-6,2*b-7,41,'#0d2046a0'));g.drawImage(pic,-a,-b)})}
// Rotate a rigid plane using pinhole projection. Strip edges overlap subpixels to avoid seams.
function plane(pic,rx,ry,from=0,to=1,dist=1470){
 let w=pic.width,h=pic.height,along=abs(ry)>0,ang=along?ry:rx,q=along?w:h,len=along?h:w;
 if(abs(ang)<.00001&&from===0&&to===1){g.drawImage(pic,-w/2,-h/2);return}
 let a=abs(cos(ang)),b=sin(ang),s=x=>dist/(dist-x*b),d=x=>x*s(x)*a;
 if(a<.012)return;
 let inc=q>500?5:3;
 for(let i=from*q;i<to*q;i+=inc){let n=min(inc,to*q-i),x=i-q/2,scale=s(x+n/2),l=scale*len,m=d(x),size=d(x+n)-m+.56;
 if(along)g.drawImage(pic,i,0,n,h,m,-l/2,size,l);else g.drawImage(pic,0,i,w,n,-l/2,m,l,size)}
}
function lightSweep(x,y,w,h,k){if(k<=0||k>=1)return;clip(x,y,w,h,36,()=>{let a=x-w*.65+k*w*2;box(x,y,w,h,0,lin(a,y,a+w*.45,y+h*.2,'#ffffff00','#ffffff55','#ffffff00'))})}
function glyph(s,x,y,r,c){
 at(x,y,r/50,0,()=>{let L=(v,w=6)=>line(v,c,w);
 switch(s){
 case 0:box(-27,-38,54,76,8,null,c,6);for(let j of [-17,0,17])L([[-14,j],[j===17?3:14,j]],5);break;
 case 1:ball(-6,-7,25,null,c,7);L([[13,11],[35,34]],8);break;
 case 2:L([[-31,33],[-31,-35]]);L([[-31,33],[36,33]]);L([[-17,14],[-17,-3]]);L([[3,14],[3,-24]]);L([[23,14],[23,-10]]);break;
 case 3:L([[-32,0],[-9,24],[33,-23]],10);break;
 case 4:L([[-17,-20],[-38,0],[-17,20]]);L([[17,-20],[38,0],[17,20]]);L([[7,-32],[-7,32]]);break;
 case 5:box(-37,-23,74,52,15,null,c,6);L([[0,-37],[0,-24]]);for(let d of [-1,1]){L([[d*14,-3],[d*14,9]],8);L([[d*46,-3],[d*46,9]])}break;
 case 6:L([[0,-39],[33,-26],[32,6],[23,24],[0,41],[-23,24],[-32,6],[-33,-26],[0,-39]]);L([[-13,0],[-3,11],[15,-9]]);break;
 case 7:for(let j of [-1,0,1])L([[-37,18*j-9],[0,18*j+8],[37,18*j-9]]);break;
 case 8:box(-26,-26,52,52,8,null,c,6);box(-12,-12,24,24,5,c);for(let j of [-14,0,14])for(let d of [-1,1]){L([[j,d*27],[j,d*38]],5);L([[d*27,j],[d*38,j]],5)}break;
 default: for(let j=0;j<4;j++)at(0,0,1,j*PI/2,()=>L([[0,-36],[0,-16],[14,-3]]));}
 })
}
function app(s,x,y,w,c=B){at(x,y,w/140,0,()=>{box(-69,-64,138,139,37,'#05113a45');box(-70,-70,140,140,38,lin(-50,-70,55,80,c,'#1022a6'),'#ffffff85',2);box(-67,-67,134,134,36,lin(0,-70,0,40,'#ffffff30','#ffffff00'));glyph(s,0,0,48,W)})}
function path(fn,e,col,w=6,bead=false,start=0){if(e<=start)return;
 let a=[];seq(64,i=>a.push(fn(lerp(start,e,i/63))));line(a,col,w);if(bead){let [x,y]=fn(e);halo(x,y,38,col+'69');ball(x,y,12,col,W,4)}}
function cubic([x,y],[a,b],[c,d],[e,f]){return u=>{let v=1-u;return [v**3*x+3*u*v*v*a+3*u*u*v*c+u**3*e,v**3*y+3*u*v*v*b+3*u*u*v*d+u**3*f]}}
function star(x,y,r,col){at(x,y,r,0,()=>{g.beginPath();g.moveTo(0,-1);g.quadraticCurveTo(.12,-.1,1,0);g.quadraticCurveTo(.12,.1,0,1);g.quadraticCurveTo(-.12,.1,-1,0);g.quadraticCurveTo(-.12,-.1,0,-1);finish(col)})}
