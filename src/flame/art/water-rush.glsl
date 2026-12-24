// Water racing upward, for the wall of a geyser, a waterspout or a waterfall: twisted ropes of white foam over cyan and teal, with torn gaps. Repeats both ways, so it can scroll. Wrap it round a flare-ring mesh.
// wraps: uv
uniform float torn; // = 0.35
uniform float twist; // = 1.0
float wn(vec2 p, vec2 per){ vec2 i=floor(p),f=fract(p),u=f*f*f*(f*(f*6.-15.)+10.);
  float a=dot(_g(mod(i,per)),f), b=dot(_g(mod(i+vec2(1,0),per)),f-vec2(1,0)), c=dot(_g(mod(i+vec2(0,1),per)),f-vec2(0,1)), d=dot(_g(mod(i+vec2(1,1),per)),f-vec2(1,1));
  return mix(mix(a,b,u.x),mix(c,d,u.x),u.y)*1.5; }
float wf(vec2 p, vec2 per, int oct){ float s=0.,a=.5,n=0.; for(int i=0;i<oct;i++){ s+=a*wn(p,per); n+=a; p*=2.; per*=2.; a*=.52; } return s/n; }
vec4 paint(vec2 uv, vec2 p){
  vec2 q=vec2(uv.x+twist*uv.y, uv.y); // one whole turn over the height, so it still meets itself
  float w=wf(q*vec2(4.,3.),vec2(4.,3.),3); q.x+=.022*w; q.y+=.03*wf(q*vec2(5.,3.)+3.,vec2(5.,3.),2);
  float rope=1.-abs(wn(q*vec2(6.,3.),vec2(6.,3.)))*1.5, thin=1.-abs(wn(q*vec2(17.,7.)+.5,vec2(17.,7.)))*1.6, flow=wf(q*vec2(9.,6.),vec2(9.,6.),4), hair=wn(q*vec2(46.,12.),vec2(46.,12.));
  float hole=cut(wf(q*vec2(8.,5.)+.3,vec2(8.,5.),4)+.55*torn-.62,.0);
  vec3 deep=vec3(.03,.20,.36), teal=vec3(.06,.42,.62), mid=vec3(.20,.76,.94), lite=vec3(.68,.96,1.), foam=vec3(.96,1.,1.);
  float v=.34*rope+.24*thin+.42*(flow*.5+.5)+.07*hair;
  vec3 c=mix(deep,teal,cut(v,.36)); c=mix(c,mid,cut(v,.50)); c=mix(c,lite,cut(v+.05*hair,.66)); c=mix(c,foam,cut(v+.07*hair,.77));
  float rim=wf(q*vec2(8.,5.)+.3,vec2(8.,5.),4)+.55*torn-.62; c=mix(c,foam,smoothstep(-.10,-.02,rim)*.9);
  return vec4(c,1.-hole); }
