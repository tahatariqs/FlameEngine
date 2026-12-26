// A sword cut drawn with a brush, for a flipbook: it races along its arc, white-hot with a coloured rim, over black strokes that run dry, and is eaten away from its tail. Lay it on with alpha, not added, or the black is lost.
uniform float thick; // = 0.24
uniform float black; // = 1.0
uniform float bend; // = 0.62
uniform float splash; // = 1.0
uniform float flip; // = 0.0
vec4 paint(vec2 uv, vec2 p){ if(flip>.5){ uv.x=1.-uv.x; p.x=-p.x; }
  float R=mix(2.6,.80,bend), top=.46; vec2 c=vec2(0.,top-R); vec2 q=p-c; float r=length(q), a=atan(q.x,q.y);
  float half_=asin(min(.97,.90/R)); float u=a/half_*.5+.5; // 0 tail, 1 head
  float run=T<.0001?1.:1.-pow(1.-clamp(T/.26,0.,1.),3.); float gone=pow(clamp((T-.28)/.72,0.,1.),1.5);
  float env=pow(max(0.,sin(PI*clamp(pow(clamp(u,0.,1.),.80),0.,1.))),1.05)*step(0.,u)*step(u,1.);
  float w=thick*env*(.72+.55*smoothstep(.2,.85,u))*(1.-.35*gone); float v=(r-R)/max(w,1e-3); // 0 on the arc, 1 at the outer rim, -1 inside
  float far=u*R*half_*2.;
  float hair=fbm(vec2(far*1.6,r*46.),0.,4), broad=fbm(vec2(far*2.2+7.,r*13.),0.,4), tip=fbm(vec2(far*9.,r*5.),0.,3);
  float head=smoothstep(run+.012,run-.012,u+.06*hair+.05*(1.-run)*min(v*v,6.)); // the front of the stroke is split like a brush
  float eat=gone*1.42-(u*.62+.34+.50*broad+.34*hair); eat=smoothstep(-.02,.05,eat);
  // black: a wide brush under everything that runs dry in hard streaks, longest on the inside
  float reach=1.9+1.5*broad+1.6*env*max(0.,noise(vec2(far*1.6,3.))); float streak=ridged(vec2(far*1.1,r*30.),0.,4);
  float side=v<0.?(-v-.4)/reach:(v-.75)/(.55+.8*max(0.,broad)); // 0 at the colour, 1 where the brush has run out of ink
  float inkA=cut(.86-side-.95*(1.-streak)*smoothstep(-.1,.9,side)-.28*hair-.50*gone,0.)*step(.10,env)*black;
  // strokes that leave the arc and fly on
  float fl=0.; for(int i=0;i<7;i++){ float f=float(i); float at=hash(f*3.7+1.), ln=mix(.10,.34,hash(f*5.1+2.)), off=mix(-.34,.20,hash(f*2.3+3.)); float rr=R+off+.10*(u-at)*(hash(f+9.)-.3); float x=(u-at)/ln; float e=smoothstep(0.,.25,x)*smoothstep(1.,.2,x); fl=max(fl,line(r-rr-.012*hair,.004+.014*e*hash(f*7.))*step(.01,e)*cut(e+.3*hair,.12)); }
  inkA=max(inkA,fl*black*.95);
  // drops of ink thrown off the outer rim
  for(int i=0;i<16;i++){ float f=float(i); float at=hash(f*1.7+11.); float an=(at*2.-1.)*half_; float d=mix(.04,.30,hash(f*2.9+4.))*(.45+.7*smoothstep(0.,.6,T))*splash; vec2 o=c+vec2(sin(an),cos(an))*(R+thick*.5+d); vec2 z=p-o; float s=mix(.004,.018,pow(hash(f*4.3),3.)); vec2 t=vec2(cos(an),-sin(an)); float el=length(vec2(dot(z,t)*.45,dot(z,vec2(t.y,-t.x)))); inkA=max(inkA,cut(s-el,.0)*step(at,run)*black*step(.02,splash)); }
  // colour, then white, each with its own torn edge
  float m=v+.10*hair+.05*tip; float col=cut(m,-.55+.45*broad)*cut(.96-m,.0)*cut(env,.07);
  float hot=cut(m,-.10+.45*broad)*cut(.72-m,.0)*cut(env,.20); float core=cut(m,.02+.24*broad)*cut(.56-m,.0)*cut(env,.32);
  float rim=cut(m,.90)*cut(1.06-m,0.)*cut(env,.12)*cut(broad+.35,.18);
  vec3 C=ramp(0.); C=mix(C,ramp(.42),col); C=mix(C,ramp(.66),col*cut(broad+.5*hair,.0)); C=mix(C,ramp(.84),hot); C=mix(C,ramp(1.),core); C=mix(C,ramp(.78),rim);
  float A=max(inkA,max(col,rim))*head*(1.-eat); return vec4(C,A*edge(p));
}
