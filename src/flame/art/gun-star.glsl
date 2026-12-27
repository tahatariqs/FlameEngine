// The flash of a gun seen down the barrel, or split by a flash hider: uneven torn prongs round a white core. As a flipbook every frame is another shot.
uniform float prongs; // = 5.0
uniform float sharp; // = 1.0
vec4 paint(vec2 uv, vec2 p){
  float k = floor(T * 16.0 + 0.01) * 5.17 + SEED;
  vec2 w = vec2(fbm(p * 2.5 + k), fbm(p * 2.5 - k)), w2 = vec2(fbm(p * 9.0 + k), fbm(p * 9.0 - k));
  vec2 q = p + w * 0.45 * length(p) + w2 * 0.20 * length(p);
  float r = length(q), a = atan(q.y, q.x) + k;
  float i = floor(a / TAU * prongs), f = fract(a / TAU * prongs) - 0.5;
  float len = 0.45 + 0.5 * hash(vec2(mod(i, prongs), floor(k)));
  float prong = pow(max(1.0 - abs(f) * 2.0, 0.0), sharp * (0.6 + 2.0 * r));
  float body = 1.0 - r / (0.14 + len * prong * 0.75);
  float st = ridged(vec2(a * 5.0, r * 1.2 - k));
  float heat = body * 1.2 + 0.6 * (st - 0.45) * smoothstep(0.1, 0.4, r) + 0.7 * fbm(q * 6.0 + k) * smoothstep(0.1, 0.5, r);
  float core = 1.0 - smoothstep(0.0, 0.2, r);
  return vec4(ramp(clamp(heat * 0.8 + core * 0.6, 0.0, 1.0)), smoothstep(0.03, 0.45, heat + core) * edge(p));
}
