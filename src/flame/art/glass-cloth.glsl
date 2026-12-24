// Thin magical glass that hangs like cloth: marbled streams, white threads of light, gold flecks and torn holes. For a veil.
uniform float holes; // = 0.45
// wraps: solid
vec4 paint(vec2 uv, vec2 p){
  vec2 q=uv*vec2(5.,2.2); vec2 w=vec2(fbm(q*.7+2.),fbm(q*.7+9.)); float n=fbm(q+w*2.6), m=fbm(q*2.1+w*4.); float s=1.-abs(noise(vec2(q.x*.8+w.x*2.2,q.y*3.6+w.y*2.8))); float s2=1.-abs(noise(vec2(q.x*1.7+w.y*2.,q.y*7.+w.x*4.)+20.));
  float v=.13+.20*smoothstep(-.3,.6,n)+.17*cut(n+.4*m,.24)+.17*cut(m+.3*n,.38); v+=.20*pow(s,9.)+.30*pow(s2,26.);
  vec3 c=ramp(v); vec2 id; float f=cells(uv*vec2(90.,38.),id); float g=step(.955,hash(id+3.))*step(.14,f)*smoothstep(-.1,.35,n); c=mix(c,vec3(1.,.80,.30),g);
  float h=fbm(uv*vec2(4.2,2.6)+w*.8+31.); float tear=(.30+.42*(1.-holes))-h; float a=step(0.,tear); c+=ramp(1.)*exp(-max(tear,0.)*46.)*.9;
  float side=min(min(uv.x,1.-uv.x)*2.4,min(uv.y,1.-uv.y))-.018-.05*fbm(uv*vec2(16.,9.)+7.); a*=step(0.,side); c+=ramp(1.)*exp(-max(side,0.)*90.)*.8;
  return vec4(c,a); }
