// The picture itself is cut: one band of colour from edge to edge, white in its heart, with ink running dry along both sides. U runs along the cut. As a flipbook it opens, burns and closes to a hair.
uniform float wide; // = 0.62
uniform float black; // = 1.0
vec4 paint(vec2 uv, vec2 p){
  float open=T<.0001?1.:pow(clamp(T/.18,0.,1.),.6)*(1.-pow(clamp((T-.40)/.60,0.,1.),1.6)); float x=p.x, y=p.y+.05*noise(vec2(x*1.7,4.))*2.; float taper=.55+.45*pow(max(0.,1.-abs(x)),.35);
  float w=wide*open*taper; float hair=fbm(vec2(x*2.5+T*3.,p.y*38.)), broad=fbm(vec2(x*3.-T*2.,p.y*9.+5.)); float v=abs(y)/max(w,1e-3)+.16*hair+.08*broad;
  float ink=cut(1.36+.45*broad-v,0.)*cut(broad+.7*hair+.50-.65*max(0.,v-1.),.12)*black; float col=cut(.98-v,0.); float hot=cut(.66+.22*broad-v,0.); float core=cut(.36+.26*broad-v,0.);
  float run=cut(ridged(vec2(x*2.-T*6.,p.y*26.))-.62,0.)*col; vec3 C=ramp(0.); C=mix(C,ramp(.46),col); C=mix(C,ramp(.30),run*.8); C=mix(C,ramp(.80),hot); C=mix(C,ramp(1.),core);
  float A=max(ink,col)*step(.004,w); return vec4(C,A*smoothstep(1.,.985,abs(p.y)));
}
