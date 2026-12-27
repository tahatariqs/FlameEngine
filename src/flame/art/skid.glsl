// The mark a sliding tyre leaves: grooves along its way, rubbed unevenly.
// wraps: u
uniform float grooves; // = 4.0
vec4 paint(vec2 uv, vec2 p){
  float y=uv.y, x=abs(y-.5)*2., worn=fbm(vec2(uv.x*6.,y*9.),6.,4)*.8+noise(vec2(uv.x*40.,y*30.),40.)*.35;
  float g=smoothstep(.14,.34,abs(fract(y*grooves)-.5)*2.);
  return vec4(ramp(.3+.5*worn),smoothstep(1.,.84,x)*mix(.35,1.,g)*clamp(.35+worn,0.,1.)); }
