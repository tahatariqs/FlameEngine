// A thin circle of light with long needle spikes of uneven length: the sight of a spell taking aim.
uniform float spikes; // = 12.0
float ink(vec2 uv, vec2 p){ vec2 q=polar(p); float r=q.x,a=q.y; float R=.66; float live=.7+.7*fbm(vec2(a*10.,2.),10.,4); float v=line(r-R,.012)*1.1*live+.5*line(r-R+.035,.004)*step(.3,fract(a*spikes*3.))+.35*exp(-abs(r-R)*32.);
  float i=floor(a*spikes+.5),f=(a*spikes-i)/spikes*TAU*r; float h=hash(mod(i,spikes)); float up=.10+.20*h*h+.06*step(mod(i,3.),.5),dn=.05+.05*h; float e=r>R?(r-R)/up:(R-r)/dn; v+=cut(.030*(1.-e)*(.7+.5*h)-abs(f),0.)*step(e,1.)*1.2; v+=.35*exp(-abs(f)*40.)*exp(-e*2.5);
  float tk=fract(a*72.)-.5; v+=.7*step(abs(tk),.13)*step(abs(r-R+.058),.012); return v*disc(p); }
