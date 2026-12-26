// The streak behind a fast blade or fist, made for a trail: u runs from the newest end back, v from the inside of the arc to its outer edge. Clean and thin, not fire.
uniform float torn; // = 0.5
float ink(vec2 uv, vec2 p){
  float u=uv.x, v=1.-uv.y; // u: 0 new .. 1 old
  float n=fbm(vec2(u*2.2,v*9.),0.,4), lines=.5+.5*noise(vec2(u*.9+3.,v*26.)); float inner=mix(.10,.72,pow(u,.7))+torn*.16*n; // the inside gives way first, the edge stays
  float body=smoothstep(inner-.04,inner+.10,v)*smoothstep(1.,.985,v); float hot=smoothstep(.80,.93,v)*smoothstep(1.,.975,v);
  float a=body*(.30+.34*lines*lines)+hot*.62; a*=smoothstep(1.,.45,u+.18*n*torn); return a*smoothstep(0.,.03,u+.02);
}
