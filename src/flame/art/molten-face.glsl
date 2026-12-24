// The inside of something cut in half while still hot: blotchy glowing flesh of rock with an uneven white-hot rind. For the seamSkin of a split-solid.
// wraps: solid
uniform float rind; // = 0.6
uniform float blotch; // = 0.6
float ink(vec2 uv, vec2 p){
  float r=length(p); float a=atan(p.y,p.x); float w=fbm(p*2.6), w2=fbm(p*7.+w*2.); float n=fbm(vec2(cos(a),sin(a))*3.4+4.), n2=fbm(vec2(cos(a),sin(a))*11.);
  float v=.42+.20*w+.16*w2; float spots=fbm(p*vec2(5.5,3.6)+9.+w); v-=blotch*.30*cut(spots,.16)+blotch*.12*cut(spots,.27); v+=.10*cut(fbm(p*9.+3.),.20)+.10*smoothstep(.5,.95,r);
  float width=.035+.10*rind*smoothstep(-.35,.55,n+.35*n2); float e=1.-r; v+=.62*cut(width+.03*w2-e,.0)+.22*exp(-e/(width*1.6)); v+=.35*cut(width*.45+.02*w2-e,.0);
  v+=.10*ridged(p*6.+w,0.,4); return max(v,.10); }
