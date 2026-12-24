// A shaft of light, narrow at the top and wide at the bottom, with streaks inside it: judgement from above, a spotlight of power, a warp column.
uniform float top; // = 0.05
uniform float base; // = 0.42
uniform float streaks; // = 0.6
float ink(vec2 uv, vec2 p){ float h=uv.y; float w=mix(base,top,pow(h,.75)); float x=p.x/w; float s=ridged(vec2(x*2.2,h*1.3),0.,4), t=fbm(vec2(x*5.,h*.9)); float v=.95*exp(-x*x*9.)+.42*exp(-x*x*2.2)*(1.-streaks+streaks*1.4*s*s)+.12*cut(t*exp(-x*x),.16); return v*smoothstep(1.35,.6,abs(x))*smoothstep(0.,.05,h)*smoothstep(1.,.93,h)*mix(.75,1.15,h); }
