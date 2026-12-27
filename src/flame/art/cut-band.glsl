// The picture itself is cut: one bowed band of colour from edge to edge, white and boiling in its heart, torn into tongues that lean back along the stroke, with ink running dry outside. U runs along the cut. As a flipbook it opens, burns and closes to a hair.
uniform float wide; // = 0.62
uniform float black; // = 1.0
uniform float bow; // = 0.16
uniform float stretch; // = 1.0
vec4 paint(vec2 uv, vec2 p){
  float open=T<.0001?1.:pow(clamp(T/.18,0.,1.),.6)*(1.-pow(clamp((T-.40)/.60,0.,1.),1.6)); float x=p.x, y=p.y+bow*2.*x*x*(.6+.4*open);
  x*=stretch; float drift=T*1.4; float side=y<0.?-1.:1.; float swirl=fbm(vec2(x*2.2-drift,p.y*5.+2.),0.,4), hair=fbm(vec2(x*3.5+T*3.,p.y*42.)), broad=fbm(vec2(x*3.-T*2.,p.y*9.+5.));
  float lean=x*9.-abs(y)*5.*min(stretch,2.)-drift*3.+swirl*1.6; float tongue=pow(abs(1.-2.*fract(lean+.37*side)),1.7)*(.45+.75*hash(floor(lean+.37*side)*3.1+side)); float fine=pow(abs(1.-2.*fract(lean*2.7)),1.5)*(.3+.6*hash(floor(lean*2.7)+7.*side));
  float taper=.30+.70*pow(max(0.,1.-p.x*p.x),.55); float w=wide*open*taper; float edge=.62+.42*tongue+.16*fine; float v=abs(y)/max(w*edge,1e-3)+.12*hair+.16*swirl;
  float ink=cut(1.30+.45*broad+.25*tongue-v,0.)*cut(broad+.7*hair+.46-.65*max(0.,v-1.),.12)*black; float col=cut(1.-v,0.); float mid=cut(.80+.30*swirl-v,0.); float hot=cut(.58+.42*swirl+.10*hair-v,0.); float core=cut(.30+.44*swirl+.12*broad-v,0.);
  float vein=cut(ridged(vec2(x*3.-T*5.+swirl,p.y*11.+swirl*2.))-.70,0.)*col; vec3 C=ramp(0.); C=mix(C,ramp(.30),col); C=mix(C,ramp(.50),mid); C=mix(C,ramp(.26),vein*(1.-hot)*.9); C=mix(C,ramp(.80),hot); C=mix(C,ramp(.62),vein*hot*(1.-core)*.7); C=mix(C,ramp(1.),core);
  float A=max(ink,col)*step(.004,w); return vec4(C,A*smoothstep(1.,.985,abs(p.y)));
}
