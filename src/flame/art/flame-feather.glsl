// One thick torn blade of energy, root at the bottom, tip at the top, bent like a feather or a wing: fan a few out of a hit point. Never straight, never even.
uniform float bend; // = 0.35
uniform float width; // = 0.30
uniform float torn; // = 0.5
float ink(vec2 uv, vec2 p){ float h=uv.y; float c=bend*(h*h*1.25-.35*h); float w=width*sin(PI*pow(clamp(h*.98+.02,0.,1.),.55))*(1.-.35*h)+.004; float x=(p.x+bend*.45-c)/w;
  float n=fbm(vec2(x*1.4+3.,h*3.5)), s=fbm(vec2(x*7.+n*1.5,h*2.2+7.)), r=ridged(vec2(x*3.2+n,h*1.5),0.,4);
  float side=x*sign(bend+1e-4); float barb=torn*.9*(fbm(vec2(h*13.-side*2.5,side*1.2+5.))+.15)*smoothstep(-.2,1.,abs(x));
  float body=cut(1.-abs(x)-barb,.0); float core=exp(-pow((x+.15*n)*2.3,2.))*smoothstep(1.,.5,h);
  float v=.22*body+body*(.16*cut(s+.5*r,.34)+.20*cut(s+.5*r,.52)+.22*cut(s+.45*r+.25*core,.66)); v+=core*body*(.25+.55*cut(r+.25*n,.55)); v+=.5*body*cut(.16-(1.-abs(x)-barb),.0)*step(side,0.)*.7;
  for(int i=0;i<7;i++){ float f=float(i); float o=(hash(f*3.1)-.5)*2.3; float hh=.25+.7*hash(f*7.7); v+=line((x-o*(.6+.5*h))*w,.0035+.006*hash(f))*smoothstep(hh-.35,hh-.1,h)*smoothstep(hh+.12,hh-.04,h)*.7; }
  return v*smoothstep(0.,.03,h)*smoothstep(1.,.95,h)*smoothstep(1.,.96,abs(p.x)); }
