// One armour leaf of a dragon in flat ink tones, in any palette: dark shaded half, lit half with a bright worn edge, black outline. U runs base to tip, V from the shaded edge (0) to the edge that faces up (1). For a creature's skin.
// wraps: solid
uniform float worn; // = 0.75
float ink(vec2 uv, vec2 p){
  float f=fbm(vec2(uv.x*5.,uv.y*34.)), w=uv.y+.030*fbm(vec2(uv.x*6.,uv.y*3.)); float up=smoothstep(.497,.503,w);
  float lit=clamp(.30+.9*(w-.5)+.30*f+.25*uv.x,0.,1.); float s=cut(lit,.395)*.5+cut(lit,.635)*.5; float low=cut(.24-w+.20*f,.12);
  float v=mix(.15+.09*low,.34+.20*s,up); float edge=smoothstep(.86,.885,w)*smoothstep(.975,.955,uv.y)*smoothstep(-.25,.15,f+.3*uv.x); v=mix(v,.98,worn*edge);
  v*=.42+.58*smoothstep(.02,.24,uv.x+.05*f); float line=max(smoothstep(.050,.030,min(uv.y,1.-uv.y)),.8*smoothstep(.012,.004,abs(w-.5))); return v*(1.-.90*line); }
