#ifndef gw_light_h_included
#define gw_light_h_included
// [GW IX] The look of the light: readable cool shade, white sun, bright sky, clear air, dark nights.
#define GW_HAZE_DENSITY 0.0038f // per metre; 0 = no haze
#define GW_HAZE_LIMIT 0.5f     // the most that the haze can cover
#define GW_HAZE_TONE float3(0.98f, 1.02f, 0.96f) // pale, not the blue of the sky; warmer than this it turns pink at sunrise
#define GW_HAZE_LIGHT 0.68f     // brightness of the haze against the sky behind it: near 1 far trees turn white
#define GW_HAZE_SUN 0.15f       // how much brighter it is towards the sun
#define GW_HAZE_GREY 0.75f      // 0 = the colour of the sky behind, 1 = only the tone above
#define GW_SHADE_CLEAR 1.0f     // light of the shade under the sun; 1 = as it was
#define GW_SHADE_OVERCAST 1.35f // the same under clouds
#define GW_SKY_CLEAR 0.86f      // brightness of a fair sky: at 1 its clouds burn out to plain white
#define GW_SKY_STORM 1.6f       // brightness of a storm sky, so that trees stand dark against it; 1 = as it was
#define GW_NIGHT 0.55f          // brightness of the night; 1 = as it was, lamps and torches keep theirs
#define GW_REED_NIGHT 0.42f     // dry reeds at night; 1 = as they were
#define GW_REED_MORNING 0.55f   // the same from sunrise until about ten
#define GW_REED_DAY 0.8f        // the same later
#define GW_GRADE 1.0f           // 0 = the colours as they were
#define GW_SUN_WHITE 0.45f      // how much of the sun's yellow is taken away; 0 = as the weather paints it
#define GW_YELLOW 0.66f         // colour left in strong yellow and orange; 1 = as it was
#define GW_COLOUR 0.84f         // colour left in everything else
#define GW_GREEN 0.6f           // colour left in fresh green
#define GW_BLUE 0.5f            // colour left in the blue of the shade
#define GW_BLUE_SKY 0.72f       // the same in the bright blue of a fair sky
#define GW_SKY_BLUE 1.3f        // how much bluer a fair sky is than it is painted; 1 = as painted
#define GW_SKY_DEEP 0.9f       // and how much darker overhead
#define GW_TINT_DARK float3(1.07f, 1.0f, 0.89f)   // of the shadows
#define GW_TINT_LIGHT float3(1.015f, 1.0f, 0.96f) // of the lights
#define GW_TOE 0.75f            // how much lighter the darkest places get; 0 = as they were, and black under trees
#define GW_VEIL 0.014f          // air in the darkest places, they are never quite black
#define GW_SHARP 0.6f           // small detail; 0 = off
#define GW_CLARITY 0.22f        // larger detail: relief of ground, bark, walls; 0 = off
#define GW_SHAFTS 0.8f         // veil of light in the air; 1 = as it was
#define GW_SHAFTS_LOW 0.4f     // the same under a low sun, where it covers everything

// from gw_clouds.script; without it both are 1 and there are no clouds of ours
uniform float test_exp_to_shaders_3; // 2 + share of the sky under clouds + 10 * percent of it before the change
uniform float test_exp_to_shaders_4; // 2 + darkness of the clouds + 10 * thousandths of the change that are over
#define GW_FRONT float2(0.86f, 0.51f) // new weather comes from here, against GW_WIND in gw_clouds.hlsli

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

// How much of the sky is under clouds: before the change, after it, and how much of the change is over
float3 GwCovers()
{
	float Tens = floor((test_exp_to_shaders_3 - 2.0f) * 0.1f);
	return float3(Tens * 0.01f, test_exp_to_shaders_3 - 2.0f - Tens * 10.0f, floor((test_exp_to_shaders_4 - 2.0f) * 0.1f) * 0.001f);
}

// The same where one looks: new weather moves over the sky from one side to the other
float GwCoverAt(float3 Look)
{
	float3 Covers = GwCovers();
	float Up = max(Look.y, 0.0f);
	float2 Place = Look.xz * (sqrt(2025.0f * Up * Up + 90.0f) - 45.0f * Up); // GwReach in gw_clouds.hlsli
	// its edge is not straight
	float Ragged = sin(dot(Place, float2(0.9f, -1.4f)) + 1.7f * sin(Place.x * 0.7f + 2.0f)) + 0.6f * sin(dot(Place, float2(-1.9f, -2.3f)) + 1.3f * sin(Place.y * 1.6f));
	float Along = dot(Place, GW_FRONT) + Ragged * 0.9f, Front = lerp(14.0f, -14.0f, Covers.z);
	return saturate(lerp(Covers.x, Covers.y, smoothstep(-3.4f, 3.4f, Along - Front)));
}

float GwDarkClouds()
{
	float Dark = test_exp_to_shaders_4 - 2.0f;
	return saturate(Dark - floor(Dark * 0.1f) * 10.0f);
}

// 0 = open sky, 1 = closed; without the script the sky is never closed
float GwClosed()
{
	float3 Covers = GwCovers();
	return smoothstep(0.6f, 0.8f, lerp(Covers.x, Covers.y, Covers.z));
}

// 1 under a fair sky, 0 in a storm. The sky is as dim at dusk: that is no storm, or it flares up white after sunset
float GwFair()
{
	return max(smoothstep(0.7f, 0.95f, GwSkyLevel()), test_exp_to_shaders_3 > 1.9f ? 1.0f - GwClosed() : 0.0f);
}

float GwSkyGain()
{
	return lerp(1.0f, lerp(GW_SKY_STORM, GW_SKY_CLEAR, GwFair()), GwDay());
}

