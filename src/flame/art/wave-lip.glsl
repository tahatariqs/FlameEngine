// The breaking edge of a great wave: claws of white foam that reach out, split into smaller claws and let go of drops. v = 0 where it grows out of the wave, 1 past its tips.
// wraps: u
uniform float claws; // = 14.0
uniform float turned; // = 0.0
vec4 paint(vec2 uv, vec2 p){
  if(turned>.5) uv=uv.yx; float u=uv.x, h=uv.y; float body=.16+.10*noise(vec2(u*6.,1.),6.)+.05*noise(vec2(u*19.,4.),19.), foam=0., tipness=0.;
  for(int j=0;j<3;j++){ float f=float(j), N=floor(claws*(1.+.9*f)); float x=u*N+.37*f+.30*noise(vec2(u*5.,f*3.+1.),5.)-(1.5-.3*f)*h*h*(1.+.4*f); float id=mod(floor(x),N), q=fract(x), s=hash(id*5.1+f*11.); float side=1.-abs(q-.5)*2.;
    float top=.12+(.80-.20*f)*(.25+.75*s)*pow(side,.55+.9*s); body=max(body,top*step(.12,s)); tipness=max(tipness,step(h,top)*smoothstep(.25,.8,h));
    for(int m=0;m<4;m++){ float g=float(m); vec2 c=vec2((q-.5-.16*(hash(id+g*3.)-.5))/N*7.,h-(.12+(.80-.20*f)*(.25+.75*s))-.03-.055*g*(.5+s)); foam=max(foam,step(length(c),(.030-.005*g)*(.5+s))); } }
  float rim=body-h, a=noise(vec2(u*22.,h*3.),22.), b=noise(vec2(u*47.,h*5.+2.),47.);
  float in_=smoothstep(-.012,.012,rim); float x=.80+.22*a+.12*b; x=mix(x,.52,smoothstep(.12,.26,a*.7+b*.6)*(1.-tipness)*smoothstep(.55,.0,h)); x=mix(x,.34,smoothstep(.20,.32,-a+.5*b)*smoothstep(.40,.0,h)); x=mix(x,1.,smoothstep(.06,.02,rim)); x=max(x,foam);
  return vec4(ramp(clamp(x,0.,1.)),max(in_,foam)); }
