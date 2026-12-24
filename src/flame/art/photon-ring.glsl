// A thin white-hot ring with loose filaments round it: the lit edge of a hole, a charge ring, a halo.
uniform float radius; // = 0.66
uniform float width; // = 0.016
uniform float wisps; // = 1.0
float ink(vec2 uv, vec2 p){
  vec2 q=polar(p); float w=fbm(vec2(q.y*6.,2.),6.,4), w2=fbm(vec2(q.y*14.,7.),14.,3); float d=q.x-radius-.004*w;
  float v=1.25*line(d,width*1.25)+.55*exp(-abs(d)/(width*2.2))+.20*exp(-max(d,0.)/.09)*step(0.,d)+.10*exp(-max(-d,0.)/.03)*step(d,0.);
  for(int i=0;i<4;i++){ float f=float(i); float e=radius+.045+.050*f+.030*fbm(vec2(q.y*(5.+f*3.),f*9.),5.+f*3.,4); v+=wisps*.42*line(q.x-e,.0045+.003*hash(f))*smoothstep(-.35,.45,noise(vec2(q.y*7.,f*5.),7.)); }
  float torn=fbm(vec2(q.y*18.,q.x*34.),18.,4); v+=wisps*.30*cut(torn,.10)*smoothstep(0.,.02,d)*smoothstep(.20,.02,d);
  return v*disc(p);
}
