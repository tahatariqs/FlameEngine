// Light that falls through the air, laid along a strand: broad and fine rays side by side that shimmer, bright in the middle and gone long before the sides. For a gaze from the sky, a spotlight, light through a window or under water.
// wraps: u
uniform float rays; // = 7.0
uniform float core; // = 0.6
float ink(vec2 uv, vec2 p){
  float y=p.y, side=pow(max(0.,1.-y*y),2.2);
  float a=.5+.5*fbm(vec2(uv.x*2.,uv.y*rays),2.,3), b=.5+.5*noise(vec2(uv.x*3.,uv.y*rays*3.7+5.),3.);
  float broad=smoothstep(.30,.80,a), thin=pow(clamp(b,0.,1.),3.); float mid=exp(-y*y*9.)*core;
  return clamp(side*(.16+.42*broad+.34*thin*mix(.4,1.,broad)+.45*mid),0.,1.);
}
