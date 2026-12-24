// A gust of water in mid air, torn above and below: for bursts racing up a geyser, a spinning water ring, a shot of water. Like water-crown, but it does not stand on anything. Wrap it round a flare-ring mesh.
// wraps: u
uniform float lean; // = 0.35
uniform float jag; // = 0.6
uniform float torn; // = 0.45
vec4 paint(vec2 uv, vec2 p){
  float h=uv.y; vec2 q=vec2(uv.x+lean*.06*h*h,h);
  float big=noise(vec2(q.x*5.,1.3),5.)*.5+noise(vec2(q.x*11.,7.1),11.)*.38, fin=ridged(vec2(q.x*24.,h*1.6),24.,3);
  float spike=pow(abs(1.-abs(noise(vec2(q.x*16.,3.7),16.))*1.9),3.);
  float top=.50+jag*(.44*big+.60*spike*(.45+.55*noise(vec2(q.x*7.,9.),7.)))+.10*(fin-.5);
  float d=top-h; float flow=fbm(vec2(q.x*20.,h*3.2-.5*big),20.,5), fold=ridged(vec2(q.x*12.,h*2.0+big),12.,4), fine=ridged(vec2(q.x*40.,h*5.),40.,3);
  float hole=cut(fbm(vec2(q.x*14.,h*5.+4.),14.,4)+torn*.9*smoothstep(.05,.8,h)-.62,.0);
  float a=cut(d,.0)*(1.-hole*smoothstep(.02,.10,d+.04));
  vec3 deep=vec3(.03,.20,.36), teal=vec3(.06,.42,.62), mid=vec3(.20,.76,.94), lite=vec3(.68,.96,1.), foam=vec3(.96,1.,1.);
  float v=.42*fold+.36*(flow*.5+.5)+.34*h+.12*fine+.03;
  vec3 c=mix(deep,teal,cut(v,.36)); c=mix(c,mid,cut(v,.52)); c=mix(c,lite,cut(v+.12*fine,.72)); c=mix(c,foam,cut(v+.18*fine,.90));
  c=mix(c,foam,cut(.055+.05*flow-d,.0)); c=mix(c,lite,.7*cut(.11+.06*flow-d,.0)*(1.-cut(.055+.05*flow-d,.0)));
  float low=.13+.16*noise(vec2(q.x*7.,2.4),7.)+.14*abs(noise(vec2(q.x*15.,5.2),15.)); a*=cut(h-low,.0); c=mix(c,foam,cut(.045+.05*flow-(h-low),.0)*.9);
  float dr=0.; for(int i=0;i<3;i++){ float s=26.+float(i)*17.; vec2 g=vec2(q.x*s,h*s*.32+float(i)*9.); vec2 id=floor(g); vec2 w=vec2(mod(id.x,s),id.y); vec2 f=fract(g)-.5-(hash2(w)-.5)*.6; float r=.05+.16*hash(w+5.); dr=max(dr,cut(r-length(f*vec2(1.,.62)),.0)*step(.55,hash(w+9.))*smoothstep(top-.05,top+.03,h)*smoothstep(top+.34,top+.08,h)); }
  c=mix(c,foam,dr); a=max(a,dr); return vec4(c,a*smoothstep(1.,.97,h));
}
