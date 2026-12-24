// A bank of painted mist with torn edges and flat tones: backdrops, dust, magic smoke. Colour it dark at one end.
uniform float cover; // = 0.5
uniform float flat_; // = 0.6
float ink(vec2 uv, vec2 p){
  vec2 q=p*1.5; vec2 w=vec2(fbm(q+3.1),fbm(q*1.1+8.4)); float n=fbm(q+w*1.1), n2=fbm(q*2.3-w*.8+5.); float r=length(p*vec2(1.,1.08));
  float m=n*.9+n2*.35+(cover-.5)+.62-r*1.05; float soft=smoothstep(-.05,.75,m); float hard=.34*cut(m,.10)+.22*cut(m,.28)+.22*cut(m+.3*n2,.44)+.16*cut(m+.4*n2,.62);
  return mix(soft,hard*(.85+.4*n2),flat_)*smoothstep(1.,.72,r);
}
