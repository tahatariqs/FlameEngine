// Branching lightning crawling out from a middle: cracks of light on the floor, a strike seen from above, a shattered shield.
uniform float arms; // = 9.0
uniform float jag; // = 1.0
uniform float thick; // = 1.0
uniform float glow; // = 1.0
vec2 kink(vec2 p){ vec2 i=floor(p),f=fract(p); return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+vec2(1,1)),f.x),f.y)-.5; } // straight pieces between random points: that is what makes it lightning and not a river
float strand(vec2 p,vec2 a,vec2 b,float w){ float t; float x=segment(p,a,b,t); float ww=w*thick*(1.-.80*t); return 1.5*smoothstep(ww*1.5,ww*.35,x)+glow*(.60*exp(-x/(ww*2.6))+.12*exp(-x/(ww*12.))); }
vec2 dir(float a){return vec2(cos(a),sin(a));}
float ink(vec2 uv, vec2 p){
  float r=length(p); float k=smoothstep(.0,.16,r); vec2 q=p+jag*k*(.150*kink(p*5.)+.080*kink(p*12.+7.)+.034*kink(p*27.+3.)); float v=0.; int n=int(arms);
  for(int i=0;i<n;i++){ float f=float(i); float a=(f+hash(f*3.+1.)*.75)/arms*TAU; float reach=mix(.50,.92,hash(f*7.+2.)); float w=mix(.0055,.0115,hash(f*5.)); vec2 e=dir(a)*reach; v+=strand(q,vec2(0),e,w);
    for(int j=0;j<4;j++){ float g=f*4.+float(j)+31.; float at=mix(.18,.80,(float(j)+hash(g*3.))/4.); vec2 s=e*at; float side=mod(float(j)+f,2.)<1.?-1.:1.; float b=a+side*mix(.35,.95,hash(g*9.)); vec2 m=s+dir(b)*mix(.10,.34,hash(g*5.))*(1.15-at*.6); v+=.8*strand(q,s,m,w*.55);
      vec2 c=mix(s,m,.45); v+=.55*strand(q,c,c+dir(b-side*mix(.4,1.1,hash(g*2.)))*length(m-s)*.6,w*.34); } }
  v+=.9*exp(-r/.030)+.25*exp(-r/.12); return v*disc(p);
}
