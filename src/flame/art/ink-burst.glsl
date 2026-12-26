// A drawn impact frame: ink lines that all run at the blow, thick at the border of the picture and gone before its middle. `flip` 1 swaps paper and ink. As a flipbook every frame is drawn anew, which is what makes it buzz.
uniform float hole; // = 0.20
uniform float flip; // = 0.0
uniform float dense; // = 1.0
uniform float paper; // = 1.0
uniform float colour; // = 0.5
vec4 paint(vec2 uv, vec2 p){
  float k=floor(T*16.+.5); vec2 j=(vec2(hash(k+3.),hash(k+5.))-.5)*.05; vec2 q=polar(p-j); float r=q.x,a=q.y; float ink=0., red=0.;
  for(int l=0;l<3;l++){ float f=float(l), n=floor(mix(26.,96.,f/2.)*dense); float x=a*n+hash(k*7.+f)*9.; float i=floor(x), c=fract(x)-.5; float h=hash(vec2(i,f*13.+k)), h2=hash(vec2(i+.5,f*17.+k));
    float from=hole*mix(.75,2.6,h*h)+.05*f; float w=mix(.10,.62,h2)*smoothstep(from,from+.62,r)*mix(1.,.55,f/2.); float rough=.10*noise(vec2(r*22.,i*3.+k)); float s=cut(w*.5-abs(c+rough*.4),0.)*step(.32,h2+.25*h); if(h>.86) red=max(red,s); else ink=max(ink,s); }
  // a few huge black wedges, so the picture has weight on one side
  for(int i=0;i<5;i++){ float f=float(i)+k*5.; float at=hash(f*3.1+2.); float d=abs(fract(a-at+.5)-.5); float w=mix(.008,.045,hash(f*5.7)); ink=max(ink,cut(w*smoothstep(hole*1.1,1.1,r)*(1.+.25*noise(vec2(r*30.,f)))-d,0.)); }
  // splatter round the blow
  vec2 id; float sp=cells(p*13.+k*3.7,id); float dot_=hash(id+k); ink=max(ink,cut(sp-.62,0.)*step(.80,dot_)*smoothstep(hole*.8,hole*1.6,r)*smoothstep(.9,.3,r));
  vec3 white=ramp(1.), black=ramp(0.), mid=ramp(.55); float I=flip>.5?1.-ink:ink; vec3 C=mix(white,black,I); C=mix(C,mid,red*step(.01,colour)*smoothstep(0.,.5,colour));
  float A=mix(max(ink,red),1.,paper); return vec4(C,A);
}
