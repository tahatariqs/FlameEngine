// Burning powder gas leaving a barrel, seen from the side: the muzzle at the left middle, it blows to the right. Torn streaks, never the curls of burning petrol. As a flipbook every frame is another shot.
uniform float wide; // = 0.55
uniform float fine; // = 1.0
uniform float puffs; // = 1.0
vec4 paint(vec2 uv, vec2 p){
  float k = floor(T * 16.0 + 0.01) * 7.31 + SEED;
  float x = uv.x / (0.74 + 0.22 * hash(vec2(k, 3.0)));
  float grow = smoothstep(0.02, 0.5, x), bend = (hash(vec2(k, 9.0)) - 0.5) * 0.25;
  vec2 w = vec2(fbm(vec2(uv.x * 2.2 - k, p.y * 2.6 + k)), fbm(vec2(uv.x * 2.2 + k, p.y * 2.6 - k)));
  vec2 w2 = vec2(fbm(vec2(uv.x * 5.0 * fine + k, p.y * 11.0 * fine)), fbm(vec2(uv.x * 5.0 * fine, p.y * 11.0 * fine - k)));
  vec2 r = vec2(x, p.y - bend * x * x) + w * vec2(0.34, 0.42) * grow + w2 * vec2(0.26, 0.16) * grow;
  float env = wide * (0.17 + 1.05 * pow(max(r.x, 0.0), 0.62) * (1.0 - smoothstep(0.30, 1.05, r.x)));
  float d = abs(r.y) / max(env, 0.004);
  float a = atan(r.y, max(r.x, 0.0) + 0.05);
  float st = ridged(vec2(a * 7.0 * fine + k, r.x * 1.1 - k));                      // threads that all come from the muzzle
  float tear = fbm(vec2(r.x * 4.0 - k, r.y * 9.0 * fine + k));
  float waist = 0.5 + 0.5 * cos(x * 17.0 + 1.5);                                   // the pinched knots of gas that is faster than sound
  float heat = (1.0 - d) * (1.0 - 0.45 * x) + 0.8 * (st - 0.45) * grow + 1.0 * tear * grow - smoothstep(0.6, 1.08, x) * 1.2;
  float core = (1.0 - smoothstep(0.0, 0.46, x)) * (1.0 - smoothstep(0.05, 0.85, d * (1.0 + 0.7 * puffs * waist)));
  float v = clamp(0.06 + heat * 0.68 + core * 0.62, 0.0, 1.0);
  float al = smoothstep(0.02, 0.42, heat + core);
  al *= smoothstep(0.0, 0.012, uv.x) * (1.0 - smoothstep(0.90, 0.995, uv.x)) * (1.0 - smoothstep(0.86, 0.99, abs(p.y)));
  return vec4(ramp(v), al);
}
