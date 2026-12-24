// Torn strokes that stream along U and wrap without a seam: disk ribbons, slashes, energy bands, comet tails. V runs across the band.
// wraps: u
uniform float cover; // = 0.55
uniform float strands; // = 9.0
uniform float hot; // = 0.6
float ink(vec2 uv, vec2 p){
  float u=uv.x, y=uv.y; float w=fbm(vec2(u*3.,y*2.),3.,4), w2=fbm(vec2(u*6.,y*5.+4.),6.,3); y+=w*.05; u+=w2*.02;
  float body=smoothstep(0.,.14,y+.05*w2)*smoothstep(1.,.80,y+.05*w);
  float s1=fbm(vec2(u*4.,y*7.),4.,5), s2=fbm(vec2(u*7.,y*24.+s1),7.,5), s3=ridged(vec2(u*4.,y*17.+w*2.),4.,4);
  float core=band(y,.52+.06*w,.17); float m=s1*.55+s2*.60+(cover-.5)*.9+core*.34-.16;
  float v=.26*cut(m,-.02)+.16*cut(m,.13)+.22*cut(m,.27)+.26*cut(m+.3*(s3-.5),.40); v*=.70+.5*s3; v+=hot*core*(.30+.55*cut(s2+s1*.5,.02))*smoothstep(-.4,.4,s1+.2);
  for(int i=0;i<int(strands);i++){ float f=float(i); float yy=mix(.07,.93,hash(f*7.+1.))+.035*sin(TAU*(uv.x*(1.+floor(hash(f*3.)*2.))+hash(f)))+.02*w; float k=smoothstep(-.35,.5,noise(vec2(uv.x*3.,f*3.7),3.)); v+=line(uv.y-yy,.0035+.007*hash(f*5.))*k*.75; }
  return v*body;
}
