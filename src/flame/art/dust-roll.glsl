// Dust that boils off a floor for a flipbook: one soft cloud of rolling curls, see-through at its rim, that opens, thins out and drifts apart. Light comes from above. The palette runs from the shaded underside to the light top.
vec4 paint(vec2 uv, vec2 p){
  float t=T, grow=mix(.88,1.30,pow(t,.5)); vec2 q=p/grow; vec2 w=vec2(fbm(q*1.5+vec2(2.3,-t*.6),0.,4),fbm(q*1.5+vec2(9.1,-t*.7),0.,4)); vec2 r=q+w*.30;
  float sum=0.,top=0.,lit=0.; // round billows that melt into each other; the one in front gives the light
  for(int i=0;i<9;i++){ float f=float(i),a=TAU*(f*.618+.07*hash(f*2.7))+.6*t*(hash(f*4.1)-.5),k=sqrt((f+.2)/9.)*.52; vec2 c=vec2(cos(a),sin(a)*.86)*k; float R=.30+.15*hash(f*5.3)+.06*t; vec2 d=(r-c)/R; float g=exp(-dot(d,d)*1.35); sum+=g; float h=g*(.7+.6*hash(f*8.7)); lit+=h*(d.y*.55+.25*d.x); top+=h; }
  lit/=max(top,1e-3); float n=fbm(r*2.1+w*.7-vec2(0,t*.8),0.,4),m=fbm(r*5.+vec2(3.,-t),0.,3);
  float body=sum*.62+.55*n+.10*m-.16-smoothstep(.10,1.,t)*(.70+.95*(fbm(q*2.3+w+t*.6,0.,4)+.2));
  float al=pow(smoothstep(.0,1.25,body),1.15)*.95; if(al<.004)return vec4(0);
  float x=.50+.85*lit+.55*n+.16*m; float v=.10+.24*smoothstep(.08,.30,x)+.22*smoothstep(.34,.54,x)+.22*smoothstep(.58,.76,x)+.18*smoothstep(.82,1.,x);
  return vec4(ramp(clamp(v,0.,1.)),al*(1.-smoothstep(.72,1.,t))*smoothstep(1.,.74,length(p))); }
