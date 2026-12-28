// [GW IX] The colour of the ground. The maps are painted in summer green, each in its own, while the grass on them is
// dry and yellow; here the green parts of every map turn to one autumn colour. Roads, sand and earth are not green
// and stay as they are.
#define GW_GROUND_AUTUMN 0.85f                          // 0: the maps' own colours, 1: no green at all
#define GW_GROUND_TINT float3(1.12f, 1.0f, 0.66f)       // that autumn colour, the brightness comes from the map

float3 GwGroundColor(float3 Color)
{
	const float3 Weight = float3(0.3f, 0.59f, 0.11f);
	float Green = saturate((Color.g - max(Color.r * 0.93f, Color.b)) / max(Color.g, 0.01f) * 9.0f);
	float3 Autumn = GW_GROUND_TINT * (dot(Color, Weight) / dot(GW_GROUND_TINT, Weight));
	return lerp(Color, Autumn, Green * GW_GROUND_AUTUMN);
}
