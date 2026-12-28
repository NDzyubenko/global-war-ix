#ifndef gw_light_h_included
#define gw_light_h_included
// [GW IX] The look of the light: deep shade, warm sun, bright sky, clear air, dark nights.
#define GW_HAZE_DENSITY 0.002f // per metre; 0 = no haze
#define GW_HAZE_LIMIT 0.35f     // the most that the haze can cover
#define GW_SHADE_CLEAR 0.62f    // light of the shade under the sun; 1 = as it was
#define GW_SHADE_OVERCAST 0.9f  // the same under clouds
#define GW_SKY_CLEAR 0.75f      // brightness of a fair sky: at 1 its clouds burn out to plain white
#define GW_SKY_STORM 1.6f       // brightness of a storm sky, so that trees stand dark against it; 1 = as it was
#define GW_NIGHT 0.55f          // brightness of the night; 1 = as it was, lamps and torches keep theirs
#define GW_REED_NIGHT 0.42f     // dry reeds at night; 1 = as they were
#define GW_REED_MORNING 0.55f   // the same from sunrise until about ten
#define GW_REED_DAY 0.8f        // the same later
#define GW_GRADE 1.0f           // 0 = the colours as they were

uniform float test_exp_to_shaders_3; // 2 + share of clouds, from gw_clouds.script

// L_lumscale.w is the player's own r2_sun_lumscale_sky: the weather is judged without it
float GwSkyLevel()
{
	return dot(L_sky_color.xyz, 0.3333f) * rcp(L_lumscale.w > 0.01f ? L_lumscale.w : 1.2f);
}

// 0 at night, 1 by day
float GwDay()
{
	return smoothstep(0.4f, 0.56f, GwSkyLevel());
}

// 0 under clouds, 1 when the sun shines; the sky says nothing about it: in rain it is as bright as in fair weather
float GwClear()
{
	float3 Sun = L_sun_color.xyz;
	return smoothstep(0.2f, 0.55f, max(Sun.x, max(Sun.y, Sun.z)) * rcp(L_lumscale.x > 0.01f ? L_lumscale.x : 1.0f));
}

// 1 at night, 0 by day and under the ground, where the weather has no ambient light at all
float GwNight()
{
	float Ambient = L_ambient.x * 0.5f * rcp(L_lumscale.z > 0.01f ? L_lumscale.z : 1.0f);
	return smoothstep(0.002f, 0.006f, Ambient) * (1.0f - smoothstep(0.0119f, 0.019f, Ambient)) * (1.0f - smoothstep(0.4f, 0.52f, GwSkyLevel()));
}

float GwSkyGain()
{
	return lerp(1.0f, lerp(GW_SKY_STORM, GW_SKY_CLEAR, smoothstep(0.7f, 0.95f, GwSkyLevel())), GwDay());
}

// Storm skies are dark pictures: made brighter, their packed colours show as green and pink patches
float3 GwSky(float3 Sky)
{
	float Storm = GwDay() * (1.0f - smoothstep(0.7f, 0.95f, GwSkyLevel()));
	float3 Grey = dot(Sky, float3(0.3f, 0.59f, 0.11f)) * float3(0.96f, 1.0f, 1.05f);
	return lerp(Sky, Grey, 0.8f * Storm) * GwSkyGain();
}

float GwShade()
{
	return lerp(1.0f, lerp(GW_SHADE_OVERCAST, GW_SHADE_CLEAR, GwClear()), GwDay());
}

float3 GwSunlight()
{
	return lerp(1.0f, float3(1.25f, 1.1f, 0.92f), GwDay() * GwClear());
}

// 0 = open sky, 1 = closed; gw_clouds.script sends it, without the script the sky is never closed
float GwClosed()
{
	return smoothstep(0.6f, 0.8f, test_exp_to_shaders_3 - 2.0f);
}

// The shade takes its colour from the painted sky, and that one has a red sunset even in bad weather
float3 GwShadeTint(float3 Irradiance)
{
	return lerp(1.0f, dot(Irradiance, float3(0.3f, 0.59f, 0.11f)) / max(Irradiance, 0.0001f), 0.85f * GwClosed());
}

