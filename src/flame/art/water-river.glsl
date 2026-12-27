// Water that is swung through the air as a woodblock artist cuts it: long lines that run with the stream, a dark deep side, white crests that lean and curl off both edges, a few flung drops. For a river, a trail or a strand.
// wraps: u
uniform float eat; // = 0.1
uniform float crests; // = 4.0
vec4 paint(vec2 uv, vec2 p){
  float u=uv.x, y=uv.y*2.-1., side=y<0.?1.:0., d=abs(y);
  float bend=.16*noise(vec2(u*3.,1.7),3.)+.07*noise(vec2(u*7.,4.1),7.); float v=y-bend;                       // every line of it follows this
  float body=.50+.10*noise(vec2(u*4.,side*7.+2.),4.), crest=0., foam=0.;
  for(int j=0;j<2;j++){ float f=float(j), N=floor(crests+f*3.); float x=u*N+side*.5+.33*f+.35*noise(vec2(u*3.,side*5.+f),3.)-1.1*pow(d,1.6); float id=mod(floor(x),N), q=fract(x), h=hash(id*3.3+f*7.+side*19.);
    float top=.48+(.46-.16*f)*h*pow(q,1.8)*(1.-smoothstep(.88,1.,q)); if(top>body){ body=top; crest=smoothstep(.40,.95,q)*h; }
    for(int m=0;m<3;m++){ float g=float(m), r=(.036-.008*g)*(.4+.8*h)*(1.-.5*eat); vec2 c=vec2((q-(.84-.10*g))/N*4.6,d-(.50+(.44-.14*f)*h*pow(.86-.10*g,1.8)+.05+.05*g*h)); foam=max(foam,step(length(c),r)*step(.35,h)); } }
  float a=noise(vec2(u*3.,v*5.),3.), b=noise(vec2(u*5.,v*11.+3.),5.), c2=noise(vec2(u*6.,v*24.+8.),6.);           // long, then finer: always longer than wide
  float gone=eat*1.3*(.62*ridged(vec2(u*3.,v*4.+2.),3.,3)+.45*b+.30*d); float rim=body-gone-d, in_=smoothstep(-.012,.012,rim);
  float x=.40+.20*a+.12*b-.20*smoothstep(-.15,.75,v)+.10*smoothstep(.1,.8,-v);                                 // one side deep, the other lit
  x=mix(x,.13,smoothstep(.16,.24,a*.5+b*.6-.18)*.85); x=mix(x,.74,smoothstep(.10,.02,abs(b-.06))*.75*smoothstep(-.3,.3,a+.2)); x=mix(x,.97,smoothstep(.05,.01,abs(c2-.10))*smoothstep(.0,.35,a+.1)*.9);
  float w=.055+.05*noise(vec2(u*9.,side*3.+6.),9.)+.10*crest; x=mix(x,.16,smoothstep(w+.075,w+.055,rim)*.8); x=mix(x,1.,smoothstep(w+.012,w-.012,rim)); x=mix(x,1.,crest*.6*smoothstep(.42,.60,d));
  foam*=step(eat,.7); x=mix(x,1.,foam*(1.-in_));
  return vec4(ramp(clamp(x,0.,1.)),max(in_,foam)*smoothstep(1.,.97,d)); }
