// A sword cut made of something that burns, sprays or blows, for a flipbook: a thin white-hot edge races along the arc and tears tongues out behind it, longer the further back, with ink in their gaps. Eaten away from the tail. Lay it on with alpha.
uniform float thick; // = 0.24
uniform float bend; // = 0.62
uniform float tongues; // = 9.0
uniform float sharp; // = 1.0
uniform float black; // = 1.0
uniform float flip; // = 0.0
vec4 paint(vec2 uv, vec2 p){ if(flip>.5) p.x=-p.x;
  float R=mix(2.6,.80,bend), top=.26; vec2 c=vec2(0.,top-R); vec2 q=p-c; float r=length(q), a=atan(q.x,q.y);
  float half_=asin(min(.97,.90/R)); float u=a/half_*.5+.5; // 0 tail, 1 head
  float run=T<.0001?1.:1.-pow(1.-clamp(T/.24,0.,1.),3.), gone=pow(clamp((T-.26)/.74,0.,1.),1.35);
  float len=R*half_*2., far=u*len, back=clamp(run-u,0.,1.); // how long ago the blade was here
  float env=pow(max(0.,sin(PI*clamp(pow(clamp(u,0.,1.),.72),0.,1.))),.85)*step(0.,u)*step(u,1.);
  float w=thick*env*(.55+.45*smoothstep(.15,.8,u)); float v=(r-R)/max(w,1e-3); // 0 on the edge of the blade, + outside
  float drift=.55*T; float n=fbm(vec2(far*3.-drift*2.,v*.9+3.),0.,4), s=fbm(vec2(far*1.7-drift,v*3.4+n*1.6),0.,4), g=ridged(vec2(far*2.6-drift*1.5+n*.6,v*1.4),0.,4);
  // tongues: two rows outside, one inside, all leaning back
  float o=0., in_=0.;
  for(int j=0;j<3;j++){ float f=float(j); float lean=u+(j<2?.055:.05)*pow(abs(v),1.35)*(1.+.7*n)/max(.5,len*.6); float x=lean*tongues*(1.+.63*f)+f*.41+.42*n; float id=floor(x), z=fract(x); float h=hash(id*3.1+f*11.+SEED), tip=mix(.5,.80-.35*hash(id*7.7+f),sharp);
    float k=1.-abs(z-tip)/(z<tip?tip:1.-tip); k=mix(sqrt(max(0.,k)),pow(max(0.,k),1.55),sharp); float tall=(.30+.90*h)*(.45+1.5*smoothstep(0.,.55,back)+.5*T);
    if(j<2) o=max(o,.42-.06*f+k*tall*(1.-.30*f)); else in_=max(in_,.26+k*tall*.55); }
  float d=v>0.?o-v:in_+v*1.0; d-=(.30*g+.22*(s-.3))*(.35+1.2*smoothstep(0.,.7,back)); // how deep inside the shape
  float eat=gone*1.55-(u*.58+.30+.55*n+.35*s)+.25*gone*abs(v); d-=max(0.,eat)*3.2;
  float shape=cut(d,.0)*cut(env,.05);
  float heat=d*.62+.80*exp(-v*v*9.)*(1.-.50*smoothstep(.0,.9,back))+.30*s-.35*gone-.12*back; 
  vec3 C=ramp(.10); C=mix(C,ramp(.34),cut(heat,.30)); C=mix(C,ramp(.55),cut(heat+.18*g,.52)); C=mix(C,ramp(.78),cut(heat+.12*s,.78)); C=mix(C,ramp(1.),cut(heat,1.02-.06*sharp));
  // ink: an uneven line round every tongue and dry strokes on the inside of the arc
  float line_=cut(d+.10+.16*n,.0); float dry=cut(.80+v/(2.0+1.6*n)-.9*(1.-ridged(vec2(far*1.1,r*30.),0.,4)),.0)*step(v,-.15)*step(-2.9,v)*cut(env,.16)*(1.-smoothstep(.0,.5,gone*1.6-u*.6));
  float ink_=max(line_*cut(env,.05),dry)*black;
  float on=max(shape,ink_); C=mix(ramp(0.),C,shape);
  // bits torn off the tips
  for(int i=0;i<18;i++){ float f=float(i); float at=hash(f*1.7+11.+SEED), an=(at*2.-1.)*half_, out_=thick*(1.0+1.7*hash(f*2.9+4.))*(.5+.9*smoothstep(0.,.7,T)); vec2 b=c+vec2(sin(an),cos(an))*(R+out_); vec2 z=p-b, t=vec2(cos(an),-sin(an)); float e=length(vec2(dot(z,t)*.38,dot(z,vec2(t.y,-t.x)))), sz=mix(.004,.015,pow(hash(f*4.3),2.))*(1.-.7*T); float dot_=cut(sz-e,.0)*step(at,run); on=max(on,dot_); C=mix(C,ramp(.66),dot_); }
  float head=smoothstep(run+.012,run-.012,u+.05*n+.03*min(v*v,6.)*(1.-run));
  return vec4(C,on*head*edge(p));
}
