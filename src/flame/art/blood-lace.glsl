// wraps: u
// What hangs between the threads of a web: fine strings that leave the middle and come back to it, thin skins with holes between them, drops that hang below. Made to run along a wide strand.
uniform float strings; // = 9.0
uniform float drops; // = 7.0
float way(float i,float u){ float k1=1.+floor(hash(i*1.7)*3.),k2=2.+floor(hash(i*2.9)*4.); float a=.16+.62*hash(i*4.3); float s=sin(u*TAU*k1+hash(i*6.1)*TAU)*.62+sin(u*TAU*k2+hash(i*8.7)*TAU)*.38; return a*s*(i<1.5?.35:1.); }
vec4 paint(vec2 uv, vec2 p){
  float u=uv.x, y=uv.y*2.-1.; y+=.035*fbm(vec2(u*9.,y*3.),9.,3); float v=0.,a=0.,last=9.; float up=1.,dn=-1.;
  for(int j=0;j<int(strings);j++){ float i=float(j),c=way(i,u); float d=y-c; float slope=(way(i,u+.002)-way(i,u-.002))/.004*.25; d/=sqrt(1.+slope*slope*.10); float w=(.010+.022*hash(i*3.3))*(1.+.9*max(0.,noise(vec2(u*(9.+i),i),9.+i)));
    float q=line(d,w); float hot=line(d-w*.28,w*.34)*smoothstep(-.1,.4,noise(vec2(u*13.,i*3.),13.)); v=max(v,q*(.34+.22*hash(i))+hot*.65); a=max(a,q); if(c>y)up=min(up,c); else dn=max(dn,c); }
  float gap=up-dn; float skin=(1.-smoothstep(.16,.52,gap)); float vein=ridged(vec2(u*16.,y*4.),16.,4),hole=fbm(vec2(u*12.,y*5.+4.),12.,4); float film=skin*smoothstep(-.16,.10,hole)*step(-.99,dn)*step(up,.99);
  float lip=smoothstep(.10,.0,abs(hole+.10))*skin; v=max(v,film*(.13+.24*pow(vein,3.)+.22*lip)); a=max(a,film*(.50+.3*vein));
  for(int j=0;j<int(drops);j++){ float i=float(j)+40.,c=hash(i*1.3),L=.22+.58*hash(i*2.1); float du=fract(u-c+.5)-.5; float top=way(mod(i,strings),c); float t=(top-y)/L; if(t>0.&&t<1.12){ float w=.0014+.0010*(1.-t); float q=line(du,w*2.); float b=length(vec2(du*26.,(t-1.)*L*4.2)); float ball=smoothstep(.16,.12,b); float shine=smoothstep(.07,.03,length(vec2(du*26.+.05,(t-1.)*L*4.2-.05))); v=max(v,max(q*.4*step(t,1.),ball*.42)+shine*.6); a=max(a,max(q*step(t,1.),ball)); } }
  float side=smoothstep(1.,.86,abs(y)); return vec4(ramp(clamp(v,0.,1.)),a*side); }
