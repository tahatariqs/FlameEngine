// The inside of a sky dome: torn clouds of coloured mist low down, stars and darkness above. U goes round, V from the ground (1) to the top (0).
// wraps: solid-u
uniform float cover; // = 0.5
uniform float stars; // = 1.0
uniform float low; // = 0.55
float ink(vec2 uv, vec2 p){
  float h=uv.y; float w=fbm(vec2(uv.x*6.,h*4.),6.,4), w2=fbm(vec2(uv.x*10.+3.,h*7.),10.,4); float n=fbm(vec2(uv.x*8.+w*.9,h*7.+w2*.9),8.,5);
  float m=n*.9+w*.4+(cover-.5)+.30-h/low*.62; float v=.10*cut(m,-.02)+.09*cut(m,.12)+.10*cut(m+.2*w2,.26)+.12*cut(m+.25*w2,.42); v+=.10*smoothstep(-.3,.7,m); v*=(.8+.4*w2)*(1.+1.1*smoothstep(.30,.02,h));
  vec2 g=vec2(uv.x*150.,h*60.); vec2 c=floor(g); c.x=mod(c.x,150.); vec2 o=hash2(c); float s=step(.985,hash(c+9.))*smoothstep(.16,.02,length(fract(g)-.2-.6*o)); return v+s*stars*(.4+.6*hash(c+3.))*(1.-smoothstep(.0,.25,m));
}
