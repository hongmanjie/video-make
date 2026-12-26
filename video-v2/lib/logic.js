function orb(x,y,r,col=A){
 halo(x,y,r*2.1,col+'45');ball(x,y,r,rad(x-r*.36,y-r*.43,r*1.42,'#fff9de',col,col===A?'#f06809':'#264edc'),W,1.7);
 ball(x-r*.31,y-r*.42,r*.115,'#ffffffdf')
}
function tip(x,y,a,c,w=11){at(x,y,1,a,()=>line([[-w,-w],[0,0],[-w,w]],c,w*.36))}
function logic(){
 if(N===17){
 let labs=['读文件','找线索','做分析','交报告'];
 seq(4,j=>{let x=83+j*224,w=193,u=out(.04+j*.79,.88),H=(256+158*j)*u,y=939-H,col=['#477ff6','#275bf1','#173fe9','#132ac8'][j];
 if(H<2)return;
 save(()=>{g.shadowColor='#0d2c5e28';g.shadowBlur=25;g.shadowOffsetY=22;box(x,y,w,H,8,col)});
 line([[x+w,y],[x+w+26,y-34],[x+w+26,905],[x+w,939]],'#1c358a',1,true);
 box(x,y,w,H,4,lin(x,y,x,927,col,j===3?'#082281':'#213c9e'));
 line([[x,y],[x+w,y],[x+w+26,y-34],[x+26,y-34]],j===3?'#ffd556':'#98d6ff',1,true);
 line([[x,y],[x+w,y]],'#ffffffb8',3);
 clip(x,y,w,H,4,()=>{label(labs[j],x+96,y+66,44,W);glyph(j,x+96,y+162,44,W);
 seq(j,m=>{line([[x+34,y+249+m*50],[x+w-34,y+249+m*50]],'#ffffff28',3)})})
 });
 let x=190,y=626;
 seq(3,i=>{let a=raw(1.01+.79*i,.71);x+=a*224;y-=158*a+132*4*a*(1-a)});
 alpha(out(.38,.54),()=>{at(x,y+45,1,0,()=>{g.scale(1,.2);halo(0,0,72,'#08224877')});orb(x,y-93*(1-out(.42,.63)),46)});
 let q=raw(3.28,1);alpha(sin(q*PI),()=>seq(12,i=>{let a=i*T/12;star(x+cos(a)*(55+98*q),y+sin(a)*(55+98*q),12,A)}))
 }
 if(N===18){
 let labels=['输入文件','提取信息','生成报告'],sub=['PDF','12 条要点','3 页'],ys=[160,520,880];
 seq(2,i=>{let a=p(.42+i*.95,.76),Y=ys[i]+100;let f=u=>[540,Y+157*u];path(f,a,'#8ca7dc',7);
 if(a>.05){let e=raw(.47+i*.95,.68),[x,y]=f(e);alpha(1-p(.98+i*.95,.3),()=>orb(x,y,20));tip(540,Y+157*a,PI/2,B,16)}});
 seq(3,i=>{let a=pop(.02+i*.96,1),q=p(.42+i*.95,.6),y=ys[i]+70*(1-a);
 alpha(sat(a*2),()=>at(540,y,.86+.14*a,0,()=>{glossy(-391,-99,782,198,43,W,1);app([0,1,2][i],-282,0,126);
 label(labels[i],-184,-3,50,I,700,337,'left');tag(sub[i],231,0,201,'#e8efff',B,32);
 alpha(q,()=>{box(-339,84,665*q,7,4,B)})}))});
 let a=pop(2.85,.84);at(916,807,a,0,()=>{ball(0,0,46,'#09ac8d',W,6);glyph(3,0,0,32,W)})
 }
 if(N===19){
 function tree(x,y,w,s,i,a){
 alpha(a,()=>at(x,y,a,0,()=>{glossy(-w/2,-78,w,156,36,i===-1?B:W,.8);if(i===-1)label(s,0,0,49,W);
 else{glyph(i,0,-27,32,B);label(s,0,36,37,I,700,w-19)}}))}
 let branch=(x,y,r,u)=>{let f=cubic([x,y],[x,y+135],[r,y+76],[r,y+225]);path(f,u,B,6,u<1)};
 seq(2,j=>{let x=306+468*j;branch(540,210,x,p(.39,.73));seq(2,i=>{let m=j*2+i,target=189+m*234;branch(x,580,target,p(1.33+.22*m,.73));
 tree(target,881,204,['整理','查证','归纳','撰写'][m],[0,1,2,4][m],pop(1.88+.22*m,.71))});tree(x,510,304,['搜集资料','输出结论'][j],[7,0][j],pop(.91+.15*j,.73))});
 tree(540,144,442,'研究任务',-1,pop(0,.73));
 }
 if(N===20){
 let x=540,y=528,r=354,a0=-PI/2;
 halo(x,y,515,'#1548ff8c');
 let a=raw(.47,3.5),angle=a*T*2;
 seq(3,i=>{let start=a0+T*i/3;
 arc(x,y,r,start+.29,start+T/3-.29,edge,10);
 let k=raw(.47+i*.58,.58);if(k>0){let end=start+.29+(T/3-.58)*k;
 arc(x,y,r,start+.29,end,C,9);tip(x+r*cos(end),y+r*sin(end),end+PI/2,C,18)}});
 let theta=angle+a0;
 seq(26,i=>{let l=theta-i*.018;alpha((1-i/26)*sin(a*PI),()=>ball(x+r*cos(l),y+r*sin(l),18-i*.55,A))});
 orb(x+r*cos(theta),y+r*sin(theta),19);
 seq(3,i=>{let r0=a0+T*i/3,s=pop(.03+i*.19,.65),k=max(0,cos(theta-r0))**12;
 at(x+r*cos(r0),y+r*sin(r0),s*(1+.09*k),0,()=>{glossy(-108,-95,216,190,46,W,.6);glyph([4,1,3][i],0,-27,41,B);label(['编写','测试','修正'][i],0,49,36,I)})});
 let k=1+min(2,floor(a*2+.01));label('版本',x,y-70,37,dim);num('V'+k,x,y+41,146,W)
 }
}
