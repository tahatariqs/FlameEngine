// What lies behind a tear in the sky: burning clouds rolled over each other in depth, dark gulfs between them, stars and threads of light. It repeats both ways, so let it slide.
uniform float stars; // = 1.0
uniform float gulf; // = 0.5
float tile(vec2 p,float per,int o){return fbm(p,per,o);}
float ink(vec2 uv, vec2 p){
  vec2 c=uv; float per=4.; vec2 w=vec2(sin(TAU*uv.y)+.5*sin(TAU*(2.*uv.y+uv.x)),cos(TAU*uv.x)+.5*sin(TAU*(uv.y-2.*uv.x)))*.06;
  // two copies of the noise, cross-faded over the V seam
  float k=smoothstep(.0,.25,uv.y); vec2 a=vec2(uv.x*per,uv.y*per)+w*per, b=a+vec2(0.,per);
  #define F(q,m,o) mix(fbm((b-vec2(0.,0.)+q)*m,per*m,o),fbm((a+q)*m,per*m,o),k)
  float n1=F(vec2(0.),1.,5), n2=F(vec2(n1*1.3,3.1+n1),2.,5), n3=F(vec2(n2*.6,7.7),4.,4); float r=mix(ridged((b+n1*.7)*2.,per*2.,4),ridged((a+n1*.7)*2.,per*2.,4),k);
  float cloud=.40+.62*n1+.42*n2+.18*n3-gulf*.22; float v=.05+.10*n3+.22*cut(cloud,.26)+.16*cut(cloud+.2*n3,.42)+.18*cut(cloud+.25*n2,.60)+.55*pow(clamp(r-.52,0.,1.)*1.9,2.2)*smoothstep(.15,.6,cloud);
  for(int i=0;i<34;i++){ float f=float(i); vec2 s=vec2(hash(f*3.1),hash(f*5.3+2.)); vec2 d=abs(fract(uv-s+.5)-.5); float z=mix(.0010,.0042,pow(hash(f*7.7),4.)); v+=stars*(light(length(d),z)*1.1+.6*light(d.x*3.+d.y*60.,z*3.)*step(.86,hash(f*9.1))); } return clamp(v,0.,1.);
}
