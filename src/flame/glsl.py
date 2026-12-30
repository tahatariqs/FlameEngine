"""Shader sources for the cinema renderer. Colours are authored display values and lit in linear light."""

NOISE = """
float h1(float n){return fract(sin(n)*43758.5453);}
float h2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*vn(p);p=mat2(1.6,1.2,-1.2,1.6)*p;a*=.5;}return s;}
float fbm3(vec2 p){float s=0.,a=.5;for(int i=0;i<3;i++){s+=a*vn(p);p=mat2(1.6,1.2,-1.2,1.6)*p;a*=.5;}return s;}
"""

COMMON = """#version 450
uniform mat4 u_vp; uniform vec3 u_eye; uniform float u_time; uniform vec4 u_clip;
uniform vec3 u_keyDir,u_keyCol,u_fillUp,u_fillDown,u_rimDir,u_rimCol,u_fogCol; uniform float u_fog,u_env;
uniform int u_nl; uniform vec4 u_lp[16]; uniform vec4 u_lc[16];
uniform vec3 u_skyTop,u_skyHor,u_skyGround,u_moonDir,u_moonCol,u_moonGlow,u_cloudCol,u_cloudLit; uniform float u_moonSize,u_stars,u_clouds,u_cloudT,u_cloudScale,u_horizonGlow,u_moonRim,u_moonHeat,u_painted;
uniform sampler2D u_shadow; uniform mat4 u_shadowVP; uniform int u_lampAt; uniform float u_shadowOn,u_beyond,u_lift,u_least,u_day;
vec3 lin(vec3 c){return pow(max(c,vec3(0)),vec3(2.2));}
"""

SKY = """
void clouds(float az,float h,out vec4 n,out float c3){
  vec2 p=vec2(az*3.2,h*7.5)*u_cloudScale; p.x+=u_cloudT; vec2 w=vec2(fbm3(p*1.1+9.),fbm3(p*1.1+31.)),q=p*vec2(1.,1.35)+w*1.15;
  n=vec4(fbm(q),fbm(q+vec2(-.10,.16)),fbm3(p*7.),fbm3(p*2.3+4.)); c3=fbm3(p*3.);
}
vec3 sky(vec3 d, float detail){
  float h=d.y; vec3 c=h>0.?mix(u_skyHor,u_skyTop,pow(clamp(h*1.6,0.,1.),.62)):mix(u_skyHor,u_skyGround,clamp(-h*6.,0.,1.));
  c+=u_skyHor*u_horizonGlow*exp(-abs(h)*26.);
  float md=dot(d,u_moonDir); vec3 q=d-u_moonDir*md; float cov=0.;
  if(u_moonSize>0.){
    float r=length(q)/u_moonSize; float disc=smoothstep(1.,.975,r)*step(0.,md);
    vec3 ax=normalize(cross(u_moonDir,vec3(0,1,0))),ay=cross(ax,u_moonDir); vec2 m=vec2(dot(q,ax),dot(q,ay))/u_moonSize;
    float mar=fbm(m*2.1+3.7)*.75+fbm(m*6.3)*.25; float pits=0.;
    for(int i=0;i<9;i++){vec2 cpos=(vec2(h1(float(i)*3.1),h1(float(i)*7.7))-.5)*1.6;float cr=.05+.13*h1(float(i)*1.9);float e=length(m-cpos)/cr;pits+=smoothstep(1.25,1.,e)*(smoothstep(.7,1.,e)*.35-.13);}
    float lum=mix(.42,1.12,smoothstep(.34,.62,mar))+pits; vec3 mc=u_moonCol*lum*(1.-.22*r*r);
    if(u_painted>.5){ float tone=smoothstep(.40,.42,mar)*.34+smoothstep(.50,.52,mar)*.33+smoothstep(.60,.62,mar)*.33; mc=u_moonCol*mix(.55,1.25,tone)*(1.+.25*r*r); }
    mc+=u_moonGlow*u_moonRim*(smoothstep(.55,1.,r)*.8+smoothstep(.90,.985,r)*2.2);
    c+=u_moonGlow*(exp(-max(r-1.,0.)*1.5)*.55+exp(-max(r-1.,0.)*.42)*.22+u_moonHeat*(exp(-max(r-1.,0.)*7.)*1.6+exp(-max(r-1.,0.)*2.4)*.5))*step(0.,md);
    c=mix(c,mc,disc); cov=disc;
  }
  if(u_stars>0.&&h>0.&&cov<.5){vec2 s=vec2(atan(d.x,-d.z)*60.,h*70.);vec2 i=floor(s);float r=h2(i);if(r>.985){vec2 o=vec2(h2(i+3.1),h2(i+7.7))*.7+.15;float f=length(fract(s)-o);c+=vec3(.8,.9,1.)*smoothstep(.16,.0,f)*u_stars*(r-.985)*66.*smoothstep(0.,.2,h);}}
  if(u_clouds>0.&&h>.005){
    float az=atan(d.x,-d.z); vec4 cn; float c3; clouds(az,h,cn,c3); float back2=smoothstep(2.35,3.14159,az);
    if(back2>0.){ vec4 e; float e3; clouds(az-6.28318531,h,e,e3); float k=1./sqrt(back2*back2+(1.-back2)*(1.-back2)); cn=(mix(cn,e,back2)-.48)*k+.48; c3=(mix(c3,e3,back2)-.48)*k+.48; } // the sky closes behind you: its last part turns into its first
    float n=cn.x; float cut=1.-u_clouds; float a=smoothstep(cut-.05,cut+.10,n);
    float n2=cn.y; float edge=clamp((n-n2)*5.,0.,1.);
    float back=exp(-max(length(q)/max(u_moonSize,.01)-1.,0.)*.55);
    vec3 cc=mix(u_cloudCol,u_cloudLit,edge*(.25+.9*back))*(.75+.5*c3);
    if(u_painted>.5){ // torn shapes with hard edges and four flat tones, like a brush laid them down
      float m=n+.10*(cn.z-.5); a=smoothstep(cut-.004,cut+.010,m); float g=(m-cut)*6.+edge*1.6+.5*(cn.w-.5); float q=smoothstep(.20,.23,g)*.30+smoothstep(.55,.58,g)*.30+smoothstep(.95,.98,g)*.40;
      cc=mix(u_cloudLit*(.10+.55*back)+u_cloudCol*.9,u_cloudCol,q)*(1.+.9*back*(1.-smoothstep(.0,.30,g))); a*=.97; }
    c=mix(c,cc,a*(.86-.34*cov)*smoothstep(.0,.06,h));
  }
  return c;
}
"""

LIGHT = """
float g_least=0.; /* how much of the main light somebody who acts gets even in the shadow of leaves */
float lift(vec3 N){ return .05+u_lift*(1.-clamp(dot(N,u_keyDir),0.,1.)); } /* what the light only grazes is asked a little further out, or its own shadow lies on it in stripes */
float shade(vec3 wp){
  if(u_shadowOn<.5)return 1.; vec4 q=u_shadowVP*vec4(wp,1); vec3 s=q.xyz/q.w*.5+.5; if(any(lessThan(s,vec3(0)))||any(greaterThan(s,vec3(1))))return u_beyond;
  float t=1./2048.,r=0.; for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)r+=step(s.z-.0016,texture(u_shadow,(s.xy+vec2(x,y)*t*1.4)*vec2(1.,2048./3412.)).r); vec2 e=abs(s.xy-.5)*2.; return mix(r/9.,u_beyond,smoothstep(.78,.98,max(e.x,e.y))); /* no hard line where the map ends */
}
float behind(int i,vec3 wp,vec3 N){ // does something stand between this place and the lamp that throws shadows
  if(i!=u_lampAt)return 1.; vec3 d=wp+N*.05-u_lp[i].xyz,a=abs(d); float m=max(a.x,max(a.y,a.z)); if(m<.27)return 1.; int f; vec2 q; if(a.x>=m){f=d.x>0.?0:1;q=d.zy;}else if(a.y>=m){f=d.y>0.?2:3;q=d.xz;}else{f=d.z>0.?4:5;q=d.xy;}
  vec2 c=(q/m*.5+.5)*682.; float R=u_lp[i].w,w=m*.975-.07,z=((R+.25)*w-.5*R)/((R-.25)*w)*.5+.5,r=0.; vec2 o=vec2(float(f%3)*682.,2048.+float(f/3)*682.);
  for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)r+=step(z,texture(u_shadow,(o+clamp(c+vec2(x,y)*1.3,1.,681.))/vec2(2048.,3412.)).r); return r/9.; }
struct Lit{vec3 d;vec3 s;};
Lit light(vec3 wp,vec3 N,vec3 V,float gloss,float wrap){
  Lit o; float sh=max(g_least,shade(wp+N*lift(N))); float nl=clamp((dot(N,u_keyDir)+wrap)/(1.+wrap),0.,1.)*sh;
  o.d=u_keyCol*nl+mix(u_fillDown,u_fillUp,N.y*.5+.5); vec3 H=normalize(u_keyDir+V); float pw=mix(8.,160.,gloss*gloss);
  o.s=u_keyCol*pow(max(dot(N,H),0.),pw)*nl*(.3+3.*gloss);
  float rm=pow(1.-clamp(dot(N,V),0.,1.),2.6)*smoothstep(-.2,.7,dot(N,u_rimDir)); o.d+=u_rimCol*rm;
  for(int i=0;i<u_nl;i++){vec3 L=u_lp[i].xyz-wp;float d=length(L),R=u_lp[i].w;if(d>=R)continue;L/=max(d,1e-3);float a=1.-d/R;a=a*a;float n=max((dot(N,L)+wrap)/(1.+wrap),0.); a*=behind(i,wp,N);
    o.d+=u_lc[i].rgb*a*n;o.s+=u_lc[i].rgb*a*pow(max(dot(N,normalize(L+V+1e-5)),0.),pw)*(.3+2.*gloss);}
  return o;
}
vec3 fogged(vec3 c,vec3 wp){float d=length(wp-u_eye);return mix(c,u_fogCol,1.-exp(-d*u_fog));}
"""

MESH_VS = COMMON + """
in vec3 in_pos; in vec3 in_nrm; in vec2 in_uv; in float in_rest; in vec3 in_edge;
in vec4 i0; in vec4 i1; in vec4 i2; in vec4 i_col; in vec4 i_par;
out vec3 wp; out vec3 nr; out vec2 uv; out vec3 lp; flat out vec4 col; flat out vec4 par; out vec3 ln; out float rest; out vec3 ed; flat out vec3 big;
void main(){ rest=in_rest; ed=in_edge*(length(i0.xyz)+length(i1.xyz)+length(i2.xyz))/3.; vec4 p=vec4(in_pos,1); wp=vec3(dot(i0,p),dot(i1,p),dot(i2,p)); if(i_par.y>16.5&&i_par.y<17.5){float h=max(in_pos.y,0.)*length(i1.xyz);wp.xz+=vec2(sin(u_time*1.9+wp.x*.35+wp.z*.21),cos(u_time*1.4+wp.z*.3))*.10*h*h;} /* grass sways */ mat3 m=transpose(mat3(i0.xyz,i1.xyz,i2.xyz));
  vec3 c0=cross(m[1],m[2]),c1=cross(m[2],m[0]),c2=cross(m[0],m[1]); nr=mat3(c0,c1,c2)*in_nrm*sign(dot(m[0],c0)); ln=in_nrm;
  uv=in_uv; big=vec3(length(m[0]),length(m[1]),length(m[2])); lp=in_pos*big; col=i_col; par=i_par; gl_Position=u_vp*vec4(wp,1); }
"""

