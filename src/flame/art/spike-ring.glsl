// A blast ring with a ragged outer edge and needles of light pointing inward: detonations, arrivals, shield breaks.
uniform float radius; // = 0.80
uniform float needles; // = 1.0
uniform float ragged; // = 1.0
float ink(vec2 uv, vec2 p){
  vec2 q=polar(p); float r=q.x; float w=fbm(vec2(q.y*22.,3.),22.,5), w2=fbm(vec2(q.y*60.,9.),60.,3); float rim=radius+ragged*.020*w;
  float d=r-rim; float v=1.3*line(d,.022)+.8*exp(-abs(d)/.022)+.28*exp(-max(d,0.)/.05)*step(0.,d);
  float torn=fbm(vec2(q.y*40.,r*16.),40.,4); v+=ragged*.5*cut(torn+.2*w,.06)*smoothstep(-.005,.01,d)*smoothstep(.12+.06*w,.01,d);
  float n=pow(max(0.,1.-abs(noise(vec2(q.y*150.,1.),150.))),6.), n2=pow(max(0.,1.-abs(noise(vec2(q.y*67.,5.),67.))),9.); float len=.10+.30*abs(noise(vec2(q.y*90.,8.),90.))+.12*n2; float x=max(-d,0.);
  v+=needles*(n*.75+n2*.6)*exp(-x/len*2.4)*step(d,0.); v+=.16*exp(-x/.12)*step(d,0.);
  v+=.30*line(r-radius*1.075-.006*w2,.004)+.18*line(r-radius*.86-.02*w,.003);
  return v*disc(p);
}
