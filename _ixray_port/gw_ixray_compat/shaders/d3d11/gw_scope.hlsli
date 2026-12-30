#ifndef GW_SCOPE_HLSLI
#define GW_SCOPE_HLSLI

// [GW] marks of optical sights as in PUBG, drawn by formula at the point of aim. The unit is the radius of the glass, y down
uniform float4 gw_reticle; // x - shape: 10, 11 scales, 12 cross, 13 broken circle, 14 mil cross; y - colour, 0 as made; z - radius of the glass, parts of the screen height; w - 1 paint the glass, 2 closed: dark glass even when aimed


static const float3 GW_SCOPE_TINT[6] = { float3(1, 0.10, 0.05), float3(1, 0.05, 0.03), float3(0.10, 1, 0.15), float3(1, 0.8, 0.05), float3(0.05, 0.85, 1), float3(1, 1, 1) };

float gw_bar(float2 p, float2 a, float2 b) // distance to a line
{
	float2 pa = p - a, ba = b - a;
	return length(pa - ba * saturate(dot(pa, ba) / dot(ba, ba)));
}

float gw_ticks(float2 p, float from, float to, float step_, float h) // vertical ticks along x
{
	float n = clamp(round((p.x - from) / step_), 0, round((to - from) / step_));
	float x = from + n * step_;
	return gw_bar(p, float2(x, -h), float2(x, h));
}

// x - distance to the black part, y - to the lit part
float2 gw_scope_mark(float2 p, int shape)
{
	float ink = 1, lit = 1;
	float2 q = float2(abs(p.x), p.y);
	if (shape == 10) // PSO-1: four chevrons, the side scale, the range by the height of a man
	{ // everything a third bigger than life: the glass is small on the screen
		p /= 1.35; q /= 1.35;
		float n = clamp(round((p.y - 0.115) / 0.075), 0, 2);
		float2 c = float2(q.x, p.y - 0.115 - n * 0.075);
		ink = gw_bar(c, float2(0, 0), float2(0.022, 0.034));
		ink = min(ink, gw_bar(q, float2(0.075, 0), float2(0.375, 0)));
		ink = min(ink, min(gw_ticks(q - float2(0, -0.011), 0.075, 0.375, 0.030, 0.011), gw_ticks(q - float2(0, -0.019), 0.225, 0.375, 0.150, 0.019)));
		ink = min(ink, gw_bar(p, float2(0, 0.345), float2(0, 1.2)));
		ink = min(ink, gw_bar(p, float2(-0.52, 0.42), float2(-0.16, 0.42)));
		float2 r = float2(clamp(p.x, -0.52, -0.16), p.y);
		float d = 2 + (r.x + 0.52) / 0.36 * 8; // hundreds of metres, 2 to 10
		float up = 0.42 - 0.34 / d, slope = 0.34 / (d * d) * 8 / 0.36;
		ink = min(ink, length(float2(p.x - r.x, (p.y - up) / sqrt(1 + slope * slope))));
		float k = clamp(round((d - 2) / 2), 0, 4), x = -0.52 + k * 0.09;
		ink = min(ink, gw_bar(p, float2(x, 0.42 - 0.34 / (2 + k * 2) - 0.022), float2(x, 0.42 - 0.34 / (2 + k * 2))));
		lit = gw_bar(q, float2(0, 0), float2(0.030, 0.046)); // its tip is the point of aim
		ink *= 1.35; lit *= 1.35;
	}
	else if (shape == 11)
	{
		ink = min(gw_bar(q, float2(0.22, 0), float2(0.55, 0)), gw_ticks(q, 0.33, 0.44, 0.11, 0.025));
		ink = min(ink, min(gw_bar(q, float2(0.22, -0.05), float2(0.22, 0.05)), gw_bar(q, float2(0.55, -0.035), float2(0.55, 0.035))));
		ink = min(ink, gw_bar(p, float2(0, 0.13), float2(0, 0.25)));
		ink = min(ink, min(gw_bar(q, float2(0, 0.17), float2(0.022, 0.17)), gw_bar(q, float2(0, 0.21), float2(0.015, 0.21))));
		lit = min(min(abs(length(p) - 0.050), length(p) - 0.004), gw_bar(p, float2(0, 0.050), float2(0, 0.12))); // circle and a dot
	}
	else if (shape == 12)
	{
		ink = min(abs(p.x), abs(p.y));
		if (max(abs(p.x), abs(p.y)) < 0.035) ink = 1;
		lit = min(gw_bar(q, float2(0, 0), float2(0.030, 0)), gw_bar(p, float2(0, -0.030), float2(0, 0.030)));
	}
	else if (shape == 13)
	{
		float2 a = abs(p);
		lit = min(a.x, a.y) > 0.035 ? abs(length(p) - 0.13) : 1;
		lit = min(lit, min(gw_bar(q, float2(0, 0), float2(0.028, 0)), gw_bar(p, float2(0, -0.028), float2(0, 0.40))));
		lit = min(lit, gw_bar(p, float2(0, 0.30), float2(0, 0.40)) - 0.005);
		lit = min(lit, min(gw_bar(q, float2(0, 0.10), float2(0.030, 0.10)), min(gw_bar(q, float2(0, 0.17), float2(0.022, 0.17)), gw_bar(q, float2(0, 0.24), float2(0.015, 0.24)))));
	}
	else // 14
	{
		float2 a = abs(p);
		ink = min(a.x > 0.15 ? a.y : 1, a.y > 0.15 ? a.x : 1) - 0.0035;                      // bold outside
		ink = min(ink, min(a.x <= 0.15 ? a.y : 1, a.y <= 0.15 ? a.x : 1));                    // fine in the middle
		ink = min(ink, length(float2(min(a.x, a.y), max(a.x, a.y) - clamp(round(max(a.x, a.y) / 0.030), 1, 4) * 0.030)) - 0.0042); // mil dots
		// range by the height of a man, lower left
		ink = min(ink, gw_bar(p, float2(-0.50, 0.36), float2(-0.10, 0.36)));
		float2 s = float2(p.x + 0.50, p.y);
		float n = clamp(floor(s.x / 0.08), 0, 4);
		ink = min(ink, gw_bar(s, float2(n * 0.08 + 0.012, 0.52 - n * 0.022), float2(n * 0.08 + 0.068, 0.52 - n * 0.022)));
		ink = min(ink, gw_bar(s, float2(n * 0.08 + 0.018, 0.33), float2(n * 0.08 + 0.062, 0.33)));
		lit = length(p) - 0.0035;
	}
	return float2(ink, lit);
}