# par: x emissive strength, y material, z seed, w alpha-mode (0 opaque, 1 blended skin, 2 additive skin)
MESH_FS = COMMON + NOISE + SKY + LIGHT + """
in vec3 wp; in vec3 nr; in vec2 uv; in vec3 lp; flat in vec4 col; flat in vec4 par; in vec3 ln; in float rest; in vec3 ed; flat in vec3 big; out vec4 o;
uniform float u_ink,u_dark; uniform vec4 u_edgeCol; uniform float u_edgeW; uniform vec3 u_hot;
uniform sampler2D u_skin; uniform int u_hasSkin; uniform vec2 u_scroll; uniform vec3 u_cell; uniform vec4 u_pulse; uniform vec3 u_pulseCol; uniform float u_pulseOn;
float tri(vec3 p,vec3 n,float k){vec3 a=abs(n);a/=a.x+a.y+a.z;return fbm(p.yz*k+5.)*a.x+fbm(p.xz*k+11.)*a.y+fbm(p.xy*k)*a.z;}
vec3 burn(vec3 c,float k){float m=max(c.r,max(c.g,c.b))+1e-4;return pow(c/m,vec3(1./(1.+k)))*m;} // hotter keeps its hue but walks toward white
vec3 ignite(vec3 c){float m=min(c.r,min(c.g,c.b));return c*(1.+2.6*m*m);} // painted white is the hottest part of glowing art, so it blooms first
vec3 edges(vec3 tint){ if(u_edgeCol.a<=0.)return vec3(0); float e=max(min(ed.x,min(ed.y,ed.z)),0.); float w=max(u_edgeW,1e-4),px=length(vec2(dFdx(e),dFdy(e)))+1e-5; float thin=clamp(w/px,0.,1.); /* a line thinner than a pixel dims, it does not sparkle */ return burn(u_edgeCol.rgb,1.2)*u_edgeCol.a*(1.5*thin*smoothstep(max(w,px),max(w,px)*.25,e))+u_edgeCol.rgb*tint/(max(tint.r,max(tint.g,tint.b))+.02)*u_edgeCol.a*thin*(.42*exp(-e/(w*3.2))+.012); }
// a cut stone you can look into: every facet keeps its own depth of colour, two layers of folded planes catch the light inside, rims gather it
vec4 crystal(vec3 N,vec3 V,vec3 tint,float seed){
  float nv=abs(dot(N,V)),fr=pow(max(1.-nv,0.),2.4),fid=h1(floor(dot(ln,vec3(31,57,13))*21.)+seed*3.7); vec3 T=refract(-V,N,.62); float lit=0.,ve=0.;
  for(int i=0;i<2;i++){ float a=float(i)+fid*9.,k=(.13+.10*float(i)); vec3 q=lp+T*(2.2+3.*float(i)); float id=0.,g=1.;
    for(int j=0;j<3;j++){ float b=a*5.+float(j); vec3 D=normalize(vec3(h1(b*3.7+seed)-.5,(h1(b*5.1+seed)-.5)*.7,h1(b*9.3+seed)-.5)); float x=dot(q,D)*k*(1.+.5*float(j))+h1(b)*4.; float f=fract(x); id+=floor(x)*(1.7+3.1*float(j)); if(j==0)g=f; float w=fwidth(x)*1.1+.006; ve=max(ve,smoothstep(w,0.,min(f,1.-f))*(j==0?1.:.35)); }
    float l=h1(id+a); lit+=l*l*l*(.35+1.1*g)*(i==0?1.:.7); }
  vec3 deep=tint*tint*.16+tint*.035; vec3 R=reflect(-V,N); float key=smoothstep(.72,.97,dot(R,normalize(u_keyDir+vec3(0,.2,0))))+.6*smoothstep(.88,.985,dot(R,normalize(vec3(-.7,.35,.5))));
  vec3 c=deep*(.5+1.6*fid)+tint*(.95*lit*(.35+.9*fid))+burn(tint,1.6)*(.55*ve*(.15+lit)+.9*fr*(.3+.7*fid))+mix(tint,vec3(1),.6)*key*u_env*.9+sky(R,0.)*(.05+.5*fr);
  Lit L=light(wp,N,V,.9,.5); c+=tint*L.d*.13*(.3+fid)+L.s*.3; return vec4(c,clamp(.74+.4*fr+.3*ve+.25*lit,0.,1.)); }
vec3 bumped(vec3 N,float h,float k){ // a height painted on a surface tilts the light on it
  vec3 a=dFdx(wp),b=dFdy(wp); float x=dFdx(h),y=dFdy(h); vec3 r1=cross(b,N),r2=cross(N,a); float d=dot(a,r1); vec3 g=sign(d)*(x*r1+y*r2); return normalize(abs(d)*N-k*g+N*1e-9); }
vec2 faceOf(vec3 p,vec3 n){vec3 a=abs(n);return a.x>a.y&&a.x>a.z?p.zy:a.y>a.z?p.xz:p.xy;}
// what things are made of, worked out per pixel: 8 planks, 9 cloth, 10 carpet, 11 bark, 12 forest floor, 13 skin, 14 hair, 15 leaves, 16 plaster or paint, 17 grass, 18 the land behind a train's window
float seen(float f,float px){return smoothstep(.55,.12,f*px);} // detail of f waves a stud fades out where a pixel is too big for it
float lit_window=0.,warm_window=0.;
void made(int mat,float seed,inout vec3 base,inout vec3 N,inout float gloss){
  vec2 q=faceOf(lp,ln); float px=max(length(dFdx(lp)),length(dFdy(lp)))+1e-5;
  if(mat==8){ vec3 a=abs(ln); vec2 s=a.x>a.y&&a.x>a.z?big.zy:a.y>a.z?big.xz:big.xy; if(s.y>s.x)q=q.yx; bool one=abs(big.x-1.)+abs(big.y-1.)+abs(big.z-1.)<.01; /* a piece cut to size has no seams, its grain runs up */ if(one)q=a.y>.6?lp.xz:vec2(lp.y,lp.x+lp.z); q+=seed*vec2(3.7,0.); float w=one?1e3:1.15,row=floor(q.y/w),r=h1(row*7.3+seed*13.+floor(dot(ln,vec3(3,5,7))+.5)),f=fract(q.y/w);
    float cut=one?.5:fract(q.x/9.+r*5.),gap=min(min(f,1.-f)*w,min(cut,1.-cut)*9.); float wave=fbm3(vec2(q.x*.22,q.y*.9)+r*9.),k=seen(9.,px),grain=mix(.5,fbm(vec2(q.x*.55+r*20.,(q.y+wave*.55)*9.)),k),ring=mix(.5,sin((q.y+wave*1.3)*22.+r*30.)*.5+.5,seen(5.,px));
    float g=mix(.9,smoothstep(.0,.05,gap),seen(4.,px)); base*=(.62+.50*r)*(.70+.50*grain+.16*ring)*mix(.30,1.,g); N=bumped(N,g*.03+grain*.010*k,1.); gloss=.55-.3*grain; }
  else if(mat==9){ float fold=fbm3(vec2(q.x*1.5+seed,q.y*.55)*1.3),wash=mix(.5,fbm3(vec2(q.x*5.+q.y*2.+seed,q.y*3.4)),seen(5.,px)); base*=.66+.60*fold+.10*wash; gloss=.08; }
  else if(mat==10){ vec2 c=vec2(q.x/3.2,q.y/3.2); vec2 f=fract(c)-.5; float d=abs(f.x)+abs(f.y),r=length(f),e=px/3.2; float dia=smoothstep(.030+e,.012,abs(d-.40)),in1=smoothstep(.024+e,.010,abs(d-.29)),dot_=smoothstep(.15+e,.13-e,r)*(.4+.6*smoothstep(-.2,.2,cos(atan(f.y,f.x)*8.)));
    float k=seen(14.,px),fib=mix(.5,fbm(q*16.),k); float pat=clamp(dia+in1*.6+dot_*.8,0.,1.); base=mix(base,mix(base*2.1,vec3(.55,.36,.12),.45),pat*.55)*(.65+.70*fib); base*=.80+.4*fbm3(q*.5); gloss=.02; }
  else if(mat==11){ float a=atan(ln.z,ln.x),R=.25*(big.x+big.z); vec2 b=vec2(a*max(1.,floor(R*2.2+.5)),lp.y*.36+seed*9.); float w=fbm3(b*vec2(.7,1.3)+3.); float r1=1.-abs(sin(b.x*1.5+w*5.+sin(b.y*2.1)*.9)),n=mix(.5,fbm(vec2(b.x*2.,b.y*3.)+w*2.),seen(3.,px)),deep=smoothstep(.10,.90,r1*.65+n*.55);
    base*=.30+1.0*deep*(.6+.6*n); float moss=smoothstep(.52,.70,fbm3(vec2(a*1.3,lp.y*.16)+seed*4.)+.18*smoothstep(8.,0.,wp.y)); base=mix(base,vec3(.045,.085,.03)*(.5+n),moss*.75); N=bumped(N,deep*.16*seen(1.6,px),1.); gloss=.10; }
  else if(mat==12){ vec2 w=wp.xz; float qx=max(length(dFdx(w)),length(dFdy(w))); float n=fbm3(w*.16),m=fbm3(w*.9+7.),f=mix(.5,fbm3(w*4.7),seen(5.,qx)); base*=.40+.95*n; base=mix(base,vec3(.055,.038,.022)*(1.+m),smoothstep(.46,.66,m)*.85); base*=.62+.75*f; float k=seen(1.4,qx);
    if(k>0.)for(int i=0;i<2;i++){ vec2 g=w*(1.1+.7*float(i))+float(i)*17.,c=floor(g),e=fract(g)-.5; float r=h2(c),t=r*6.283; e-=vec2(h2(c+3.)-.5,h2(c+5.)-.5)*.5; e=mat2(cos(t),sin(t),-sin(t),cos(t))*e; float leaf=length(e*vec2(1.,2.3+.8*r)); float a=smoothstep(.24+qx,.20-qx,leaf)*step(.45,r); base=mix(base,mix(vec3(.12,.055,.016),vec3(.075,.07,.022),h2(c+9.))*(.7+.8*smoothstep(.0,.06+qx,abs(e.y))),a*.8*k); }
    N=normalize(N+vec3(fbm3(w*.7+3.)-.5,0.,fbm3(w*.7+23.)-.5)*.45); gloss=.10; }
  else if(mat==14){ float s=mix(.5,fbm3(vec2(q.x*7.+seed,q.y*.7)),seen(7.,px)); base*=.62+.75*s; gloss=.45; }
  else if(mat==15){ float n=fbm3(lp.xz*1.6+lp.y*1.1+seed*5.),f=mix(.5,fbm3(lp.xy*4.+lp.z*3.7),seen(4.,px)); base*=.35+.75*n+.55*f; N=normalize(N+(vec3(f,n,1.-f)-.5)*1.1); gloss=.1; }
  else if(mat==17){ base*=(.22+.95*uv.y)*(.75+.5*fbm3(wp.xz*.3)); base+=base*vec3(1.1,1.,.3)*pow(max(dot(-normalize(u_eye-wp),u_keyDir),0.),2.)*uv.y; gloss=.12; }
  else if(mat==19){ float n=mix(.5,fbm3(q*7.+seed*3.),seen(7.,px)),f=mix(.5,fbm3(q*19.),seen(19.,px)); base*=.78+.44*n; N=bumped(N,(n*.05+f*.012),1.); gloss=.96; } // raw flesh
  else if(mat==21||mat==22){ // the front of a house: shops along the street, over them rows of windows in walls of plaster or brick, some lit from inside at night
    if(abs(ln.y)<.5){ float hs=h1(seed*3.7+1.),px2=max(fwidth(q.x),fwidth(q.y)),y=wp.y; float wall=.74+.32*fbm3(q*.35+seed*9.)+.18*(mix(.5,fbm3(q*5.),seen(5.,px))-.5)-.25*smoothstep(.0,.35,fbm3(vec2(q.x*2.1,q.y*.08)+seed)-.55); vec3 b=base*wall;
      if(y>12.){ // the floors with people in them; every house has its own kind of window
        vec2 s=hs<.33?vec2(5.6,6.2):hs<.66?vec2(7.6,6.2):vec2(4.4,6.2),g=vec2(q.x,y-12.),c=floor(g/s),f=fract(g/s); float w=hs<.33?.24:hs<.66?.13:.27; vec2 m=vec2(min(f.x-w,1.-w-f.x)*s.x,min(f.y-.20,.80-f.y)*s.y); float e=min(m.x,m.y),in1=smoothstep(-px2,px2,e),r=h2(c+seed*17.),r2=h2(c*1.7+seed*5.);
        if(mat==22){ vec2 k=vec2(q.x/.9+.5*mod(floor(q.y/.34),2.),q.y/.34),fk=fract(k); float mo=smoothstep(.0,.10,min(min(fk.x,1.-fk.x)*2.6,min(fk.y,1.-fk.y))); b*=mix(1.,mix(.72,.90+.22*h2(floor(k)),mo),seen(1.6,px)); }
        float band=smoothstep(.30+px2,.30-px2,abs(g.y-s.y*floor(g.y/s.y+.5))); b*=1.+.16*band*step(hs,.75); b*=1.-.40*smoothstep(.55,.0,abs(g.y-s.y*floor(g.y/s.y+.5)+.55))*step(hs,.75); // a ledge under every floor and its shadow
        float sill=smoothstep(px2,-px2,max(abs(f.x-.5)*s.x-(.5-w)*s.x-.22,abs((f.y-.20)*s.y+.10)-.13)); b=mix(b,base*1.22,sill); b*=1.-.45*smoothstep(.9,.0,(.20-f.y)*s.y-.2)*step(f.y,.18)*step(abs(f.x-.5),.5-w+.02); b*=1.-.22*smoothstep(1.4,.0,(.2-f.y)*s.y)*step(f.y,.19)*step(abs(f.x-.5),.42-w)*fbm3(vec2(q.x*3.,q.y*.2)); // the sill, its shadow, what the rain left under it
        float bars=hs<.66?2.:1.,fx=(f.x-w)/(1.-2.*w); float frame=in1*(1.-(1.-smoothstep(.17+px2,.17-px2,e))*(1.-smoothstep(.08+px2,.08-px2,abs(fract(fx*bars+.5*step(bars,1.5))-.5*step(1.5,bars)-(bars>1.5?.0:.5))*s.x*(1.-2.*w)/bars))*(1.-smoothstep(.08+px2,.08-px2,abs(f.y-.5)*s.y)));
        float deep=smoothstep(.0,.55,min((f.x-w)*s.x,(.80-f.y)*s.y)); vec3 V0=normalize(u_eye-wp),R0=reflect(-V0,N); float town=smoothstep(.0,.12,R0.y-.16-.12*h1(floor(R0.x*9.+wp.x*.02)+3.)); vec3 mirror=mix(base*.22+vec3(.03),sky(normalize(vec3(R0.x+.06*(r-.5),abs(R0.y)+.02,R0.z+.06*(r2-.5))),0.),town);
        vec3 room=vec3(.020,.024,.030)*(.6+.8*fbm3(g*.8+r*9.)); float blind=step(.55,r2)*step(.80-(.10+.45*r)*.6,f.y),cloth=step(r2,.30)*smoothstep(.30,.22,min(fx,1.-fx)+.05*sin(q.x*9.)*.3); room=mix(room,vec3(.42,.39,.34)*(.75+.25*sin(g.y*22.)*seen(4.,px)),blind); room=mix(room,vec3(.36,.30,.26)*(.7+.3*sin(q.x*17.)*seen(3.,px)),cloth*(1.-blind));
        float fr=.10+.90*pow(1.-clamp(abs(dot(N,V0)),0.,1.),4.); vec3 glass=mix(room*(.35+.65*deep),mirror,clamp(fr*1.7,.18,.85)); base=mix(mix(b,glass,in1),hs<.5?vec3(.52,.50,.47):vec3(.055,.055,.06),frame); base*=mix(1.,.55+.45*deep,in1*(1.-frame)*.6);
        float box=step(.80,h2(c+seed*29.+3.))*smoothstep(px2,-px2,max(abs((f.x-.5)*s.x)-.75,abs((f.y-.06)*s.y)-.42)); base=mix(base,vec3(.50,.49,.46)*(.55+.45*step(.35,fract((f.y*s.y)*4.))),box*(1.-in1)); // an air conditioner here and there
        gloss=mix(.10,.85,in1*(1.-frame)); lit_window=in1*(1.-frame)*step(.66,r)*(.35+.65*h2(c+5.))*(.5+.6*fbm3(g*.9+r*40.))*(.35+.65*deep)*(1.-.6*blind); warm_window=h2(c+11.); }
      else { // shops: glass from the pavement up, a door, a board with the shop's own colours over it
        float s=9.5+4.*hs,c=floor(q.x/s),f=fract(q.x/s)*s,r=h2(vec2(c,seed*31.)),r2=h2(vec2(c+7.,seed*13.)); vec3 own=.5+.5*cos(6.283*(r+vec3(0.,.33,.67))); own=mix(vec3(dot(own,vec3(.33))),own,.44)*mix(.08,.34,r2);
        float pier=min(f,s-f)-.55,board=smoothstep(px2,-px2,max(abs(y-9.7)-1.05,-pier)),e=min(pier,min(y-1.15,8.35-y)),in1=smoothstep(-px2,px2,e); bool shut=r2>.82; float door=smoothstep(px2,-px2,abs(f-s*.5)-1.55),panes=min(abs(f-s*.5)-1.55,min(abs(f-s*.27),abs(f-s*.73)));
        float frame=in1*(1.-smoothstep(.09-px2,.09+px2,abs(panes)))+in1*smoothstep(.12+px2,.12-px2,abs(y-7.)); frame=clamp(frame+in1*door*smoothstep(.08+px2,.08-px2,abs(f-s*.5)),0.,1.);
        vec3 V0=normalize(u_eye-wp),R0=reflect(-V0,N); float fr=.08+.92*pow(1.-clamp(abs(dot(N,V0)),0.,1.),4.); vec2 in2=vec2(f+V0.z*0.,y)+(V0.xy/max(abs(dot(N,V0)),.25))*vec2(-1.2,-.5); float rows=2.3,ry=in2.y/rows,wide2=1.1+1.9*h2(vec2(floor(ry),r*31.)),gx=in2.x*wide2; float thing=h2(vec2(floor(gx),floor(ry))+r*9.),tall=.18+.55*thing*step(.30,h2(vec2(floor(gx)+7.,floor(ry))+r)); /* things of every height and width on two or three shelves, not a wall of tiles */
        float shelf=.45*smoothstep(.07,.0,abs(fract(ry)-.05))+.85*smoothstep(px2+.04,-px2,abs(fract(gx)-.5)-.40)*smoothstep(px2+.05,-px2,fract(ry)-tall)*step(in2.y,6.4)*(.5+.5*h2(vec2(floor(gx)+3.,floor(ry))));
        vec3 goods=mix(vec3(.5),.5+.5*cos(6.283*(thing*7.+vec3(0.,.33,.67))),.55)*vec3(.13,.12,.10)*shelf+vec3(.030,.028,.026)*(.6+.8*fbm3(in2*.4+r*9.)); float town=smoothstep(.0,.10,R0.y-.10-.10*h1(floor(R0.x*7.+wp.x*.03)+3.)); vec3 seenIn=mix(base*.10+vec3(.035,.038,.042)*(.7+.6*fbm3(vec2(q.x*.35+wp.z*.1,y*.5)+r*7.)),sky(normalize(vec3(R0.x,abs(R0.y)+.05,R0.z)),0.)*.7,town); vec3 glass=mix(goods*mix(.22,1.6,u_dark),seenIn,clamp(fr*1.7,mix(.62,.34,u_dark),.88)); if(shut){ glass=vec3(.30,.31,.32)*(.6+.4*smoothstep(.0,.35,fract(y*2.6))); frame*=.0; }
        b*=.92; if(y<1.15)b*=.62; base=mix(b,glass,in1); base=mix(base,mix(vec3(.030,.029,.028),own*.14,.35),frame); vec3 sign=own; float lt=f*2.7,li=h1(floor(lt)+r*50.); float mark=smoothstep(.33+px2,.33-px2,abs(y-9.7))*step(s*(.18+.2*r2),min(f,s-f)); vec2 lp2=vec2(fract(lt)-.5,(y-9.7)*1.5); float word=step(.16,li)*step(abs(lp2.x),.34)*clamp(step(abs(abs(lp2.x)-.25),.085)*step(.35,fract(li*7.))+step(abs(lp2.x),.09)*step(fract(li*7.),.35)+step(abs(abs(lp2.y)-.40),.09)*step(.4,fract(li*13.))+step(abs(lp2.y),.08),0.,1.); sign*=.75+.35*smoothstep(-1.,1.,y-9.7); sign=mix(sign,mix(vec3(.62),own.zxy*1.6,r),mark*word*seen(3.4,px)*.85); base=mix(base,sign,board);
        gloss=mix(.12,shut?.25:.9,in1*(1.-frame)); lit_window=shut?0.:in1*(1.-frame)*(.21+.20*shelf)*(.45+.75*smoothstep(1.,8.,y))*(.7+.6*fbm3(in2*.5+r*11.))*u_dark*u_dark+board*mark*word*.8; warm_window=r; } } }
  else if(mat==23&&abs(ln.y)<.5){ // a bank's wall of deposit boxes: steel doors in a frame, two locks and a number plate on each
    vec2 s=vec2(2.5,1.25),c=floor(q/s),f=fract(q/s)*s; if(h2(floor(c/vec2(4.,8.))+seed*3.)>.62){ s=vec2(2.5,2.5); c=floor(q/s)+91.; f=fract(q/s)*s; } vec2 m=min(f,s-f); float px2=max(fwidth(q.x),fwidth(q.y)),e=min(m.x,m.y),r=h2(c+seed*7.),leaf=smoothstep(.05,.05+px2+.02,e),edge=smoothstep(.05,.13,e);
    float brush=mix(.5,fbm3(vec2(q.x*.8,q.y*34.)+r*40.),seen(30.,px)); vec2 l1=f-vec2(s.x*.30,s.y*.42),l2=f-vec2(s.x*.42,s.y*.42); float lock=smoothstep(.13+px2,.13-px2,min(length(l1),length(l2))),hole=smoothstep(.045+px2,.045-px2,min(length(l1*vec2(2.2,1.)),length(l2*vec2(2.2,1.)))); vec2 pl=abs(f-vec2(s.x*.72,s.y*.56))-vec2(.30,.13); float plate=smoothstep(px2,-px2,max(pl.x,pl.y));
    base*=(.80+.26*r)*(.80+.34*brush); base=mix(base,vec3(.30,.20,.075),plate*.8); base=mix(base,vec3(.42,.31,.13),lock); base=mix(base*.10,base,leaf)*(1.-.92*hole); N=bumped(N,edge*.05+lock*.03+brush*.002,1.); gloss=mix(.55,.8,max(lock,plate)); }
  else if(mat==26&&abs(ln.y)<.5){ // a brick wall: courses, joints that lie deeper, every brick burnt a little differently, soot and rain
    vec2 s=vec2(.98,.34),k=q/s; k.x+=.5*mod(floor(k.y),2.); vec2 c=floor(k),f=fract(k); float px2=max(fwidth(q.x),fwidth(q.y)),w=.026,e=min(min(f.x,1.-f.x)*s.x,min(f.y,1.-f.y)*s.y)-.014*fbm3(q*7.+c),in1=smoothstep(w-px2-.012,w+px2+.012,e),r1=h2(c+seed*7.),r2=h2(c+31.),g=mix(.5,fbm3(q*9.+c*3.),seen(9.,px)),wide=fbm3(q*.22+seed*5.);
    vec3 br=base*(.62+.55*r1)*(.72+.56*g); br=mix(br,br*vec3(.62,.60,.66),step(.86,r2)); br=mix(br,vec3(dot(br,vec3(.33)))*1.2,.25*r2); vec3 joint=vec3(.33,.31,.28)*(.55+.5*g); base=mix(joint,br,mix(.84,in1,seen(2.8,px))); base*=.72+.5*wide; base*=1.-.30*smoothstep(.45,.75,fbm3(vec2(q.x*1.1,q.y*.10)+seed*3.));
    N=bumped(N,(in1*.030+g*.010)*seen(2.4,px),1.); gloss=.14; }
  else if(mat==28&&abs(ln.y)<.5){ // the side of a container: pressed ribs, paint that has gone chalky, chips and rust that ran down from them, a scrape
    float s=1.15,x=q.x+seed*3.,f=abs(fract(x/s)-.5)*2.,px2=max(fwidth(q.x),fwidth(q.y)),rib=smoothstep(.36,.62,f); float n=fbm3(q*.5+seed*5.),g=mix(.5,fbm3(q*11.),seen(11.,px)),m=fbm3(q*2.6+seed*7.);
    float chip=smoothstep(.62,.66,m*.72+g*.30+.05*smoothstep(1.2,.0,q.y+big.y*.5)),run=smoothstep(.52,.78,fbm3(vec2(q.x*3.1,q.y*.22)+seed*4.)); base*=(.70+.30*n+.16*g)*mix(.80,1.06,rib); base=mix(base,vec3(dot(base,vec3(.33)))*1.25,.22*n); base=mix(base,vec3(.14,.058,.026),run*.38); base=mix(base,mix(vec3(.155,.062,.026),vec3(.055,.030,.020),g),chip);
    float sc=smoothstep(.030+px2,.0,abs(q.y+1.1+.12*sin(q.x*.7)+.05*fbm3(q*3.)))*step(.45,fbm3(vec2(q.x*.4,seed)))*seen(3.,px); base=mix(base,vec3(.42,.42,.41),sc*.6); N=bumped(N,rib*.16*seen(1.1,px)-chip*.012,1.); gloss=mix(.38,.10,max(chip,run*.6)); }
  else if(mat==27){ // concrete: cast in panels, pores, stains where the water runs
    vec2 s=abs(ln.y)<.5?vec2(8.,5.):vec2(6.,6.),k=(q+seed*3.)/s,f=min(fract(k),1.-fract(k))*s; float px2=max(fwidth(q.x),fwidth(q.y)),gap=smoothstep(.03+px2,.075+px2,min(f.x,f.y)),n=fbm3(q*.35+seed*9.),m=mix(.5,fbm3(q*3.1+4.),seen(3.,px)),g=mix(.5,fbm3(q*17.),seen(17.,px)); vec2 ho=abs(f-vec2(1.3,1.2)); float hole=smoothstep(.07+px2,.07-px2,length(ho))*step(abs(ln.y),.5);
    float big1=h2(floor(q*17.)+3.),pore=step(.86,big1)*smoothstep(.10+.28*fract(big1*31.),.04,length(fract(q*17.)-.5-.25*vec2(h2(floor(q*17.)+9.)-.5,h2(floor(q*17.)+21.)-.5)))*seen(17.,px)*smoothstep(.42,.62,fbm3(q*.8+seed)); base*=(.66+.36*n+.22*m+.16*g)*(1.-.35*pore)*mix(.45,1.,mix(1.,gap,seen(1.,px)))*(1.-.65*hole); base*=1.-.26*smoothstep(.42,.72,fbm3(vec2(q.x*.9,q.y*.07)+seed*7.))*step(abs(ln.y),.5);
    N=bumped(N,(gap*.05+g*.010-pore*.02-hole*.06)*seen(2.,px),1.); gloss=.20; }
  else if(mat==16){ float n=fbm3(q*.7+seed*3.),f=mix(.5,fbm3(q*5.),seen(5.,px)); base*=.80+.24*n+.12*f; gloss=.18; }
}
// 18, a window: what rushes by behind it. Five ridges at their true distances, so near things race and far ones hardly move
vec3 view(vec3 at,vec3 N,vec3 tint){
  vec3 d=normalize(at-u_eye); float into=max(-dot(d,N),.06),run=abs(N.x)>.5?u_time*62.:0.; vec3 T=abs(N.x)>.5?vec3(0,0,-1):vec3(1,0,0); vec3 c=sky(d,1.);
  float far[5]=float[5](520.,210.,92.,40.,13.); float sun=pow(max(dot(d,u_keyDir),0.),6.); vec3 warm=u_skyHor+u_keyCol*.22*sun;
  for(int i=0;i<5;i++){ float D=far[i]; vec3 p=at+d*(D/into); float u=dot(p,T)+run+float(i)*137.,h,px=D/into*.0016+62./48.*(i==4?.8:.35),a; float k=float(i);
    if(i==0)h=8.+95.*pow(fbm(vec2(u*.0062,3.)),1.5)+9.*fbm3(vec2(u*.05,9.));
    else if(i==1)h=-2.+34.*fbm3(vec2(u*.013,5.))+3.*fbm3(vec2(u*.3,1.));
    else { float w=i==2?7.:i==3?9.:26.; float n=u/w,cell=floor(n),f=abs(fract(n)-.5)*2.,r=h1(cell*3.7+k*11.),tall=(i==2?17.:i==3?19.:5.)*(.45+.75*r)*step(i==3?.45:i==4?.75:.0,h1(cell*9.1+k)); float saw=i==4?0.:.10*fract(p.y*.42+r); h=-5.5+3.5*fbm3(vec2(u*.05,k))+max(0.,tall*(1.-f*(1.05+saw))); }
    a=smoothstep(h+px*.6+.02,h-px*.6-.02,p.y); float haze=exp(-k*.72); vec3 q=mix(tint*mix(.05,.16,haze)+warm*.035,warm*.78+tint*.10,haze*.86); q*=.82+.36*fbm3(vec2(u*.11/(1.+k*.2),p.y*.16)); q+=u_keyCol*.05*(1.-haze)*smoothstep(3.,-.5,h-p.y);
    c=mix(c,q,a); }
  { vec3 p=at+d*(16./into); float u=dot(p,T)+run,f=fract(u/74.),s=(f-.5)*2.; for(int i=0;i<2;i++){ float y=12.5+float(i)*1.6-3.2*(1.-s*s),e=.05+16./into*.0014; c=mix(c,tint*.06,smoothstep(e*1.8,e*.4,abs(p.y-y))*.75); } c=mix(c,tint*.05,smoothstep(1.35,.25,min(f,1.-f)*74.)*step(p.y,15.)*.72); } // wires that dip from pole to pole
  vec2 g=vec2(dot(at,T),at.y); float gl=g.x*.55+g.y; c+=(u_keyCol*.05+.012)*(smoothstep(.02,.0,abs(fract(gl*.17)-.5)-.09)+.6*smoothstep(.02,.0,abs(fract(gl*.17+.22)-.5)-.02)); 
  if(u_day<1.){ float u=dot(at,T)+run*2.2,l=smoothstep(.10,.02,abs(fract(u/58.)-.5))*smoothstep(1.6,.2,abs(at.y-6.9)); vec3 rock=u_fillUp*(.10+.16*fbm3(vec2(u*.02,at.y*1.3))); c=mix(rock+vec3(1.,.55,.20)*l*2.4,c,u_day); } // in a tunnel: black rock, and its lamps that shoot past
  c+=u_fillUp*.6*pow(1.-into,4.); return c; }
vec3 inked(vec3 base,vec3 N,vec3 V,float gloss){ // light falls in flat steps, and the side away from the camera keeps a bright rim
  float sh=max(g_least,shade(wp+N*lift(N))),nl=dot(N,u_keyDir); float q=(smoothstep(-.02,.04,nl)*.55+smoothstep(.45,.52,nl)*.45)*sh; vec3 c=base*(mix(u_fillDown,u_fillUp,N.y*.5+.5)+u_keyCol*q);
  for(int i=0;i<u_nl;i++){vec3 D=u_lp[i].xyz-wp;float d=length(D),R=u_lp[i].w;if(d>=R)continue;float k=1.-d/R,f=max(dot(N,D/max(d,1e-3))*.75+.25,0.);k*=k;float z=k*f;z=.45*z+.55*k*(smoothstep(.22,.30,f)*.5+smoothstep(.62,.70,f)*.5);c+=(base+.015)*u_lc[i].rgb*z;}
  float g=1.-clamp(dot(N,V),0.,1.),toRim=smoothstep(-.10,.45,dot(N,u_rimDir)); c+=u_rimCol*smoothstep(.52,.64,g)*toRim*(.12+base*1.2);
  c+=u_keyCol*(.04+base)*smoothstep(.93,.95,dot(N,normalize(u_keyDir+V)))*sh*gloss*1.6; return c; }
void main(){
  int mat=int(par.y+.5);
#ifndef SOLID
  if(dot(u_clip.xyz,wp)<u_clip.w)discard;
  if(mat==25){ float x=abs(lp.x),e=big.x*.5; if(x>.05&&(fract(lp.z*3.4-x*2.2)>.62-.30*x/e||x>e*(.80+.20*sin(lp.z*31.))))discard; } // leaflets of a palm
  if(mat==17&&length(wp-u_eye)<2.6+1.2*h2(gl_FragCoord.xy))discard; // grass right before the lens gives way
#endif
  vec3 N=normalize(nr+1e-7),V=normalize(u_eye-wp); if(dot(N,V)<0.&&mat!=17&&mat!=15)N=-N; float seed=par.z; if(par.x<0.&&par.x>-.5)g_least=u_least;
  vec4 tx=u_hasSkin==1?texture(u_skin,u_cell.x>0.?clamp(uv,.01,.99)*u_cell.x+u_cell.yz:uv+u_scroll):vec4(1); vec3 base=lin(col.rgb); float gloss=.35,a=col.a; vec3 c;
#ifndef SOLID
  if(par.w>.5&&mat==2){ vec4 k=crystal(N,V,base*(.3+.7*lin(tx.rgb)*2.),seed); k.rgb+=base*abs(par.x)+edges(base); k.a*=a; o=vec4(fogged(k.rgb,wp)*k.a,k.a); return; }
  if(par.w>.5&&mat==24){ // a window: nearly nothing from the front, the sky in it from the side, a bright line where its edge catches the light
    float nv=abs(dot(N,V)),fr=pow(1.-nv,3.); vec3 R=reflect(-V,N); Lit L=light(wp,N,V,.95,.3); float sun=smoothstep(.90,.985,dot(R,normalize(u_keyDir)));
    float e=max(min(ed.x,min(ed.y,ed.z)),0.),line=u_edgeCol.a>0.?smoothstep(.05,.0,e):0.;
    vec3 k=sky(R,0.)*(.35+.65*fr)+base*L.d*.22+L.s*.6+mix(base,vec3(1),.6)*sun*1.6+base*line*(.35+L.d*.6); float al=clamp(.16+.62*fr+.55*sun+.5*line+max(par.x,0.)*.2,0.,.95)*a;
    o=vec4(fogged(k,wp)*al,al); return; }
  if(par.w>.5){ base*=lin(tx.rgb); a*=tx.a; if(a<.004)discard; vec3 e; if(par.w<1.5&&par.x<.002){Lit L=light(wp,N,V,.3,.6);e=base*L.d*1.0+L.s*.10;}else e=ignite(base)*(par.x<.002?1.:par.x);
    float add=par.w>1.5?1.:0.; e=fogged(e,wp); o=vec4(e*a,a*(1.-add)); return; }
#endif
  if(u_hasSkin==1)base*=lin(tx.rgb);
  if(mat==18){ o=vec4(view(wp,N,base),1.); return; }
  if(mat==7){ // molten: a crust that splits over something white hot
    float n=tri(lp*.9+seed*7.,ln,1.),n2=tri(lp*.9+seed*3.+vec3(0,-u_time*.12,0),ln,2.7),n3=tri(lp+seed,ln,6.5); float ridge=1.-abs(n2*2.-1.); float crack=smoothstep(.80,.97,ridge+.18*(n3-.5));
    float e=max(min(ed.x,min(ed.y,ed.z)),0.); float rim=exp(-e/max(u_edgeW*2.5,.05)); float heat=abs(par.x)*(.10+.75*smoothstep(.38,.72,n)*n3*1.6+1.5*crack+1.9*rim); Lit L=light(wp,N,V,.2,.2);
    c=base*L.d*.35+u_hot*heat; c=burn(c,clamp(heat*.35-.25,0.,1.6)); }
  else if(par.x>0.){ c=(u_hasSkin==1?ignite(base):base)*par.x; float f=pow(1.-clamp(dot(N,V),0.,1.),2.); c*=mix(1.,.72,f); }
  else if(mat==6){ // inked: light falls in flat steps, edges go dark, and the moonlit side keeps a bright rim
    float sh=max(g_least,shade(wp+N*lift(N))),nl=dot(N,u_keyDir); float q=(smoothstep(-.10,-.04,nl)*.40+smoothstep(.30,.36,nl)*.35+smoothstep(.70,.75,nl)*.35)*mix(.3,1.,sh);
    c=base*(mix(u_fillDown,u_fillUp,N.y*.5+.5)+u_keyCol*q);
    for(int i=0;i<u_nl;i++){vec3 D=u_lp[i].xyz-wp;float d=length(D),R=u_lp[i].w;if(d>=R)continue;float k=1.-d/R;k*=k*max(dot(N,D/max(d,1e-3))*.7+.3,0.);k=.35*k+.65*floor(k*4.+.5)/4.;c+=(base+.03)*u_lc[i].rgb*k;}
    float g=1.-clamp(dot(N,V),0.,1.),toRim=smoothstep(-.15,.35,dot(N,u_rimDir)); float rim=smoothstep(.60,.70,g)*toRim; c*=1.-.72*smoothstep(.78,.90,g)*(1.-toRim); c+=u_rimCol*rim*(.10+base*1.4);
    c+=u_keyCol*(.05+base)*smoothstep(.965,.975,dot(N,normalize(u_keyDir+V)))*sh*.9;
  }
  else {
    if(mat==1){ float n=tri(lp+seed*7.,ln,1.1),n2=tri(lp+seed*3.,ln,4.3); float q=u_hasSkin==1?.35:1.; base*=mix(1.,.55+.75*n+.45*(n2-.5),q); N=normalize(N+(vec3(n2,n,1.-n2)-.5)*.35); gloss=.16; }
    else if(mat==2){ gloss=.95; }
    else if(mat==3){ gloss=.8; }
    else if(mat==4){ float n=tri(lp+seed*7.,ln,.8); base*=.72+.55*n; gloss=.45; }
    else if(mat>7)made(mat,seed,base,N,gloss);
    Lit L=light(wp,N,V,gloss,mat==0||mat==13?.25:.08); float fr=pow(1.-clamp(dot(N,V),0.,1.),4.);
    if(lit_window>0.){ c=base*L.d+sky(reflect(-V,N),0.)*fr*.4+mix(vec3(1.,.62,.28),vec3(.75,.88,1.),step(.72,warm_window))*lit_window*u_dark*1.5; }
    else if(u_ink>0.&&mat!=2&&mat!=3){ vec3 k=inked(base,N,V,gloss); c=mix(base*L.d+L.s*(.2+base*.6),k,mat>7&&mat!=9&&mat<13?u_ink*.35:u_ink); }
    else if(mat==2){ // cut stone: painted depth behind a hard polished skin
      if(u_hasSkin==0||par.x!=0.){ c=crystal(N,V,base,seed).rgb; } else {
      vec3 T=refract(-V,N,.62); vec2 off=vec2(dot(T,normalize(cross(N,vec3(.2,1,.1)))),dot(T,vec3(0,1,0)))*.28;
      vec3 deep=u_hasSkin==1?lin(texture(u_skin,uv*.72+off+vec2(h1(floor(dot(ln,vec3(7,13,29))*9.+.5)),h1(floor(dot(ln,vec3(17,3,11))*9.+.5)))).rgb):vec3(.4);
      vec3 R=reflect(-V,N); float key=smoothstep(.55,.98,dot(R,normalize(vec3(.35,.75,.45))))+.7*smoothstep(.80,.97,dot(R,normalize(vec3(-.7,.35,.5))))+.5*smoothstep(.86,.99,dot(R,normalize(vec3(.1,-.4,.9))));
      float facet=.45+.55*h1(floor(dot(ln,vec3(31,57,13))*21.)+seed);
      c=lin(col.rgb)*deep*(.45+2.3*facet)*(.65+L.d*.75)+base*(.10+.55*pow(max(tx.r+tx.g-.9,0.),1.5))*(.5+L.d)+mix(lin(col.rgb)*1.6,vec3(1),.28)*key*u_env*(.35+1.1*dot(deep,vec3(.33)))+L.s*.35+sky(R,0.)*fr*.6; }
    } else { c=base*L.d+L.s*(mat==3?base*1.6:u_hasSkin==1?base*.6:vec3(.35)); vec3 R=reflect(-V,N); if(mat==3)c+=base*.16+base*(.25+.75*fr)*(u_env*(smoothstep(.2,.9,R.y)*.9+.35*smoothstep(.7,.95,dot(R,normalize(vec3(-.6,.2,.7)))))+sky(R,0.)*.5); else c+=sky(R,0.)*fr*gloss*.5; }
  }
  if(par.x<0.)c+=base*-par.x; // lit, with a little of its own light
  c+=edges(base)*(mat==1?.08+1.6*smoothstep(.50,.70,tri(lp*.8+seed*5.,ln,1.)):1.); // broken stone glows in places, a cut gem all along its edges
  if(u_pulseOn>.5){ float at=rest; float g=exp(-pow((at-u_pulse.x)/u_pulse.y,2.)); c+=u_pulseCol*g*u_pulse.z*(.05+2.3*dot(base,vec3(.3,.4,.3))); }
  o=vec4(fogged(c,wp)*a,a);
}
"""

