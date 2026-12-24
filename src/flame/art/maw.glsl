// The inside of a glowing mouth or throat, in greys so the light's own colour tints it: white-hot at the back (U 0), ribbed folds, veins, nearly black flesh toward the lips (U 1). For a mouthSkin.
// wraps: solid
uniform float ribs; // = 11
uniform float dark; // = 0.93
vec4 paint(vec2 uv, vec2 p){
  float side=abs(p.y), w=fbm(vec2(uv.x*4.,uv.y*5.)), bow=.13*side*side; float x=(uv.x+bow)*ribs+.55*w; float f=fract(x);
  float rib=smoothstep(.0,.30,f)*smoothstep(1.,.62,f); float mid=1.-smoothstep(.0,.10,abs(p.y+.12*w));
  float deep=1.-smoothstep(.0,.72,uv.x+.16*w+.10*side); float v=mix(1.-dark,1.25,deep*deep);
  v*=.34+.62*cut(rib,.42)+.26*cut(rib,.80); v*=1.-.55*smoothstep(.55,1.,side)*(1.-deep); v*=1.-.45*mid*smoothstep(.10,.4,uv.x);
  float vein=ridged(vec2(uv.x*5.+w,uv.y*7.),0.,3); v+=.42*cut(vein,.90)*(.12+deep); return vec4(vec3(clamp(v,.015,1.)),1.); }
