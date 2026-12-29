#ifndef gw_puddles_h_included
#define gw_puddles_h_included
#include "gw_look.hlsli"
// [GW IX] Rain puddles for levels without a rain_mask, for the old and the PBR light.
// rain_render.cs lays the water into the G-buffer, combine_1.ps adds what it reflects.
// The includer gives: float GwDepth(float2 uv), float3 GwPoint(float2 uv, float depth), float2 GwProject(float3 view_point)

float GwCell(float2 P)
{
	float3 Q = frac(P.xyx * 0.1031f);
	Q += dot(Q, Q.yzx + 33.33f);
	return frac((Q.x + Q.y) * Q.z);
}

float GwNoise(float2 P)
{
	float2 Cell = floor(P);
	float2 F = P - Cell;
	F = F * F * (3.0f - 2.0f * F);
	return lerp(lerp(GwCell(Cell), GwCell(Cell + float2(1.0f, 0.0f)), F.x), lerp(GwCell(Cell + float2(0.0f, 1.0f)), GwCell(Cell + 1.0f), F.x), F.y);
}

// How far the place is under the water line: > 0 water, a little below 0 damp shore
float GwPuddleLevel(float2 P, float Wetness)
{
	P += (float2(GwNoise(P * 0.45f + 7.7f), GwNoise(P * 0.45f + 31.1f)) - 0.5f) * 2.4f;
	float N = 0.0f, Amplitude = 0.46f;
	P *= 0.3f;
	[unroll]
	for (int i = 0; i < 5; ++i)
	{
		N += GwNoise(P) * Amplitude;
		P = float2(P.x * 1.6f - P.y * 1.2f, P.x * 1.2f + P.y * 1.6f) + 19.7f;
		Amplitude *= 0.54f;
	}
	// the player sets how large they get: 0 none, 1 as we made them, 2 half of the ground
	float Amount = gw_look.z;
	return Amount > 0.01f ? N - lerp(0.86f, 0.53f, sqrt(saturate(Wetness)) * min(Amount, 1.0f)) + 0.08f * saturate(Amount - 1.0f) * saturate(Wetness * 4.0f) : -1.0f;
}

float GwWater(float Level) { return smoothstep(0.0f, 0.035f, Level); }
float GwDamp(float Level) { return smoothstep(-0.14f, 0.0f, Level); }

// Stones and clods stand out of the water: light spots of the ground are its high places
float GwRelief(float3 Color)
{
	return min(0.12f, saturate(dot(Color, 0.3333f) - 0.22f) * 0.45f);
}

// 1 = level ground. The slope is taken over 80 cm: a crack, a leaf or a bevel of the asphalt does not cut the water.
float GwLevelGround(float3 Point, float3 X, float3 Up, float3 Z)
{
	const float Radius = 0.4f;
	float3 Side[4] = { X, -X, Z, -Z };
	float Height[4];
	bool Known[4];
	[unroll]
	for (int i = 0; i < 4; ++i)
	{
		float2 Uv = GwProject(Point + Side[i] * Radius);
		float3 Delta = GwPoint(Uv, GwDepth(Uv)) - Point;
		float Reach = dot(Delta, Side[i]);
		Known[i] = all(saturate(Uv) == Uv) && Reach > Radius * 0.4f && Reach < Radius * 1.8f;
		Height[i] = Known[i] ? dot(Delta, Up) / Reach : 0.0f;
	}
	float2 Slope;
	Slope.x = Known[0] && Known[1] ? (Height[0] - Height[1]) * 0.5f : Height[0] - Height[1];
	Slope.y = Known[2] && Known[3] ? (Height[2] - Height[3]) * 0.5f : Height[2] - Height[3];
	return 1.0f - smoothstep(0.10f, 0.24f, length(Slope));
}

// Marches the picture along the reflected ray; xy = where it ends, z = 1 if something is there
float3 GwTraceReflection(float3 Point, float3 Ray)
{
	float Last = 0.0f, T = 0.12f + Point.z * 0.01f;
	[loop]
	for (int i = 0; i < 30; ++i)
	{
		float3 Place = Point + Ray * T;
		float2 Uv = GwProject(Place);
		if (Place.z < 0.1f || any(saturate(Uv) != Uv))
			break;
		float Depth = GwDepth(Uv);
		float Behind = Place.z - GwPoint(Uv, Depth).z;
		if (Depth > 0.02f && Behind > 0.0f && Behind < (T - Last) * 1.5f + 0.2f)
		{
			float Near = Last, Far = T;
			[unroll]
			for (int k = 0; k < 6; ++k)
			{
				float Middle = (Near + Far) * 0.5f;
				Place = Point + Ray * Middle;
				Uv = GwProject(Place);
				if (Place.z > GwPoint(Uv, GwDepth(Uv)).z)
					Far = Middle;
				else
					Near = Middle;
			}
			float2 Edge = saturate(min(Uv, 1.0f - Uv) * 10.0f);
			return float3(Uv, Edge.x * Edge.y);
		}
		Last = T;
		T *= 1.23f;
	}
	return 0.0f;
}
#endif