# the same for what is solid all through: a pixel that never throws itself away need not be painted where something else stands in front
SOLID_FS = MESH_FS.replace("#version 450\n", "#version 450\n#define SOLID\nlayout(early_fragment_tests) in;\n", 1)

SHADOW_FS = "#version 450\nvoid main(){}"

SURF_VS = COMMON + """
in vec3 in_pos; in vec3 in_nrm; in vec2 in_uv; in float in_strain; out vec3 wp; out vec3 nr; out vec2 uv; out float st;
void main(){ wp=in_pos; nr=in_nrm; uv=in_uv; st=in_strain; gl_Position=u_vp*vec4(wp,1); }
"""

SURF_FS = COMMON + NOISE + SKY + LIGHT + """
in vec3 wp; in vec3 nr; in vec2 uv; in float st; out vec4 o;
uniform sampler2D u_paint,u_accent; uniform int u_hasAccent,u_np,u_me; uniform vec4 u_seed[14]; uniform vec2 u_stretch; uniform float u_rough,u_phase[10];
uniform vec3 u_col,u_accCol,u_rimC,u_edgeCol; uniform float u_accB,u_bright,u_flow,u_rimW,u_op,u_wear,u_edge,u_tension,u_glass,u_fold,u_burn; uniform vec2 u_accT,u_burnAt; uniform vec3 u_burnC;
float sn(vec2 p,int k){return(sin(23.*p.x+7.*p.y+u_phase[k])+.6*sin(41.*p.x-19.*p.y+u_phase[k+1])+.45*sin(5.*p.x+67.*p.y+u_phase[k+2])+.28*sin(97.*p.x+31.*p.y+u_phase[k+3])+.2*sin(-61.*p.x+113.*p.y+u_phase[k+4]))/2.5;}
void main(){
  if(dot(u_clip.xyz,wp)<u_clip.w)discard; float torn=1.;
  if(u_np>0&&u_me>=0){ vec2 w=uv+u_rough*vec2(sn(uv,0),sn(uv.yx,5)); float me=length((w-u_seed[u_me].xy)*u_stretch),other=1e9;
    for(int i=0;i<u_np;i++)if(i!=u_me)other=min(other,length((w-u_seed[i].xy)*u_stretch)); torn=(other-me)*.5; float th=0.;
    if(u_wear>0.){ float strands=vn(vec2(uv.x*5.+u_phase[0],uv.y*95.))*.6+vn(vec2(uv.x*17.,uv.y*31.))*.4; th=u_wear*u_seed[u_me].z*1.25*(.35+1.1*strands); }
    if(torn<=th)discard; torn-=th; }
  vec4 P=texture(u_paint,uv); if(P.a<(u_glass>0.?.06:.35))discard; float soft=u_glass>0.?smoothstep(.06,.75,P.a):1.;
  vec3 N=normalize(nr+1e-7),V=normalize(u_eye-wp); float face=dot(N,V); if(face<0.)N=-N; float graze=max(1.-abs(face),0.);
  vec3 fire=vec3(0); float gone=0.;
  if(u_burn>0.){ // a front of heat eats across it: white line, then the art turns to embers, then only strips are left, then nothing
    float n=vn(uv*vec2(7.,5.)+u_phase[0])*.6+vn(uv*vec2(19.,13.)+u_phase[1])*.28+vn(vec2(uv.x*4.,uv.y*60.))*.12; float d=length((uv-u_burnAt)*vec2(1.25,.8)); float b=u_burn*1.35-d*.95-n*.62+.10;
    float lum0=dot(P.rgb,vec3(.3,.5,.2)); vec3 hot=lin(u_burnC); vec3 em=hot*(.10+2.2*lum0*lum0)+mix(hot,vec3(1),.6)*2.0*smoothstep(.45,.9,lum0); gone=smoothstep(0.,.10,b); fire=em*gone+mix(hot,vec3(1),.75)*5.*exp(-abs(b)/.018);
    float eat=b-.50-.55*vn(vec2(uv.x*3.+u_phase[2],uv.y*17.)); if(eat>0.)discard; fire+=mix(hot,vec3(1),.5)*4.*exp(eat/.022)*step(.001,gone); }
  Lit L=light(wp,N,V,.55,.5); vec3 paint=lin(P.rgb*u_col);
  float lum=dot(paint,vec3(.3,.5,.2)); vec3 c=paint*(L.d*.9+.18)+paint*lum*2.6*u_bright; c+=L.s*(.15+paint*.7)*.55;
  c*=face<0.?.62:1.; c+=paint*pow(graze,3.)*1.6*u_bright;
  if(u_hasAccent==1){ vec4 A=texture(u_accent,vec2(uv.x*u_accT.x-u_flow,uv.y*u_accT.y)); c+=lin(A.rgb*u_accCol)*A.a*A.a*u_accB*(face<0.?.55:1.); }
  float eg=min(min(uv.x,1.-uv.x)*2.2,min(uv.y,1.-uv.y)); float fw=max(fwidth(eg),1e-5);
  if(u_rimW>0.){ float n=.4+.9*vn(vec2(uv.x*37.,uv.y*23.)); c+=lin(u_rimC)*smoothstep(u_rimW*n+fw,u_rimW*n*.2,eg)*2.2; }
  if(u_np>0&&u_me>=0&&u_edge>0.)c+=u_edgeCol*u_edge*(exp(-torn/.008)*5.+exp(-torn/.04)*.5);
  if(u_glass>0.){ // light runs along every fold where the sheet turns away from you, and you see through the flat parts
    float f3=pow(graze,3.),f8=pow(graze,9.); vec3 fc=lin(u_rimC); c=mix(c,paint*(.55+1.9*lum)*u_bright,u_glass)+fc*u_fold*(.42*f3*(.4+lum)+1.5*f8)+vec3(1)*u_fold*1.8*smoothstep(.90,.99,graze); float side=dot(N,normalize(u_eye*0.+vec3(.35,.8,.45))); c+=paint*u_glass*(smoothstep(.1,.9,side)*1.1-.25); }
  c=mix(c,fire+c*graze*graze*.4,gone)+(gone<1.?fire*(1.-gone):vec3(0));
  c+=u_accCol*u_accCol*min(st*st,.45)*2.4*step(.001,st)*pow(vn(uv*vec2(46,90)),1.5)*1.6;
  float al=mix(1.,clamp(.16+1.0*lum+.95*pow(graze,2.)+.5*gone,0.,1.),u_glass)*(u_glass>0.?u_op:1.); o=vec4(fogged(c,wp)*(u_glass>0.?u_op*soft:1.),al*soft);
}
"""

