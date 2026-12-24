// A banded fin in any palette: each band has a torn, painted border, bright at the leading edge and dark behind. U runs root to tip, V from the leading edge (0) to the trailing edge (1). For a creature's finSkin.
// wraps: solid
uniform float bands; // = 6
float ink(vec2 uv, vec2 p){
  float x=uv.y*bands*.93+.35*fbm(vec2(uv.x*9.,uv.y*3.))+.10*fbm(vec2(uv.x*30.,uv.y*6.))-.35*uv.x; float i=clamp(floor(x),0.,bands-1.), f=x-i;
  float q=(i+.40*smoothstep(.55,.62,f))/(bands-1.); float v=mix(.92,.22,clamp(q,0.,1.)); v*=.88+.16*smoothstep(-.1,.1,fbm(vec2(uv.x*4.,uv.y*46.)));
  v=mix(v,1.,.55*smoothstep(.10,.02,abs(f-.06))*step(.5,x)); v*=.45+.55*smoothstep(0.,.18,uv.x); float line=max(smoothstep(.035,.018,uv.y),smoothstep(.965,.985,uv.y)); return v*(1.-.9*line); }
