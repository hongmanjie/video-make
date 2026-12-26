function flap(ch,yellow){
 return memo('f'+ch+yellow,218,308,()=>{
 box(0,0,218,308,22,yellow?lin(0,0,20,308,'#fff5a5','#ffcc29','#ffb214'):lin(0,0,10,308,'#485e94','#223257','#111932'),'#ffffff65',3);
 box(0,153,218,155,19,'#0409211b');num(ch,109,156,ch==='10'?164:209,yellow?I:W,202);box(0,150,218,8,2,'#00091dbb');box(0,158,218,2,1,'#ffffff40');
 for(let x of [0,205]){box(x,137,13,34,3,'#091124');box(x+1,142,11,8,3,'#a4bad2')}
 })
}
function sourceCard(type=0){return memo('src'+type,type===0?620:644,type===0?436:258,()=>{
 let w=type===0?620:644,h=type===0?436:258;box(0,0,w,h,25,W);g.drawImage(type===0?post:reply,(w-(type===0?592:610))/2,(h-(type===0?408:224))/2)})}
function numbers(){
 if(N<=2){
 let f=N===2?p(.3,.72):0,q=N===1?pop(-.13,1.18):1;
 if(N===2){let m=p(.22,1.42);alpha(m,()=>{paper(sourceCard(),540,516,776+135*m,-.035*(1-m))})}
 at(540,526,.89+.11*q,N===1?-.058*(1-q):0,()=>{
 alpha(1-f,()=>{halo(0,0,650,'#416aff70');glossy(-488,-359,976,718,54,lin(0,-370,0,360,'#475785','#121c37','#222f52'),1.5);box(-473,-342,946,684,40,'#081126','#0b0e1a',3)});
 let target=[...String(P[1].year),'A','I',String(P[1].factor),'×'];
 seq(8,j=>{let i=7-j,l=i%4,row=floor(i/4),start=.17+i*.195;
 let age=N===1?raw(start,.795):1,idx=min(2,floor(age*3)),k=age*3-idx;
 let choices=[i%2?'–':'·',String((i+6)%10),String((i+1)%10),target[i]],a=flap(choices[idx],false),b=flap(choices[idx+1],i>=6&&idx===2);
 let u=N===2?raw(.35+l*.107+.28*(1-row),.99):0,x=(l-1.5)*231,y=(row-.5)*323;
 if(u===1)return;
 let paint=v=>at(x+(l-1.5)*245*v*v,y+1670*v*v-48*sin(PI*v),1-.27*v,(l-1.55)*v*.37,()=>{
 if(v>0){plane(b,4.6*v*(l%2?1:-1),0);return}
 box(-109,-149,218,309,20,'#00071a');if(age===1)plane(b,0,0);
 else{plane(b,0,0,0,.5);plane(a,0,0,.5,1);if(k<.5)plane(a,-k*PI,0,0,.5);else plane(b,(1-k)*PI,0,.5,1)}
 });
 if(u>.19&&y+1670*u*u+526<1110)for(let z=3;z>0;z--)alpha(.092,()=>paint(u-z*.004));alpha(1-p(980,236,y+1670*u*u+526),()=>paint(u))
 })
 });
 if(N===1){let a=raw(2.28,.91);lightSweep(72,180,938,680,a);alpha(sin(PI*a),()=>star(964,225,52,W))}
 }
 if(N===3){
 let prog=p(.36,2.41),[lo,hi]=P[3].values,first=lo/hi*912;
 seq(18,i=>{let u=rand(i),y=1000-((rand(20+i)+t*(.2+u*.4))%1)*930;
 line([[60+950*u,y],[60+950*u,y+50+80*u]],'#5685ed55',2+3*u)});
 halo(540,527,512,'#1976ffb0');tag(P[3].items[0],540,164,263,'#20457a',C,34);
 seq(5,i=>{let x=166+i*187,m=p(.23+.14*(4-i),1.94),dest=+String(hi).padStart(5,'0')[i],start=+String(lo).padStart(5,'0')[i];
 let r=start+(10*(1+i)+dest-start)*m,off=r-floor(r);
 glossy(x-86,355,172,298,26,lin(0,355,0,653,'#23376e','#0b1952','#23449e'),.7);
 clip(x-86,355,172,298,26,()=>{for(let j=-1;j<=1;j++)num((floor(r)+j+100)%10,x,509+(j-off)*260,211,W,154);box(x-86,355,172,298,25,lin(0,355,0,653,'#040c38ab','#06173800','#040c38ab'))});
 });
 box(84,743,912,15,8,edge);box(84,743,first+(912-first)*prog,15,8,lin(80,0,990,0,B,C));ball(84+first+(912-first)*prog,750,14,W);
 label(lo.toLocaleString('en-US')+' '+P[3].items[1],90,822,38,dim,700,220,'left');label(hi.toLocaleString('en-US')+' '+P[3].items[1],988,822,38,C,700,230,'right')
 }
 if(N===4){
 let s=p(.55,1.14),j=pop(1.12,.91);
 at(540,512,1,0,()=>{halo(0,0,610,'#2854ffcd');
 seq(152,i=>{let u=rand(i+30),a=i*2.399,dist=160+rand(i)*190+s*150,vel=raw(.95+u*.61,.95);
 let r=dist+vel*680;line([[r*cos(a),r*sin(a)],[(r+30+sin(vel*PI)*230)*cos(a),(r+30+sin(vel*PI)*230)*sin(a)]],i%8?'#69cbff74':'#ffbe28b5',1+3*u)});
 seq(P[4].factor,i=>{let a=i*T/P[4].factor-PI/2+.45*(1-s),v=pop(.36+.096*i,.64),r=330+111*s;
 at(cos(a)*r,sin(a)*r,v,a,()=>{box(-39,-20,78,40,16,i%2?A:'#ffdf72');box(-31,-15,60,6,3,'#fff7c8')})});
 for(let i of [0,1,2]){let a=raw(1.13+i*.18,1);alpha(1-a,()=>arc(0,0,92+455*a,0,T,C,5*(1-a)))}
 at(0,0,1-.34*sat(s*2)+.35*j,-.04,()=>{num(s<.55?'1×':P[4].factor+'×',0,6,324,W,720);lightSweep(-361,-137,722,280,raw(2.05,.8))})
 })
 }
}
function pictures(){
 let a=imageCard(0),b=imageCard(1),c=imageCard(2),d=imageCard(3);
 if(N===5){
 let v=raw(.08,1.09),w=v*v,rest=t-1.17,bounce=rest>0?abs(sin(min(1,rest/1.34)*T*1.5))*exp(-3.8*rest):0;
 let y=152+400*w-139*bounce,sc=.31+.69*w-.025*bounce;
 at(540,899,.25+.75*sc,0,()=>{g.scale(1,.12);halo(0,0,454,'#17398286')});
 seq(3,i=>{let q=raw(1.12+.135*i,.89);alpha(sin(q*PI),()=>{at(540,904,1,0,()=>{g.scale(1,.19);arc(0,0,140+380*q,0,T,B,6)})})});
 alpha(out(.06,.37),()=>at(540-186*(1-w),y,sc,-.29*(1-w)+.08*bounce-.038,()=>{plane(a,(1-w)*1.32,0)}));
 lightSweep(118,248,841,606,raw(1.81,.95))
 }
 if(N===6){
 let v=pop(.52,1.57),k=pop(-.1,.92),w=(195+709*v)*k,h=(195+520*pop(.68,1.57))*k;
 at(540,521,1,-.14*(1-v),()=>{glossy(-w/2-12,-h/2-12,w+24,h+24,48,W,1.33);
 clip(-w/2,-h/2,w,h,38,()=>{let z=1.44-.2*v-.055*t;g.drawImage(c,-420*z,-300*z,840*z,600*z)});
 for(let i of [-1,1])for(let j of [-1,1])alpha(1-p(1.65,.48),()=>at((w/2+35)*i,(h/2+35)*j,1,0,()=>line([[0,-j*39],[0,0],[-i*39,0]],B,8)))
 })
 }
 if(N===7){
 [a,d,b].forEach((pic,i)=>{let u=pop(.02+.63*i,1.01),split=p(1.95,.97),l=i-1;
 if(u>0)alpha(sat(u*2),()=>paper(pic,540+l*76*split+(1-u)*(i%2?580:-520),495+(1-u)*850+205*l*split,785*(.78+.22*u)-72*split,l*.16*split+(1-u)*.54,1.6))})
 }
 if(N===8)flip8();
}