SPRITE_VS = COMMON + """
in vec3 in_pos; in vec2 in_uv; in vec4 in_col; in vec3 in_par; out vec2 uv; out vec4 col; flat out vec2 par; out vec3 wp; out float vd;
void main(){ wp=in_pos; uv=in_uv; col=in_col; par=in_par.xy; vec4 p=u_vp*vec4(in_pos,1); gl_Position=p; vec4 q=u_vp*vec4(in_pos+normalize(u_eye-in_pos)*in_par.z,1); gl_Position.z=q.z/q.w*p.w; vd=q.w; }
"""


def sprite_fs(units: int) -> str:
    cases = "".join(f"case {i}:t=textureGrad(u_t{i},uv,dx,dy);break;" for i in range(units))
    decl = "".join(f"uniform sampler2D u_t{i};" for i in range(units))
    return COMMON + decl + """
in vec2 uv; in vec4 col; flat in vec2 par; in vec3 wp; in float vd; out vec4 o; uniform sampler2D u_depth; uniform vec2 u_res; uniform vec2 u_nf; uniform float u_soft;
void main(){ if(dot(u_clip.xyz,wp)<u_clip.w)discard; vec2 dx=dFdx(uv),dy=dFdy(uv); vec4 t; switch(int(par.x+.5)){""" + cases + """default:t=vec4(1);}
  float a=max(0.,t.a-.012)*1.0122*col.a; a=mix(a,pow(a,1.6),par.y); if(a<.0005)discard; /* added light is judged on screen, as the engine does, so faint edges stay faint */ if(u_soft>0.&&fract(par.x)<.1){float z=texture(u_depth,gl_FragCoord.xy/u_res).r*2.-1.;float d=2.*u_nf.x*u_nf.y/(u_nf.y+u_nf.x-z*(u_nf.y-u_nf.x));a*=clamp((d-vd)/u_soft+.15,0.,1.);}
  vec3 c=lin(t.rgb)*col.rgb; float f=exp(-length(wp-u_eye)*u_fog); c=mix(u_fogCol*(1.-par.y),c,f); a*=mix(1.,f,par.y); if(!(a>=0.&&a<=1.01&&dot(c,vec3(1))<4e3))discard; /* a sliver of a triangle can interpolate to nonsense */ o=vec4(c*a,a*(1.-par.y)); }
"""


