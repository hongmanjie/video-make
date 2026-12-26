function token(x,y,r,col=A){
 halo(x,y,2.2*r,col+'65');ball(x,y,r,rad(x-.41*r,y-.4*r,r*1.45,'#fffce5',col,col===A?'#dc600d':'#1f3bba'),W,1.3);
 ball(x-.35*r,y-.45*r,r*.14,'#fffa')
}
function bot(x,y,size,c,kind=0){
 at(x,y,size/112,0,()=>{
 box(-55,-46,110,103,41,'#3652ac');box(-55,-54,110,101,39,lin(0,-47,20,61,W,c),'#ffffffc0',2);
 box(-45,-37,90,64,28,lin(0,-34,0,27,'#1e2c52','#010824'));
 for(let d of [-1,1])box(17*d-5,-14,10,23,5,c);
 if(kind){ball(35,37,22,c,W,3);glyph(kind,35,37,15,I)}
 })
}
function rounds(n,m){
 if(n===17){
 const loc=i=>[208+i*216,761-i*180];
 for(let i=3;i>=0;i--){
 let [x,y]=loc(i),v=pop(.06+.84*i,1);
 at(x,y+108*(1-v),v,0,()=>{
 let a=i===3?A:B;
 const shape=[[-127,-17],[-62,-70],[131,-70],[72,-17]];
 shade(.85,()=>line([[-127,-17],[72,-17],[131,-70],[131,76],[72,131],[-127,131]],'#4466ac',1,true));
 line([[72,-17],[131,-70],[131,76],[72,131]],i===3?'#d07b09':'#0d34c8',1,true);
 box(-127,-17,199,148,5,lin(0,-15,0,131,W,'#dbe8ff'));
 line(shape,i===3?A:lin(0,-71,0,-15,'#679dff',B),1,true);
 line([[-127,-16],[72,-16],[131,-69]],W,3);
 label(m[i],-28,57,40,I,700,173)
 })
 }
 let x=210,y=664;
 for(let i=0;i<3;i++){let a=raw(.97+.84*i,.77),[x0,y0]=loc(i),f=u=>[x0+216*u,y0-97-u*180-89*4*u*(1-u)];x+=216*a;y-=a*180+89*4*a*(1-a);
 if(a>0)save(()=>{g.setLineDash([2,15]);path(f,a,'#396cd5',4)})}
 token(x,y+60*(1-out(0,.75)),43);
 let u=raw(3.41,1.08);alpha(sin(u*PI),()=>seq(12,i=>star(x+cos(i*T/12)*u*131,y+sin(i*T/12)*u*127,12,A)))
 }
 if(n===18){
 let fold=p(.34,.69),scan=p(.96,1.3),f=p(2.05,1.12),x=540;
 for(let i of [-1,1])at(x+i*156*(1-fold),477+abs(i)*21,.89-.03*fold,.24*i*(1-fold)+.062*i,()=>{glossy(-298,-342,596,694,35,i<0?'#b6d5ff':W,1.22)});
 at(x,468,1,0,()=>{
 glossy(-275,-333,550,666,32,W,1);
 box(-216,-269,96,26,10,B);box(-98,-269,209,25,10,'#b4cae5');
 for(let i=0;i<9;i++){let Y=-177+i*52;
 alpha(1-f,()=>{box(-218,Y,325+rand(48+i)*109,18,8,Y<-215+430*scan&&i%3===1?'#2970ff':'#d4e0f2');if(i%3===1)alpha(scan,()=>ball(-239,Y+9,6,A))})}
 alpha(f,()=>{for(let i=0;i<4;i++){let h=[120,270,189,369][i]*pop(2.06+i*.12,.86);if(h>0)box(-213+110*i,228-h,80,h,14,i===3?A:B)}
 line([[-225,244],[225,244]],'#abc4de',3);glyph(3,187,-253,37,B)})
 });
 let Y=228+504*scan;
 alpha(sin(PI*scan)**.4,()=>{box(174,Y-114,732,117,6,lin(0,Y-110,0,Y,'#216eff00','#217dff67'));box(168,Y-2,744,9,6,B);ball(168,Y,14,W,B,5);ball(912,Y,14,W,B,5)});
 let index=t<.92?0:t<2.39?1:2;seq(3,i=>{let c=i===index?B:'#8095b7';label(m[i],237+i*304,929,43,c,700,242);if(i<2)line([[362+i*304,929],[399+i*304,929]],'#8095b7',4)});
 }
 if(n===19)fork(m,[.12,.55,1.43,1.9,2.87]);
 if(n===20){
 let u=raw(.18,3.42),v=p(3.27,.88),a=T*(u-.25),x=540,y=511;
 halo(x,y,530,'#0862eb75');
 let ring=angle=>[x+382*cos(angle),y+302*sin(angle)];
 seq(3,i=>{let a0=-PI/2+i*T/3,r=i===2?A:i===1?'#a894ff':C;
 let f=w=>ring(a0+.1+w*(T/3-.23));path(f,1,r+'33',37);path(f,raw(.18+i*1.14,1.14),r,11);
 let [px,py]=ring(a0);at(px,py,1,0,()=>{glossy(-107,-49,214,98,44,I,.3);label(m[i],0,-3,42,r,700,183)})});
 seq(28,j=>{let [px,py]=ring(a-j*.013);alpha((1-j/28)*(1-v),()=>ball(px,py,15-j*.48,A))});
 alpha(1-v,()=>{let [x,y]=ring(a);token(x,y,22)});
 at(540,500,1,0,()=>{
 for(let j=0;j<3;j++){let h=j*52-54;g.globalAlpha=1-v;
 line([[-138,h],[130,h]],'#5570ab',14);let prog=raw(.18+j*.9,.91);
 box(-144,h-9,288*prog,18,9,j===1&&t<2.34?R:C)}
 g.globalAlpha=1;alpha(v,()=>{ball(0,0,121*v,S,W,5);glyph(3,0,0,88*v,K)})});
 alpha(v,()=>tag(m[3],540,957,202,C,I,40))
 }
}
function fork(m,times){
 let [start,first,result,second,last]=times;
 let end=(side)=>side===0?second:times[4]+1;
 let g1=p(start,.71);
 at(540,144,g1,0,()=>{
 glossy(-265,-82,530,164,37,I,1);glyph(0,-181,0,49,C);label(m[0],51,0,48,W,700,340)});
 seq(2,i=>{
 let s=i===0?first:second,r=i===0?result:last,k=p(s,.9),u=pop(r,.83),x=i?785:295,col=i?'#fb762c':B;
 let f=cubic([540,232],[540,407],[x,311],[x,542]);
 path(f,1,'#cad9ef',16);path(f,k,col,11,k<1);
 alpha(k,()=>{tag(m[1+i],x,506,367,col,W,39)});
 at(x,768+74*(1-u),u,0,()=>{
 shade(.65,()=>ball(0,-50,123,W));ball(0,-50,106,col);
 if(i===0){box(-61,-63,122,26,13,W)}else{box(-13,-116,26,83,12,W);ball(0,-1,15,W)}
 label(m[3+i],0,151,48,I,700,380)
 })
 })
}
function historyArc(m,stops){
 const P=[ [157,736],[185,379],[493,169],[835,318],[926,730] ];
 function f(u){let a=PI*(1.077*u-.541);return [540+384*sin(a),655-500*cos(a)]}
 halo(540,533,562,'#1457f489');
 let Y=1480;
 ball(540,Y,824,rad(540,Y-1000,1174,'#9de8ff','#154ce2','#001534'),'#b7f0ff',6);
 seq(9,j=>arc(540,Y,824+j*5,PI*1.294,PI*1.705,'#53caff12',5));
 save(()=>{g.setLineDash([9,20]);path(f,1,'#acd5ff77',5)});
 let a=0;for(let i=1;i<stops.length;i++)a+=p(stops[i-1],stops[i]-stops[i-1]+(i===2&&D>6?2.5:0))/(stops.length-1);
 path(f,a,C,7);
 let [x,y]=f(a),[ex,ey]=f(a+.001);y-=73*p(.83,.17,a);
 box(977,571,23,246,5,'#96bfff');for(let j=0;j<9;j++)box(979,582+j*26,19,10,3,I);
 let docking=p(.91,.09,a);line([[986,628],[966-77*docking,628]],W,9);
 // First-stage recovery is a separate object from the orbital vehicle.
 const split=stops[1]*.42,land=p(split,stops[1]*.57),co=674-605*sm(.5*p(0,stops[1],split));
 const [a0,b0]=f(.5*p(0,stops[1],split));
 const yy=lerp(b0,641,land),xx=lerp(a0,148,land);
 alpha(.94,()=>{box(80,576,26,238,5,'#96bfff');for(let j=0;j<6;j++)box(82,584+j*26,21,10,3,I)});
 alpha(p(split-.09,.18),()=>at(xx,yy,1,.7*(1-land),()=>{
 box(-18,-56,36,112,6,lin(-18,0,18,0,'#7792ba',W,'#668ab9'));box(-20,40,40,12,3,I);box(-23,-43,46,9,2,B);if(land<.95)line([[-10,57],[0,79+sin(45*t)*7],[10,57]],A,1,true)
 }));line([[91,619],[112+65*land,619]],W,9);
 at(x,y,1,lerp(Math.atan2(ey-y,ex-x)+PI/2,0,p(.71,.24,a)),()=>{
 halo(0,55,88,'#ff912e8a');if(a<.96)line([[-16,37],[0,95+10*sin(t*30)],[16,37]],A,1,true);
 line([[-40,52],[-34,13],[0,-8],[34,13],[40,52],[0,35]],'#648bff',1,true);
 g.beginPath();g.moveTo(0,-68);g.quadraticCurveTo(38,-27,20,37);g.lineTo(-20,37);g.quadraticCurveTo(-38,-27,0,-68);finish(lin(-24,0,25,0,'#a9d2ff',W,'#7c9bd2'));ball(0,-15,13,B)});
 let index=t<stops[1]?0:t<stops[2]?1:2;
 if(a>=.45){let v=p(stops[1]+(D>6?1:0),.81);seq(24,j=>{let an=2.4*j;let r=(34+4*j)*v;at(474+cos(an)*r,152+sin(an)*r,v,.45*j,()=>{box(-16,-6,32,12,1,'#80cfff');box(-5,-8,10,16,1,A)})})}
 at(540,544,1,0,()=>{label(m[index*2],0,-42,41,C,700,524);label(m[1+index*2],0,37,65,W,700,549)});
 seq(3,i=>{let x=207+i*330;ball(x,872,15,i<=index?A:'#9fb5e2');if(i<2)line([[x+26,872],[x+302,872]],i<index?A:'#a8bbdb',3);label(m[i*2+1],x,943,36,W,700,275)})
}
