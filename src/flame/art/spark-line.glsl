// A flying spark as a lens sees it: a hair of light as long as it flew while the picture was taken, hottest at its head, with a faint glow round it.
vec4 paint(vec2 uv, vec2 p){
  float y=uv.y, along=smoothstep(.02,.80,y)*smoothstep(.99,.90,y), w=mix(.010,.040,smoothstep(0.,.9,y));
  float line=exp(-pow(p.x/w,2.)), halo=exp(-abs(p.x)/.11)*.16; float a=(line+halo)*along*disc(p*vec2(1.,.98));
  return vec4(ramp(clamp(line*along*1.1,0.,1.)),clamp(a,0.,1.)); }
