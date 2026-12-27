// A hard flame that stands out of a pipe toward +x: nitro, an afterburner, a cutting torch. White at the root, bright knots down its middle, torn at the end. Loops.
// loops
uniform float knots; // = 4.0
vec4 paint(vec2 uv, vec2 p){
  float x=uv.x, a=T*6.2832; vec2 go=vec2(cos(a),sin(a))*.35;
  float n=fbm(vec2(x*5.,p.y*3.+SEED)+go,99.,5)-.5, n2=fbm(vec2(x*14.,p.y*9.+SEED)+go.yx*1.6,99.,4)-.5;
  float w=mix(.34,.20,smoothstep(0.,.25,x))*(1.-pow(x,2.4))+.10*x; float y=abs(p.y+n*.55*x*x)/(w*(1.+n2*.9*x));
  float len=1.-smoothstep(.52,.98,x+n*.45+.10*sin(a+SEED)); float body=smoothstep(1.,.25,y)*len;
  float core=smoothstep(.55,.0,y)*(1.-smoothstep(.12,.72,x)); float dia=pow(.5+.5*cos(x*6.2832*knots-1.2),4.)*smoothstep(.42,.05,y)*(1.-smoothstep(.25,.80,x))*smoothstep(.02,.10,x);
  float v=clamp(.18+.50*body+.55*core+.65*dia-.35*x+n2*.25*x,0.,1.); float al=clamp(body*(.55+.6*core+.7*dia)+.0,0.,1.)*smoothstep(0.,.03,x)*smoothstep(1.,.92,x)*smoothstep(1.,.85,abs(p.y));
  return vec4(ramp(v),al); }
