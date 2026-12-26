// Both textures are attached to the same card. The back has its own horizontal basis.
function flip8(){
 const front=imageCard(0),back=imageCard(1),u=raw(.29,2.15);
 const theta=PI*(u-sin(T*u)*.55/T - sin(T*2*u)*.45/(T*2));
 const a=theta<PI/2?theta:theta-PI,side=theta>=PI/2,fl=sin(theta),texture=side?back:front;
 let k=1-.077*fl,w=420,h=300,dist=1740;
 const project=(x,z)=>{let depth=x*sin(a)+z*cos(a),s=dist/(dist-depth);return [(x*cos(a)-z*sin(a))*s,h*s]};
 const light=p(.23,.54,theta/PI);
 halo(540,513,560,'#164fea8a');alpha(light,()=>halo(540,513,560,'#ff82256e'));
 at(540,917,1,0,()=>{g.scale(.48+.52*abs(cos(a)),.106);halo(0,0,474,'#010524ca')});
 at(540,511,k,0,()=>{
 let left=project(-w,0),right=project(w,0);
 let near=a>=0?right:left;
 const dx=(side?-1:1)*fl*22;
 for(let i=16;i>=1;i--)at(dx*i/16,0,1,0,()=>{let poly=[[left[0],-left[1]+27],[right[0],-right[1]+27],[right[0],right[1]-27],[left[0],left[1]-27]];
 line(poly,['#7f95ad','#e3ebf9','#93a5bf','#425c7f'][floor((i-1)/4)],2,true)});
 if(abs(cos(a))<.027)box(near[0]-11,-near[1]+28,22,near[1]*2-56,10,lin(-11,0,11,0,'#42516b',W,'#8296a4'));
 plane(texture,0,a,0,1,dist);
 save(()=>{g.beginPath();g.moveTo(left[0]+14,-left[1]+14);g.lineTo(right[0]-14,-right[1]+14);g.lineTo(right[0]-14,right[1]-14);g.lineTo(left[0]+14,left[1]-14);g.closePath();g.clip();
 if(right[0]-left[0]>40)alpha(.33*fl,()=>box(-550,-455,1100,910,0,lin(-420,0,420,0,side?'#001127':'#ffffff',side?'#ffffff':'#001127')));
 });
 })
}
