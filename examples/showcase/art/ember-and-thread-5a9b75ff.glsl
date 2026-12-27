// One falling drop: round below, drawn out above, with a wet light on it.
vec4 paint(vec2 uv, vec2 p){
  float w=.42*smoothstep(-1.,.35,-p.y*1.+.1)+.02; float d=length(vec2(p.x,(p.y+.35)*(p.y>-.35?.45:1.)))-.40; float a=smoothstep(.03,-.03,d); float s=smoothstep(.14,.04,length(p-vec2(-.12,-.24)));
  return vec4(ramp(clamp(.42+.25*(-p.y-.2)-.25*smoothstep(-.18,.0,d)+.55*s,0.,1.)),a); }
