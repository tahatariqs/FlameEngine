// A great magic seal: heavy double rings, a band of cut runes, star polygons with small seals on their points, and a flower at the heart. Every line is alive, never one even weight.
uniform float points; // = 8.0
uniform float skip; // = 3.0
uniform float runes; // = 28.0
uniform float petals; // = 12.0
uniform float open_; // = 0.16
uniform float spikes; // = 0.0
float W;
float ln(float d,float w){ return smoothstep(w+W,w-W,abs(d))+.30*exp(-abs(d)/(w*3.5+.004)); }
float glyph(vec2 g,float id){ float v=0.; vec2 a=vec2(-.28,-.38),b; for(int i=0;i<4;i++){ float h=hash(id*7.1+float(i)*3.3); b=vec2(floor(h*3.)*.28-.28,floor(hash(id*3.7+float(i)*5.9)*3.)*.38-.38); float t; float d=segment(g,a,b,t); v=max(v,smoothstep(.085,.055,d)); a=b; } if(hash(id*9.3)>.55)v=max(v,smoothstep(.04,.015,abs(length(g-vec2(0,.05))-.24)-.03)); return v; }
float star(vec2 p,float n,float k,float R,float w){ float v=0.; for(int i=0;i<int(n);i++){ float a=TAU*float(i)/n+PI/2.,b=TAU*(float(i)+k)/n+PI/2.,t; float d=segment(p,R*vec2(cos(a),sin(a)),R*vec2(cos(b),sin(b)),t); v=max(v,ln(d,w)); } return v; }
float ink(vec2 uv, vec2 p){ W=length(vec2(dFdx(p.x),dFdy(p.y)))*.6; vec2 q=polar(p); float r=q.x,a=q.y; float live=.62+.75*fbm(vec2(a*9.,r*4.),9.,4)+.25*ridged(vec2(a*20.,r*7.),20.,3); float v=0.;
  float top=spikes>0.?.80:.955; float k=top/.955; r/=k; vec2 s=p/k;
  v+=ln(r-.955,.007)+.8*ln(r-.925,.0025)+ln(r-.735,.006)+.7*ln(r-.715,.002)+.7*ln(r-.768,.002);
  float gi=floor(a*runes); vec2 g=vec2((fract(a*runes)-.5)*TAU*.845/runes*7.4,(r-.848)*7.4); v+=glyph(g,gi)*step(abs(r-.848),.075)*1.05; float tk=fract(a*runes*4.); v+=.6*step(abs(tk-.5),.12)*step(abs(r-.915),.009);
  v+=star(s,points,skip,.71,.0055)*step(r,.735); v+=.75*star(s*turn(PI/points),points,skip,.62,.0025)*step(r,.72);
  for(int i=0;i<int(points);i++){ float b=TAU*float(i)/points+PI/2.; vec2 c=s-.71*vec2(cos(b),sin(b)); float d=length(c); v=mix(v,0.,smoothstep(.075+W,.075-W,d)*.92); v+=ln(d-.072,.0045)+.7*ln(d-.050,.002)+glyph(c*11.,float(i)+50.)*step(d,.05); }
  v+=ln(r-.40,.0045)+.6*ln(r-.385,.0018); float pa=fract(a*petals)-.5; float pr=.285+.105*cos(pa*TAU); v+=.85*ln(r-pr,.0032)*step(r,.41); float pb=fract(a*petals+.5)-.5; v+=.6*ln(r-(.235+.075*cos(pb*TAU)),.0022)*step(r,.40);
  v+=ln(r-open_,.006)+.7*ln(r-open_*.80,.0022); float ray=fract(a*petals*2.); v+=.55*step(abs(ray-.5),.035)*step(open_,r)*step(r,.235);
  if(spikes>0.){ float f=fract(a*spikes)-.5,big=step(.5,fract(floor(a*spikes)*.5)); float L=.20*mix(.55,1.,big); float e=(r-.955)/L; v+=step(0.,e)*step(e,1.)*cut((1.-e)*.16*mix(.6,1.,big)-abs(f),0.)*1.1; }
  v*=clamp(live,.35,1.35); v+=.05*smoothstep(1.,.2,r)*(.6+.8*fbm(s*3.)); return v*disc(p); }
