// [GW IX] The colour of the ground. The maps are painted in summer green, each in its own, while the grass on them is
// dry and yellow; here the green parts of every map turn to one autumn colour. Sand and earth are not green
// and stay as they are; asphalt and concrete are painted nearly white and get darker.
#define GW_GROUND_AUTUMN 0.85f                          // 0: the maps' own colours, 1: no green at all
#define GW_GROUND_TINT float3(1.12f, 1.0f, 0.66f)       // that autumn colour, the brightness comes from the map
#define GW_ROAD_MOST 0.15f                              // grey ground brighter than this is held back
#define GW_ROAD_LEFT 0.35f                              // how much of the rest is left, 1: roads as they were

float3 GwGroundColor(float3 Color)
{
	const float3 Weight = float3(0.3f, 0.59f, 0.11f);
	float Green = saturate((Color.g - max(Color.r * 0.93f, Color.b)) / max(Color.g, 0.01f) * 9.0f);
	float3 Autumn = GW_GROUND_TINT * (dot(Color, Weight) / dot(GW_GROUND_TINT, Weight));
	float Luma = dot(Color, Weight), Most = max(max(Color.r, Color.g), max(Color.b, 0.01f));
	float Grey = 1.0f - smoothstep(0.14f, 0.3f, (Most - min(Color.r, min(Color.g, Color.b))) / Most);
	float Road = (min(Luma, GW_ROAD_MOST) + max(Luma - GW_ROAD_MOST, 0.0f) * GW_ROAD_LEFT) / max(Luma, 0.001f);
	return lerp(Color, Autumn, Green * GW_GROUND_AUTUMN) * lerp(1.0f, Road, Grey);
}

// Bright yellow sand looked like a beach: damp brown soil instead. Called with the close-up texture already on it
#define GW_SAND_MOST 0.2f                               // soil brighter than this is held back, 1: the sand as it was
#define GW_SAND_TINT float3(1.14f, 1.0f, 0.78f)

float3 GwGroundSand(float3 Color)
{
	const float3 Weight = float3(0.3f, 0.59f, 0.11f);
	float Luma = dot(Color, Weight);
	float Yellow = (min(Color.r, Color.g) - Color.b) / max(max(Color.r, Color.g), 0.01f);
	float Sand = smoothstep(GW_SAND_MOST, GW_SAND_MOST + 0.16f, Luma) * smoothstep(0.12f, 0.3f, Yellow);
	float Damp = min(Luma, GW_SAND_MOST) + max(Luma - GW_SAND_MOST, 0.0f) * 0.3f;
	return lerp(Color, GW_SAND_TINT * (Damp / dot(GW_SAND_TINT, Weight)), Sand);
}
