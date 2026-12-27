// The second drawing of a blow: the star has torn open. Only its points are left, flung outwards round an empty middle, so the fist that made it stays in sight.
uniform float points; // = 13.0
uniform float open; // = 0.36
uniform float core; // = 0.085
float ink(vec2 uv, vec2 p){
  float r=length(p), a=atan(p.y,p.x), v=-1.; int n=int(points);
  for(int i=0;i<n;i++){ float f=float(i); float c=(f+.5+.8*(hash(f*3.1+1.)-.5))/points*TAU; float d=abs(mod(a-c+PI,TAU)-PI); if(d>1.2) continue;
    float o=open*mix(.86,1.25,hash(f*2.3+9.)), L=mix(.46,.96,pow(hash(f*7.7+3.),1.5)); float x=(r*cos(d)-o)/(L-o); float w=core*mix(.40,1.0,hash(f*5.3))*min(x*5.,1.)*(1.-x); v=max(v,x<0.||x>1.?-1.:w-r*sin(d)); }
  return (cut(v,0.)*.60+cut(v,.014)*.70)*disc(p);
}
