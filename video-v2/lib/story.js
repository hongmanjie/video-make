function evidence(){
 const a=sourceCard(),b=sourceCard(1);
 let u=N===9?pop(.18,1.68):1,arr=N<10?0:N===10?p(.14,.95):1,zoom=N<10?0:N===10?p(1.91,1.07):N===11?1-p(.18,.98):p(.13,.91);
 let thread=N===11?p(.95,.85)*(1-p(2.56,.94)):0;
 let w=920-311*zoom-89*thread,y=515-190*arr-100*zoom-34*thread,x=540+38*thread;
 if(N===9){
 let fold=p(.16,1.38),h=195+453*fold,Wd=406+514*u;
 alpha(out(0,.38),()=>at(540,527-12*fold,1,-.092*(1-fold),()=>{
 glossy(-Wd/2,-h/2,Wd,h,36,W,1.5);
 clip(-Wd/2+4,-h/2+3,Wd-8,h-6,32,()=>{g.drawImage(a,-Wd/2,-h/2-149*(1-fold),Wd,Wd*436/620)});
 lightSweep(-Wd/2,-h/2,Wd,h,raw(1.49,1.03));
 alpha(p(1.66,.57),()=>{box(-314,144,382*p(1.68,.56),6,3,A)})}));
 return
 }
 let ry=854-88*zoom+12*thread;
 if(thread>0){
 let to=858*thread+153*(1-thread);path(cubic([109,142],[109,390],[109,500],[109,880]),thread,B,6);
 ball(109,142,17,B,W,6);ball(109,to,17,B,W,6);
 alpha(thread,()=>{tag(P[11].items[0],264,624,145,B,W);tag(P[11].items[1],448,624,145,I,W);line([[345,624],[365,624]],B,4)})
 }
 paper(a,x,y,w,-.008*arr-.009*thread,1);
 if(N===10)alpha(1-p(.16,.53),()=>box(226,y+144,382,6,3,A));
 let jump=N===10?pop(.45,1.23):1;
 let width=912-77*thread,h=width*258/644+170*zoom;
 alpha(sat(jump*1.4),()=>at(x,ry+123*(1-jump),.72+.28*jump,.009*(1-zoom)+.047*(1-jump),()=>{
 glossy(-width/2,-h/2,width,h,39,W,1.43);
 let k=(width-48)/(610-225*zoom);
 clip(-width/2+21,-h/2+13,width-42,h-26,21,()=>{
 g.translate(-width/2+24,-112*k);g.scale(k,k);g.drawImage(reply,0,0);
 if(N===12){let m=p(1.11,.9);if(m){g.globalCompositeOperation='multiply';box(17,169,302*m,39,5,'#ffdc57');g.globalCompositeOperation='source-over';alpha(1-p(1.87,.36),()=>box(16+302*m,166,2,46,1,'#ee9600'))}}
 })
 }))
}
function human(x,y,w,col){at(x,y,w/40,0,()=>{ball(0,-12,8,col);box(-14,-1,28,19,8,col);box(-14,9,28,11,4,col)})}
function charts(){
 if(N===13){
 let u=p(.98,1.25),f=p(2.36,.98),lead=pop(1.41,.97);
 seq(100,i=>{let row=floor(i/10),j=i%10;if(i===9)return;
 let v=pop(-.07+(row+j)*.046,.58);
 human(157+j*(84-33*u)-38*u,134+row*(81-20*u)+134*u+70*(1-v),55*v-15*u*v,'#7892bb')});
 let x=913-u*90,y=134+u*173-113*sin(u*PI);
 alpha(u,()=>{let x0=913-335*u;save(()=>{g.setLineDash([6,14]);line([[x0,249],[x0,131],[x,131],[x,y]],B,4)})});
 if(u>0)at(x,y,lead,0,()=>{glossy(-79,-79,158,158,44,lin(0,-80,0,90,'#3c93ff','#1231c9'));});
 human(x,y,55+59*lead,u>.48?W:B);
 alpha(p(1.85,.53),()=>{num('1%',823,488,116,B);label(P[13].items[0],823,583,39,I)});
 alpha(f,()=>{num('99%',823,779+53*(1-f),104,I);label(P[13].items[1],823,864+53*(1-f),39,dim)})
 }
 if(N===14){
 let names=P[14].items.slice(1),vals=P[14].values;
 label(P[14].items[0],100,111,53,fg,700,500,'left');
 for(let i=0;i<5;i++){let y=850-i*152;line([[112,y],[984,y]],edge,2)}
 vals.forEach((v,i)=>{let k=p(.19+i*.41,1.38),h=v*6.88*k,x=255+i*286,y=850-h;
 alpha(out(.12+i*.41,.22),()=>{if(h>1){let c=['#afd2ff','#5989f6',B][i];
 box(x-97,y,194,h,[22,22,1,1],lin(x-97,y,x+97,y,c,c,'#204ebc'));
 box(x-97,y,194,min(23,h),14,['#deebff','#a7d4ff','#699bff'][i]);lightSweep(x-97,y,194,h,raw(1.65+i*.4,.77))}num(round(v*k)+'%',x,y-64,68,i===2?B:I)});label(names[i],x,920,42,I,700,245)})
 }
 if(N===15){
 let l=out(.16,3.22),a=p(.11,2.77),b=p(.65,2.19);
 for(let i=0;i<6;i++)line([[100,877-i*138],[986,877-i*138]],edge,1.6);
 const fn=(q,i)=>[118+818*q,869-(i?287*q:674*(exp(3.92*q)-1)/49.4)];
 let v=[[118,877]];seq(83,j=>v.push(fn(j*a/82,0)));v.push([118+818*a,877]);line(v,lin(0,175,0,898,'#1b82f4ad','#0054e509'),1,true);
 [b,a].forEach((k,j)=>{let c=j?C:'#ffbc49',f=x=>fn(x,1-j);path(f,k,c,10,true);
 let [x,y]=f(k);
 alpha(p(j?1.87:1.77,.5),()=>{let Y=j?y-51:y+117;
 label(P[15].items[j],x-8,Y,47,c,700,230,'right')})});
 alpha(p(2.8,.65),()=>{save(()=>{g.setLineDash([4,11]);line([[938,235],[938,546]],W,3)})})
 }
 if(N===16){
 let [before,after]=P[16].seconds,gain=1-after/before,q=p(.17,1.19),b=p(1.1,1.18),s=pop(2.09,.85);
 for(let i of [0,1]){let y=255+327*i,u=i?b:q;
 label(P[16].items[i],95,y-56,47,fg,700,320,'left');
 num((i?lerp(before,after,u):before).toFixed(1)+' s',975,y-63,78,i?B:I,390,'right');
 box(97,y+19,886,103,32,'#c7d9f2');let w=886*(i?q*(1-gain*b):q);
 if(w>0)box(97,y+19,w,103,32,i?lin(90,0,320,0,'#609dff',B):'#657fac');
 if(i===1)alpha(b,()=>{seq(16,j=>{let X=349+39*j;if(X>w+117)line([[X,y+95],[X+24,y+46]],'#96afd8',9)})})}
 at(544,880,s,0,()=>{box(-242,-75,484,150,75,A);label('节省 '+round(gain*100)+'% 用时',0,-4,55,I)})
 }
}
