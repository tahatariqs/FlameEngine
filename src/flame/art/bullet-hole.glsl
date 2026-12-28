// What a bullet leaves in a wall: a hole, what broke away round it and the cracks. Lies on the surface; lay it on with alpha. `made` = 0 stone or plaster, 1 metal, 2 glass, 3 wood, 4 brick.
uniform float made; // = 0.0
vec4 paint(vec2 uv, vec2 p){
  float r=length(p),a=atan(p.y,p.x); vec2 d=vec2(cos(a),sin(a)); float n=fbm(p*4.,0.,5),up=p.y/max(r,.001);
  if(made<.5||made>3.5){ // stone and brick break in facets: shells with straight edges, a dark deep middle, cracks, crumbs that lost their skin
    float red=step(3.5,made),tone=0.,deep=0.,chip=0.,rim=0.; vec2 w=p*vec2(.86+.42*hash(SEED*1.7),.86+.42*hash(SEED*2.9))+.09*vec2(fbm(p*4.,0.,4)-.5,fbm(p*4.+7.,0.,4)-.5); float wide=mix(.20,.44,hash(SEED*4.3));
    for(int i=0;i<6;i++){ float f=float(i),b=(f+.55*hash(f*3.7+SEED))/6.*TAU; vec2 c=vec2(cos(b),sin(b))*mix(.05,wide,hash(f*5.3+SEED)); float R=mix(.16,.40,hash(f*9.1+SEED)),e=-9.; // one shell: a leaning plane inside a polygon
      for(int j=0;j<5;j++){ float g=(float(j)+.7*hash(f*7.+float(j)*3.3+SEED))/5.*TAU; e=max(e,dot(w-c,vec2(cos(g),sin(g)))-R*mix(.62,1.,hash(f+float(j)*11.+SEED))); }
      float in1=smoothstep(.012,-.012,e+.02*(fbm(p*16.,0.,3)-.5)); vec2 lean=normalize(c+1e-3); float face=.52+.42*dot(lean,vec2(.25,-.95))+.30*(hash(f*13.+SEED)-.5); if(in1>0.){ tone=mix(tone,face,in1); rim=mix(rim,smoothstep(-.05,-.005,e),in1); } chip=max(chip,in1); }
    float hole=smoothstep(.135,.085,length(w)+.05*(n-.5)),near=smoothstep(.42,.08,length(w)); vec3 pale=red>.5?vec3(.47,.31,.245):vec3(.66,.64,.60),dark=red>.5?vec3(.20,.095,.07):vec3(.19,.185,.175);
    vec3 c=mix(dark,pale,clamp(tone,0.,1.))*(.72+.55*fbm(p*22.,0.,4))*(1.-.55*near); c*=mix(1.,.38+1.05*smoothstep(-.26,.30,-w.y+.10*(n-.5)),smoothstep(.50,.10,length(w))); c+=pale*rim*(red>.5?.06:.10+.30*smoothstep(.35,.8,tone)); // the pit lies in the shade of its upper edge, its lower lip is lit; fresh breaks are pale c=mix(c,vec3(.012,.010,.009),hole);
    float cr=0.; for(int i=0;i<6;i++){ float b=(float(i)+hash(float(i)*3.1+SEED))/6.*TAU,far=mix(.5,.95,hash(float(i)*7.7+SEED)),u; vec2 k=p+.06*vec2(fbm(p*6.,0.,3),fbm(p*6.+9.,0.,3)); cr=max(cr,smoothstep(.010,.002,segment(k,vec2(0),vec2(cos(b),sin(b))*far,u))*(1.-u*.7)); }
    float bits=smoothstep(.70,.76,noise(p*17.+SEED))*smoothstep(.80,.35,r)*(1.-chip),dust=.30*smoothstep(.95,.25,r+.25*n)*(1.-chip); vec3 o=mix(pale*1.02,c,chip); o=mix(o,dark*.5,cr*(1.-chip)*.9);
    return vec4(o,clamp(max(max(chip,dust),max(cr*.8,bits*.9)),0.,1.)*smoothstep(1.,.85,r)); }
  if(made<1.5){ float hole=smoothstep(.20,.17,r+.02*n),lip=smoothstep(.38,.24,r+.05*fbm(d*5.,0.,3)); float shine=pow(clamp(.5+.5*dot(d,normalize(vec2(-.4,1.))),0.,1.),3.); vec3 c=mix(vec3(.10,.10,.11),vec3(.95,.93,.88),shine*smoothstep(.17,.24,r)); float bare=smoothstep(.62,.36,r+.14*fbm(d*7.,0.,4)); c=mix(vec3(.55,.55,.56)*(.8+.5*fbm(p*vec2(30.,4.),0.,3)),c,lip); c=mix(c,vec3(.01),hole);
    float soot=.5*smoothstep(.95,.3,r+.25*n); return vec4(mix(vec3(.05),c,max(bare,lip)),clamp(max(max(bare,lip),soot),0.,1.)*smoothstep(1.,.9,r)); }
  if(made<2.5){ float ring=0.,ray=0.; for(int i=0;i<13;i++){ float f=float(i),b=(f+.7*hash(f*3.1))/13.*TAU,far=mix(.55,1.,hash(f*7.7)),t; vec2 k=p+.03*vec2(noise(p*5.),noise(p*5.+9.)); ray=max(ray,smoothstep(.012,.003,segment(k,vec2(0),vec2(cos(b),sin(b))*far,t))*(1.-.6*t)); }
    for(int i=0;i<4;i++){ float R=.16+.17*float(i)+.05*noise(d*3.+float(i)*7.); ring=max(ring,smoothstep(.012,.003,abs(r-R))*step(.35,hash(floor((a+float(i))*2.1)+float(i)*5.))*(1.-.2*float(i))); }
    float frost=smoothstep(.26,.10,r+.06*n),hole=smoothstep(.075,.055,r+.02*n); vec3 c=mix(vec3(.80,.88,.90),vec3(.02),hole); return vec4(c,clamp(max(max(ray,ring)*.85,max(frost*.75,hole)),0.,1.)*smoothstep(1.,.92,r)); }
  { float hole=smoothstep(.15,.11,r+.03*n); vec2 q=p*vec2(1.,.42); float torn=smoothstep(.36,.28,length(q)*1.5+.12*fbm(vec2(p.x*12.,p.y*1.5),0.,4)); vec3 c=mix(vec3(.72,.53,.33),vec3(.36,.22,.11),fbm(vec2(p.x*22.,p.y*2.),0.,4)*.5+.5); c=mix(c,vec3(.02,.012,.008),hole); return vec4(c,clamp(torn,0.,1.)*smoothstep(1.,.9,r)); }
}
