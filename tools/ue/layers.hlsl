// Body of the Custom node in the post-process material M_SFLayers (blendable location: before tonemapping or scene color after DOF; output float3).
// Inputs: Scene (SceneTexture PostProcessInput0), WP (AbsoluteWorldPosition, excluding offsets), Ids + IdsSampler (ids.png: no sRGB, no mips, nearest,
// uncompressed RGBA8), Lut + LutSampler (lenses.png: sRGB on, nearest, no mips), Lens and Sel (from the parameter collection), Org (x_west, y_north, cm_per_px), Size (w, h), Rows,
// Nz (SceneTexture WorldNormal, blue), Model (SceneTexture ShadingModelID times 255; 6 is two-sided foliage).
if (Lens < .5 && Sel < .5) return Scene.rgb;
float2 p = floor((WP.xy - Org.xy) / Org.z); if (any(p < 0) || any(p >= Size.xy)) return Scene.rgb;
float4 t = Ids.Load(int3(p, 0)); float id = round(t.r * 255) + 256 * round(t.g * 255); if (id < .5) return Scene.rgb;
float over = WP.z / 100 - round(t.b * 255) * .5; if (abs(round(Model) - 6) < .5 || (abs(Nz) > .6 && over < 2.5)) return Scene.rgb;      // leaves, street and sidewalk stay as they are; walls are tinted down to the foot
float3 c = Scene.rgb; float l = dot(c, float3(.3, .59, .11));
if (Lens > .5) { float3 k = Lut.Load(int3(fmod(id, 128), floor(id / 128) + (Lens - 1) * Rows, 0)).rgb; c = lerp(c, k * (l * 1.9 + .012), .72); }
if (abs(id - Sel) < .5) c = lerp(c, float3(1, .42, .16) * (l * 2.1 + .02), .38);
return c;
