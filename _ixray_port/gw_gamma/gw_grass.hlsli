// [GW IX] The wind in the grass. IX-Ray slides the corners of a card sideways, so a tuft moves like a stiff sheet and
// gets longer; here a blade stands still at the root, bends more and more towards the tip and keeps its length.
// Speed and strength of the wind: configs\mod_system_gw_grass.ltx.
#define GW_GRASS_LEAN 0.3f      // the steady part of the bend, down the wind
#define GW_GRASS_GUST 0.4f      // slow waves that run over the field
#define GW_GRASS_SWAY 0.2f      // every tuft on its own
#define GW_GRASS_FLUTTER 0.1f   // quick trembling of the tips; the four together must not exceed 1: the shadows count on it
#define GW_GRASS_UP 0.5f        // how much of the light the tufts take as the ground does (0: every card is lit as a flat wall)
#define GW_GRASS_ROOT 0.62f     // sky light at the roots
#define GW_GRASS_TIP 1.45f      // the same at the tips: light tips keep the tufts apart in the shade
#define GW_GRASS_UNLIKE 0.4f    // how much lighter or darker one tuft is than another; 0 = all the same

#include "gw_look.hlsli"

// Root: where the tuft stands, World: the vertex, Frac: its height as a share of the tuft's, Height: in metres
float3 GwGrassWind(float3 Root, float3 World, float Frac, float Height, float4 Wave, float2 Wind)
{
	float Bend = saturate(Frac);
	float Own = frac(sin(dot(floor(Root.xz * 16.0f), float2(12.9898f, 78.233f))) * 43758.5453f);
	float Phase = dot(Root, Wave.xyz);
	float Gust = calc_cyclic(Phase + Wave.w * 0.37f) * (0.6f + 0.4f * calc_cyclic(Phase * 0.43f + Wave.w * 0.11f));
	float Sway = calc_cyclic(Phase + Wave.w + Own);
	float Flutter = calc_cyclic(dot(World.xz, float2(1.9f, 1.3f)) + Wave.w * 3.1f + Own) * Bend;
	float Tall = max(Height, 0.0f) * Bend;
	float2 Push = Wind * (GW_GRASS_LEAN + GW_GRASS_GUST * Gust + GW_GRASS_SWAY * Sway) + float2(-Wind.y, Wind.x) * (GW_GRASS_FLUTTER * Flutter);
	Push *= Tall;
	return float3(Push.x, -0.667f * dot(Push, Push) / max(Height, 0.02f), Push.y);
}

// N looks at the camera, in view space like the result
float3 GwGrassNormal(float3 N)
{
	return normalize(lerp(normalize(N), mul((float3x3)m_V, float3(0.0f, 1.0f, 0.0f)), GW_GRASS_UP));
}

float GwGrassSky(float3 Root, float Frac)
{
	float Own = frac(sin(dot(floor(Root.xz * 16.0f), float2(39.3468f, 11.135f))) * 24634.6345f);
	float Up = saturate(Frac);
	return lerp(GW_GRASS_ROOT, GW_GRASS_TIP, Up * sqrt(Up)) * (1.0f + GW_GRASS_UNLIKE * (Own - 0.5f));
}
