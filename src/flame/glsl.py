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
uniform vec3 u_skyTop,u_skyHor,u_skyGround,u_moonDir,u_moonCol,u_moonGlow,u_cloudCol,u_cloudLit; uniform float u_moonSize,u_stars,u_clouds,u_cloudT,u_cloudScale,u_horizonGlow;
uniform sampler2D u_shadow; uniform mat4 u_shadowVP; uniform float u_shadowOn;
vec3 lin(vec3 c){return pow(max(c,vec3(0)),vec3(2.2));}
"""

SKY = """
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
    c+=u_moonGlow*(exp(-max(r-1.,0.)*1.5)*.55+exp(-max(r-1.,0.)*.42)*.22)*step(0.,md);
    c=mix(c,mc,disc); cov=disc;
  }
  if(u_stars>0.&&h>0.&&cov<.5){vec2 s=vec2(atan(d.x,-d.z)*60.,h*70.);vec2 i=floor(s);float r=h2(i);if(r>.985){vec2 o=vec2(h2(i+3.1),h2(i+7.7))*.7+.15;float f=length(fract(s)-o);c+=vec3(.8,.9,1.)*smoothstep(.16,.0,f)*u_stars*(r-.985)*66.*smoothstep(0.,.2,h);}}
  if(u_clouds>0.&&h>.005){
    vec2 p=vec2(atan(d.x,-d.z)*3.2,h*7.5)*u_cloudScale; p.x+=u_cloudT; vec2 w=vec2(fbm3(p*1.1+9.),fbm3(p*1.1+31.));
    float n=fbm(p*vec2(1.,1.35)+w*1.15); float cut=1.-u_clouds; float a=smoothstep(cut-.05,cut+.10,n);
    float n2=fbm(p*vec2(1.,1.35)+w*1.15+vec2(-.10,.16)); float edge=clamp((n-n2)*5.,0.,1.);
    float back=exp(-max(length(q)/max(u_moonSize,.01)-1.,0.)*.55);
    vec3 cc=mix(u_cloudCol,u_cloudLit,edge*(.25+.9*back))*(.75+.5*fbm3(p*3.));
    c=mix(c,cc,a*(.86-.34*cov)*smoothstep(.0,.06,h));
  }
  return c;
}
"""

LIGHT = """
float shade(vec3 wp){
  if(u_shadowOn<.5)return 1.; vec4 q=u_shadowVP*vec4(wp,1); vec3 s=q.xyz/q.w*.5+.5; if(any(lessThan(s,vec3(0)))||any(greaterThan(s,vec3(1))))return 1.;
  float t=1./2048.,r=0.; for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)r+=step(s.z-.0016,texture(u_shadow,s.xy+vec2(x,y)*t*1.4).r); return r/9.;
}
struct Lit{vec3 d;vec3 s;};
Lit light(vec3 wp,vec3 N,vec3 V,float gloss,float wrap){
  Lit o; float sh=shade(wp+N*.05); float nl=clamp((dot(N,u_keyDir)+wrap)/(1.+wrap),0.,1.)*sh;
  o.d=u_keyCol*nl+mix(u_fillDown,u_fillUp,N.y*.5+.5); vec3 H=normalize(u_keyDir+V); float pw=mix(8.,160.,gloss*gloss);
  o.s=u_keyCol*pow(max(dot(N,H),0.),pw)*nl*(.3+3.*gloss);
  float rm=pow(1.-clamp(dot(N,V),0.,1.),2.6)*smoothstep(-.2,.7,dot(N,u_rimDir)); o.d+=u_rimCol*rm;
  for(int i=0;i<u_nl;i++){vec3 L=u_lp[i].xyz-wp;float d=length(L),R=u_lp[i].w;if(d>=R)continue;L/=max(d,1e-3);float a=1.-d/R;a=a*a;float n=max((dot(N,L)+wrap)/(1.+wrap),0.);
    o.d+=u_lc[i].rgb*a*n;o.s+=u_lc[i].rgb*a*pow(max(dot(N,normalize(L+V)),0.),pw)*(.3+2.*gloss);}
  return o;
}
vec3 fogged(vec3 c,vec3 wp){float d=length(wp-u_eye);return mix(c,u_fogCol,1.-exp(-d*u_fog));}
"""

MESH_VS = COMMON + """
in vec3 in_pos; in vec3 in_nrm; in vec2 in_uv;
in vec4 i0; in vec4 i1; in vec4 i2; in vec4 i_col; in vec4 i_par;
out vec3 wp; out vec3 nr; out vec2 uv; out vec3 lp; flat out vec4 col; flat out vec4 par; out vec3 ln;
void main(){ vec4 p=vec4(in_pos,1); wp=vec3(dot(i0,p),dot(i1,p),dot(i2,p)); mat3 m=transpose(mat3(i0.xyz,i1.xyz,i2.xyz));
  vec3 c0=cross(m[1],m[2]),c1=cross(m[2],m[0]),c2=cross(m[0],m[1]); nr=mat3(c0,c1,c2)*in_nrm*sign(dot(m[0],c0)); ln=in_nrm;
  uv=in_uv; lp=in_pos*vec3(length(m[0]),length(m[1]),length(m[2])); col=i_col; par=i_par; gl_Position=u_vp*vec4(wp,1); }
