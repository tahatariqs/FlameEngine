// A lake of blood, slime, water or molten light seen from above: slow folds that turn into each other, rings where drops fall in, a wet rim. For a flipbook: T loops.
uniform float rings; // = 5.0
uniform float ragged; // = 0.06
vec4 paint(vec2 uv, vec2 p){
  float r=length(p), an=atan(p.y,p.x); vec2 go=.16*vec2(cos(TAU*T),sin(TAU*T));
  float edge=.93-ragged*(fbm(vec2(cos(an),sin(an))*2.2+3.,0.,4)*.9+.6); float depth=edge-r;
  vec2 w=vec2(fbm(p*1.7+go+2.,0.,3),fbm(p*1.7-go+9.,0.,3)); vec2 q=p+w*.62; float swirl=.9*(1.-r); q=mat2(cos(swirl),-sin(swirl),sin(swirl),cos(swirl))*q;
  float fold=ridged(q*2.2+go*1.3,0.,2), fine=ridged(q*4.6+w*2.-go,0.,2), wave=0.;
  for(int i=0;i<9;i++){ float f=float(i); if(f>=rings) break; float s=fract(T+hash(f*4.1)); vec2 c=.62*vec2(hash(f*7.3)-.5,hash(f*2.9)-.5)*2.; float d=length(p-c), front=s*.55; wave+=sin((d-front)*70.)*exp(-pow((d-front)*11.,2.))*(1.-s)*(1.-s)*1.5; }
  float h=fold*.78+fine*.24+wave*.40; float lit=clamp(h+.26*(p.y*.7-p.x*.5),0.,1.6);
  float x=.13; x=mix(x,.27,smoothstep(.36,.40,lit)); x=mix(x,.42,smoothstep(.62,.655,lit)); x=mix(x,.58,smoothstep(.86,.885,lit)); x=mix(x,.94,smoothstep(1.06,1.08,lit));
  float rim=smoothstep(.075,.0,depth); x=mix(x,.33,rim*.8); float lip=noise(vec2(cos(an),sin(an))*2.6+go*2.+5.,0.); x=mix(x,.84,smoothstep(.004,-.004,abs(depth-.034)-.017*smoothstep(-.05,.5,lip)));
  return vec4(ramp(clamp(x,.03,1.)),smoothstep(0.,.008,depth));
}
