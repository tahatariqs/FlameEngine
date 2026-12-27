// A broken water main: ropes of white water that shoot up out of the middle of the lower edge, tear into drops, lean over and fall. Loops: T is one turn of the drops.
// loops
uniform float wide;  // = 1.0
float h11(float x){ return fract(sin(x * 127.1 + SEED * 31.7) * 43758.5453); }
float drops(float u, float lane, float id, float far){ // beads and torn ropes that run along the way of the water
  float n = 5. + floor(4. * h11(id + 3.)), q = u * 13. - T * n, c = mod(floor(q), n), f = fract(q);
  float r = h11(c * 1.37 + id * 17.3 + lane), len = mix(.98, .34 + .4 * r, far);
  return smoothstep(0., .12, f) * smoothstep(len, len - .22, f) * step(far * .42, r); }
vec4 paint(vec2 uv, vec2 p){
  vec2 q = vec2(p.x, uv.y * 2.) ; float a = 0., l = 0.;                          // x -1..1, y 0..2
  for (float i = 0.; i < 90.; i++){
    float r1 = h11(i + .5), r2 = h11(i + 40.5), r3 = h11(i + 80.5);
    float vx = (r1 - .5) * mix(.18, .95, r2 * r2) * wide, vy = mix(2.15, 2.62, r3) * (1. - .35 * abs(vx));   // y = vy u - 1.0 u^2 * .92
    float wob = .012 * sin(q.y * 9. + i * 2.1 + T * 6.2832);
    float best = 0.;
    for (float s = 0.; s < 2.; s++){                                             // on its way up, on its way down
      float disc = vy * vy - 4. * .92 * q.y; if (disc < 0.) continue;
      float u = (vy + (s < .5 ? -1. : 1.) * sqrt(disc)) / 1.84; float x = vx * u + wob * u; float far = clamp(u / 2.4, 0., 1.);
      float w = mix(.020, .0065, smoothstep(0., .5, far)) * (.6 + .9 * r2); float d = abs(q.x - x);
      float b = smoothstep(w, w * .25, d) * drops(u / 2.4, s, i, smoothstep(.10, .75, far)); best = max(best, b * mix(1., .55, far)); }
    a = 1. - (1. - a) * (1. - best * .85); l += best * (.55 + .45 * r1); }
  // the mist it drags along, and the hard white core at the foot
  float y = q.y / 1.72, spread = .05 + .30 * pow(max(y, 0.), 1.3) * wide; float body = exp(-pow(abs(q.x) / spread, 2.) * 1.6);
  float n = fbm(vec2(q.x * 5. + SEED, q.y * 2.4 - 0.) + vec2(cos(T * 6.2832), sin(T * 6.2832)) * .22, 99., 5), n2 = fbm(vec2(q.x * 26., q.y * 6. + SEED) + vec2(sin(T * 6.2832), cos(T * 6.2832)) * .5, 99., 4);
  float core = smoothstep(.34, 0., y) * smoothstep(.042 + .10 * y, .012 + .05 * y, abs(q.x)) * (.7 + .5 * n2);
  float mist = body * smoothstep(1.08, .75, y) * smoothstep(-.02, .10, y) * clamp(n * 1.9 - .22, 0., 1.) * (.45 + .6 * n2);
  float al = 1. - (1. - a) * (1. - core) * (1. - mist * .75);
  float shade = clamp(.34 + .20 * l + .45 * core * n2 + .22 * (n - .4) - .16 * smoothstep(-.6, .6, p.x), 0., 1.);
  al *= smoothstep(1., .90, abs(p.x)) * smoothstep(1., .93, uv.y);
  return vec4(ramp(shade), clamp(al, 0., 1.)); }
