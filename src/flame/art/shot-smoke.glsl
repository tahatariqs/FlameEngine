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
  // how far it has come: nearly all of the way in the first tenth of its life
  float go = 1. - exp(-t / .085), reach = .30 + .98 * go + .08 * t, x = q.x + 1.0, u = x / reach;
  if (x < -.02) return -1.;
  vec3 c = q; c.y -= .10 * t * t * u + .03 * sin(x * 3. + S3.x);           // warm gas climbs a little
  float r = length(c.yz) + 1e-4; vec2 e = c.yz / r;
  // the head turns over like a ring: out at the front, back along the side
  vec2 k0 = vec2(reach * .76, .15 + .08 * go), k = vec2(x, r) - k0; float turn = (1.5 * go + .9 * t) * exp(-dot(k, k) * 16.) * smoothstep(0., .12, r);
  k = mat2(cos(turn), -sin(turn), sin(turn), cos(turn)) * k; vec2 m = k + k0; m.y = sqrt(m.y * m.y + .0009); vec3 p = vec3(m.x - reach * .55, e * m.y);
  vec3 w = p * 2.6 + S3 + vec3(-t * .4, -t * .9, t * .7);
  vec3 warp = vec3(f3(w, 3), f3(w + 11.3, 3), f3(w + 23.9, 3)) - .47;
  p += warp * (.16 + .62 * go * smoothstep(.0, .5, u) + .45 * t);
  float wide = (.035 + .13 * smoothstep(0., .35, u) + .15 * smoothstep(.25, .95, u)) * (.55 + .45 * go) * (1. + .42 * t);
  float d = 1. - length(vec2(max(u - .72, 0.) * 2.3, (r + (warp.x) * .16 * smoothstep(0., .4, u)) / wide));
  float big = strands(p * vec3(2.1, 3.0, 3.0) + S3 * 1.3, oct), fine = strands(p * vec3(5.6, 7.8, 7.8) + S3 - vec3(t * 1.4, 0., 0.), max(oct - 1, 2));
  d += (big - .60) * (2.6 + 5.0 * t) + (fine - .55) * (1.25 + 2.4 * t);
  // it opens: first behind the barrel, then in its thin places, until only strands are left
  d -= smoothstep(.04, .42, t) * (1. - smoothstep(.0, .75, u)) * 1.5 + 3.0 * smoothstep(.10, 1.05, t) * (.45 + .55 * f3(p * 1.7 + S3 * 2.1, 3) * 2.) ;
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
    float a = 1. - exp(-mix(9., 5.5, smoothstep(0., .5, t)) * smoothstep(0., .55, d) * dz);
    float open = 0.; for (float k = 1.; k < 5.; k++) open += max(0., shape(q + sun * .055 * k * k * .6, t, 3) + .05);
    float lit = exp(-open * 1.7);
    vec3 c = mix(vec3(.15, .155, .17), vec3(.98, .97, .95), lit); c = mix(c, c * vec3(1., .985, .96), dirt);
    col += clear * a * c; clear *= 1. - a;
  }
  float a = 1. - clear; vec3 c = a > 1e-3 ? col / a : vec3(.6);
  a *= smoothstep(1., .72, abs(p.y)) * smoothstep(1., .70, p.x) * smoothstep(-1., -.88, p.x) * smoothstep(1., .82, t);
  return vec4(pow(clamp(c, 0., 1.), vec3(1. / 2.2)), a);
}