// The picture in the glass: sharp in the middle, soft and with a coloured fringe at the rim, as real optics have
static const float GW_LENS_FRINGE = 0.010; // 0 = none

float3 GwLensScene(float2 tc, float2 pos)
{
	float edge = smoothstep(0.55, 1.0, length(tc - 0.5) * 2);
	uint w, h;
	s_image.GetDimensions(w, h);
	float2 uv = pos / float2(w, h), away = (uv - 0.5) * edge * edge * GW_LENS_FRINGE;
	// no branch: with one the compiler fails on model_scope_lense_lerp
	float3 rim = 0;
	[unroll]
	for (int i = -1; i <= 1; ++i)
	{
		float2 at = uv + away * i * 0.5;
		rim.r += s_image.SampleLevel(smp_rtlinear, saturate(at - away), 0).r;
		rim.g += s_image.SampleLevel(smp_rtlinear, saturate(at), 0).g;
		rim.b += s_image.SampleLevel(smp_rtlinear, saturate(at + away), 0).b;
	}
	return lerp(s_image[pos].xyz, rim / 3, edge);
}

// how much of a pixel a line of the half-width w covers, d away from it: lines thinner than a pixel get paler, not wider
float gw_cover(float d, float w)
{
	return saturate(w + 0.5 - d) - saturate(0.5 - w - d) * saturate(1 + 2 * d);
}

float3 GwScope(float3 scene, float2 pos)
{
	// the picture is drawn a part of a pixel aside in every frame, DLSS and TAA gather the frames into a finer one:
	// a mark that did not move with it came out as coarse as the small frame
	float2 uv = pos * scaled_screen_res.zw - m_taa_jitter.xy * float2(0.5, -0.5);
	float2 s = (uv - 0.5) * float2(scaled_screen_res.w / scaled_screen_res.z, 1);
	const float unit = (gw_reticle.z + 0.27) * 0.5; // marks shrink less than small glass does
	float2 p = s / unit;
	float px = scaled_screen_res.w / unit; // a pixel
	int shape = (int)(gw_reticle.x + 0.5), colour = (int)(gw_reticle.y + 0.5);
	float2 d = gw_scope_mark(p, shape) / px;
	float w = max(0.0027 / px, 0.42); // half of the line width
	float3 tint = GammaToLinear(colour > 0 ? GW_SCOPE_TINT[colour] : shape == 13 ? float3(0.80, 1, 0.10) : GW_SCOPE_TINT[0]);

	float halo = saturate(1 - max(d.x - w, 0) * px / 0.009); // a dark line is seen on dark things too
	scene = scene * (1 + 0.30 * halo) + 0.012 * halo;
	scene = lerp(scene, 0.0008, gw_cover(d.x, w));
	float glow = 0.05 * exp(-max(d.y - w, 0) * px / 0.006);
	scene = lerp(scene + tint * glow, tint * 0.95, gw_cover(d.y, w * 1.1));
	return scene * smoothstep(1.04, 0.94, length(s) / gw_reticle.z); // dark rim, the glass itself may be a little larger
}

float3 GwScopePaint(float3 c) // to measure the glass
{
#ifdef GW_MEASURE // only for our own measuring: a player with gw_scope_fov in the console got a magenta sun instead of the scope
	return gw_reticle.w > 0.5 && gw_reticle.w < 1.5 ? float3(4, 0, 4) : c;
#else
	return c;
#endif
}

// not aimed through: dark coated glass, else the hollow tube is seen through. aim: 0 at the hip, 1 aimed
float4 GwScopeGlass(float3 view, float2 tc, float aim)
{
	float2 c = tc - 0.5;
	float r = saturate(length(c) * 2);
	float3 glass = float3(0.0035, 0.0045, 0.0065) + float3(0.010, 0.016, 0.026) * pow(saturate(dot(c, float2(-0.7, -0.7)) * 1.6 + 0.15), 2);
	glass *= 1 - 0.7 * r * r;
	return float4(lerp(glass, view, gw_reticle.w > 1.5 ? 0 : smoothstep(0.25, 0.9, aim)), 1);
}

#endif
