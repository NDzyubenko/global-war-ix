#ifndef gw_light_h_included
#define gw_light_h_included
// [GW IX] The look of the light: a damp haze that glows around the sun, calmer and slightly colder colours.
#define GW_HAZE_DENSITY 0.007f // per metre; 0 = no haze
#define GW_HAZE_LIMIT 0.55f     // the farthest things still keep this much less than the haze
#define GW_GRADE 1.0f           // 0 = the colours as they were

float GwHaze(float Distance, float Hemi)
{
	// no haze indoors, where the sky does not reach
	return GW_HAZE_LIMIT * (1.0f - exp(-max(0.0f, Distance - 8.0f) * GW_HAZE_DENSITY / GW_HAZE_LIMIT)) * smoothstep(0.05f, 0.3f, Hemi);
}

float3 GwHazeColor(float3 SkyThere, float3 Sun, float ToSun)
{
	ToSun = saturate(ToSun);
	return SkyThere + Sun * (0.05f * ToSun * ToSun + 0.22f * pow(ToSun, 12.0f));
}

float3 GwGrade(float3 Color)
{
	Color = saturate(Color);
	float Luma = dot(Color, float3(0.3f, 0.59f, 0.11f));
	float3 Graded = lerp(Luma.xxx, Color, 0.76f);
	Graded *= lerp(float3(0.93f, 1.0f, 1.06f), float3(1.03f, 1.0f, 0.95f), smoothstep(0.1f, 0.7f, Luma));
	// a little more contrast; the darkest tones stay as they are, nights must not turn black
	float Curve = lerp(1.0f, 0.86f + 0.24f * smoothstep(0.15f, 0.75f, Luma), smoothstep(0.02f, 0.2f, Luma));
	return lerp(Color, saturate(Graded * Curve), GW_GRADE);
}
#endif
