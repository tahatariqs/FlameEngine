// A stream of cherry petals: hundreds of notched petals at every angle, dark ones deep inside, pale ones on top, thick in the middle, single ones flung out at the sides. For a river, a trail or a strand.
// wraps: u
uniform float eat; // = 0.1
uniform float count; // = 1.0
vec4 paint(vec2 uv, vec2 p){
  vec3 C=vec3(0.); float A=0.; float y=uv.y*2.-1.;
  for(int l=0;l<5;l++){ float f=float(l), N=floor((7.+2.*f)*count); vec2 g=vec2(uv.x*N,uv.y*N*.62+f*3.7); 
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){ vec2 id=floor(g)+vec2(i,j); vec2 w=vec2(mod(id.x,N),id.y); vec2 h=hash2(w+f*13.); float s=hash(w+f*31.+5.); vec2 at=id+.5+(h-.5)*1.0; float yc=(at.y-f*3.7)/(N*.62)*2.-1.;
      float keep=(1.-.75*eat)*exp(-2.6*yc*yc*yc*yc)*(1.15-.70*yc*yc)*(.95-.05*f); if(s>keep) continue;
      float ang=6.283*hash(w+f*7.+2.), fold=.35+.65*abs(sin(6.283*hash(w+f*17.)))
        ; vec2 q=g-at; float c=cos(ang),n=sin(ang); q=vec2(c*q.x+n*q.y,-n*q.x+c*q.y); float r=.34+.26*hash(w+f*23.); q/=r; q.x/=fold; q.x+=.18*q.y*q.y;
      float yy=q.y; if(abs(yy)>1.) continue; float wd=.66*pow(max(0.,1.-yy*yy),.5)*(.62+.38*yy); float notch=.34*smoothstep(.26,.0,abs(q.x))*smoothstep(.50,.95,yy); float e=wd-notch-abs(q.x); float a=smoothstep(-.02,.05,e); if(a<=0.) continue;
      float v=.34+.105*f+.20*yy*.5+.12*(fold-.5)-.22*smoothstep(.16,.0,e)+.10*smoothstep(.06,.0,abs(q.x-.05*yy)); vec3 col=ramp(clamp(v,.12,1.)); C=mix(C,col,a); A=max(A,a); } }
  return vec4(C/max(A,.001)*step(.001,A),A*smoothstep(1.,.94,abs(y))); }