"""

# par: x emissive strength, y material, z seed, w alpha-mode (0 opaque, 1 blended skin, 2 additive skin)
MESH_FS = COMMON + NOISE + SKY + LIGHT + """
in vec3 wp; in vec3 nr; in vec2 uv; in vec3 lp; flat in vec4 col; flat in vec4 par; in vec3 ln; out vec4 o;
uniform sampler2D u_skin; uniform int u_hasSkin; uniform vec2 u_scroll; uniform vec4 u_pulse; uniform vec3 u_pulseCol; uniform float u_pulseOn;
float tri(vec3 p,vec3 n,float k){vec3 a=abs(n);a/=a.x+a.y+a.z;return fbm(p.yz*k+5.)*a.x+fbm(p.xz*k+11.)*a.y+fbm(p.xy*k)*a.z;}
void main(){
  if(dot(u_clip.xyz,wp)<u_clip.w)discard;
  vec3 N=normalize(nr),V=normalize(u_eye-wp); if(dot(N,V)<0.)N=-N; int mat=int(par.y+.5); float seed=par.z;
  vec4 tx=u_hasSkin==1?texture(u_skin,uv+u_scroll):vec4(1); vec3 base=lin(col.rgb); float gloss=.35,a=col.a; vec3 c;
  if(par.w>.5){ base*=lin(tx.rgb); a*=tx.a; if(a<.004)discard; vec3 e; if(par.w<1.5&&par.x<=1.001){Lit L=light(wp,N,V,.3,.6);e=base*L.d*1.0+L.s*.10;}else e=base*max(par.x,1.);
    float add=par.w>1.5?1.:0.; e=fogged(e,wp); o=vec4(e*a,a*(1.-add)); return; }
  if(u_hasSkin==1)base*=lin(tx.rgb);
  if(par.x>0.){ c=base*par.x; float f=pow(1.-clamp(dot(N,V),0.,1.),2.); c*=mix(1.,.72,f); }
  else {
    if(mat==1){ float n=tri(lp+seed*7.,ln,1.1),n2=tri(lp+seed*3.,ln,4.3); float q=u_hasSkin==1?.35:1.; base*=mix(1.,.55+.75*n+.45*(n2-.5),q); N=normalize(N+(vec3(n2,n,1.-n2)-.5)*.35); gloss=.16; }
    else if(mat==2){ gloss=.95; }
    else if(mat==3){ gloss=.8; }
    else if(mat==4){ float n=tri(lp+seed*7.,ln,.8); base*=.72+.55*n; gloss=.45; }
    Lit L=light(wp,N,V,gloss,mat==0?.25:.08); float fr=pow(1.-clamp(dot(N,V),0.,1.),4.);
    if(mat==2){ // cut stone: painted depth behind a hard polished skin
      vec3 T=refract(-V,N,.62); vec2 off=vec2(dot(T,normalize(cross(N,vec3(.2,1,.1)))),dot(T,vec3(0,1,0)))*.28;
      vec3 deep=u_hasSkin==1?lin(texture(u_skin,uv*.72+off+vec2(h1(floor(dot(ln,vec3(7,13,29))*9.+.5)),h1(floor(dot(ln,vec3(17,3,11))*9.+.5)))).rgb):vec3(.4);
      vec3 R=reflect(-V,N); float key=smoothstep(.55,.98,dot(R,normalize(vec3(.35,.75,.45))))+.7*smoothstep(.80,.97,dot(R,normalize(vec3(-.7,.35,.5))))+.5*smoothstep(.86,.99,dot(R,normalize(vec3(.1,-.4,.9))));
      float facet=.45+.55*h1(floor(dot(ln,vec3(31,57,13))*21.)+seed);
      c=lin(col.rgb)*deep*(.45+2.3*facet)*(.65+L.d*.75)+base*(.10+.55*pow(max(tx.r+tx.g-.9,0.),1.5))*(.5+L.d)+mix(lin(col.rgb)*1.6,vec3(1),.28)*key*u_env*(.35+1.1*dot(deep,vec3(.33)))+L.s*.35+sky(R,0.)*fr*.6;
    } else { c=base*L.d+L.s*(mat==3?base*1.6:u_hasSkin==1?base*.6:vec3(.35)); vec3 R=reflect(-V,N); if(mat==3)c+=base*.16+base*(.25+.75*fr)*(u_env*(smoothstep(.2,.9,R.y)*.9+.35*smoothstep(.7,.95,dot(R,normalize(vec3(-.6,.2,.7)))))+sky(R,0.)*.5); else c+=sky(R,0.)*fr*gloss*.5; }
  }
  if(par.x<0.)c+=base*-par.x; // lit, with a little of its own light
  if(u_pulseOn>.5){ float at=u_pulse.w>0.?uv.x*u_pulse.w:lp.z; float g=exp(-pow((at-u_pulse.x)/u_pulse.y,2.)); c+=u_pulseCol*g*u_pulse.z*(.35+.65*max(dot(base,vec3(.6)),.25)); }
  o=vec4(fogged(c,wp)*a,a);
}
"""

SHADOW_FS = "#version 450\nvoid main(){}"

SURF_VS = COMMON + """
in vec3 in_pos; in vec3 in_nrm; in vec2 in_uv; in float in_strain; out vec3 wp; out vec3 nr; out vec2 uv; out float st;
void main(){ wp=in_pos; nr=in_nrm; uv=in_uv; st=in_strain; gl_Position=u_vp*vec4(wp,1); }
"""

SURF_FS = COMMON + NOISE + SKY + LIGHT + """
in vec3 wp; in vec3 nr; in vec2 uv; in float st; out vec4 o;
uniform sampler2D u_paint,u_accent; uniform int u_hasAccent,u_np,u_me; uniform vec4 u_seed[14]; uniform vec2 u_stretch; uniform float u_rough,u_phase[10];
uniform vec3 u_col,u_accCol,u_rimC,u_edgeCol; uniform float u_accB,u_bright,u_flow,u_rimW,u_op,u_wear,u_edge,u_tension; uniform vec2 u_accT;
float sn(vec2 p,int k){return(sin(23.*p.x+7.*p.y+u_phase[k])+.6*sin(41.*p.x-19.*p.y+u_phase[k+1])+.45*sin(5.*p.x+67.*p.y+u_phase[k+2])+.28*sin(97.*p.x+31.*p.y+u_phase[k+3])+.2*sin(-61.*p.x+113.*p.y+u_phase[k+4]))/2.5;}
void main(){
  if(dot(u_clip.xyz,wp)<u_clip.w)discard; float torn=1.;
  if(u_np>0&&u_me>=0){ vec2 w=uv+u_rough*vec2(sn(uv,0),sn(uv.yx,5)); float me=length((w-u_seed[u_me].xy)*u_stretch),other=1e9;
    for(int i=0;i<u_np;i++)if(i!=u_me)other=min(other,length((w-u_seed[i].xy)*u_stretch)); torn=(other-me)*.5; float th=0.;
    if(u_wear>0.){ float strands=vn(vec2(uv.x*5.+u_phase[0],uv.y*95.))*.6+vn(vec2(uv.x*17.,uv.y*31.))*.4; th=u_wear*u_seed[u_me].z*1.25*(.35+1.1*strands); }
    if(torn<=th)discard; torn-=th; }
  vec4 P=texture(u_paint,uv); if(P.a<.35)discard;
  vec3 N=normalize(nr),V=normalize(u_eye-wp); float face=dot(N,V); if(face<0.)N=-N; float graze=1.-abs(face);
  Lit L=light(wp,N,V,.55,.5); vec3 paint=lin(P.rgb*u_col);
  float lum=dot(paint,vec3(.3,.5,.2)); vec3 c=paint*(L.d*.9+.18)+paint*lum*2.6*u_bright; c+=L.s*(.15+paint*.7)*.55;
  c*=face<0.?.62:1.; c+=paint*pow(graze,3.)*1.6*u_bright;
  if(u_hasAccent==1){ vec4 A=texture(u_accent,vec2(uv.x*u_accT.x-u_flow,uv.y*u_accT.y)); c+=lin(A.rgb*u_accCol)*A.a*A.a*u_accB*(face<0.?.55:1.); }
  float eg=min(min(uv.x,1.-uv.x)*2.2,min(uv.y,1.-uv.y)); float fw=max(fwidth(eg),1e-5);
  if(u_rimW>0.){ float n=.4+.9*vn(vec2(uv.x*37.,uv.y*23.)); c+=lin(u_rimC)*smoothstep(u_rimW*n+fw,u_rimW*n*.2,eg)*2.2; }
  if(u_np>0&&u_me>=0&&u_edge>0.)c+=u_edgeCol*u_edge*(exp(-torn/.008)*5.+exp(-torn/.04)*.5);
  c+=u_accCol*u_accCol*min(st*st,.45)*2.4*step(.001,st)*pow(vn(uv*vec2(46,90)),1.5)*1.6;
  o=vec4(fogged(c,wp),1);
}
"""

SPRITE_VS = COMMON + """
in vec3 in_pos; in vec2 in_uv; in vec4 in_col; in vec3 in_par; out vec2 uv; out vec4 col; flat out vec2 par; out vec3 wp; out float vd;
void main(){ wp=in_pos; uv=in_uv; col=in_col; par=in_par.xy; vec4 p=u_vp*vec4(in_pos,1); gl_Position=p; vec4 q=u_vp*vec4(in_pos+normalize(u_eye-in_pos)*in_par.z,1); gl_Position.z=q.z/q.w*p.w; vd=p.w; }
"""


def sprite_fs(units: int) -> str:
    cases = "".join(f"case {i}:t=textureGrad(u_t{i},uv,dx,dy);break;" for i in range(units))
    decl = "".join(f"uniform sampler2D u_t{i};" for i in range(units))
    return COMMON + decl + """
