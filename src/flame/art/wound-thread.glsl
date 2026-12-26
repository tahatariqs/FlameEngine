// wraps: u
// Wet threads wound over each other in every direction, layer on layer, with dark gaps: the skin of a cocoon, a bandaged fist, a bound door. Opaque.
uniform float threads; // = 7.0
vec4 paint(vec2 uv, vec2 p){
  float v=.05, deep=0.;
  for(int k=0;k<5;k++){ float f=float(k), n=floor(threads*(.7+.35*hash(f*3.1))), m=(mod(f,2.)<.5?1.:-1.)*floor(1.+3.*hash(f*5.7+2.));
    float c=uv.y*n+uv.x*m+.10*noise(vec2(uv.x*6.,uv.y*5.+f*9.),6.); float id=floor(c), r=fract(c)*2.-1.;
    float h=hash(mod(id,97.)*1.7+f*13.); float w=mix(.45,.95,h); if(h<.22+.05*f) continue;               // some are missing, so that one sees what is under them
    float q=r/w; float in_=1.-abs(q); if(in_<=0.){ v*=mix(1.,.55,smoothstep(-.35,0.,in_)); continue; }       // and every one throws a little shade on the next
    float round_=cos(asin(clamp(q,-1.,1.))); float fib=.5+.5*sin(TAU*(uv.x*floor(26.+20.*h)+q*1.4)+4.*noise(vec2(uv.x*9.,id),9.));
    float lam=.10+.42*round_*(.62+.38*fib)+.14*max(0.,q)*round_; float wet=smoothstep(.20,.05,abs(q-.38))*smoothstep(.0,.4,noise(vec2(uv.x*7.+h*5.,id*1.3),7.)+.25*fib);
    float x=mix(lam*(.62+.09*f),.90,.8*wet*step(1.5,f)); x*=mix(.35,1.,smoothstep(0.,.30,in_)); v=x; deep=f; }
  return vec4(ramp(clamp(v,.03,1.)),1.);
}
