// The smoke of one shot, or the dust that jumps out of a wall: a lit volume, marched through. It leaves the left edge fast, stops in the air, rolls over and is torn into strands; it never fades as a whole. T = its life. `scripts/fire.py` bakes it into sheets.
uniform float dirt;  // = 0.0
float h3(vec3 p){ p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float n3(vec3 p){
  vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
  return mix(mix(mix(h3(i), h3(i+vec3(1,0,0)), f.x), mix(h3(i+vec3(0,1,0)), h3(i+vec3(1,1,0)), f.x), f.y),
             mix(mix(h3(i+vec3(0,0,1)), h3(i+vec3(1,0,1)), f.x), mix(h3(i+vec3(0,1,1)), h3(i+vec3(1,1,1)), f.x), f.y), f.z);
}
float f3(vec3 p, int n){ float a = .5, s = 0.; for (int i = 0; i < n; i++){ s += a * n3(p); p = p * 2.03 + vec3(7.1, 3.3, 5.7); a *= .52; } return s; }
float strands(vec3 p, int n){ float a = .5, s = 0.; for (int i = 0; i < n; i++){ s += a * (1. - abs(2. * n3(p) - 1.)); p = p * 2.07 + vec3(3.1, 9.7, 1.3); a *= .55; } return s; }
vec3 S3;
float shape(vec3 q, float t, int oct){
  // how far it has come: most of the way in the first tenth of its life, then ever slower, never back
  float go = 1. - exp(-t / .075), slow = 1. - exp(-t * 1.6), x = q.x + 1.0; if (x < -.02) return -1.;
  vec3 c = q; c.y -= mix(.16, -.20, dirt) * slow * smoothstep(.1, 1.1, x) + .02 * sin(x * 3. + S3.x);           // warm gas climbs a little, dust sinks
  // it breaks into lobes: every direction has a reach of its own
  vec3 aim = normalize(vec3(x + .25, c.yz * 2.2)); float lobe = n3(aim * 3.1 + S3 * 1.7), lobe2 = n3(aim * 7.3 + S3 * 2.9);
  float reach = (.24 + .74 * go + .52 * slow) * mix(1., .86, dirt) * (.62 + .50 * lobe + .20 * lobe2), u = x / reach;
  float r = length(c.yz);
  vec3 p = c - vec3(reach * .55, 0., 0.);
  // it turns over in itself: the pattern is folded again and again, more the older it is
  vec3 w = p * mix(3.4, 2.0, slow) + S3 + vec3(-t * .5, -t * .7, t * .6);
  vec3 a1 = vec3(f3(w, 3), f3(w + 11.3, 3), f3(w + 23.9, 3)) - .47;
  vec3 a2 = vec3(f3(w * 1.9 + a1 * 3.2, 3), f3(w * 1.9 + a1 * 3.2 + 7.7, 3), f3(w * 1.9 + a1 * 3.2 + 15.1, 3)) - .47;
  float loose = smoothstep(0., .45, u) * go; p += (a1 * (.30 + .34 * slow) + a2 * (.16 + .20 * slow)) * loose;
  float wide = (.030 + .11 * dirt + (.11 + .10 * dirt) * smoothstep(0., .40, u) + .15 * smoothstep(.30, 1., u)) * (.50 + .50 * go + .75 * slow) * (.72 + .56 * lobe2);
  float d = 1. - length(vec2(max(u - .66, 0.) * 2.6, (r + (a1.x + a2.y) * .15 * loose) / wide));
  float big = strands(p * vec3(2.3, 3.0, 3.0) * mix(1., .78, slow) + S3 * 1.3, oct), fine = strands(p * vec3(6.2, 8.1, 8.1) * mix(1., .8, slow) + S3 - vec3(t, 0., 0.), max(oct - 1, 2));
  d += (big - .60) * (2.2 + 3.4 * slow) + (fine - .55) * (1.15 + 1.1 * slow);
  // it opens: first behind the barrel, then in its thin places
  d -= smoothstep(.05, .45, t) * (1. - smoothstep(.05, .70, u)) * 1.4 * (1. - dirt) + (1.35 - .5 * dirt) * slow * smoothstep(.10, .9, t);
  return d;
}
vec4 paint(vec2 uv, vec2 p){
  S3 = vec3(SEED * 3.71, SEED * 1.93, SEED * 5.17);
  float t = T; vec3 col = vec3(0.); float clear = 1.;
  const float N = 48.; float far = .75, dz = 2. * far / N, j = h3(vec3(uv * 913., 1.)) - .5;
  vec3 sun = normalize(vec3(-.35, .86, .38));
  for (float i = 0.; i < N && clear > .02; i++){
    vec3 q = vec3(p, far - (i + .5 + j) * dz);
    float d = shape(q, t, 5); if (d < 0.) continue;
    float a = 1. - exp(-mix(9., 1.5, smoothstep(.02, .95, t)) * smoothstep(0., .62, d) * dz);
    float open = 0.; for (float k = 1.; k < 5.; k++) open += max(0., shape(q + sun * .055 * k * k * .6, t, 3) + .05);
    float lit = exp(-open * 1.7);
    vec3 c = mix(vec3(.15, .155, .17), vec3(.98, .97, .95), lit); c = mix(c, c * vec3(1., .985, .96), dirt);
    col += clear * a * c; clear *= 1. - a;
  }
  float a = 1. - clear; vec3 c = a > 1e-3 ? col / a : vec3(.6);
  a *= smoothstep(1., .72, abs(p.y)) * smoothstep(1., .70, p.x) * smoothstep(-1., -.88, p.x) * smoothstep(1., .55, t);
  return vec4(pow(clamp(c, 0., 1.), vec3(1. / 2.2)), a);
}
