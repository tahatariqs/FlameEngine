// Thin broken rings on a water surface, bright on one side: lay it flat and let it grow.
uniform float rings; // = 5.0
uniform float broken; // = 0.5
float ink(vec2 uv, vec2 p){ vec2 q=polar(p); float r=q.x, v=0.; float w=fbm(vec2(q.y*8.,r*3.),8.,4);
  for(int i=0;i<int(rings);i++){ float f=float(i)/rings; float R=.93-.80*pow(f,.8); float wob=.018*noise(vec2(q.y*7.,f*9.),7.); float t=(.006+.012*(1.-f))*(1.+.8*w); float gap=smoothstep(-.35,.25,noise(vec2(q.y*9.,f*17.+2.),9.)+.75-broken); v+=(line(r-R-wob,t)*1.0+.35*band(r,R+wob-.02,.022)*(.5+.5*w))*gap*mix(1.,.45,f); }
  return v*disc(p); }
