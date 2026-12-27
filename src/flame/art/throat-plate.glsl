// One broad plate of a creature's throat, belly or jaw in flat ink tones, in any palette: small lapped scales that follow the body, dark sides, a worn lip where it laps over the next plate, a torn black seam and a few cracks with light in them. U runs from the front of a plate to its lapping edge, V goes round the body. For a bellySkin.
// wraps: solid
uniform float ember; // = 0.6
uniform float rows; // = 5
float ink(vec2 uv, vec2 p){
  float side=abs(p.y), w=fbm(vec2(uv.x*3.,uv.y*6.)), fine=fbm(vec2(uv.x*9.,uv.y*30.)); float bend=.10*(1.-side*side)+.05*w; float u=uv.x+bend-.08;
  vec2 g=vec2(u*3.,uv.y*rows*3.); float odd=mod(floor(g.x),2.); g.y+=.5*odd; vec2 f=fract(g)-vec2(0.,.5); float leaf=length(vec2(max(f.x-.25,0.)*1.30,f.y*1.15)); float rim=smoothstep(.44,.52,leaf);
  float v=.30+.34*smoothstep(.0,.8,u)+.14*w+.16*(f.x-.5)-.62*smoothstep(.42,1.,side+.08*w); v=mix(.12+.10*cut(v,.12),.30+.16*cut(v,.40),cut(v,.24)); v=mix(v,v*.35,rim*.85);
  float lip=smoothstep(.80,.84,u+.05*fine)*smoothstep(.95,.92,u)*(1.-smoothstep(.55,.9,side)); v=mix(v,.72,lip*step(-.12,fine)); vec2 id; float e=cells(vec2(uv.x*1.7+.5*w,uv.y*3.4+.5*fine),id); float cr=(1.-smoothstep(.0,.05,e))*step(.62,hash(id+4.))*(1.-smoothstep(.5,.85,side));
  v=mix(v,.96,cr*ember); float seam=max(cut(u,.955+.03*fine),1.-cut(uv.x,.02)); return v*(1.-.95*clamp(seam,0.,1.)); }
