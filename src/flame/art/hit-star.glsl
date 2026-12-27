// The flash of a blow as an animator draws it: one flat torn star, white inside, a coloured edge, long points one way and short ones the other.
uniform float points; // = 12.0
uniform float reach; // = 1.0
uniform float core; // = 0.15
float ink(vec2 uv, vec2 p){
  float r=length(p), a=atan(p.y,p.x), v=-1.; int n=int(points);
  for(int i=0;i<n;i++){ float f=float(i); float c=(f+.5+.7*(hash(f*3.1+1.)-.5))/points*TAU; float d=abs(mod(a-c+PI,TAU)-PI); if(d>1.2) continue;
    float L=mix(.22,.95,pow(hash(f*7.7+3.),1.7))*reach*(.70+.30*cos((c-PI*.5)*2.)); float w=core*mix(.55,1.0,hash(f*5.3))*(1.-r*cos(d)/L); v=max(v,w-r*sin(d)); }
  v=max(v,core*(.92+.22*noise(vec2(a*2.,1.)))-r); // straight-sided points out of one body
  return (cut(v,0.)*.60+cut(v,.016)*.70)*disc(p);
}
