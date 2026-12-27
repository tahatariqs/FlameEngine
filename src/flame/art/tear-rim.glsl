// The burning edge of a tear or a hole, for a strip along its outline: a thin white wound (v = 0) that swells and dies away, with torn hooks and splinters licking outward (v = 1).
// wraps: u
uniform float hooks; // = 22.0
uniform float heat; // = 1.0
float ink(vec2 uv, vec2 p){
  float v=uv.y; float n=fbm(vec2(uv.x*18.,v*3.),18.,4), m=fbm(vec2(uv.x*60.,v*2.),60.,3); float big=smoothstep(.34,.66,fbm(vec2(uv.x*7.,3.),7.,3)); float a=0.;
  for(int k=0;k<3;k++){ float f=float(k); float K=floor(hooks*(1.+f*.9)); float x=uv.x*K+(k==1?-1.:1.)*(1.2-.3*f)*v*v*2.+.45*n; float i=mod(floor(x),K); float h=hash(i*3.7+f*9.); float reach=mix(.06,1.,pow(h,2.2))*mix(.35,1.,big); float w=.40*(1.-pow(clamp(v/reach,0.,1.),.8))*mix(.5,1.,hash(i*7.1)); a=max(a,cut(w-abs(fract(x)-.5),0.)*step(v,reach)*mix(.80,.30,v/reach)); }
  float wide=mix(.018,.12,big); float core=smoothstep(wide*(1.+n),wide*.25,v)*mix(.62,1.,big); float body=cut(wide*2.2+.10*n-v,0.)*.52; float fray=cut(m-.46-v*.7,.0)*.40*(1.-v)*big;
  return heat*max(core,max(max(a,body),fray))*smoothstep(1.,.92,v);
}
