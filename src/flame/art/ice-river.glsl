// Ice that shoots out along a cut: long crystals leaning back from a spine, flat bright faces, dark seams, white edges. For a river, a trail or a strand.
// wraps: u
uniform float eat; // = 0.1
uniform float spikes; // = 9.0
vec4 paint(vec2 uv, vec2 p){
  float u=uv.x,y=uv.y*2.-1.,d=abs(y),side=y<0.?1.:0.; float A=0.,X=0.,Z=-1.; for(int j=0;j<3;j++){ float f=float(j),N=floor(spikes*(1.+.6*f)); for(int o=-1;o<=1;o++){ float x=u*N+side*.37+f*.41; float id=floor(x)+float(o); float h=hash(mod(id,N)*3.7+f*11.+side*29.),h2=hash(mod(id,N)*8.3+f+side*5.); float lean=(.35+1.1*h2); float cx=(x-id-.5)-lean*d; float tall=(.28+.68*h*h)*(1.-.16*f)*(1.-.85*eat*h2)-eat*.18; float w=(.26+.30*h2)*(1.-smoothstep(.55,1.,d/max(tall,.02))); float s=w-abs(cx); float z=h2+f*.2; if(s>0.&&d<tall&&z>Z){ Z=z; A=1.; float face=step(0.,cx+.10*(h-.5)); X=mix(.42,.70,face)+.12*(h-.5)+.16*(d/tall); X=mix(X,1.,smoothstep(.07,.015,s)*(.6+.4*face)); X=mix(X,.94,step(d/tall,.0)); } } }
  float n=fbm(vec2(u*9.,y*5.),9.,3); float spine=cut(.16+.08*n-.24*eat-d,0.); X=mix(X,.90+.1*n,spine); A=max(A,spine); X-=.22*cut(ridged(vec2(u*11.,y*5.),11.,3),.84)*(1.-spine); return vec4(ramp(clamp(X,.12,1.)),A*mix(.97,.86,d)*smoothstep(1.,.98,d)); }