FULL_VS = "#version 450\nin vec2 in_p; out vec2 uv; void main(){uv=in_p*.5+.5;gl_Position=vec4(in_p,.99999,1);}"

SKY_FS = COMMON + NOISE + SKY + "in vec2 uv; out vec4 o; uniform mat4 u_ivp; void main(){vec4 q=u_ivp*vec4(uv*2.-1.,1,1);vec3 d=normalize(q.xyz/q.w-u_eye);o=vec4(mix(sky(d,1.),u_fogCol,(1.-smoothstep(0.,.12,abs(d.y)))*clamp(u_fog*60.,0.,.8)),1);}"

REAL_FS = COMMON + NOISE + SKY + LIGHT + """
in vec3 wp; in vec3 nr; in vec2 uv; in vec3 lp; flat in vec4 col; flat in vec4 par; in vec3 ln; out vec4 o; uniform sampler2D u_skin; uniform int u_hasSkin;
float tri(vec3 p,vec3 n,float k){vec3 a=abs(n);a/=a.x+a.y+a.z;return fbm3(p.yz*k+5.)*a.x+fbm3(p.xz*k+11.)*a.y+fbm3(p.xy*k)*a.z;}
uniform sampler2D u_shine; uniform sampler2D u_bumps; uniform vec4 u_real; uniform vec3 u_emits;
float ggx(float nh,float r){float a=r*r;a*=a;float d=nh*nh*(a-1.)+1.;return a/(3.1416*d*d+1e-5);}
vec3 lobe(vec3 N,vec3 V,vec3 L,vec3 base,vec3 f0,float r,float metal,out float nl){ nl=max(dot(N,L),0.); vec3 H=normalize(L+V+1e-5); float nv=clamp(dot(N,V),.04,1.),nh=clamp(dot(N,H),0.,1.),vh=clamp(dot(V,H),0.,1.),k=(r+1.)*(r+1.)/8.; vec3 F=f0+(max(vec3(1.-r*r),f0)-f0)*pow(1.-vh,5.);  // what is rough has no bright edge
  float g=(nl/(nl*(1.-k)+k))*(nv/(nv*(1.-k)+k)); return (1.-F)*(1.-metal)*base+min(ggx(nh,r),60.)*g*F/(4.*nv*max(nl,.05))*3.1416*.55; }
// a model with real materials: colour, bumps, roughness and metal from its own pictures. par.z = how far it is burnt, par.x = how hot
vec4 real(vec3 N,vec3 V,vec4 tx,float a){
  vec3 base=lin(col.rgb)*(u_hasSkin==1?lin(tx.rgb):vec3(1)); vec3 sh=texture(u_shine,uv).rgb; float r=clamp(u_real.x*sh.g,.05,1.),metal=clamp(u_real.y*sh.b,0.,1.);
  if(u_real.z>.5){ vec3 b=texture(u_bumps,uv).xyz*2.-1.; vec3 p1=dFdx(wp),p2=dFdy(wp); vec2 u1=dFdx(uv),u2=dFdy(uv); vec3 q2=cross(p2,N),q1=cross(N,p1),T=q2*u1.x+q1*u2.x,B=q2*u1.y+q1*u2.y; float m=max(dot(T,T),dot(B,B)); if(m>1e-20)N=normalize((T*b.x-B*b.y)*inversesqrt(m)+N*max(b.z,.05)); }
  float burnt=par.z; vec3 ember=vec3(0); bool wheel=burnt>=2.; if(wheel)burnt-=2.;
  if(burnt>0.){ float n=tri(lp,ln,.55)*.6+tri(lp+7.,ln,2.1)*.4,left=smoothstep(.56,.66,tri(lp+71.,ln,.62))*smoothstep(.35,-.05,ln.y)*.62; if(wheel)left=0.;
    float k=smoothstep(n-.16+left,n+.10+left,burnt*1.25-.12),fine=tri(lp,ln,6.),mid=tri(lp+3.,ln,1.4),grit=tri(lp+23.,ln,17.),done=smoothstep(.90,1.,burnt);
    vec3 soot=mix(vec3(.007,.0068,.0066),vec3(.028,.026,.025),smoothstep(.35,.75,mid*.6+fine*.4)); // paint that burnt: black, blistered
    // where it was hottest nothing is left of the paint: bare steel gone grey and pale, orange rust round every edge of it and in runs down the sides, white ash on what faces up
    float q=tri(lp+19.,ln,.34)*.66+mid*.22+fine*.12+.10*clamp(ln.y,-.4,1.),bare=smoothstep(.535,.575,q)*done,rim=smoothstep(.40,.535,q)*(1.-smoothstep(.575,.68,q))*done,run=smoothstep(.50,.72,tri(lp*vec3(3.4,.45,3.4)+31.,ln,1.6))*smoothstep(.5,-.1,ln.y);
    vec3 steel=mix(vec3(.055,.056,.055),vec3(.150,.152,.148),smoothstep(.30,.70,fine*.6+grit*.4)),rust=mix(vec3(.038,.021,.009),vec3(.165,.084,.030),smoothstep(.32,.68,grit*.55+mid*.45)); steel=mix(steel,rust,clamp(run*.8+smoothstep(.55,.66,fine*.4+tri(lp+47.,ln,.9)*.6)*.85,0.,.95));
    soot=mix(soot,rust*.75,rim*smoothstep(.36,.56,fine)*.85); soot=mix(soot,steel,bare); float ash=smoothstep(.50,.92,ln.y)*smoothstep(.53,.62,mid*.45+fine*.35+grit*.20)*done; soot=mix(soot,vec3(.27,.268,.26)*(.45+.9*grit),ash*.68);
    float h=bare*-.020+smoothstep(.45,.70,fine)*.030*(1.-bare)+abs(tri(lp+61.,ln,.85)-.5)*.20+abs(tri(lp+83.,ln,1.9)-.5)*.10; // blisters, the edge of the paint, and sheet that buckled into hard folds
    if(wheel){ float alloy=smoothstep(.06,.22,dot(base,vec3(.33))+metal*.10); soot=mix(vec3(.0075)+vec3(.016)*smoothstep(.45,.7,fine),vec3(.23,.225,.22)*(.35+1.1*fine)*(.4+.6*smoothstep(.38,.58,mid)),alloy); soot=mix(soot,vec3(.36,.35,.34),smoothstep(.54,.66,mid*.5+fine*.5)*(1.-alloy)*.7*done); bare=0.; h=smoothstep(.40,.65,fine)*.05+mid*.05; } // rubber burns to black crumbs and pale ash, the rim goes dull
    { vec3 dx=dFdx(wp),dy=dFdy(wp),r1=cross(dy,N),r2=cross(N,dx); float det=dot(dx,r1); vec3 g=sign(det)*(dFdx(h)*r1+dFdy(h)*r2); N=normalize(abs(det)*N-clamp(k,0.,1.)*clamp(g,vec3(-1.2*abs(det)),vec3(1.2*abs(det)))+1e-9); }
    base=mix(base,soot,k); r=mix(r,mix(.90,.58,bare*(1.-ash)),k); metal*=1.-.9*k; metal=max(metal,.35*bare*k*(1.-ash)); float edge=smoothstep(.15,.5,k)*smoothstep(.85,.5,k); ember=vec3(1.,.23,.03)*(edge*1.1*smoothstep(.45,.75,tri(lp+11.,ln,2.6))+smoothstep(.60,.78,tri(lp+vec3(0,u_time*.03,0),ln,7.5))*smoothstep(.52,.70,tri(lp+5.,ln,.8))*k*.8)*max(par.x,0.); /* coals: small points close together, never a line one could read as a letter */ }
  vec3 f0=mix(vec3(.045),max(base,vec3(.075)),metal); float nl,sd=max(g_least,shade(wp+N*lift(N))); vec3 c=lobe(N,V,u_keyDir,base,f0,r,metal,nl)*u_keyCol*nl*sd;
  vec3 R=reflect(-V,N); float nv=clamp(dot(N,V),0.,1.); vec3 F=f0+(max(vec3(1.-r),f0)-f0)*pow(1.-nv,5.);
  vec3 amb=mix(u_fillDown,u_fillUp,N.y*.5+.5); vec3 sharp=sky(normalize(R+vec3(0,.02,0)),0.),soft=mix(u_fillDown,u_fillUp,smoothstep(-.6,.6,R.y))*1.1; float up=smoothstep(-.10-.5*r,.12+.5*r,R.y);
  vec3 env=mix(mix(u_fillDown*.8,max(sharp,soft*.5),up),soft,smoothstep(.12,.75,r)); env+=u_keyCol*.05*smoothstep(.0,.25,R.y)*smoothstep(.55,.2,R.y)*(1.-r);
  c+=base*(1.-metal)*amb+env*F*1.45*max(u_env,.55);
  for(int i=0;i<u_nl;i++){ vec3 L=u_lp[i].xyz-wp; float d=length(L),w=u_lp[i].w; if(d>=w)continue; L/=max(d,1e-3); float k=1.-d/w,q; k*=k*behind(i,wp,N); c+=lobe(N,V,L,base,f0,max(r,.16),metal,q)*u_lc[i].rgb*k*q; }
  c+=u_rimCol*pow(1.-nv,3.)*smoothstep(-.2,.7,dot(N,u_rimDir))*.35*(1.-r*.9);
  c+=ember+u_emits*base*1.5; if(any(isnan(c))||any(isinf(c)))c=base*.2; if(par.w>.5){ float g=clamp(a*.75+.22+F.g*1.4,0.,.96); return vec4(fogged(c,wp)*g,g); } return vec4(fogged(c,wp),1.); }
void main(){ if(dot(u_clip.xyz,wp)<u_clip.w)discard; vec3 N=normalize(nr+1e-7),V=normalize(u_eye-wp); if(dot(N,V)<0.)N=-N; vec4 tx=u_hasSkin==1?texture(u_skin,uv):vec4(1); if(u_real.w>.5&&tx.a<.5)discard; o=real(N,V,tx,col.a*(u_hasSkin==1?tx.a:1.)); }
"""

