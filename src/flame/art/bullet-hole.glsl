// What a bullet leaves in a wall: a hole, what broke away round it and the cracks. Lies on the surface; lay it on with alpha. `made` = 0 stone or plaster, 1 metal, 2 glass, 3 wood.
uniform float made; // = 0.0
vec4 paint(vec2 uv, vec2 p){
  float r=length(p),a=atan(p.y,p.x); vec2 d=vec2(cos(a),sin(a)); float n=fbm(p*4.,0.,5),up=p.y/max(r,.001);
  if(made<.5){ float edge=.34+.16*fbm(d*2.2,0.,4)+.06*fbm(d*8.,0.,3),chip=smoothstep(edge,edge-.05,r),hole=smoothstep(.13,.09,r+.03*n); float slope=clamp(.5-.55*up*smoothstep(.05,.3,r),0.,1.);
    vec3 c=mix(vec3(.62,.60,.57),vec3(.24,.23,.22),slope)*(.75+.5*fbm(p*14.,0.,4)); float cr=0.; for(int i=0;i<7;i++){ float b=(float(i)+hash(float(i)*3.1))/7.*TAU,far=mix(.5,.95,hash(float(i)*7.7)),t; vec2 k=p+.05*vec2(fbm(p*6.,0.,3),fbm(p*6.+9.,0.,3)); cr=max(cr,smoothstep(.014,.004,segment(k,vec2(0),vec2(cos(b),sin(b))*far,t))*(1.-t)); }
    float dust=.45*smoothstep(.95,.3,r+.2*n)*(1.-chip); c=mix(c,vec3(.015),hole); vec3 o=mix(vec3(.70,.68,.64),c,chip); o=mix(o,vec3(.08),cr*(1.-chip)); return vec4(o,clamp(max(max(chip,dust*.6),cr*.85),0.,1.)*smoothstep(1.,.9,r)); }
  if(made<1.5){ float hole=smoothstep(.20,.17,r+.02*n),lip=smoothstep(.38,.24,r+.05*fbm(d*5.,0.,3)); float shine=pow(clamp(.5+.5*dot(d,normalize(vec2(-.4,1.))),0.,1.),3.); vec3 c=mix(vec3(.10,.10,.11),vec3(.95,.93,.88),shine*smoothstep(.17,.24,r)); float bare=smoothstep(.62,.36,r+.14*fbm(d*7.,0.,4)); c=mix(vec3(.55,.55,.56)*(.8+.5*fbm(p*vec2(30.,4.),0.,3)),c,lip); c=mix(c,vec3(.01),hole);
    float soot=.5*smoothstep(.95,.3,r+.25*n); return vec4(mix(vec3(.05),c,max(bare,lip)),clamp(max(max(bare,lip),soot),0.,1.)*smoothstep(1.,.9,r)); }
  if(made<2.5){ float ring=0.,ray=0.; for(int i=0;i<13;i++){ float f=float(i),b=(f+.7*hash(f*3.1))/13.*TAU,far=mix(.55,1.,hash(f*7.7)),t; vec2 k=p+.03*vec2(noise(p*5.),noise(p*5.+9.)); ray=max(ray,smoothstep(.012,.003,segment(k,vec2(0),vec2(cos(b),sin(b))*far,t))*(1.-.6*t)); }
    for(int i=0;i<4;i++){ float R=.16+.17*float(i)+.05*noise(d*3.+float(i)*7.); ring=max(ring,smoothstep(.012,.003,abs(r-R))*step(.35,hash(floor((a+float(i))*2.1)+float(i)*5.))*(1.-.2*float(i))); }
    float frost=smoothstep(.26,.10,r+.06*n),hole=smoothstep(.075,.055,r+.02*n); vec3 c=mix(vec3(.80,.88,.90),vec3(.02),hole); return vec4(c,clamp(max(max(ray,ring)*.85,max(frost*.75,hole)),0.,1.)*smoothstep(1.,.92,r)); }
  { float hole=smoothstep(.15,.11,r+.03*n); vec2 q=p*vec2(1.,.42); float torn=smoothstep(.36,.28,length(q)*1.5+.12*fbm(vec2(p.x*12.,p.y*1.5),0.,4)); vec3 c=mix(vec3(.72,.53,.33),vec3(.36,.22,.11),fbm(vec2(p.x*22.,p.y*2.),0.,4)*.5+.5); c=mix(c,vec3(.02,.012,.008),hole); return vec4(c,clamp(torn,0.,1.)*smoothstep(1.,.9,r)); }
}
