// Ice that grows where something went: a spine of clear blue crystal with splinters of every length standing out of it on both sides, each cut in two facets, one lit and one deep. For a river, a trail or a strand.
// wraps: u
uniform float eat; // = 0.1
uniform float count; // = 6.0
float seg(vec2 q, vec2 dir, float L, float w, out float side){ float a=dot(q,dir)/L; float b=dot(q,vec2(-dir.y,dir.x)); side=b; if(a<-.12||a>1.) return -1.; float prof=a<.16?mix(.35,1.,(a+.12)/.28):pow((1.-a)/.84,.85); return w*prof-abs(b); }
vec4 paint(vec2 uv, vec2 p){
  float y=uv.y*2.-1.; float A=0., X=0.;
  float bend=.05*sin(TAU*uv.x)+.03*sin(TAU*(3.*uv.x+.4)); float core=.15+.05*noise(vec2(uv.x*9.,2.),9.); float in0=smoothstep(.012,-.012,abs(y-bend)-core*(1.-.7*eat));
  if(in0>0.){ A=in0; X=.44+.22*step(0.,y-bend)+.16*noise(vec2(uv.x*14.,y*5.),14.); }
  for(int l=0;l<3;l++){ float f=float(l), N=floor(count*(1.+.55*f)); for(int i=-2;i<=2;i++) for(int s=0;s<2;s++){
      float id=floor(uv.x*N)+float(i); float w=mod(id,N); float h=hash(w*3.1+f*17.+float(s)*41.), h2=hash(w*7.7+f*5.+float(s)*9.); if(h2<.95*eat||h>.93) continue;
      float up=s==0?1.:-1.; vec2 at=vec2((id+.5+.5*(h2-.5))/N,bend*.7); vec2 q=(uv-vec2(at.x,0.))*vec2(4.2,2.); q.y=(y-at.y)*up; float lean=.45+.75*h; vec2 dir=normalize(vec2(lean*(h>.5?1.:.55),1.)); float L=(.22+.74*pow(h2,1.6))*(1.-.10*f)*(1.-.35*eat), wd=(.085+.095*h)*(1.-.16*f);
      float side; float d=seg(q,dir,L,wd,side); if(d<=0.) continue; float a=smoothstep(0.,.014,d); float t=dot(q,dir)/L;
      float v=side>0.?.40+.22*t:.70+.16*t; v-=.10*f; v+=.12*noise(vec2(uv.x*40.,q.y*7.+f*3.),40.); v=mix(v,.98,smoothstep(.016,.004,abs(side))*.75); v=mix(v,.16,smoothstep(.022,.006,d)*.75); v=mix(v,1.,smoothstep(.86,1.,t)); X=mix(X,v,a); A=max(A,a); } }
  return vec4(ramp(clamp(X,0.,1.)),A*smoothstep(1.,.95,abs(y))); }
