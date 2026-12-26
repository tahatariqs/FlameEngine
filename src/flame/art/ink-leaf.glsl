// One black splinter of ink with a hot edge, pointed at both ends: throw many of them off a cut, long along their flight. Needs alpha, not added light.
uniform float wide; // = 0.34
uniform float hot; // = 1.0
vec4 paint(vec2 uv, vec2 p){
  float y=p.y/.94; float w=wide*pow(max(0.,1.-y*y),1.15)*(1.+.28*noise(vec2(y*4.,3.)))*(.88+.12*smoothstep(-.4,.4,y)); float x=p.x-.16*(1.-y*y)-.04*noise(vec2(y*7.,1.)); float in_=cut(w-abs(x),0.);
  float n=fbm(vec2(p.x*22.,p.y*3.)); float rim=cut(x/max(w,1e-3),.52+.3*n)*in_*hot; float white=cut(x/max(w,1e-3),.80+.2*n)*in_*hot; vec3 C=ramp(0.); C=mix(C,ramp(.55),rim); C=mix(C,ramp(.95),white); return vec4(C,in_*edge(p));
}
