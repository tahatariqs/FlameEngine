// The inside of a glowing mouth or throat, in greys so the light's own colour tints it: white-hot at the back (U 0), ribbed folds, veins, dark toward the lips (U 1). For a mouthSkin.
// wraps: solid
uniform float ribs; // = 11
uniform float dark; // = 0.7
vec4 paint(vec2 uv, vec2 p){
  float side=abs(p.y), w=fbm(vec2(uv.x*4.,uv.y*5.)), bow=.10*side*side; float x=(uv.x+bow)*ribs+.55*w; float f=fract(x);
  float rib=smoothstep(.0,.30,f)*smoothstep(1.,.62,f); float mid=1.-smoothstep(.0,.10,abs(p.y+.12*w));
  float v=mix(1.12,1.-dark,smoothstep(.02,.80,uv.x+.12*w)); v*=.50+.62*cut(rib,.42)+.16*cut(rib,.80); v*=1.-.45*smoothstep(.55,1.,side); v*=1.-.35*mid*smoothstep(.10,.4,uv.x);
  float vein=ridged(vec2(uv.x*5.+w,uv.y*7.),0.,3); v+=.30*cut(vein,.90)*(1.-uv.x); return vec4(vec3(clamp(v,.05,1.)),1.); }
