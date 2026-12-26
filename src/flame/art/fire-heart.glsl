// wraps: u
// The white middle of a stream of fire: threads of light that run together and apart. For an additive layer over fire-river.
uniform float threads; // = 4.0
float ink(vec2 uv, vec2 p){
  float u=uv.x, y=uv.y*2.-1.; float v=0.; for(int i=0;i<int(threads);i++){ float f=float(i); float c=.34*sin(u*TAU*(1.+mod(f,3.))+f*2.1)*(.4+.6*hash(f*3.7))+.10*noise(vec2(u*7.,f*5.),7.); float w=.05+.09*(.5+.5*noise(vec2(u*5.,f*9.),5.)); v+=line(y-c,w)*.55+line(y-c,w*.35)*.6; }
  v+=.35*pow(max(0.,1.-abs(y)*1.25),2.); return v*smoothstep(1.,.75,abs(y))*(.75+.5*noise(vec2(u*9.,y*3.),9.)); }
