// Frost creeping over a floor: ice feathers that branch at sixty degrees, frozen plates between them, a crisp torn rim. For the ground round something that froze.
uniform float arms; // = 11.0
uniform float fine; // = 1.0
uniform float plates; // = 1.0
vec2 dir(float a){return vec2(cos(a),sin(a));}
float line(vec2 p,vec2 a,vec2 b,float w){ float t; float x=segment(p,a,b,t); float k=w*(1.-.85*t); return smoothstep(k*1.6,k*.3,x)+.30*exp(-x/(k*3.)); }
float ink(vec2 uv, vec2 p){
  float r=length(p),v=0.; vec2 q=p+.010*vec2(noise(p*9.),noise(p*9.+40.));
  int n=int(arms);
  for(int i=0;i<n;i++){ float f=float(i),a=(f+hash(f*3.+1.)*.6)/arms*TAU,reach=mix(.55,.95,hash(f*7.+2.)); vec2 e=dir(a)*reach; v=max(v,line(q,vec2(0),e,.011));
    for(int j=0;j<9;j++){ float at=.14+.80*(float(j)+.5*hash(f*9.+float(j)))/9.; vec2 s=e*at; float len=.26*reach*(1.05-at)*mix(.7,1.3,hash(f*5.+float(j)*3.))+.03;
      for(int k=-1;k<2;k+=2){ float b=a+float(k)*1.047; vec2 m=s+dir(b)*len; v=max(v,.85*line(q,s,m,.0065));
        for(int l=0;l<3;l++){ vec2 c=mix(s,m,.28+.24*float(l)); v=max(v,.62*fine*line(q,c,c+dir(b-float(k)*1.047)*len*.30*(1.-.2*float(l)),.0036)); } } } }
  vec2 id; float seam=smoothstep(.09,.0,cells(q*8.,id)); float rim=.80+.13*fbm(vec2(atan(p.y,p.x)*3.,2.))+.05*noise(p*30.); // the frozen plates, thin at the rim
  float inside=smoothstep(rim,rim-.16,r);
  v+=plates*inside*(.22+.10*fbm(q*7.)+.14*hash(id)+.16*seam); v+=.35*smoothstep(.05,.0,abs(r-rim+.05))*(.5+.5*noise(p*24.));
  return clamp(v,0.,1.35)*smoothstep(1.,.86,r);
}
