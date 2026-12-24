// One heavy billow of painted smoke for a flipbook: round lobes that roll and swell, dark on top and lit from below by the fire they came from, then thinning out in torn wisps. The palette runs from the dark top to the glowing underside.
uniform float glow; // = 1.0
vec4 paint(vec2 uv, vec2 p){
  float t=T, grow=mix(.62,.90,pow(t,.5)); vec2 q=p/grow; vec2 w=vec2(fbm(q*1.6+vec2(2.3,-t*.9),0.,4),fbm(q*1.6+vec2(9.1,-t*1.1),0.,4)); q+=w*.16;
  float top=-1., lit=0.; // the lobe that stands furthest out gives the shape its light
  for(int i=0;i<11;i++){ float f=float(i), a=TAU*(f*.618+.05*hash(f*2.7))+.5*t*(hash(f*4.1)-.5), k=sqrt((f+.3)/11.)*.60; vec2 c=vec2(cos(a),sin(a))*k; float r=.27+.17*hash(f*5.3)+.05*t; vec2 d=(q-c)/r; float z=1.-dot(d,d);
    if(z>0.){ float h=sqrt(z)*r+.22*hash(f*8.7)+.10*(1.-k); if(h>top){ top=h; vec3 n=normalize(vec3(d,sqrt(z)+.15)); lit=dot(n,normalize(vec3(.25,-.92,.35))); } } }
  float n=fbm(q*4.6+w*1.6-vec2(0,t*1.2),0.,5); float body=top>0.?top+.16*n:-.1+.2*n; float thin=smoothstep(.45,1.,t); body-=thin*(.34+.55*(fbm(q*3.1+w*2.+t,0.,4)+.35));
  if(body<.03)return vec4(0);
  float x=.42+.40*lit+.26*n-.42*t*(1.-.3*glow); float v=.10+.15*cut(x,.12)+.15*cut(x,.30)+.18*cut(x,.50)+.20*cut(x,.70)+.18*cut(x,.90);
  float crease=smoothstep(.10,.03,body); v=mix(v,min(1.,v+.16),crease*step(.3,x));
  return vec4(ramp(v),smoothstep(.03,.06,body)*(1.-smoothstep(.86,1.,t))*smoothstep(1.,.92,max(abs(p.x),abs(p.y)))); }
