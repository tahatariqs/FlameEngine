// The streak behind a fast blade or fist, made for a trail: u runs from the newest end back, v from the inside of the arc to its outer edge.
// One clean sickle: a hot thin edge, light that falls off towards the inside, and a tail that thins out and tears. No stripes across it: they look like a barcode.
uniform float torn; // = 0.5
float ink(vec2 uv, vec2 p){
  float u=uv.x, v=1.-uv.y; // u: 0 new .. 1 old
  float n=fbm(vec2(u*1.6,v*5.),0.,3), inner=mix(.06,.80,pow(u,.85))+torn*.14*(n-.3)*u; // the inside gives way first, the edge stays
  float k=clamp((v-inner)/max(.02,.985-inner),0.,1.), veil=pow(k,1.5), strand=smoothstep(.62,.80,noise(vec2(u*.7+7.,v*11.)))*smoothstep(.15,.6,k);
  float edge=smoothstep(.90,.955,v)*smoothstep(1.,.978,v);
  float a=veil*(.78+.20*strand)*smoothstep(1.,.97,v)+edge*.42; a*=smoothstep(1.,.35,u+.22*n*torn);
  return a*smoothstep(0.,.03,u+.02);
}
