// A long ribbon of light for a strand or a river: a few silk-fine threads that cross each other, glow between them, beads of light that race along.
// wraps: u
uniform float threads; // = 6.0
uniform float haze; // = 0.35
float ink(vec2 uv, vec2 p){
  float v=0.,y=p.y; for(int i=0;i<int(threads);i++){ float f=float(i); float c=.62*(hash(f*3.+1.)*2.-1.)*.6*sin(TAU*(uv.x*floor(1.+hash(f*5.)*2.)+hash(f*7.)))+.30*(hash(f*11.)*2.-1.); float wd=mix(.018,.06,pow(hash(f*13.),2.)); float b=.45+.55*pow(.5+.5*sin(TAU*(uv.x*floor(2.+3.*hash(f*17.))+hash(f*19.))),3.); v+=b*(line(y-c,wd)*.62+.30*light(abs(y-c),wd*1.6)); }
  v+=haze*pow(max(0.,1.-y*y),2.)*(.25+.5*(.5+.5*noise(vec2(uv.x*8.,y*3.),8.))); return v*smoothstep(1.,.80,abs(y));
}
