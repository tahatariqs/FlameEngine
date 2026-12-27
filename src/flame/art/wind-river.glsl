// Wind you can see: long pale strokes that overtake each other, thin out and end in points, with a few turned-in curls. For a river, a trail or a strand.
// wraps: u
uniform float eat; // = 0.1
uniform float strokes; // = 13.0
vec4 paint(vec2 uv, vec2 p){
  float u=uv.x,y=uv.y*2.-1.; float A=0.,X=.6; for(int i=0;i<int(strokes);i++){ float k=float(i),h=hash(k*3.1),h2=hash(k*7.7),at=hash(k*5.3); float L=(.25+.55*h2)*(1.-.5*eat); float x=fract(u-at)/L; if(x>1.)continue; float c=(k+.5)/strokes*1.7-.85+.10*sin(TAU*(u+h))+.05*sin(TAU*(2.*u+h2)); float w=(.016+.060*h*h)*pow(max(0.,sin(3.1416*pow(x,.6))),.8)*(1.-.45*eat); float n=fbm(vec2(u*40.,k*3.),40.,2); float a=smoothstep(w,w*.55,abs(y-c)+.012*n)*step(eat*.75,h2+.18); if(a>A){A=a;X=mix(.55,1.,h2);} }
  float haze=.16*(1.-eat)*pow(max(0.,1.-y*y),2.)*fbm(vec2(u*6.,y*3.),6.,4); return vec4(ramp(X),max(A*.92,haze)); }