GROUND_VS = COMMON + "in vec2 in_p; uniform float u_y,u_ext; out vec3 wp; void main(){wp=vec3(u_eye.x,0,u_eye.z)+vec3(in_p.x,0,in_p.y)*u_ext;wp.y=u_y;gl_Position=u_vp*vec4(wp,1);}"

GROUND_FS = COMMON + NOISE + SKY + LIGHT + """
in vec3 wp; out vec4 o; uniform sampler2D u_mirror; uniform vec2 u_res; uniform int u_kind; uniform vec3 u_a,u_b; uniform float u_tile,u_reflect,u_gloss,u_blur,u_spill; uniform vec3 u_hole[4]; uniform vec4 u_rift[4]; uniform vec3 u_riftAt[4]; uniform vec4 u_under[16],u_underT[16];
float under(vec3 p){ // no light of the sky gets below a thing that stands on the ground: dark and sharp under a tyre, soft and wide under a car
  float k=1.; for(int i=0;i<16;i++){ vec4 b=u_under[i],t=u_underT[i]; if(t.z<=0.)continue; vec2 q=p.xz-b.xy; q=abs(vec2(q.x*t.x-q.y*t.y,q.x*t.y+q.y*t.x))-b.zw; float d=length(max(q,0.))+min(max(q.x,q.y),0.),w=t.w; k*=1.-t.z*(1.-smoothstep(-w*.6,w,d)); } return k; }
float stones(vec2 p){ // rounded stones close together, each with a shade of its own
  vec2 c=floor(p),f=p-c; float d=9.,id=0.; for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ vec2 g=vec2(x,y),o=vec2(h2(c+g),h2(c+g+71.)); float q=length(g+.15+.7*o-f); if(q<d){d=q;id=h2(c+g+13.);} } return (.35+.65*id)*smoothstep(.78,.22,d); }
float groovy(vec3 p){return .5+fbm3(p.xz*.7);}
void main(){
  for(int i=0;i<4;i++)if(length(wp.xz-u_hole[i].xy)<u_hole[i].z)discard; // the ground is really open here
  for(int i=0;i<4;i++)if(u_riftAt[i].z>0.){ vec2 q=wp.xz-u_rift[i].xy,k=u_rift[i].zw; float u=dot(q,k)/u_riftAt[i].x; if(u>0.&&u<1.&&abs(q.x*k.y-q.y*k.x)<u_riftAt[i].y*sqrt(4.*u*(1.-u)))discard; } // or torn along a line
  vec3 V=normalize(u_eye-wp),N=vec3(0,1,0); vec3 base=lin(u_a); float d=length(wp-u_eye),gl=u_gloss,rough=0.;
  if(u_kind==1){ vec2 q=wp.xz/u_tile; float row=floor(q.y); q.x+=.5*mod(row,2.); vec2 i=vec2(floor(q.x),row),f=fract(q); float r=h2(i),r2=h2(i+19.); vec2 e=min(f,1.-f)*u_tile; float g=min(e.x,e.y);
    float w=fwidth(g)+.02; float groove=smoothstep(.05+.05*r,.05+.05*r+w,g+(fbm3(wp.xz*1.4)-.5)*.09); float wear=fbm(wp.xz*.55+r*3.);
    base=lin(mix(u_a,u_b,r*.6+.4*wear))*(.62+.55*wear); base*=mix(.30,1.,groove); N=normalize(vec3((r-.5)*.05,1,(r2-.5)*.05)+vec3(fbm3(wp.xz*2.1)-.5,0,fbm3(wp.xz*2.1+7.)-.5)*.16*step(d,120.)); rough=.5+wear; gl*=.4+.9*(1.-wear); }
  else if(u_kind==3){ // plates with studs, one to a square stud, as classic Roblox has them
    vec2 f=fract(wp.xz)-.5; float d=length(f), far=smoothstep(.35,.06,fwidth(wp.x)+fwidth(wp.z)), ring=smoothstep(.34,.30,d)-smoothstep(.28,.24,d); vec2 b=floor(wp.xz/u_tile); base=lin(mix(u_a,u_b,mod(b.x+b.y,2.)));
    base*=1.+far*(.16*smoothstep(.32,.28,d)-.22*smoothstep(.10,.0,abs(d-.33))*step(0.,dot(f,vec2(.7,.7)))+.10*ring); N=normalize(vec3(ring*f.x*1.4*far,1.,ring*f.y*1.4*far)); }
  else if(u_kind==4){ // a road: stones in tar, patches, cracks, a wet sheen here and there, and lines of paint that wear off (u_tile = half its width, 0 = no lines)
    vec2 q=wp.xz; float px=fwidth(q.x)+fwidth(q.y),n=fbm(q*.13),m=fbm3(q*.45+9.),kg=smoothstep(.13,.03,px),g=kg>0.?mix(.42,stones(q*15.),kg):.42,g2=mix(.5,fbm3(q*4.1+3.),smoothstep(.3,.08,px)); base=lin(u_a)*(.55+.55*n+.35*m)*(.72+.38*g+.2*g2);
    float cr=abs(fbm(q*.21+31.)-.5)+.05*abs(m-.5); base*=mix(1.,mix(.45,1.,smoothstep(.0,.007+px*.02,cr)),smoothstep(.42,.60,fbm(q*.05+3.))); float seam=smoothstep(.03+px,.0,abs(fract(q.y/42.)-.5)*42.-.02); base*=1.-.45*seam;
    if(u_tile>0.){ float wear=smoothstep(.30,.62,fbm(q*.9)+.25*g),x=abs(q.x),w=.22,l=0.; l=smoothstep(w+px,w-px,abs(x-u_tile+1.1)); l=max(l,smoothstep(w+px,w-px,abs(x-.42))*step(0.,1.)); float dash=step(fract(q.y/14.),.42); l=max(l,smoothstep(w+px,w-px,abs(x-u_tile*.5))*dash); vec3 paint=x<.9?lin(u_b):vec3(.62); base=mix(base,paint*(.75+.3*g),l*wear*.85); }
    N=normalize(vec3((g-.5)*.16+(g2-.5)*.14+(m-.5)*.12,1.,(g2-.5)*.22+(g-.5)*.10+(n-.5)*.12)); rough=1.+g; gl*=.25+1.1*smoothstep(.45,.75,n); }
  else if(u_kind==5){ // poured concrete in slabs
    vec2 q=wp.xz,f=abs(fract(q/u_tile)-.5)*u_tile; float px=fwidth(q.x)+fwidth(q.y),e=u_tile*.5-max(f.x,f.y),n=fbm(q*.35),m=fbm3(q*2.1),g=mix(.5,fbm3(q*11.),smoothstep(.12,.03,px)); vec2 id=floor(q/u_tile); base=lin(mix(u_a,u_b,n))*(.86+.22*h2(id))*(.80+.25*m+.10*g); base*=mix(.35,1.,smoothstep(.03,.07+px,e));
    N=normalize(vec3((m-.5)*.10+(g-.5)*.08,1.,(n-.5)*.10)); rough=.6+m; gl*=.5+.7*(1.-n); }
  else if(u_kind==2){ float n=fbm(wp.xz*.11); base=lin(mix(u_a,u_b,n)); N=normalize(vec3(fbm3(wp.xz*.35)-.5,30.,fbm3(wp.xz*.35+5.)-.5)); }
  Lit L=light(wp,N,V,gl,0.); float ud=under(wp); vec3 c=base*L.d+L.s*.5*gl; float fr=.04+.96*pow(1.-clamp(dot(N,V),0.,1.),4.);
  if(u_reflect>0.){ vec2 s=gl_FragCoord.xy/u_res; vec2 k=N.xz*vec2(.6,1.2)*.5+vec2(0,0); vec3 m=vec3(0); float bl=u_blur*(1.+rough); for(int i=0;i<7;i++){vec2 of=vec2((h1(float(i)+wp.x*0.)-.5)*.5,(float(i)-3.)/3.)*bl;m+=texture(u_mirror,s+k*.08+of*vec2(.6,1.)).rgb;} c+=m/7.*u_reflect*mix(.35,1.,fr); }
  if(u_spill>0.){ vec2 s=gl_FragCoord.xy/u_res; vec3 m=vec3(0); float w=0.; for(int i=0;i<9;i++){ float a=float(i)*2.4,r=sqrt(float(i)/9.); vec2 of=vec2(cos(a)*.16,sin(a)*.22)*r; vec3 q=textureLod(u_mirror,clamp(s+of,vec2(.01),vec2(.99)),5.2).rgb; q=max(q-.03,0.); m+=q; w+=1.; } c+=m/w*u_spill*(base*2.4+.10)*(.55+.45*groovy(wp)); }
  c*=ud; o=vec4(fogged(c,wp),1);
}
"""

# waves: x,y direction * frequency, z amplitude, w speed
SEA_VS = COMMON + """
in vec2 in_p; uniform vec4 u_wave[8]; uniform float u_y; uniform vec2 u_center; uniform float u_waveT; uniform vec4 u_bump[8]; uniform vec4 u_swell[12]; out vec3 wp; out vec2 rest;
void main(){ float r=length(in_p); vec2 p=in_p*(1.+r*r*r*18.)*70.+u_center; rest=p; float far=exp(-length(p-u_center)*.004); vec3 q=vec3(p.x,u_y,p.y);
  for(int i=0;i<8;i++){vec4 w=u_wave[i];float ph=dot(p,w.xy)-w.w*u_waveT;q.y+=w.z*sin(ph)*far;q.xz-=normalize(w.xy+1e-6)*w.z*.7*cos(ph)*far;}
  for(int i=0;i<8;i++){vec4 b=u_bump[i];float d=length(p-b.xy);q.y+=b.z*exp(-d*d/(b.w*b.w));}
  for(int i=0;i<12;i++){vec4 b=u_swell[i];if(b.w==0.)continue;float w=2.2+b.z*.055,x=(length(p-b.xy)-b.z)/w;q.y+=b.w*exp(-x*x*.5)*cos(x*2.4);}
  wp=q; gl_Position=u_vp*vec4(wp,1); }
"""

