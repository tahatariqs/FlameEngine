// A root or tendril that burns from inside, for a strand: white-hot veins under a dark split bark, knots, small side shoots.
// wraps: u
uniform float bark; // = 0.6
vec4 paint(vec2 uv, vec2 p){
  float y=p.y; float wob=.12*sin(TAU*uv.x)+.07*sin(TAU*(3.*uv.x+.3)); float knot=.10*pow(.5+.5*sin(TAU*(2.*uv.x+.2)),4.); float w=.50+knot+.10*noise(vec2(uv.x*10.,2.),10.); float d=abs(y-wob); float in_=cut(w-d,0.);
  float v1=ridged(vec2(uv.x*8.,y*3.4+wob*4.),8.,4), v2=ridged(vec2(uv.x*22.,y*8.),22.,3); float crack=cut(v1+.25*v2-.10*bark,.74)+.0; float glow=pow(max(0.,1.-d/w),1.2);
  float v=.16+.20*v2*(1.-d/w)+.34*glow*(1.-bark*.5)+.62*crack*(.5+glow)+.35*band(d/w,.0,.20); vec3 C=ramp(clamp(v,0.,1.)); C=mix(C,ramp(.06),band(d/w,.93,.08)*.8);
  float sh=0.; for(int i=0;i<7;i++){ float f=float(i); float at=hash(f*3.7); float s=hash(f*5.)>.5?1.:-1.; float x=fract(uv.x-at+.5)-.5; float yy=(y-wob)*s-w*.9; float c=x-.05*yy*yy*3.; sh=max(sh,line(c-.10*max(yy,0.)*(hash(f)-.3),.010*(1.-yy*2.2))*step(0.,yy)*step(yy,.42*hash(f*9.)+.08)); }
  return vec4(mix(C,ramp(.80),sh*(1.-in_)),max(in_,sh)*smoothstep(1.,.96,abs(y)));
}
