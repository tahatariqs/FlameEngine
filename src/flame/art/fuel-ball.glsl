// A ball of burning petrol, from the first white picture to the black cloud: a lit volume, marched through, that rolls over like a real one. T = its life. `scripts/fire.py` bakes it into the sheets of the large explosion.
uniform float dirty;  // = 1.0
uniform float dust;   // = 0.0
float h3(vec3 p){ p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float n3(vec3 p){
  vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
  return mix(mix(mix(h3(i), h3(i+vec3(1,0,0)), f.x), mix(h3(i+vec3(0,1,0)), h3(i+vec3(1,1,0)), f.x), f.y),
             mix(mix(h3(i+vec3(0,0,1)), h3(i+vec3(1,0,1)), f.x), mix(h3(i+vec3(0,1,1)), h3(i+vec3(1,1,1)), f.x), f.y), f.z);
}
float f3(vec3 p, int n){ float a = .5, s = 0.; for (int i = 0; i < n; i++){ s += a * n3(p); p = p * 2.03 + vec3(7.1, 3.3, 5.7); a *= .52; } return s; }
float lumps(vec3 p, int n){ float a = .5, s = 0.; for (int i = 0; i < n; i++){ s += a * (1. - abs(2. * n3(p) - 1.)); p = p * 2.11 + vec3(3.1, 9.7, 1.3); a *= .5; } return s; }  // rounded heads with sharp creases between them
vec3 S3; float heads;
// the gas turns over: up in the middle, out at the top, down at the side
vec3 rolled(vec3 q, float a){
  float r = length(q.xz) + 1e-4; vec2 e = q.xz / r, c = vec2(r - .46, q.y - .10); float k = a * exp(-dot(c, c) * 1.3) * smoothstep(0., .30, r);
  c = mat2(cos(k), sin(k), -sin(k), cos(k)) * c; r = c.x + .46; return vec3(e.x * r, c.y + .10, e.y * r);
}
float shape(vec3 q, float t, out vec3 m, int oct){
  m = rolled(q, mix(-.45 + 1.05 * (1. - exp(-t * 3.)) + .15 * t, -.25 + .65 * (1. - exp(-t * 4.)) + .30 * t, dust));   // petrol keeps rolling over, it never stands still while it cools
  float young = exp(-t * 26.);
  // several bursts, not one round ball
  float d = -9.;
  for (float i = 0.; i < 7.; i++){
    vec3 c = vec3(h3(vec3(i, SEED, 1.)) - .5, .85 * h3(vec3(i, SEED, 2.)) - .36, h3(vec3(i, SEED, 3.)) - .5) * vec3(1.25, .95, 1.0);
    if (i < .5) c = vec3(0., .10, 0.);
    else c += (1. - dust) * vec3(c.x * .30, .42 * h3(vec3(i, SEED, 5.)) - .10, c.z * .30) * (1. - exp(-t * 3.)) * (1. - .4 * t);   // every burst goes its own way
    float r = .28 + .15 * step(i, .5) + .26 * h3(vec3(i, SEED, 4.)) - .08 * step(4., i);
    float k = 1. - length((q - c) * vec3(1., 1.08, 1.)) / r; d = max(d, k) + .10 * exp(-6. * abs(d - k));
  }
  vec3 w = m * 2.3 / (1. + .25 * t) + S3 + vec3(0., -t * 1.1, t * .5);
  vec3 warp = vec3(f3(w, 3), f3(w + 11.3, 3), f3(w + 23.9, 3)) - .47;
  vec3 p = m + warp * (.34 + .10 * t);
  vec3 climb = (1. - dust) * vec3(.3 * t, -3.4 * t, 2.4 * t);
  float big = lumps(p * 1.9 + S3 * 1.3 + climb, oct), fine = lumps(p * 6.1 + S3 + vec3(0., -t * 1.6, 0.) + climb * 2., max(oct - 2, 2));
  d += (big - .52) * 2.9 + (fine - .5) * .85 - .10;
  heads = big + .55 * (fine - .5);
  d += young * (pow(f3(normalize(q + 1e-4) * 3.4 + S3, 3), 3.) * 3.2 - .75) * smoothstep(.1, .6, length(q));       // the first pictures are torn tongues
  return d;
}
vec4 paint(vec2 uv, vec2 p){
  S3 = vec3(SEED * 3.71, SEED * 1.93, SEED * 5.17);
  float t = T, cool = t * mix(3.3, 3.6, dust);
  vec3 col = vec3(0.); float clear = 1.;
  const float N = 64.;
  vec3 sun = normalize(vec3(-.62, .74, .10));
  float far = 1.18, dz = 2. * far / N, j = h3(vec3(uv * 913., 1.)) - .5;
  for (float i = 0.; i < N && clear > .02; i++){
    vec3 q = vec3(p.x * 1.52, p.y * 1.52, far - (i + .5 + j) * dz), m, m2;                     // y up, z toward the eye
    q.y = q.y + .02;
    
    float d = shape(q, t, m, 5);
    float gone = smoothstep(.60, 1., t);                                                     // at the end the cloud is eaten from its thin places
    d -= gone * (.22 + 1.1 * f3(m * 2.6 + S3 * 2.1 + vec3(0., -t, 0.), 4));
    if (d < 0.) continue;
    float crease = smoothstep(.40, .78, heads);
    float body = smoothstep(0., .16, d), thick = 26. * body * mix(1., .30, gone) * mix(.45, 1., smoothstep(.0, .06, t));
    // heat sits deep and in the creases, soot on the heads
    float vein = f3(m * 3.4 + S3 * .7 + vec3(0., -t * mix(7.5, 2.2, dust), (1. - dust) * t * 4.), 5), depth = smoothstep(.0, .75, d);
    float heat = 1.0 * exp(-t * 16.) + 1.22 + .55 * depth - cool + (vein - .47) * (1.1 + 5.2 * smoothstep(.02, .30, t)) - .35 * max(q.y, 0.) * smoothstep(.1, .4, t);
    heat = mix(heat, heat - 1.0 + 1.6 * exp(-t * 30.), dust); heat = max(heat, 0.);
    float soot = smoothstep(1.05, .30, heat);
    vec3 fire = mix(vec3(1.), vec3(.95, .66, .42), smoothstep(.08, .5, t)) * vec3(1., .155 + .092 * min(heat, 2.4), .012 + .046 * heat * heat) * pow(heat, 2.6) * 1.15;
    if (dust < .5) {  // petrol: a blinding core low in the middle, an orange skin around it, dark folds from the first moments on; the pictures keep that range, the card makes the core burn out
      float skin = smoothstep(.55, .0, d) * smoothstep(.0, .05, t), core = exp(-dot(q - vec3(0., -.12, 0.), q - vec3(0., -.12, 0.)) * 4.2) * exp(-t * 6.5);
      heat = 1.62 + .9 * exp(-t * 60.) + 1.55 * core + .25 * depth - .62 * skin - 3.0 * t + (vein - .47) * (2.0 + 4.0 * smoothstep(.0, .22, t)) - .85 * smoothstep(.62, .30, crease) * smoothstep(.01, .10, t) - .40 * max(q.y, 0.) * smoothstep(.05, .4, t);
      heat = clamp(heat, 0., 3.); soot = smoothstep(.95, .28, heat);
      fire = vec3(1., .10 + .20 * smoothstep(.6, 2.6, heat) + .30 * smoothstep(1.9, 3., heat), .008 + .62 * smoothstep(1.9, 2.9, heat)) * pow(heat, 2.3) * .62;
    }
    // what does not burn is lit by the sky and by the fire below it
float open = 0.; for (float k = 0.; k < 4.; k++) open += max(0., shape(q + sun * (.05 + .055 * k + .02 * k * k), t, m2, 4) + .02);
    open = exp(-open * 1.35) * (.62 + .38 * clamp(q.y * 1.3 + .5, 0., 1.));
    if (dust > .5) { float lean = clamp(.42 + 1.5 * (d - shape(q + sun * .07, t, m2, 5)), 0., 1.); open *= .16 + 1.1 * lean * lean; crease = smoothstep(.42, 1.0, heads); }  // dust shows every lump, soot hides them
    vec3 ash = mix(vec3(.0048, .0042, .0039), vec3(.085, .073, .060), dust) * (mix(.10, .26, dust) + 3.6 * pow(open, 1. + .7 * dust) * (.12 + .88 * crease)) + vec3(.30, .075, .012) * smoothstep(.9, .15, t) * smoothstep(.55, .05, open) * exp(-t * mix(6., 6., dust)) * dirty * mix(1., .6, dust);
    vec3 c = mix(fire * .95, ash, soot * (1. - .0 * depth)) + fire * soot * .35;
    float a = 1. - exp(-thick * dz * (1. + soot * .8));
    col += clear * a * c; clear *= 1. - a;
  }
  float a = 1. - clear;
  vec3 c = a > 1e-3 ? col / a : vec3(0.);
  c = 1. - exp(-c * 1.35);
  c = pow(c, vec3(1. / 2.2)) ;
  c = mix(vec3(dot(c, vec3(.3, .6, .1))), c, 1.06);
  a = mix(smoothstep(.05, .62, a), a, dust);  // a thin orange veil over a blue sky would be pink
  a *= smoothstep(1., .93, max(abs(p.x), abs(p.y)));
  return vec4(clamp(c, 0., 1.), a);
}
