// A column or a wall of falling or rising water: long smooth streaks from foot to top, dark depths between ropes of light, white foam that tears open in tall slits. Repeats both ways, so it can scroll. Wrap it round a flare-ring mesh, or lay it on a surface (`turned` = the streaks run along u, `rep` = how often it repeats across them).
// wraps: uv
uniform float torn; // = 0.35
uniform float lean; // = 0.0
uniform float rep; // = 1.0
uniform float turned; // = 0.0
float wn(vec2 p, vec2 per){ vec2 i=floor(p),f=fract(p),u=f*f*f*(f*(f*6.-15.)+10.);
  float a=dot(_g(mod(i,per)),f), b=dot(_g(mod(i+vec2(1,0),per)),f-vec2(1,0)), c=dot(_g(mod(i+vec2(0,1),per)),f-vec2(0,1)), d=dot(_g(mod(i+vec2(1,1),per)),f-vec2(1,1));
  return mix(mix(a,b,u.x),mix(c,d,u.x),u.y)*1.5; }
vec4 paint(vec2 uv, vec2 p){
  uv=fract((turned>.5?uv.yx:uv)*vec2(rep,1.)); vec2 q=vec2(uv.x+lean*uv.y,uv.y); q.x+=.012*wn(q*vec2(5.,2.),vec2(5.,2.))+.004*wn(q*vec2(13.,4.)+2.,vec2(13.,4.));
  float big=wn(q*vec2(7.,1.)+.3,vec2(7.,1.)), mid=wn(q*vec2(17.,2.)+4.,vec2(17.,2.)), fine=wn(q*vec2(41.,3.)+7.,vec2(41.,3.)), hair=wn(q*vec2(96.,5.)+1.,vec2(96.,5.));
  float x=.36+.34*big+.22*mid+.10*fine; x=mix(x,.10,smoothstep(.12,.30,-big+.5*mid)*.8);
  float rope=smoothstep(.16,.03,abs(mid-.10-.2*big)); x=mix(x,.72,rope*.7*smoothstep(-.35,.25,big)); x=mix(x,1.,smoothstep(.10,.02,abs(fine-.16))*smoothstep(-.05,.30,big+.4*mid)); x+=.10*hair;
  float hole=wn(q*vec2(11.,2.)+9.,vec2(11.,2.))+.55*wn(q*vec2(29.,4.)+5.,vec2(29.,4.))-(.95-1.0*torn); x=mix(x,1.,smoothstep(-.16,-.05,hole)*.95);
  return vec4(ramp(clamp(x,0.,1.)),1.-smoothstep(-.02,.02,hole)); }
