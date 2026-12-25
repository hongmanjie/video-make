// Time-independent helpers. All scene lengths use one consistent world scale.
const {sin,cos,PI,hypot,max,min,sqrt,floor}=Math
function ease(a,b,t){
  const u=min(1,max(0,(t-a)/(b-a)))
  return u*u*u*(10+u*(6*u-15))
}
function pulse(t,start,peak,end){
  return t<peak?ease(start,peak,t):1-ease(peak,end,t)
}
// Project unreachable targets onto the reachable annulus, retaining limb lengths.
function reach([x,y],[X,Y],a,b,bend=1){
  if(!(a>0&&b>0))throw Error('Lengths must be positive')
  const dx=X-x,dy=Y-y,d=hypot(dx,dy),ux=d?dx/d:1,uy=d?dy/d:0
  const s=min(a+b,max(Math.abs(a-b),d))
  const u=s?(s*s+a*a-b*b)/(2*s):0
  const h=sqrt(max(0,a*a-u*u))*(bend>=0?1:-1)
  return {joint:[x+ux*u-uy*h,y+uy*u+ux*h],end:[x+ux*s,y+uy*s],error:Math.abs(s-d)}
}
// Phase follows distance, so planted feet stay put through acceleration and pauses.
// The track can include any number of unequal strides, measured on the ground.
function step(distance,landings,{stance=.38,lift=90,back=.2}={}){
  if(!(stance>0&&stance<1))throw Error('Invalid stance')
  const i=landings.findIndex(v=>v>distance)-1
  if(i<0)throw Error('Provide previous and next footfalls')
  const x=landings[i],len=landings[i+1]-x,phase=(distance-x)/len
  const u=max(0,(phase-stance)/(1-stance))
  const bend=sin(PI*u)**2
  const ground=x+len*(ease(0,1,u)-back*sin(2*PI*u)*bend)
  return {x:ground-distance,y:-lift*bend*(1+.35*sin(2*PI*u)),phase,planted:u===0,
          pitch:bend*(.91-.42*sin(2*PI*u))}
}
module.exports={ease,pulse,reach,step}
