// wraps: u
// Light that shoots along a thread: a few bright heads with long tails, made to run fast along a strand of its own.
uniform float heads; // = 3.0
float ink(vec2 uv, vec2 p){
  float u=uv.x, y=uv.y*2.-1.; float v=0.; for(int i=0;i<int(heads);i++){ float f=float(i),c=(f+.7*hash(f*3.1))/heads,L=.12+.16*hash(f*5.3); float d=fract(c-u+1.); float t=1.-d/L; if(t>0.){ float nose=smoothstep(1.,.93,t); float w=(.05+.50*t*t)*sqrt(max(nose,0.))+.001; v+=pow(t,1.7)*(smoothstep(w,w*.1,abs(y))*.55+smoothstep(w*.35,0.,abs(y))*.9); } }
  v+=.10*smoothstep(.25,.0,abs(y))*(.6+.6*noise(vec2(u*24.,1.),24.)); return v*smoothstep(1.,.8,abs(y)); }
