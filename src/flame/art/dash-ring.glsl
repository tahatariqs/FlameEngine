// A thin ring broken into painted dashes and arcs, for the floor of a hard hit: it slides outward while the hit burns.
uniform float radius; // = 0.84
uniform float dashes; // = 26.0
uniform float lanes; // = 3.0
float ink(vec2 uv, vec2 p){ vec2 q=polar(p); float v=0.; for(int i=0;i<int(lanes);i++){ float f=float(i); float R=radius-.085*f; float n=floor(dashes*(1.-.22*f)); float a=q.y*n+hash(f*3.)*9.; float id=mod(floor(a),n); float fr=fract(a); float len=.35+.6*hash(id*1.7+f*31.); float on=smoothstep(0.,.05,fr)*smoothstep(len,len-.05,fr)*step(.22+.12*f,hash(id*3.3+f*7.)); float t=(.010+.022*hash(id*5.+f))*(1.-.2*f); v+=on*(cut(t-abs(q.x-R-.02*(hash(id+f)-.5)),.0)*(.65+.5*hash(id*9.))+.18*band(q.x,R,.035)); }
  return v*disc(p); }
