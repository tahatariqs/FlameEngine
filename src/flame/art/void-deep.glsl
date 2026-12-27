// What lies far below an opening in the floor, seen from above: arms of mist that sink towards a black middle, gulfs between them, stars of every size. Lay several at different depths and turn them.
uniform float mist; // = 1.0
uniform float stars; // = 1.0
uniform float middle; // = 0.16
uniform float whirl; // = 0.9
float ink(vec2 uv, vec2 p){
  vec2 q=polar(p); float r=q.x, a=q.y+whirl*.16*log(max(r,.03));
  float w=fbm(vec2(a*4.,r*2.2),4.,4), w2=fbm(vec2(a*8.+3.,r*5.+w*1.6),8.,4), w3=fbm(vec2(a*16.+7.,r*11.+w2*2.),16.,3);
  float arms=.5+.5*sin(TAU*(a*3.)+w*4.2+r*3.); float m=arms*.42+w*.75+w2*.55-.02-smoothstep(.50,.98,r)*.9;
  float body=smoothstep(middle*.5,middle*1.9,r); float v=.09*cut(m,.0)+.11*cut(m+.2*w3,.16)+.14*cut(m+.3*w3,.34)+.20*smoothstep(.35,.8,m)*w3; v*=body*mist;
  for(int k=0;k<3;k++){ float n=7.+float(k)*8.; vec2 g=p*n+float(k)*3.7, c=floor(g), o=hash2(c+float(k)*11.); float h=hash(c+float(k)*5.+2.); vec2 d=fract(g)-.2-.6*o; float z=mix(.03,.10,pow(hash(c+9.),3.));
    v+=stars*step(.72,h)*(light(length(d),z)*1.3+.5*(light(abs(d.x)*3.+abs(d.y)*34.,z*2.5)+light(abs(d.y)*3.+abs(d.x)*34.,z*2.5))*step(.93,h))*(1.-.25*float(k))*smoothstep(.98,.80,r); }
  return clamp(v,0.,1.)*disc(p*1.02);
}