// Dry reeds are painted twice as bright as other plants and shine through: at night and under a low sun they glowed.
// Plants only, Color = their own colour; green ones stay as they were
float GwReeds(float3 Color)
{
	float Bright = dot(Color, float3(0.3f, 0.59f, 0.11f));
	float Dry = smoothstep(0.12f, 0.25f, Bright) * smoothstep(0.98f, 1.12f, Color.x / max(Color.y, 0.0001f));
	// L_sun_dir_w looks from the sun to the ground, and the sun rises at +x
	float Morning = smoothstep(-0.1f, 0.25f, -L_sun_dir_w.x) * (1.0f - smoothstep(0.6f, 0.78f, -L_sun_dir_w.y));
	// at dawn the sky is bright already, but there is no sun yet
	float3 Sun = L_sun_color.xyz;
	Morning = max(Morning, (1.0f - smoothstep(0.02f, 0.15f, max(Sun.x, max(Sun.y, Sun.z)))) * (1.0f - GwClosed()));
	return lerp(1.0f, lerp(lerp(GW_REED_DAY, GW_REED_MORNING, Morning), GW_REED_NIGHT, 1.0f - GwDay()), Dry);
}

float GwHaze(float Distance, float Hemi)
{
	// no haze indoors, where the sky does not reach
	return GW_HAZE_LIMIT * (1.0f - exp(-max(0.0f, Distance - 15.0f) * GW_HAZE_DENSITY / GW_HAZE_LIMIT)) * smoothstep(0.05f, 0.3f, Hemi);
}

// SkyThere is the visible sky behind the point: the haze stays darker than it, or far trees turn white
float3 GwHazeColor(float3 SkyThere, float3 Sun, float ToSun)
{
	return SkyThere * (0.75f + Sun * 0.25f * pow(saturate(ToSun), 8.0f));
}

float3 GwGrade(float3 Color)
{
	Color = saturate(Color);
	float Clear = GwClear();
	float Luma = max(dot(Color, float3(0.3f, 0.59f, 0.11f)), 0.0001f);
	float Deep = pow(Luma, lerp(1.14f, 1.22f, Clear));
	float Curve = saturate(1.12f * lerp(Deep, smoothstep(0.0f, 1.0f, Deep), lerp(0.35f, 0.4f, Clear)));
	float3 Graded = Color * (Curve / Luma);
	Graded = max(0.0f, lerp(Curve.xxx, Graded, lerp(1.26f, 1.28f, Clear)));
	float3 Warm = lerp(float3(1.03f, 1.0f, 0.92f), float3(1.03f, 1.0f, 0.94f), smoothstep(0.05f, 0.75f, Curve));
	Graded *= lerp(1.0f, Warm, lerp(0.25f, 1.0f, Clear));
	Color = lerp(Color, saturate(Graded), GW_GRADE * GwDay());

	// after the exposure, or the eye would adapt and make the night bright again
	// what is nearly black stays as it was, or an overcast night turns into a black screen
	float3 Dark = lerp(Luma.xxx, Color, 0.8f) * float3(0.94f, 1.0f, 1.08f) * lerp(1.0f, GW_NIGHT, smoothstep(0.015f, 0.1f, Luma));
	return lerp(Color, lerp(Dark, Color, smoothstep(0.2f, 0.6f, Luma)), GwNight());
}

// The screen has 256 steps of each colour: grain finer than a step hides them in the sky
float3 GwDither(float3 Color, float2 Pixel)
{
	Pixel = floor(Pixel);
	float3 A = frac(52.9829189f * frac(dot(Pixel, float2(0.06711056f, 0.00583715f)) + float3(0.0f, 0.37f, 0.71f)));
	float3 B = frac(52.9829189f * frac(dot(Pixel + 47.0f, float2(0.00583715f, 0.06711056f)) + float3(0.0f, 0.37f, 0.71f)));
	return Color + (A - B) / 255.0f;
}
#endif
