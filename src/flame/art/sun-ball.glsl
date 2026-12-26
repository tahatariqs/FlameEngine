// A sun: a boiling ball in flat hot tones, dark cells that tear open and close, a bright limb, tongues of fire all round it and sparks that leave it. For a flipbook: T loops. `part` 1 or -1 is only the half above or below a cut.
uniform float part; // = 0.0
uniform float tongues; // = 17.0
vec4 paint(vec2 uv, vec2 p){
  const float R=.56; float r=length(p), an=atan(p.y,p.x); vec2 go=.22*vec2(cos(TAU*T),sin(TAU*T)); vec2 s=p/R; float z=sqrt(max(0.,1.-dot(s,s))); vec2 q=s*(1.15-.40*z);
  vec2 w=vec2(fbm(q*2.+go+3.,0.,3),fbm(q*2.-go+11.,0.,3)); float cell=ridged(q*2.5+w*.9+go*1.4,0.,3), fine=ridged(q*6.+w*1.6-go*1.8,0.,2), big=fbm(q*1.3-go*1.2+5.,0.,3);
  float heat=.60+.34*z+.42*big-.62*pow(cell,1.6)*.7+.18*fine; float x=.30; x=mix(x,.44,cut(heat,.34)); x=mix(x,.60,cut(heat,.50)); x=mix(x,.78,cut(heat,.66)); x=mix(x,1.,cut(heat,.86)); x=mix(x,1.,smoothstep(.88,.99,length(s))*.9);
  float ball=smoothstep(R+.004,R-.004,r);
  vec2 dir=vec2(cos(an),sin(an)); float o=max(0.,r-R), curl=2.6*o*(1.+.8*sin(an*2.+1.)); float turb=fbm(dir*3.2*(1.+o)+go*2.4,0.,4), lick=fbm(vec2(cos(an+curl),sin(an+curl))*8.+go*5.-dir*o*9.,0.,3);
  float up=0.; for(int l=0;l<2;l++){ float g=float(l), N=floor(tongues*(1.+.65*g)+.5), k=(an+curl+.26*turb)/TAU*N+g*.41, id=mod(floor(k),N), h=hash(id*3.7+g*9.), f=fract(k), beat=.5+.5*sin(TAU*(T*(1.+floor(h*2.))+h*7.)); float tip=max(0.,1.-abs(f-.5)/(.30+.20*h)); up=max(up,(.05+.30*h*h*(.45+.55*beat))*pow(tip,1.5)); }
  up+=.040+.075*(lick*.5+.5)+.04*turb; float v=o/max(up,.01); float crown=smoothstep(1.02,.97,v); float cx=.20; cx=mix(cx,.36,cut(.88-v,0.)); cx=mix(cx,.54,cut(.66-v+.22*lick,0.)); cx=mix(cx,.80,cut(.40-v+.25*lick,0.)); cx=mix(cx,1.,cut(.14-v+.10*lick,0.));
  float bits=0.; for(int i=0;i<22;i++){ float g=float(i), l=fract(T*(1.+floor(hash(g*2.3)*2.))+hash(g*6.1)), a=TAU*hash(g*5.3)+.7*l; vec2 c=vec2(cos(a),sin(a))*(R+.05+.36*l); vec2 e=p-c; float la=dot(e,vec2(cos(a),sin(a))), lb=dot(e,vec2(-sin(a),cos(a))); bits=max(bits,smoothstep(.003,-.003,length(vec2(la*.5,lb))-.013*(1.-l)*(.4+hash(g*8.)))); }
  float loops=bits;
  float A=max(ball,max(crown,loops)); float X=mix(max(cx*step(.01,crown),loops*.62),x,ball); if(part!=0.) A*=smoothstep(-.006,.006,(p.y+.03*noise(vec2(p.x*9.,3.)))*part);
  return vec4(ramp(clamp(X,.03,1.)),A*smoothstep(1.,.97,r));
}
