// Painted silk: long brush streams that run with the cloth, bright turquoise shallows, white threads of light, fields of gold leaf and leaf-shaped tears. For a veil.
uniform float holes; // = 0.5
uniform float aqua; // = 0.8
// wraps: solid
vec4 paint(vec2 uv, vec2 p){
  vec2 q=uv*vec2(3.2,1.7); vec2 w=vec2(fbm(q*.8+4.),fbm(q*.8+13.)); float bend=.35*sin(q.x*1.9+w.x*3.)+.8*w.y; float y=uv.y*2.6+bend; // the current every stroke follows
  float a=fbm(vec2(q.x*1.1+w.y,y*3.2)), b=fbm(vec2(q.x*1.7+7.,y*9.+w.x*2.)), c=fbm(vec2(q.x*2.6+21.,y*26.+w.x*3.));
  float v=.12+.20*smoothstep(-.35,.45,a)+.17*cut(a+.5*b,.08)+.15*cut(b+.35*c,.16)+.14*cut(c+.5*a,.28);
  float line=1.-abs(noise(vec2(q.x*1.3+w.y*2.,y*4.2))); float line2=1.-abs(noise(vec2(q.x*2.1+9.,y*11.))); v+=.30*pow(line,16.)+.30*pow(line2,26.);
  vec3 col=ramp(v); float sh=smoothstep(.08,.34,fbm(vec2(q.x*.9+40.,y*2.1))+.35*b); col=mix(col,mix(vec3(.02,.34,.62),vec3(.62,1.,1.),smoothstep(.12,.62,v)),sh*aqua);
  vec2 id; float f=cells(vec2(uv.x*110.,(uv.y+bend*.22)*84.),id); float field=smoothstep(-.02,.36,fbm(vec2(q.x*1.2+60.,y*2.6))); float leaf=step(1.-.34*field,hash(id+5.))*step(.10,f)*step(.12,field); col=mix(col,mix(vec3(1.,.62,.12),vec3(1.,.95,.70),hash(id+9.)),leaf);
  float gash=1e3; for(int i=0;i<5;i++){ float n=float(i); vec2 o=vec2(.12+.19*n+.05*hash(n+SEED),.25+.5*hash(n*3.1+SEED+2.)); vec2 d=uv-o; float s=.35*(hash(n*5.7)-.5); d.y-=s*d.x+.03*sin(d.x*22.+n); float L=.05+.06*hash(n*7.3); float W=.045*holes*(.6+.8*hash(n*9.1)); gash=min(gash,abs(d.y)/W-(1.-pow(abs(d.x)/L,1.6))); }
  float al=step(0.,gash); col+=ramp(1.)*exp(-max(gash,0.)*3.4)*.9;
  float side=min(min(uv.x,1.-uv.x)*2.4,min(uv.y,1.-uv.y))-.016-.06*fbm(uv*vec2(11.,8.)+7.); al*=step(0.,side); col+=ramp(1.)*exp(-max(side,0.)*70.)*.8;
  return vec4(col,al); }
