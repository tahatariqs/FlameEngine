// A wall somebody was thrown into: a pushed-in middle, tilted plates round it, cracks running out. Neutral light and shadow, so it fits a wall of any colour.
uniform float arms; // = 11.0
uniform float hollow; // = 0.30
uniform float wide; // = 1.0
vec2 kink(vec2 p){ vec2 i=floor(p),f=fract(p); return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+vec2(1,1)),f.x),f.y)-.5; } // straight pieces between random points: broken, not melted
vec2 dir(float a){return vec2(cos(a),sin(a));}
float crack(vec2 p,vec2 a,vec2 b,float w){ float t; float x=segment(p,a,b,t); float ww=w*wide*(1.-.88*t); return smoothstep(ww,ww*.45,x)*step(.0008,ww); }
float cutAngle(float i,float n){ return (i+.62*(hash(i*3.7+2.)-.5))/n; }
float cracks(vec2 q){ float n=arms,c=0.;
  for(int i=0;i<int(n);i++){ float f=float(i),b=cutAngle(f,n)*TAU; float reach=mix(.56,.98,pow(hash(f*7.+2.),1.2)); vec2 e=dir(b)*reach; c=max(c,crack(q,dir(b)*hollow*.6,e,mix(.014,.030,hash(f*5.))));
    for(int j=0;j<3;j++){ float g=f*4.+float(j)+31.; vec2 s=e*mix(.45,.85,(float(j)+hash(g*3.))/3.); float side=mod(float(j)+f,2.)<1.?-1.:1.; c=max(c,crack(q,s,s+dir(b+side*mix(.4,1.0,hash(g*9.)))*mix(.08,.26,hash(g*5.)),.0125)); } }
  return c; }
vec4 paint(vec2 uv,vec2 p){
  float r0=length(p); vec2 q=p+smoothstep(.04,.3,r0)*(.075*kink(p*5.)+.036*kink(p*12.+7.)+.014*kink(p*29.+3.)); float r=length(q),a=fract(atan(q.y,q.x)/TAU+1.);
  float n=arms, k=floor(a*n), id=k; if(a<cutAngle(k,n)) id=k-1.; else if(a>cutAngle(k+1.,n)) id=k+1.; id=mod(id,n);
  float mid=(id+.5)/n*TAU; vec2 out_=dir(mid);
  float r1=hollow*(.86+.30*hash(id*5.+1.)), r2=r1+.13+.12*hash(id*9.+4.), r3=r2+.10+.16*hash(id*11.+8.);
  float ring=r<r1?0.:r<r2?1.:r<r3?2.:3.;
  float dark=0.,lit=0.;
  float up=dot(out_,normalize(vec2(-.35,1.)));                                   // the light comes from above
  if(ring<.5){ dark=.80-.26*smoothstep(0.,r1,r)*(.5-.5*up); vec2 id2; cells(q*9.+3.,id2); dark+=.12*(hash(id2)-.5); lit=.10*step(.62,hash(id2+4.))*(.5-.5*up); }
  else if(ring<1.5){ float s=-up*.75+.35*(hash(id*13.)-.5); dark=clamp(.34-s*.55,.0,.72); lit=clamp(s*.42,0.,.4); }
  else if(ring<2.5){ float s=up*.8+.5*(hash(id*17.+3.)-.5); dark=clamp(.10-s*.42,0.,.5); lit=clamp(s*.34,0.,.34); }
  float c=cracks(q); float edge_=cracks(q+vec2(-.006,.013))*(1.-c); // the lower lip of every crack catches the light, so it shows on a dark wall too
  float w=.0085*wide; c=max(c,line(r-r1,w*1.7)); c=max(c,line(r-r2,w*1.2)*step(.5,ring)); if(hash(id*19.)>.35) c=max(c,line(r-r3,w)*step(1.5,ring));
  lit=max(lit,.42*edge_); lit=max(lit,.32*(1.-c)*line(r-r2+.016,.010)*step(0.,up)+.28*(1.-c)*line(r-r1-.016,.010)*step(up,0.));
  dark=max(dark,c*.94); float shade=.20*smoothstep(.80,.25,r0)*step(2.5,ring); dark=max(dark,shade);
  float A=clamp(dark+lit*(1.-dark),0.,1.); vec3 col=mix(vec3(.035,.028,.036),vec3(1.,.95,.86),A>0.?lit*(1.-dark)/max(A,1e-4):0.);
  return vec4(col,A*disc(p));
}
