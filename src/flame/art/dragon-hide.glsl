// The hide of a dragon in flat ink tones, in any palette, with nothing to see through: rows of lapped scales with a dark seam and a light lip, stained and worn. For the `skin` of a body that is all hide; it wraps both ways.
// wraps: solid
uniform float rows; // = 18
vec4 paint(vec2 uv, vec2 p){
  vec2 g=uv*vec2(rows,rows*1.5); float odd=mod(floor(g.y),2.); g.x+=.5*odd; vec2 id=mod(floor(g),vec2(rows,rows*1.5)), f=fract(g)-.5;
  float leaf=length(vec2(f.x*1.25,max(f.y+.05,0.)*1.15)), seam=smoothstep(.40,.50,leaf), lip=smoothstep(.27,.36,leaf)*(1.-seam);
  float own=hash(id+7.), wave=.5+.5*sin(6.2832*(uv.x*2.+uv.y))*sin(6.2832*uv.y*2.);
  float v=.50+.16*f.y+.16*(own-.5)-.14*wave; v=mix(v,.74,lip*.6*step(.35,own)); return vec4(ramp(mix(v,.16,seam)),1.); }