SEA_FS = COMMON + NOISE + SKY + LIGHT + """
in vec3 wp; in vec2 rest; out vec4 o; uniform vec4 u_wave[8]; uniform float u_waveT; uniform vec3 u_deep,u_mid,u_light,u_foamCol; uniform sampler2D u_mirror; uniform vec2 u_res; uniform vec4 u_ring[24]; uniform vec4 u_ring2[24]; uniform int u_nr; uniform float u_reflect,u_brush; uniform vec4 u_swell[12]; uniform vec4 u_glowAt[8]; uniform vec3 u_glowCol;
void main(){
  vec3 V=normalize(u_eye-wp); float dist=length(wp-u_eye); vec3 N=vec3(0,1,0); float far=exp(-dist*.004);
  for(int i=0;i<8;i++){vec4 w=u_wave[i];float ph=dot(rest,w.xy)-w.w*u_waveT;N.xz-=w.xy*w.z*cos(ph)*far;}
  float lift=0.; for(int i=0;i<12;i++){vec4 b=u_swell[i];if(b.w==0.)continue;vec2 dv=rest-b.xy;float dl=max(length(dv),.01),w=2.2+b.z*.055,x=(dl-b.z)/w;float e0=exp(-x*x*.5);float dy=b.w*e0*(-x*cos(x*2.4)-2.4*sin(x*2.4))/w;N.xz-=dv/dl*dy;lift+=b.w*e0*cos(x*2.4);}
  vec2 p=rest*vec2(.055,.16); p.y+=u_waveT*.05; vec2 warp=vec2(fbm3(p*1.3+u_waveT*.05),fbm3(p*1.7+13.-u_waveT*.04)); float n=fbm(p+warp*1.7); float n2=fbm(p*2.7-warp*1.1+u_waveT*.06);
  float e=.05; N.x+=(fbm3(rest*.33+vec2(e,0)+u_waveT*.12)-fbm3(rest*.33-vec2(e,0)+u_waveT*.12))*3.2*exp(-dist*.02); N.z+=(fbm3(rest*.33+vec2(0,e)+9.+u_waveT*.1)-fbm3(rest*.33-vec2(0,e)+9.+u_waveT*.1))*3.2*exp(-dist*.02); N=normalize(N);
  float band=smoothstep(.46,.60,n)-smoothstep(.62,.80,n); float crest=smoothstep(.02,.10,abs(n-.52)); vec3 c=mix(u_deep,u_mid,smoothstep(.30,.70,n2)); c=mix(c,u_light,band*.55*(1.-.5*crest));
  float line=smoothstep(.030,.006,abs(n-.555))*smoothstep(.35,.65,n2); c+=u_light*line*.85*exp(-dist*.006);
  float inner=0.; for(int i=0;i<8;i++){vec4 g=u_glowAt[i];if(g.w<=0.)continue;float d=length(rest-g.xy)/g.z;inner+=g.w*exp(-d*d*1.4);} // light under the surface, strongest near what disturbs it
  if(u_brush>0.){ // flat strokes that run along the swell
    vec2 s=rest*vec2(.10,.34)+warp*1.3; s.x+=u_waveT*.10; float b=fbm(s*vec2(1.,1.)),b2=fbm(s*vec2(2.3,3.1)+7.); float t=smoothstep(.44,.455,b)*.30+smoothstep(.54,.555,b)*.32+smoothstep(.64,.655,b+.12*(b2-.5))*.38; t=clamp(t+N.z*.25,0.,1.);
    vec3 flat_=mix(u_deep,u_mid,smoothstep(0.,.5,t)); flat_=mix(flat_,u_light,smoothstep(.5,1.,t)*.75); c=mix(c,flat_,u_brush*exp(-dist*.0035));
    float cut=smoothstep(.022,.008,abs(b-.60))*smoothstep(.42,.60,b2); c+=u_glowCol*cut*(.30+1.6*inner)*exp(-dist*.006); }
  c+=u_glowCol*inner*(.10+.90*smoothstep(.40,.72,n+.35*(n2-.5))*smoothstep(.2,.8,n2+.3)); c+=u_glowCol*max(lift,0.)*.16+u_foamCol*smoothstep(.55,1.3,lift)*smoothstep(.42,.60,n2)*.8;
  vec3 R=reflect(-V,N); R.y=abs(R.y); float fr=.03+.97*pow(1.-clamp(dot(N,V),0.,1.),5.); c+=sky(normalize(R),0.)*fr*.55;
  vec2 az=normalize(u_moonDir.xz+1e-5); vec3 H=normalize(u_moonDir+V); float sp=pow(max(dot(N,H),0.),90.); vec2 toe=normalize(wp.xz-u_eye.xz); float col=pow(max(dot(toe,az),0.),420.); float gz=log2(max(dist,8.)/16.); float g0=floor(gz),gf=fract(gz); float k0=exp2(-g0); vec2 gp=vec2(dot(rest,vec2(-az.y,az.x)),dot(rest,az));
  float gl=mix(fbm(vec2(gp.x*1.1*k0+warp.x,gp.y*3.2*k0-u_waveT*.9)),fbm(vec2(gp.x*.55*k0+warp.x,gp.y*1.6*k0-u_waveT*.9)),gf);
  c+=u_moonCol*sp*.75*(.10+.90*smoothstep(.47,.62,gl)); c+=u_moonCol*col*smoothstep(.55,.70,gl)*.42*pow(1.-clamp(V.y,0.,1.),2.)*smoothstep(8.,40.,dist)*clamp(.35+dot(N,H),0.,1.);
  Lit L=light(wp,N,V,.8,.4); vec3 pl=vec3(0); for(int i=0;i<u_nl;i++){vec3 Q=u_lp[i].xyz-wp;float d=length(Q),r=u_lp[i].w;if(d<r){float a=1.-d/r;pl+=u_lc[i].rgb*a*a*(.08+.57*smoothstep(.45,.7,n))*.55;}} c+=pl/(1.+1.3*max(pl.r,max(pl.g,pl.b)))*mix(u_mid*1.6+.04,u_light,.35+.45*band)*1.25; // water takes a light in its own colour, and does not turn to snow under it
  c+=L.s*.10; if(u_reflect>0.){vec2 s=gl_FragCoord.xy/u_res+N.xz*vec2(.05,.13);vec3 m=vec3(0);for(int i=0;i<5;i++)m+=texture(u_mirror,s+vec2((h1(float(i))-.5)*.01,(float(i)-2.)*.012)).rgb;c+=m/5.*u_reflect*(.22+.78*fr);}
  float foam=0.,arcs=0.; for(int i=0;i<u_nr;i++){vec4 r=u_ring[i],k=u_ring2[i];vec2 q=(rest-r.xy)*vec2(1.,k.w);float d=length(q);float ang=atan(q.y,q.x);float rag=fbm3(vec2(ang*2.3+float(i),d*.35-u_waveT*.25))*2.-1.;float ring=exp(-pow((d-r.z+rag*k.y)/k.y,2.));float fill=smoothstep(r.z+rag*k.y,r.z*.45,d)*k.z;float m=(ring+fill)*r.w; foam+=m; if(m>.02)arcs+=m*fbm(vec2(ang*1.6+float(i)*3.1,d*.85-u_waveT*.5)+warp*.6);}
  vec2 fw=rest*.42; float cells=1.; for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=floor(fw+warp*1.4)+vec2(x,y);vec2 of=vec2(h2(g),h2(g+31.));cells=min(cells,length(g+of-fw-warp*1.4));}
  float ridge=1.-abs(arcs/max(foam,.02)*2.-1.); float lace=smoothstep(.70,1.0,ridge+.55*(fbm(rest*1.3-warp)-.5)+.10*cells); float fm=clamp(foam,0.,1.6); float a=smoothstep(.0,.55,fm*(.10+.95*lace)-.12)*clamp(fm*1.6,0.,1.); // where many rings lie over each other it stays foam on water, a net with holes, and never closes to a white sheet
  float net=smoothstep(.42,.80,cells+.55*(fbm(rest*.9+warp*2.)-.5))*.75+.55*smoothstep(.50,.68,n)*smoothstep(.40,.62,n2+.1); a=mix(a,min(a,net*.92),smoothstep(.45,1.1,foam));
  c=mix(c,u_foamCol*(.42+.5*n+min(L.d,vec3(1.6))*.28),clamp(a,0.,1.)); c+=u_glowCol*fm*.035;
  o=vec4(fogged(c,wp),1);
}
"""

DOWN_FS = """#version 450
in vec2 uv; out vec4 o; uniform sampler2D u_src; uniform vec2 u_px; uniform float u_first,u_thr;
void main(){vec3 s=vec3(0);float w=0.;for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++){vec3 c=texture(u_src,uv+vec2(x,y)*u_px).rgb;c=min(c,vec3(40.));float k=(x==0?2.:1.)*(y==0?2.:1.);if(u_first>.5)k/=1.+max(c.r,max(c.g,c.b));s+=c*k;w+=k;}s/=w;
if(u_first>.5){float m=max(s.r,max(s.g,s.b));s*=max(m-u_thr,0.)/max(m,1e-4);}o=vec4(s,1);}
"""
UP_FS = """#version 450
in vec2 uv; out vec4 o; uniform sampler2D u_src; uniform vec2 u_px; uniform float u_gain;
void main(){vec3 s=vec3(0);for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)s+=texture(u_src,uv+vec2(x,y)*u_px).rgb*(x==0?2.:1.)*(y==0?2.:1.);o=vec4(s/16.*u_gain,1);}
"""
# dark lines where one thing stands in front of another, drawn before anything that glows
LINE_FS = """#version 450
in vec2 uv; out vec4 o; uniform sampler2D u_depth; uniform vec2 u_px,u_nf; uniform float u_wide,u_dark,u_far; uniform vec3 u_line;
float z(vec2 p){float q=texture(u_depth,p).r*2.-1.;return 2.*u_nf.x*u_nf.y/(u_nf.y+u_nf.x-q*(u_nf.y-u_nf.x));}
void main(){ float c=z(uv); vec2 w=u_px*u_wide; float a=0.; for(int i=0;i<4;i++){ vec2 d=i==0?vec2(1,0):i==1?vec2(0,1):i==2?vec2(.7,.7):vec2(.7,-.7); float l=z(uv-d*w),r=z(uv+d*w); float bend=l+r-2.*c; a=max(a,smoothstep(.035,.09,bend/c)); } // only the far side of an edge
  a*=u_dark*(1.-smoothstep(u_far*.4,u_far,c)); o=vec4(u_line*a,a); }
"""
# beams of the main light through whatever stands in its way, seen in the haze
# a lens that is sharp at one distance: every point that is not there becomes a disc, so that far lamps turn into round spots. Half size; alpha = how blurred
FOCUS_FS = """#version 450
in vec2 uv; out vec4 o; uniform sampler2D u_src,u_depth; uniform vec2 u_px,u_nf; uniform vec4 u_lens; // focus, clear depth, widest disc in pixels
float away(vec2 q){ float z=texture(u_depth,q).r*2.-1.; return 2.*u_nf.x*u_nf.y/(u_nf.y+u_nf.x-z*(u_nf.y-u_nf.x)); }
float disc(float d){ return min(u_lens.z,u_lens.w*max(0.,abs(d-u_lens.x)-u_lens.y)/max(d,.05)); }
void main(){
  float d0=away(uv), c0=disc(d0), tot=1., cover=c0; vec3 c=min(texture(u_src,uv).rgb,vec3(24.));
  float r=.8;
  for(float a=0.; r<u_lens.z&&a<520.; a+=2.39996323){
    vec2 q=uv+vec2(cos(a),sin(a))*u_px*r; vec3 s=min(textureLod(u_src,q,min(2.,r*.35)).rgb,vec3(24.)); float d=away(q), k=disc(d);
    if(d>d0) k=min(k,c0*1.6);
    float m=smoothstep(r-.7,r+.7,k); c+=mix(c/tot,s,m); tot+=1.; if(d<d0) cover=max(cover,k*m); r+=1.1/r*u_lens.z/14.;
  }
  o=vec4(c/tot,cover);
}"""

FOCUSED_FS = """#version 450
in vec2 uv; out vec4 o; uniform sampler2D u_src;
void main(){ vec4 c=texture(u_src,uv); o=vec4(c.rgb,1.)*smoothstep(.45,1.4,c.a); }"""

SHAFT_FS = COMMON + """
in vec2 uv; out vec4 o; uniform sampler2D u_depth; uniform mat4 u_ivp; uniform vec2 u_nf; uniform float u_reach,u_power,u_low; uniform vec3 u_beam; uniform float u_dust;
float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
void main(){ vec4 q=u_ivp*vec4(uv*2.-1.,1,1); vec3 d=normalize(q.xyz/q.w-u_eye); float z=texture(u_depth,uv).r*2.-1.; vec4 e=u_ivp*vec4(uv*2.-1.,z,1); float far=min(length(e.xyz/e.w-u_eye),u_reach); const int n=28; float s=0.,j=h(gl_FragCoord.xy);
  for(int i=0;i<n;i++){ float x=(float(i)+j)/float(n); x*=x; float w=2.*sqrt(x)/float(n); vec3 p=u_eye+d*far*x; vec4 k=u_shadowVP*vec4(p,1); vec3 c=k.xyz/k.w*.5+.5; float l=1.; if(all(greaterThan(c,vec3(0)))&&all(lessThan(c,vec3(1))))l=step(c.z-.001,texture(u_shadow,c.xy*vec2(1.,2048./3412.)).r); s+=l*w*exp(-max(p.y-u_low,0.)*.035); }
  float g=.35+.65*pow(max(dot(d,u_keyDir),0.),3.); o=vec4(u_beam*s*far*u_power*g*.01,0.); }
"""
# what moves across the picture while the shutter is open: the place against the camera, and every limb by itself
STREAK_FS = """#version 450
in vec2 uv; out vec4 o; uniform sampler2D u_src,u_depth; uniform mat4 u_ivp,u_was; uniform vec2 u_nf; uniform int u_n; uniform vec4 u_at[64]; uniform vec4 u_go[64]; uniform float u_open,u_most;
float z(vec2 p){float q=texture(u_depth,p).r*2.-1.;return 2.*u_nf.x*u_nf.y/(u_nf.y+u_nf.x-q*(u_nf.y-u_nf.x));}
void main(){ float d=texture(u_depth,uv).r*2.-1.; vec4 e=u_ivp*vec4(uv*2.-1.,d,1); vec3 p=e.xyz/e.w,go=vec3(0); float near=1.; for(int i=0;i<u_n;i++){ float r=length(p-u_at[i].xyz)/u_at[i].w; if(r<near){near=r;go=u_go[i].xyz;} }
  vec4 q=u_was*vec4(p-go,1); vec2 v=q.w>.05?(uv-(q.xy/q.w*.5+.5))*u_open:vec2(0); float l=length(v*vec2(1.78,1.)); if(near<1.){v*=.55;l*=.55;} /* somebody who moves stays readable */ if(l<.0012){o=texture(u_src,uv);return;} if(l>u_most)v*=u_most/l;
  float c=z(uv),j=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453); vec4 s=vec4(texture(u_src,uv).rgb,1.); const int n=11;
  for(int i=0;i<n;i++){ vec2 a=uv+v*((float(i)+j)/float(n)-.5); float k=z(a)<c-1.1?0.:1.; s+=vec4(min(texture(u_src,a).rgb,vec3(24.)),1.)*k; } o=vec4(s.rgb/s.a,1.); }
"""
GRADE_FS = """#version 450
in vec2 uv; out vec4 o; uniform sampler2D u_src,u_bloom; uniform float u_strength,u_exposure,u_br,u_ct,u_sat,u_vig,u_seed; uniform vec3 u_tint;
float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
void main(){ vec3 b=texture(u_bloom,uv).rgb; float bl=dot(b,vec3(.3,.5,.2)); b=max(mix(vec3(bl),b,1.35),0.)*u_strength; float bm=max(b.r,max(b.g,b.b)); b*=bm/(bm+.022); /* glow keeps its colour, and where there is almost none the black stays black */ vec3 c=texture(u_src,uv).rgb+b; c*=u_exposure; float m=max(c.r,max(c.g,c.b))+1e-5; vec3 hue=c/m; float hot=1.-exp(-max(m-.95,0.)*.26); // bright light burns through its own colour toward white: orange, yellow, white
  float cold=hue.b*(1.-hue.r); hue.g=mix(hue.g,max(hue.g,hue.b*.90),cold*min(1.,hot*1.6)); // blue heats up through cyan, never through lilac
  hue=pow(hue,vec3(1./(1.+2.6*hot))); hue=mix(hue,vec3(1),.80*smoothstep(.70,1.,hot)); float k=max(m-.62,0.); m=min(m,.62)+.38*(1.-exp(-k/.62)); c=hue*m; vec2 q=uv-.5; c*=1.-u_vig*dot(q,q)*1.6; c=pow(c,vec3(1./2.2)); c+=u_br; c=(c-.5)*(1.+u_ct)+.5; float l=dot(c,vec3(.299,.587,.114)); c=mix(vec3(l),c,1.+u_sat); c*=u_tint; c+=(h(gl_FragCoord.xy+u_seed)-.5)/200.; o=vec4(clamp(c,0.,1.),1); }
"""


