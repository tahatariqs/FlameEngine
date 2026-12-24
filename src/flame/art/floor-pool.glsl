// A pool of light on the ground with a hot middle and a ragged rim. Lay it flat under a caster, an impact or a landing.
uniform float ragged; // = 0.6
float ink(vec2 uv, vec2 p){ vec2 q=polar(p); float w=fbm(vec2(q.y*9.,2.),9.,4); float r=q.x*(1.+.22*ragged*w); float v=1.2*exp(-r/.10)+.55*exp(-r/.24)+.20*exp(-r/.46); v+=.10*cut(fbm(vec2(q.y*14.,q.x*9.),14.,4)-r*.7,-.2)*ragged; return v*disc(p); }
