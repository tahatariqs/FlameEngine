// The wall of a wide shaft of light: soft rays of every width that run along it and shimmer, no edge anywhere. Wrap it round a cone and let it scroll; for a glance from the sky, a spotlight, light under water.
// wraps: u
uniform float rays; // = 9.0
uniform float soft; // = 0.6
float ink(vec2 uv, vec2 p){
  float a=fbm(vec2(uv.x*rays,uv.y*.35),rays,4), b=ridged(vec2(uv.x*rays*2.+.3,uv.y*.45+4.),rays*2.,3), c=ridged(vec2(uv.x*rays*5.,uv.y*.3+9.),rays*5.,2);
  float broad=smoothstep(-.25,.45,a), thin=pow(clamp(b,0.,1.),2.5), hair=pow(clamp(c,0.,1.),6.);
  float v=.10*soft+.40*broad+.42*thin*mix(.3,1.,broad)+.40*hair*broad; return clamp(v,0.,1.);
}
