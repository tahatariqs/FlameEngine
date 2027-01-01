// Lightning that is dragged through the air: broken white lines that jump, split and meet again inside a coloured glow. For a river, a trail or a strand, over dark.
// wraps: u
uniform float eat; // = 0.1
uniform float lines_; // = 6.0
float jag(float u,float k){ float v=0.,a=1.,N=5.; for(int i=0;i<4;i++){ float x=u*N,i0=mod(floor(x),N),i1=mod(i0+1.,N); v+=a*(mix(hash(i0*3.1+k*17.+float(i)*5.),hash(i1*3.1+k*17.+float(i)*5.),fract(x))-.5); a*=.52; N*=2.; } return v; }
vec4 paint(vec2 uv, vec2 p){
  float u=uv.x,y=uv.y*2.-1.; float core=0.,halo=0.; for(int i=0;i<int(lines_);i++){ float k=float(i); float s=i==0?.55:1.05; float d=abs(y-jag(u,k)*s-(i==0?0.:.12*(k-1.5))); float live=i==0?1.:smoothstep(.34,.44,noise(vec2(u*6.,k*5.),6.)); live*=smoothstep(eat-.30,eat+.08,noise(vec2(u*12.,k*3.+9.),12.)+(i==0?.30:.10)); float w=(i==0?.10:.045)*(1.-.5*eat)*(.6+.8*noise(vec2(u*16.,k),16.))*max(live*live,.001); core=max(core,live*smoothstep(w,w*.35,d)); halo=max(halo,live*pow(max(0.,1.-d/(w*6.)),2.)); }
  float x=mix(.42,.62,halo); x=mix(x,1.,core); return vec4(ramp(x),max(core,halo*.62)*smoothstep(1.,.8,abs(y))); }
