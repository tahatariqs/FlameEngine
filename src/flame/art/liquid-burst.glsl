// Blood, slime or ink that is flung apart from one point: a mass that tears into thick ropes, beads at their ends, holes, dark folds and a wet light. For a flipbook: T runs from the blow to the last drops.
uniform float arms; // = 13.0
uniform float drops; // = 1.0
vec4 paint(vec2 uv, vec2 p){
  float r=length(p), an=atan(p.y,p.x)/TAU+.5, grow=1.-pow(1.-T,3.2);
  float w=fbm(p*2.3+4.,0.,3)*.16; an=fract(an+w*(.45+.15*r));
  float a=0.,thick=0.,core=.10+.46*grow*(1.-.12*T);
  float lobes=noise(vec2(an*6.,1.7),6.)*.5+.5; float gap=core*1.12*smoothstep(.08,.62,T)*(.70+.45*noise(vec2(an*5.,8.),5.)+.35*noise(vec2(an*13.,3.),13.)); float body=min(core*(.66+.60*lobes)-r,(r-gap)*1.2+.05*(1.-smoothstep(.05,.2,T)))-.30*smoothstep(.40,.80,T); thick=body;
  for(int l=0;l<2;l++){ float f=float(l), n=arms*(1.+.7*f), x=an*n+f*.37; float id=mod(floor(x),n), h=hash(id*3.7+f*17.), g=hash(id*7.1+f*5.);
    float side=(fract(x)-.5-.45*(g-.5))/n*TAU*max(r,.05); float reach=(.30+.68*pow(h,.7))*grow*(1.-.10*f);
    float neck=.086*(.45+.9*g)*(1.-.55*T); float along=r/max(reach,.02);
    float wob=.012*sin(r*(26.+20.*g)+h*40.-T*7.)*(.3+T); float beads=.55+.45*sin(r*(34.+22.*h)-9.*T+g*30.);
    float width=neck*mix(1.25,.34,smoothstep(0.,.86,along))*mix(1.,beads*1.35,smoothstep(.25,.9,T)); 
    float rope=width-abs(side+wob); rope=min(rope,(reach-r)*.9); float root=smoothstep(.10,1.,T)*.62*reach; rope-=smoothstep(root+.03,root-.05,r)*(.02+.10*T); 
    vec2 e=vec2(r-reach*1.01,side+wob); float bead=(.030+.052*g)*(1.-.40*T)-length(e*vec2(.55,1.)); thick=max(thick,max(rope,bead)); }
  float tear=fbm(p*6.5+7.*T,0.,5)*.5+.5; thick-=smoothstep(.25,1.,T)*(.008+.070*tear)*smoothstep(1.1,.2,r)+smoothstep(.78,1.,T)*.030;
  float fold=ridged(p*(5.-2.*T)+w*3.,0.,4), fine=ridged(p*15.,0.,3), bulk=clamp(thick/.09,0.,1.);
  float top=clamp(.5+.5*(p.y*.8-p.x*.5)/max(r,.08),0.,1.);
  a=smoothstep(-.002,.007,thick);
  float x=.16; x=mix(x,.34,cut(bulk*.8+.35*fold-.30,.0)); x=mix(x,.50,cut(bulk*.55+.55*fold+.25*top-.72,.0)); x=mix(x,.64,cut(bulk*.35+.55*fold+.45*top+.15*fine-1.02,.0));
  float sheen=fbm(p*vec2(9.,13.)+w*8.,0.,3); float wet=smoothstep(.10,.22,sheen+.42*top-.30)*smoothstep(.25,.55,bulk)*smoothstep(.55,.9,top); x=mix(x,.96,clamp(wet,0.,1.));
  float dr=0.; for(int i=0;i<46;i++){ float f=float(i); if(f>=46.*drops) break; float q=hash(f*1.9)*TAU, v=.35+.62*hash(f*5.3); vec2 c=vec2(cos(q),sin(q))*v*(1.-pow(1.-T,2.4))-vec2(0.,.10*T*T); vec2 d=p-c; float la=dot(d,vec2(cos(q),sin(q))), lb=dot(d,vec2(-sin(q),cos(q))); float s=(.006+.020*pow(hash(f*8.7),2.))*(1.-.4*T); dr=max(dr,smoothstep(.004,-.004,length(vec2(la*mix(.35,1.,T),lb))-s)*step(.05,T)); }
  x=mix(x,.50,dr*(1.-a)); a=max(a,dr); return vec4(ramp(clamp(x,.03,1.)),a*smoothstep(1.,.985,r));
}
