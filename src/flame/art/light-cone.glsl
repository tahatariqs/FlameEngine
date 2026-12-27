// A whole beam of light seen from the side, from the lamp (left) to where it dies (right): bright at its mouth, no hard edge, fine streaks that all come out of the lamp. Laid once along a strand that widens. `bars` splits it as leaves or broken boards would.
uniform float bars; // = 0.0
uniform float streaks; // = 0.35
uniform float fall; // = 1.0
float ink(vec2 uv, vec2 p){
  float y=p.y, side=pow(max(0.,1.-y*y),mix(2.6,1.7,fall)), mid=exp(-y*y*7.);
  float far=pow(1.-uv.x,mix(.35,1.35,fall))*mix(1.,.42+.58*exp(-uv.x*4.5),fall)*smoothstep(0.,mix(.25,.012,fall),uv.x);
  float fine=.5+.5*noise(vec2(3.1,uv.y*26.)), broad=.5+.5*noise(vec2(7.7,uv.y*9.));
  float s=mix(1.,.45+.9*broad*mix(.6,1.3,fine),streaks);
  if(bars>.5){ float b=.5+.5*noise(vec2(1.3,uv.y*bars*1.6)), c=.5+.5*noise(vec2(5.9,uv.y*bars*3.7)); s=smoothstep(.38,.72,b)*(.55+.7*c)+.05; mid=.6; }
  return clamp(side*far*s*(.62+.60*mid)*1.25,0.,1.);
}
