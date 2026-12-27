// Water that has run out over a road: dark, wet asphalt with a ragged edge, standing water in the low places that mirrors a little sky.
uniform float still; // = 0.5
vec4 paint(vec2 uv, vec2 p){
  float r=length(p), a=atan(p.y,p.x); float edge=.66+.30*fbm(p*2.2+SEED*3.1,99.,5)+.07*sin(a*3.+SEED)-.10;
  float wet=smoothstep(edge+.03,edge-.05,r+.10*fbm(p*7.+SEED,99.,4)); float n=fbm(p*3.4+SEED*7.,99.,5);
  float pool=smoothstep(.02,.16,n-.5+still*.16)*smoothstep(edge-.06,edge-.2,r);
  vec3 c=mix(ramp(.22),ramp(.55+.45*fbm(p*1.3+4.,99.,3)),pool*.75);
  return vec4(c, wet*mix(.62,.86,pool)); }
