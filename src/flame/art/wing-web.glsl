// The skin of a dragon's wing between two finger bones: deep shadow by the bones, light coming through in painted steps toward the edge, fine veins. U runs from the wrist to the trailing edge, V from bone to bone. For a creature's finSkin.
// wraps: solid
uniform float veins; // = 0.8
float ink(vec2 uv, vec2 p){
  float m=1.-pow(abs(uv.y-.5)*2.,2.2); float x=uv.x*.92+.16*m*uv.x+.13*fbm(vec2(uv.x*5.,uv.y*4.)+3.)+.05*fbm(vec2(uv.x*16.,uv.y*9.));
  float v=.12+.13*cut(x-.22,.05)+.14*cut(x-.48,.05)+.14*cut(x-.72,.05)+.13*cut(x-.92,.04); v*=.62+.38*smoothstep(0.,.35,m);
  vec2 q=vec2(uv.x*3.2,uv.y*4.6+uv.x*1.1); q+=.55*vec2(fbm(q*1.3),fbm(q*1.3+7.)); float n=1.-abs(noise(q*1.25)); float w=1.-abs(noise(q*2.9+11.));
  v+=veins*(.22*pow(n,16.)+.10*pow(w,18.))*smoothstep(.06,.4,uv.x)*(.35+.65*m); v+=.05*fbm(vec2(uv.x*7.,uv.y*60.));
  float e=1.-uv.x; v=mix(v,1.,.8*smoothstep(.055,.035,e)*smoothstep(.0,.012,e)); return clamp(v,0.,1.); }
