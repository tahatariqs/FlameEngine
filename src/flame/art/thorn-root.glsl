// A black root or tentacle with thorns: wet dark bark that twists round itself, a thin burning rim on one side, a few cracks with light in them. For a strand or a river. Dark things need a thin bright edge, not a bright body.
// wraps: u
uniform float thorns; // = 9.0
uniform float cracks; // = 0.5
vec4 paint(vec2 uv, vec2 p){
  float u=uv.x, y=uv.y*2.-1.; float wob=.07*sin(TAU*u)+.04*sin(TAU*(3.*u+.3)); float d=y-wob, a=abs(d), side=d<0.?0.:1.; float w=.50+.05*noise(vec2(u*6.,side*3.),6.);
  float spike=0.; for(int j=0;j<2;j++){ float f=float(j), N=floor(thorns*(1.+.6*f)); float x=u*N+.5*side+.37*f; float id=mod(floor(x),N), q=fract(x), h=hash(id*3.7+side*17.+f*9.); if(h>.35){ float r=clamp((q-.10)/.70,0.,1.); float top=w-.06+(.50*h)*pow(r,1.7)*step(q,.80); spike=max(spike,step(a,top)*step(.10,q)*step(q,.80)); w=max(w,min(top,a+.0)*step(q,.80)*step(.10,q)); } }
  float body=.50+.05*noise(vec2(u*6.,side*3.),6.); float in_=max(smoothstep(.012,-.012,a-body),spike);
  float turn=fract(u*5.+d*1.3+.12*noise(vec2(u*8.,d*3.),8.)); float groove=smoothstep(.16,.03,abs(turn-.5)); float bark=ridged(vec2(u*9.,d*6.+u*0.),9.,4); // strands wound round each other
  float v=.10+.12*(1.-a/body)+.13*bark-.10*groove; float lit=smoothstep(.10,.55,-d)*smoothstep(body+.02,body-.16,a); v+=.16*lit*(.5+bark);
  float rim=smoothstep(body-.085,body-.02,a)*(1.-spike*step(body,a)); v=mix(v,.80,rim*(d<0.?.95:.35)); float edge=spike*step(body,a); v=mix(v,.30+.45*(d<0.?1.:.2),edge*.75);
  float crack=smoothstep(.80,.92,ridged(vec2(u*7.,d*2.4+4.),7.,3))*smoothstep(body,body*.4,a)*cracks; v=mix(v,.92,crack);
  return vec4(ramp(clamp(v,0.,1.)),in_*smoothstep(1.,.97,abs(y))); }
