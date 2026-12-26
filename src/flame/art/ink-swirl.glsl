// A drawn impact frame that turns: hard two-tone bands sucked into a middle, like ink going down a drain. For a black hole, a nova, a mind breaking. As a flipbook it spins and tightens.
uniform float arms; // = 5.0
uniform float tight; // = 1.4
uniform float torn; // = 1.0
uniform float eye; // = 0.10
vec4 paint(vec2 uv, vec2 p){
  vec2 q=polar(p); float r=max(q.x,.004),a=q.y; float turn_=T*1.0; float wob=fbm(vec2(a*6.,r*3.-T*2.),6.,4)*torn;
  float s=a*arms+tight*log(r)*2.2+turn_*2.+wob*.55; float w=fract(s); float band_=smoothstep(0.,.03/(.2+r),w)*smoothstep(.52+.18*wob,.49+.18*wob,w);
  float fine=fract(s*3.+wob*1.5); float hair=cut(abs(fine-.5)*2.,.80)*step(.52,w); float brush=fbm(vec2(s*8.,r*26.),0.,4); band_*=cut(brush+.55+.6*(1.-r),.12);
  float d=band_; d=max(d,hair*cut(brush+.28,.10)); vec3 C=mix(ramp(1.),ramp(0.),d); float tint=cut(fbm(vec2(a*4.+3.,r*2.5-T),4.,3)+.12*sin(s*TAU),.12); C=mix(C,mix(ramp(.62),ramp(.30),d),tint*.92);
  float e=smoothstep(eye*1.05,eye*.95,r+.02*wob); C=mix(C,ramp(1.),e); C=mix(C,ramp(.7),band(r,eye*1.12,.012)); return vec4(C,1.);
}