# Water with volume: flat tones, white torn crests, dark hollows, light coming through where it is thin
LIQUID_VS = COMMON + """
in vec3 in_pos; in vec3 in_nrm; in vec3 in_vel; in float in_foam; out vec3 wp; out vec3 nr; out vec3 ve; out float fo; uniform float u_dt;
void main(){ vec3 p=in_pos+in_vel*u_dt; wp=p; nr=in_nrm; ve=in_vel; fo=in_foam; gl_Position=u_vp*vec4(p,1); }
"""

LIQUID_FS = COMMON + NOISE + SKY + LIGHT + """
in vec3 wp; in vec3 nr; in vec3 ve; in float fo; out vec4 o; uniform vec3 u_deep,u_mid,u_light,u_foamCol,u_glowCol; uniform float u_glow,u_foam,u_op,u_level,u_lt,u_fine; uniform vec4 u_box; uniform float u_phase[2]; uniform vec4 u_face; uniform float u_tear,u_thick,u_flat;
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);float n=dot(i,vec3(1,57,113));return mix(mix(mix(h1(n),h1(n+1.),f.x),mix(h1(n+57.),h1(n+58.),f.x),f.y),mix(mix(h1(n+113.),h1(n+114.),f.x),mix(h1(n+170.),h1(n+171.),f.x),f.y),f.z);}
float f3(vec3 p){return n3(p)*.5+n3(p*2.1+3.)*.27+n3(p*4.3+9.)*.15+n3(p*8.9+1.)*.08;}
float torn(vec3 p,vec3 d,float s){ vec3 q=p-d*dot(p,d)*.80; return f3(q*s*u_fine); } // stretched along the flow
void main(){
  if(dot(u_clip.xyz,wp)<u_clip.w)discard; vec3 N=normalize(u_flat>.5?cross(dFdx(wp),dFdy(wp)):nr+1e-7),V=normalize(u_eye-wp); if(dot(N,V)<0.)N=-N;
  if(u_thick>1.5){ // dark matter: a black skin over a night with stars in it, that seems to go on far behind the surface; only where it turns away from the eye it burns
    float w=n3(wp*1.3+vec3(0.,-u_lt*1.1,0.))-.5; N=normalize(N+vec3(n3(wp*2.3+vec3(0.,-u_lt*1.6,0.))-.5,0.,n3(wp*2.3+vec3(9.,-u_lt*1.6,0.))-.5)*.35); float nv=clamp(dot(N,V),0.,1.),nl=max(dot(N,u_keyDir),0.),sh=max(g_least,shade(wp+N*lift(N))); float e=1.-nv;
    vec3 c=u_deep*(.35+.65*nl*sh); vec3 R=normalize(-V-N*.35);
    for(int i=0;i<3;i++){ float D=float(i)*7.+3.; vec3 q=(wp+R*D)*(.62-.13*float(i)); float mist=f3(q*.30+vec3(float(i)*7.,u_lt*.10,0.)); c+=mix(u_mid,u_glowCol,float(i)*.4)*smoothstep(.56,.80,mist)*(.17-.04*float(i))*(1.-.6*e); // clouds, each deeper than the last
      vec3 g=floor(q*2.),f=fract(q*2.)-.5; float h=h1(dot(g,vec3(1.,57.,113.))); vec3 o=vec3(h1(h*91.),h1(h*47.),h1(h*13.))*.6-.3; c+=mix(u_glowCol,vec3(1.),.6)*step(.80,h)*smoothstep(.13,.02,length(f-o))*(1.6-.4*float(i))*(.6+.4*sin(u_lt*5.+h*40.)); }
    float rim=smoothstep(.50,.80,e+w*.22)*.16+smoothstep(.70,.76,e+w*.22)*.55; c+=u_glowCol*rim*(.55+.35*N.y)*(.5+u_glow); c=mix(c,u_light*(.5+u_glow),smoothstep(.93,.97,e+w*.12)*.8);
    vec3 H=normalize(u_keyDir+V); c+=mix(u_light,vec3(1.),.4)*smoothstep(.975,.988,dot(N,H)+w*.012)*sh*.85; c+=mix(u_glowCol,u_light,.3)*smoothstep(.94,.965,dot(N,normalize(vec3(-.5,.35,-.6)+V)))*.12;
    float hot=smoothstep(.34,.60,fo*u_foam); c=mix(c,u_glowCol*(1.2+u_glow),hot*.8); c=mix(c,mix(u_foamCol,vec3(1.),.35)*(1.6+u_glow),smoothstep(.66,.92,fo*u_foam));
    for(int i=0;i<u_nl;i++){vec3 L=u_lp[i].xyz-wp;float r=length(L),Q=u_lp[i].w;if(r<Q){float k=1.-r/Q;c+=u_lc[i].rgb*k*k*(max(dot(N,L/r),0.)*.012+smoothstep(.965,.988,dot(N,normalize(L/r+V)))*.16);}}
    c*=smoothstep(-.42,-.06,wp.y/u_level); if(u_op<n3(wp*1.7)*1.1-.05)discard; o=vec4(fogged(c,wp),1); return; }
  if(u_thick>.5){ // blood: thick and dark, the colour lives in what is thin, a hard wet light on its back, a dark line where it turns away
    float film=smoothstep(.5,.9,fo),n=n3(wp*vec3(2.2,1.,2.2))-.5,m=n3(wp*7.)-.5; N=normalize(N+vec3(n3(wp*3.1)-.5,0.,n3(wp*3.1+9.)-.5)*mix(.22,.30,film)); float nv=clamp(dot(N,V),0.,1.),nl=dot(N,u_keyDir),sh=max(g_least,shade(wp+N*lift(N)));
    float tone=.42*nl*sh+.30*N.y*(1.-film)+.24*n+.10*m+.30; float q=smoothstep(.16,.24,tone)*.5+smoothstep(.52,.60,tone)*.5; vec3 c=mix(u_deep,u_mid,q); c=mix(c,u_deep*.75,film*.55*smoothstep(-.10,.25,n)); vec3 lit=u_keyCol*.45+mix(u_fillDown,u_fillUp,N.y*.5+.5)*.9+.30; c*=lit;
    vec3 H=normalize(u_keyDir+V),H2=normalize(vec3(-.35,.75,.2)+V); vec3 wet=mix(u_light,vec3(1.,.93,.90),.55); c+=wet*(smoothstep(.990,.997,dot(N,H))*sh*.70+smoothstep(.994,.998,dot(N,H2))*.30); c+=u_light*.10*pow(1.-nv,3.)*(1.-film); c*=1.-.45*smoothstep(.70,.86,1.-nv)*(1.-film);
    for(int i=0;i<u_nl;i++){vec3 L=u_lp[i].xyz-wp;float r=length(L),R=u_lp[i].w;if(r<R){float k=1.-r/R;c+=u_lc[i].rgb*k*k*(max(dot(N,L/r),0.)*.35*u_mid+smoothstep(.97,.99,dot(N,normalize(L/r+V)))*.14);}}
    o=vec4(fogged(c,wp),1); return; }
  vec2 e=min(wp.xz-u_box.xy,u_box.zw-wp.xz); float side=smoothstep(0.,9.,min(e.x,e.y));
  float sp=length(ve); vec3 d=sp>.5?ve/sp:vec3(0,1,0); d=normalize(d+vec3(0,.35,0)); float T=.35;
  float a=fract(u_lt/T),b=fract(u_lt/T+.5); float w=abs(a*2.-1.); // the pattern travels with the water and is renewed before it smears
  float n=mix(torn(wp-ve*(a-.5)*T*.8+u_phase[0],d,.26),torn(wp-ve*(b-.5)*T*.8+u_phase[1],d,.26),w), m=mix(torn(wp-ve*(a-.5)*T*.8+7.,d,.74),torn(wp-ve*(b-.5)*T*.8+31.,d,.74),w);
  if(side*u_op<n*1.35-.12)discard; // it ends in torn shapes, never in a straight wall or in dots
  float lip=0.; if(u_tear>0.){ vec3 way=u_face.xyz-u_eye; float far=length(way); way/=far; float along=dot(wp-u_eye,way); // a hole torn in the curtain between the eye and a creature's face
    if(along<far+u_face.w*.3){ float k=length(wp-u_eye-way*along)*far/max(along,1.)/u_face.w+(n-.5)*1.5+(m-.5)*.5; if(k<u_tear)discard; lip=smoothstep(.16,.03,k-u_tear); } }
  float sh=max(g_least,shade(wp+N*lift(N))),nl=dot(N,u_keyDir),nv=clamp(dot(N,V),0.,1.); float thin=pow(1.-nv,1.6); float back=pow(max(dot(-V,u_keyDir),0.),2.);
  float tone=.50*nl*sh+.34*N.y+1.3*(n-.5)+.35*thin+.16; float q=smoothstep(.10,.13,tone)*.34+smoothstep(.34,.37,tone)*.33+smoothstep(.60,.63,tone)*.33;
  vec3 c=mix(u_deep,u_mid,smoothstep(0.,.5,q)); c=mix(c,u_light,smoothstep(.5,1.,q)); vec3 lit=u_keyCol*.55+mix(u_fillDown,u_fillUp,N.y*.5+.5)*.8+.25; c*=lit;
  float h=smoothstep(u_level,u_level+9./u_fine,wp.y); c+=u_glowCol*u_glow*((.16+.95*thin*thin)*(.35+.65*smoothstep(.40,.62,n))+.45*back+.30*(1.-h)*smoothstep(.35,.6,m));
  // foam lives in streaks along the flow and on torn edges; fast water stays water: blue, lit from inside
  float f=min(fo*u_foam,.55)*.62+.12*h+.10*smoothstep(20.,90.,sp)+1.55*(m-.5)+1.75*(n-.5)+.16*N.y+.30*thin+.5*lip; float white=smoothstep(.56,.585,f); float mist=smoothstep(.36,.56,f)*.30;
  c+=u_glowCol*u_glow*.55*smoothstep(.30,.50,f)*(1.-white); // a lit band just inside every crest
  c=mix(c,mix(u_foamCol,u_light,.25)*(lit*.50+.42),mist); c=mix(c,u_foamCol*(lit*.62+.50),white); c=mix(c,mix(u_light,u_foamCol,.35)*(lit*.45+.30)+u_glowCol*u_glow*.18,white*(1.-smoothstep(.66,.70,f+.20*nl))*.75);
  float rim=smoothstep(.62,.70,1.-nv); c+=u_rimCol*(u_light*.9+.08)*rim*smoothstep(-.1,.4,dot(N,u_rimDir))*.35; c*=1.-.55*smoothstep(.80,.92,1.-nv)*(1.-white)*(1.-smoothstep(-.1,.4,dot(N,u_rimDir)));
  c+=vec3(1)*smoothstep(.985,.990,dot(N,normalize(u_keyDir+V)))*sh*.9;
  vec3 pl=vec3(0); for(int i=0;i<u_nl;i++){vec3 L=u_lp[i].xyz-wp;float r=length(L),R=u_lp[i].w;if(r<R){float k=1.-r/R;pl+=u_lc[i].rgb*k*k*(.12+.63*max(dot(N,L/r),0.));}}
  pl/=1.+.75*max(pl.r,max(pl.g,pl.b)); c+=pl*(.30+.70*q)*mix(u_mid*2.+.1,vec3(.8),white); // the flash of a blow shows its folds, it does not wash them out
  o=vec4(fogged(c,wp),1);
}
"""

# Bends the finished picture: gravity round a hole, a pressure front, a lens rushing at its target
WARP_FS = """#version 450
in vec2 uv; out vec4 o; uniform sampler2D u_src; uniform vec4 u_lens[6]; uniform vec4 u_lens2[6]; uniform int u_n; uniform float u_aspect,u_zoom,u_split; uniform vec2 u_at;
vec2 bend(vec2 p){ for(int i=0;i<u_n;i++){ vec4 l=u_lens[i],k=u_lens2[i]; vec2 d=(p-l.xy)*vec2(u_aspect,1.); float r=max(length(d),1e-4); vec2 n=d/r;
    if(k.x<.5){ float x=r/l.z; float a=l.w*l.z*(1./max(x,.35))*exp(-pow(x/4.5,2.))*smoothstep(1.0,2.0,x); float s=k.y*exp(-x*.9); float cs=cos(s),sn=sin(s); d=mat2(cs,sn,-sn,cs)*d-n*a; }
    else { float x=(r-l.z)/max(k.y,1e-3); vec2 e=min(p,1.-p); d-=n*min(l.w,.045)*exp(-x*x)*(-x)*1.6*smoothstep(0.,.10,min(e.x,e.y)); }  // calm at the border: there is no picture beyond it to bend in
    p=l.xy+d/vec2(u_aspect,1.); } return p; }
vec2 fold(vec2 q){ return 1.-abs(1.-mod(q,2.)); }
void main(){ vec2 p=bend(uv); int n=u_zoom>0.0005?14:1; vec3 c=vec3(0); vec2 d=(p-u_at); float j=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453);
  for(int i=0;i<n;i++){ float t=n==1?0.:(float(i)+j)/float(n); vec2 q=p-d*u_zoom*t; if(u_split>0.0002){vec2 s=d*u_split*2.; c+=vec3(texture(u_src,fold(q+s)).r,texture(u_src,fold(q)).g,texture(u_src,fold(q-s)).b);} else c+=texture(u_src,fold(q)).rgb; } o=vec4(c/float(n),1); }
"""