in vec2 uv; in vec4 col; flat in vec2 par; in vec3 wp; in float vd; out vec4 o; uniform sampler2D u_depth; uniform vec2 u_res; uniform vec2 u_nf; uniform float u_soft;
void main(){ if(dot(u_clip.xyz,wp)<u_clip.w)discard; vec2 dx=dFdx(uv),dy=dFdy(uv); vec4 t; switch(int(par.x+.5)){""" + cases + """default:t=vec4(1);}
  float a=max(0.,t.a-.012)*1.0122*col.a; a=mix(a,pow(a,1.6),par.y); if(a<.0005)discard; /* added light is judged on screen, as the engine does, so faint edges stay faint */ if(u_soft>0.){float z=texture(u_depth,gl_FragCoord.xy/u_res).r*2.-1.;float d=2.*u_nf.x*u_nf.y/(u_nf.y+u_nf.x-z*(u_nf.y-u_nf.x));a*=clamp((d-vd)/u_soft+.15,0.,1.);}
  vec3 c=lin(t.rgb)*col.rgb; float f=exp(-length(wp-u_eye)*u_fog); c=mix(u_fogCol*(1.-par.y),c,f); a*=mix(1.,f,par.y); o=vec4(c*a,a*(1.-par.y)); }
"""


FULL_VS = "#version 450\nin vec2 in_p; out vec2 uv; void main(){uv=in_p*.5+.5;gl_Position=vec4(in_p,.99999,1);}"

SKY_FS = COMMON + NOISE + SKY + "in vec2 uv; out vec4 o; uniform mat4 u_ivp; void main(){vec4 q=u_ivp*vec4(uv*2.-1.,1,1);vec3 d=normalize(q.xyz/q.w-u_eye);o=vec4(mix(sky(d,1.),u_fogCol,(1.-smoothstep(0.,.12,abs(d.y)))*clamp(u_fog*60.,0.,.8)),1);}"

GROUND_VS = COMMON + "in vec2 in_p; uniform float u_y,u_ext; out vec3 wp; void main(){wp=vec3(u_eye.x,0,u_eye.z)+vec3(in_p.x,0,in_p.y)*u_ext;wp.y=u_y;gl_Position=u_vp*vec4(wp,1);}"

GROUND_FS = COMMON + NOISE + SKY + LIGHT + """
in vec3 wp; out vec4 o; uniform sampler2D u_mirror; uniform vec2 u_res; uniform int u_kind; uniform vec3 u_a,u_b; uniform float u_tile,u_reflect,u_gloss,u_blur;
void main(){
  vec3 V=normalize(u_eye-wp),N=vec3(0,1,0); vec3 base=lin(u_a); float d=length(wp-u_eye),gl=u_gloss,rough=0.;
  if(u_kind==1){ vec2 q=wp.xz/u_tile; float row=floor(q.y); q.x+=.5*mod(row,2.); vec2 i=vec2(floor(q.x),row),f=fract(q); float r=h2(i),r2=h2(i+19.); vec2 e=min(f,1.-f)*u_tile; float g=min(e.x,e.y);
    float w=fwidth(g)+.02; float groove=smoothstep(.05+.05*r,.05+.05*r+w,g+(fbm3(wp.xz*1.4)-.5)*.09); float wear=fbm(wp.xz*.55+r*3.);
    base=lin(mix(u_a,u_b,r*.6+.4*wear))*(.62+.55*wear); base*=mix(.30,1.,groove); N=normalize(vec3((r-.5)*.05,1,(r2-.5)*.05)+vec3(fbm3(wp.xz*2.1)-.5,0,fbm3(wp.xz*2.1+7.)-.5)*.16*step(d,120.)); rough=.5+wear; gl*=.4+.9*(1.-wear); }
  else if(u_kind==2){ float n=fbm(wp.xz*.11); base=lin(mix(u_a,u_b,n)); N=normalize(vec3(fbm3(wp.xz*.35)-.5,30.,fbm3(wp.xz*.35+5.)-.5)); }
  Lit L=light(wp,N,V,gl,0.); vec3 c=base*L.d+L.s*.5*gl; float fr=.04+.96*pow(1.-clamp(dot(N,V),0.,1.),4.);
  if(u_reflect>0.){ vec2 s=gl_FragCoord.xy/u_res; vec2 k=N.xz*vec2(.6,1.2)*.5+vec2(0,0); vec3 m=vec3(0); float bl=u_blur*(1.+rough); for(int i=0;i<7;i++){vec2 of=vec2((h1(float(i)+wp.x*0.)-.5)*.5,(float(i)-3.)/3.)*bl;m+=texture(u_mirror,s+k*.08+of*vec2(.6,1.)).rgb;} c+=m/7.*u_reflect*mix(.35,1.,fr); }
  o=vec4(fogged(c,wp),1);
}
"""

# waves: x,y direction * frequency, z amplitude, w speed
SEA_VS = COMMON + """
in vec2 in_p; uniform vec4 u_wave[8]; uniform float u_y; uniform vec2 u_center; uniform float u_waveT; uniform vec4 u_bump[8]; out vec3 wp; out vec2 rest;
void main(){ float r=length(in_p); vec2 p=in_p*(1.+r*r*r*18.)*70.+u_center; rest=p; float far=exp(-length(p-u_center)*.004); vec3 q=vec3(p.x,u_y,p.y);
  for(int i=0;i<8;i++){vec4 w=u_wave[i];float ph=dot(p,w.xy)-w.w*u_waveT;q.y+=w.z*sin(ph)*far;q.xz-=normalize(w.xy+1e-6)*w.z*.7*cos(ph)*far;}
  for(int i=0;i<8;i++){vec4 b=u_bump[i];float d=length(p-b.xy);q.y+=b.z*exp(-d*d/(b.w*b.w));}
  wp=q; gl_Position=u_vp*vec4(wp,1); }