// Storm skies are dark pictures: made brighter, their packed colours show as green and pink patches
float3 GwSky(float3 Sky)
{
	float Storm = GwDay() * (1.0f - GwFair());
	float3 Grey = dot(Sky, float3(0.3f, 0.59f, 0.11f)) * float3(0.96f, 1.0f, 1.05f);
	return lerp(Sky, Grey, 0.8f * Storm) * GwSkyGain();
}

// The blue of a fair sky. Clouds are not blue and stay as they are, the horizon stays pale
float3 GwSkyBlue(float3 Sky, float Up)
{
	float Fair = GwDay() * GwClear() * (1.0f - GwClosed());
	float Luma = dot(Sky, float3(0.3f, 0.59f, 0.11f));
	float Blue = saturate((Sky.z - Sky.x) * 7.0f / max(Sky.z, 0.0001f)) * smoothstep(0.0f, 0.3f, Up) * Fair;
	float3 Deep = max(0.0f, Luma + (Sky - Luma) * GW_SKY_BLUE) * lerp(1.0f, GW_SKY_DEEP, smoothstep(0.05f, 0.7f, Up));
	return lerp(Sky, Deep, Blue);
}

// L_sun_dir_w looks from the sun to the ground
float GwShafts()
{
	return lerp(1.0f, lerp(GW_SHAFTS_LOW, GW_SHAFTS, smoothstep(0.2f, 0.65f, -L_sun_dir_w.y)), GwDay());
}

float GwShade()
{
	return lerp(1.0f, lerp(GW_SHADE_OVERCAST, GW_SHADE_CLEAR, GwClear()), GwDay());
}

float3 GwSunlight()
{
	// the weather paints the sun yellow, and the ground is yellow already: half of it is enough
	float3 Sun = max(L_sun_color.xyz, 0.0001f);
	float3 White = lerp(1.0f, clamp(dot(Sun, float3(0.3f, 0.59f, 0.11f)) / Sun, 0.6f, 1.8f), GW_SUN_WHITE);
	return lerp(1.0f, White * float3(1.14f, 1.1f, 1.04f), GwDay() * GwClear());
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
	SkyThere = lerp(SkyThere, dot(SkyThere, float3(0.3f, 0.59f, 0.11f)) * GW_HAZE_TONE, GW_HAZE_GREY * GwDay());
	return SkyThere * (lerp(0.8f, GW_HAZE_LIGHT, GwDay()) + min(Sun, 1.0f) * GW_HAZE_SUN * pow(saturate(ToSun), 6.0f));
}

// Colours of the shade under the sun: the open sky lights it, not the sun
float3 GwShadeCool()
{
	return lerp(1.0f, float3(0.98f, 1.0f, 1.02f), GwDay() * GwClear());
}

// Sharper picture before the exposure. The limits keep white rims off trees against the sky
float3 GwDetail(Texture2D Image, SamplerState Smp, float2 UV, float2 Texel, float3 Color)
{
	static const float3 Weight = float3(0.3f, 0.59f, 0.11f);
	static const float2 Cross[4] = { float2(1, 0), float2(-1, 0), float2(0, 1), float2(0, -1) };
	float Here = dot(Color, Weight) + 0.01f, Near = Here, Wide = 0.0f;
	[unroll]
	for (int i = 0; i < 4; ++i)
	{
		Near += dot(Image.SampleLevel(Smp, UV + Cross[i] * Texel, 0).xyz, Weight) + 0.01f;
		Wide += dot(Image.SampleLevel(Smp, UV + (Cross[i] * 5.0f + Cross[i].yx * 2.5f) * Texel, 0).xyz, Weight) + 0.01f;
		Wide += dot(Image.SampleLevel(Smp, UV + (Cross[i] + Cross[i].yx * float2(1, -1)) * 7.0f * Texel, 0).xyz, Weight) + 0.01f;
	}
	Near *= 0.2f;
	Wide = (Wide + Near) / 9.0f;
	float Detail = clamp(log2(Here / Near) * GW_SHARP, -0.3f, 0.3f) + clamp(log2(Near / Wide) * GW_CLARITY, -0.16f, 0.16f);
	return Color * exp2(Detail * lerp(1.0f, 0.4f, GwNight())); // less at night, or the grain of the dark stands out
}

float3 GwGrade(float3 Color)
{
	Color = saturate(Color);
	float Luma = max(dot(Color, float3(0.3f, 0.59f, 0.11f)), 0.0001f);
	float Curve = lerp(pow(Luma, 1.08f), saturate(1.06f * lerp(Luma, smoothstep(0.0f, 1.0f, Luma), 0.45f)), 0.8f);
	float Most = max(Color.x, max(Color.y, Color.z));
	float Yellow = saturate((min(Color.x, Color.y) - Color.z) / max(Most, 0.001f));
	float Green = saturate((Color.y - max(Color.x, Color.z)) / max(Most, 0.001f) * 6.0f);
	float Blue = saturate((Color.z - Color.x) / max(Most, 0.001f) * 4.0f);
	float Left = lerp(lerp(lerp(GW_COLOUR, GW_YELLOW, smoothstep(0.2f, 0.7f, Yellow)), GW_GREEN, Green), lerp(GW_BLUE, GW_BLUE_SKY, smoothstep(0.4f, 0.6f, Curve) * GwClear()), Blue);
	float3 Graded = max(0.0f, lerp(Curve.xxx, Color * (Curve / Luma), Left));
	Graded *= lerp(GW_TINT_DARK, GW_TINT_LIGHT, smoothstep(0.03f, 0.45f, Curve));
	float Low = exp(-Curve * 9.0f);
	Graded = Graded * (1.0f + GW_TOE * Low) + GW_VEIL * Low * float3(1.05f, 1.0f, 0.9f);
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
