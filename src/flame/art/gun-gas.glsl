// Burning powder gas as a camera catches it: a lit volume, marched through, overexposed in the middle. The muzzle is at the left middle and it blows to the right. As a flipbook of 2 x 2: a shot, the same shot a picture later, torn and cooler, then another shot.
uniform float kind;    // = 0.0
uniform float prongs;  // = 0.0
uniform float hot;     // = 1.0
float h3(vec3 p){ p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float n3(vec3 p){
  vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
  return mix(mix(mix(h3(i), h3(i+vec3(1,0,0)), f.x), mix(h3(i+vec3(0,1,0)), h3(i+vec3(1,1,0)), f.x), f.y),
             mix(mix(h3(i+vec3(0,0,1)), h3(i+vec3(1,0,1)), f.x), mix(h3(i+vec3(0,1,1)), h3(i+vec3(1,1,1)), f.x), f.y), f.z);
}
float f3(vec3 p, int n){ float a = .5, s = 0.; for (int i = 0; i < n; i++){ s += a * n3(p); p = p * 2.07 + 7.1; a *= .5; } return s; }
// how thick the gas is: x away from the muzzle, the radius round the axis
float puff(vec3 q, float len, float wide, float sharp){
  float x = q.x / len; if (x < -.02 || x > 1.25) return -3.;
  float R = wide * pow(clamp(x, 0., 1.) + .012, sharp) * (1. - smoothstep(.5, 1.12, x) * .95) + .02;
  return 1. - length(q.yz) / R - smoothstep(.6, 1.12, x) * .9;
}
vec4 paint(vec2 uv, vec2 p){
  float cell = floor(T * 3. + .5), shot = floor(cell * .5) + SEED * 3.7, late = mod(cell, 2.);
  float r1 = h3(vec3(shot, 1.3, 2.)), r2 = h3(vec3(shot, 7.7, 5.)), r3 = h3(vec3(shot, 3.1, 9.));
  float grow = 1. + .16 * late;
  vec3 e = vec3(0.);
  const float steps = 44.;
  bool front = kind > 3.5;
  for (float i = 0.; i < steps; i++){
    float z = (i + .5 + .7 * (h3(vec3(uv * 900., i)) - .5)) / steps * 1.2 - .6;
    vec3 q = front ? vec3(uv.x - .5, p.y * .5, z) / grow : vec3(uv.x - .015, p.y * .5, z) / grow;
    float along = front ? length(uv - .5) : uv.x;
    float far = front ? smoothstep(.02, .3, along) : smoothstep(.02, .5, prongs > .5 ? length(q) * 1.6 : q.x);
    float rough = 1. + .55 * late;                                                      // the further it has flown the more it is torn
    vec3 w = vec3(q.x * 4.2, q.yz * 7.) + vec3(shot * 5.1 - late * .25, shot * 2.3, 0.);
    vec3 t = vec3(f3(w, 5), f3(w + 19., 5), f3(w + 41., 5)) - .48;
    q += t * vec3(.14, .24, .24) * far * rough;
    float d;
    if (kind < .5)       d = puff(q, .50 + .22 * r1, .15 + .06 * r2, .55);                 // light: a short torn ball
    else if (kind < 1.5) d = puff(q, .52 + .28 * r1, .080 + .035 * r2, .42);               // medium: a narrow tongue between the prongs
    else if (kind < 2.5) d = max(puff(q, .55 + .10 * r1, .20 + .05 * r2, .60), 1. - length((q - vec3(.44 + .07 * r3, .06 * (r1 - .5), 0.)) / vec3(.32, .17 + .06 * r2, .19)));  // heavy: the gas lights up a second time in front, still one body with the first
    else if (kind < 3.5) d = puff(q, .66 + .24 * r1, .17 + .05 * r2, .75);                 // out of the side of a brake, or up
    else { float a = atan(q.y, q.x);                                                       // into the barrel: a ball with uneven rays
      float ray = pow(.5 + .5 * cos(a * (2. + floor(r1 * 2.99)) + r2 * TAU + 1.5 * sin(a + r3 * 6.)), 3.);
      d = 1. - length(q) / (.15 + .17 * ray * (.6 + .5 * r3)); }
    if (prongs > .5) for (float k = 0.; k < prongs; k++){                                   // the slots of a flash hider: petals that end in a point
      float a = TAU * (k + .5 * h3(vec3(shot, k, 1.)) + r2) / prongs, lean = .85 + .5 * h3(vec3(shot, k, 4.));
      vec3 u = normalize(vec3(lean, cos(a) * .72, sin(a) * .72));
      float al = dot(q, u); vec3 o = q - u * al;
      d = max(d, puff(vec3(al, length(o), 0.), .20 + .34 * h3(vec3(shot, k, 8.)), .050, .5));
    }
    if (d > -.5){
      float body = f3(w * 2.1 + t * 3., 5);
      d = d * 1.25 - (body - .36) * 3.0 * far * rough;
      float g = smoothstep(0., .55, d);
      float heat = exp(-along * (front ? 5. : kind > 1.5 ? 2.4 : 3.4)) * 1.5 + .28 + .9 * smoothstep(.2, 1., d);
      heat *= .35 + 1.3 * smoothstep(.30, .72, 1. - body);
      e += g * heat * heat * vec3(1., .30 + .13 * heat, .045 + .10 * heat) / steps;
    }
  }
  e *= 24. * hot * mix(1., .17, late);
  vec3 c = 1. - exp(-e);
  c *= smoothstep(0., .03, uv.y) * smoothstep(1., .97, uv.y) * smoothstep(1., .93, uv.x) * smoothstep(0., .008, uv.x);
  float a = max(c.r, max(c.g, c.b));
  return vec4(c / max(a, .001), a);
}