"""

SEA_FS = COMMON + NOISE + SKY + LIGHT + """
in vec3 wp; in vec2 rest; out vec4 o; uniform vec4 u_wave[8]; uniform float u_waveT; uniform vec3 u_deep,u_mid,u_light,u_foamCol; uniform sampler2D u_mirror; uniform vec2 u_res; uniform vec4 u_ring[24]; uniform vec4 u_ring2[24]; uniform int u_nr; uniform float u_reflect;
void main(){
  vec3 V=normalize(u_eye-wp); float dist=length(wp-u_eye); vec3 N=vec3(0,1,0); float far=exp(-dist*.004);
  for(int i=0;i<8;i++){vec4 w=u_wave[i];float ph=dot(rest,w.xy)-w.w*u_waveT;N.xz-=w.xy*w.z*cos(ph)*far;}
  vec2 p=rest*vec2(.055,.16); p.y+=u_waveT*.05; vec2 warp=vec2(fbm3(p*1.3+u_waveT*.05),fbm3(p*1.7+13.-u_waveT*.04)); float n=fbm(p+warp*1.7); float n2=fbm(p*2.7-warp*1.1+u_waveT*.06);
  float e=.05; N.x+=(fbm3(rest*.33+vec2(e,0)+u_waveT*.12)-fbm3(rest*.33-vec2(e,0)+u_waveT*.12))*3.2*exp(-dist*.02); N.z+=(fbm3(rest*.33+vec2(0,e)+9.+u_waveT*.1)-fbm3(rest*.33-vec2(0,e)+9.+u_waveT*.1))*3.2*exp(-dist*.02); N=normalize(N);
  float band=smoothstep(.46,.60,n)-smoothstep(.62,.80,n); float crest=smoothstep(.02,.10,abs(n-.52)); vec3 c=mix(u_deep,u_mid,smoothstep(.30,.70,n2)); c=mix(c,u_light,band*.55*(1.-.5*crest));
  float line=smoothstep(.030,.006,abs(n-.555))*smoothstep(.35,.65,n2); c+=u_light*line*.85*exp(-dist*.006);
  vec3 R=reflect(-V,N); R.y=abs(R.y); float fr=.03+.97*pow(1.-clamp(dot(N,V),0.,1.),5.); c+=sky(normalize(R),0.)*fr*.55;
  vec2 az=normalize(u_moonDir.xz+1e-5); vec3 H=normalize(u_moonDir+V); float sp=pow(max(dot(N,H),0.),90.); vec2 toe=normalize(wp.xz-u_eye.xz); float col=pow(max(dot(toe,az),0.),420.); float gz=log2(max(dist,8.)/16.); float g0=floor(gz),gf=fract(gz); float k0=exp2(-g0); vec2 gp=vec2(dot(rest,vec2(-az.y,az.x)),dot(rest,az));
  float gl=mix(fbm(vec2(gp.x*1.1*k0+warp.x,gp.y*3.2*k0-u_waveT*.9)),fbm(vec2(gp.x*.55*k0+warp.x,gp.y*1.6*k0-u_waveT*.9)),gf);
  c+=u_moonCol*sp*.75*(.10+.90*smoothstep(.47,.62,gl)); c+=u_moonCol*col*smoothstep(.55,.70,gl)*.42*pow(1.-clamp(V.y,0.,1.),2.)*smoothstep(8.,40.,dist)*clamp(.35+dot(N,H),0.,1.);
  Lit L=light(wp,N,V,.8,.4); for(int i=0;i<u_nl;i++){vec3 Q=u_lp[i].xyz-wp;float d=length(Q),r=u_lp[i].w;if(d<r){float a=1.-d/r;c+=u_lc[i].rgb*a*a*(.10+.55*smoothstep(.45,.7,n))*.55;}}
  c+=L.s*.10; if(u_reflect>0.){vec2 s=gl_FragCoord.xy/u_res+N.xz*vec2(.05,.13);vec3 m=vec3(0);for(int i=0;i<5;i++)m+=texture(u_mirror,s+vec2((h1(float(i))-.5)*.01,(float(i)-2.)*.012)).rgb;c+=m/5.*u_reflect*(.22+.78*fr);}
  float foam=0.,arcs=0.; for(int i=0;i<u_nr;i++){vec4 r=u_ring[i],k=u_ring2[i];vec2 q=(rest-r.xy)*vec2(1.,k.w);float d=length(q);float ang=atan(q.y,q.x);float rag=fbm3(vec2(ang*2.3+float(i),d*.35-u_waveT*.25))*2.-1.;float ring=exp(-pow((d-r.z+rag*k.y)/k.y,2.));float fill=smoothstep(r.z+rag*k.y,r.z*.45,d)*k.z;float m=(ring+fill)*r.w; foam+=m; if(m>.02)arcs+=m*fbm(vec2(ang*1.6+float(i)*3.1,d*.85-u_waveT*.5)+warp*.6);}
  vec2 fw=rest*.42; float cells=1.; for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=floor(fw+warp*1.4)+vec2(x,y);vec2 of=vec2(h2(g),h2(g+31.));cells=min(cells,length(g+of-fw-warp*1.4));}
  float ridge=1.-abs(arcs/max(foam,.02)*2.-1.); float lace=smoothstep(.70,1.0,ridge+.55*(fbm(rest*1.3-warp)-.5)+.10*cells); float fm=clamp(foam,0.,1.6); float a=smoothstep(.0,.55,fm*(.10+.95*lace)-.12)*clamp(fm*1.6,0.,1.); c=mix(c,u_foamCol*(.55+.6*n+L.d*.35),clamp(a,0.,1.)); c+=u_foamCol*fm*.05;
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
GRADE_FS = """#version 450
in vec2 uv; out vec4 o; uniform sampler2D u_src,u_bloom; uniform float u_strength,u_exposure,u_br,u_ct,u_sat,u_vig,u_seed; uniform vec3 u_tint;
float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
void main(){ vec3 c=texture(u_src,uv).rgb+texture(u_bloom,uv).rgb*u_strength; c*=u_exposure; float m=max(c.r,max(c.g,c.b)); c+=vec3(max(m-1.6,0.))*.10*vec3(1.);
  vec3 k=max(c-.62,0.); c=min(c,.62)+.38*(1.-exp(-k/.62)); vec2 q=uv-.5; c*=1.-u_vig*dot(q,q)*1.6; c=pow(c,vec3(1./2.2)); c+=u_br; c=(c-.5)*(1.+u_ct)+.5; float l=dot(c,vec3(.299,.587,.114)); c=mix(vec3(l),c,1.+u_sat); c*=u_tint; c+=(h(gl_FragCoord.xy+u_seed)-.5)/200.; o=vec4(clamp(c,0.,1.),1); }
"""
