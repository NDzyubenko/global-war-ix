#ifndef gw_clouds_h_included
#define gw_clouds_h_included
// [GW IX] Clouds that are made, not painted: a layer of vapour above the player, lit by the sun or the moon, drifting
// with the wind. The painted cube of the hour only gives its colours. gw_clouds.script says how many clouds there are.
#include "gw_sky.hlsli"

#define GW_WIND float2(0.0105f, 0.0062f) // drift, in heights of the clouds for each second
#define GW_CLOUD_THICK 0.42f  // thickness of the layer, in its heights above the ground
#define GW_CLOUD_SIZE 0.62f   // more = smaller clouds
#define GW_CLOUD_STEPS 16     // slices through the layer overhead, twice as many at the horizon; fewer = faster and coarser
#define GW_STORM_SIZE 0.72f   // the same for the rolls of a closed sky
#define GW_STORM_STEPS 14     // slices through them overhead, half as many again at the horizon
#define GW_STORM_DEEP 0.45f   // how far they hang down
#define GW_CIRRUS 0.28f       // thin high clouds of fair weather

float GwHash2(float2 P)
{
	float3 Q = frac(P.xyx * 0.1031f);
	Q += dot(Q, Q.yzx + 33.33f);
	return frac((Q.x + Q.y) * Q.z);
}

float GwNoise2(float2 P)
{
	float2 Cell = floor(P), F = P - Cell;
	F = F * F * F * (F * (F * 6.0f - 15.0f) + 10.0f);
	return lerp(lerp(GwHash2(Cell), GwHash2(Cell + float2(1.0f, 0.0f)), F.x),
		lerp(GwHash2(Cell + float2(0.0f, 1.0f)), GwHash2(Cell + 1.0f), F.x), F.y);
}

static const float2x2 GwTurn2 = float2x2(0.8f, 0.6f, -0.6f, 0.8f);

struct GwPalette
{
	float3 Zenith, Middle, Horizon, East, North; // Horizon and how it changes to the sides
	float3 Bright, Mean;
};

// The colours of the painted sky, from a few places that are the same for every pixel: no trace of its clouds is left
// Day = 0 by night: there the clear sky is the darkest, by day the bluest
GwPalette GwPaletteOf(TextureCube Sky, SamplerState Smooth, float Day)
{
	GwPalette Out = (GwPalette)0;
	float SumMiddle = 0.0001f, SumZenith = 0.0001f, SumBright = 0.0001f;
	[unroll]
	for (int i = 0; i < 8; ++i)
	{
		float2 Side;
		sincos(i * 0.785398f + 0.2f, Side.y, Side.x);
		// the cube is stretched: -1 is the horizon
		float3 Low = Sky.SampleLevel(Smooth, float3(Side.x, -0.78f * max(abs(Side.x), abs(Side.y)), Side.y), 0.0f).xyz;
		float3 High = Sky.SampleLevel(Smooth, float3(Side.x, 0.1f * (i % 2), Side.y), 0.0f).xyz;
		float3 Top = Sky.SampleLevel(Smooth, float3(Side.x * 0.45f, 1.0f, Side.y * 0.45f), 0.0f).xyz;
		Out.Horizon += Low * 0.125f;
		Out.East += Low * Side.x * 0.25f;
		Out.North += Low * Side.y * 0.25f;
		// clear sky is bluer than the clouds in it
		float Blue = exp(lerp(-40.0f * dot(High, 0.3333f), 14.0f * (High.z - High.x), Day));
		Out.Middle += High * Blue;
		SumMiddle += Blue;
		Blue = exp(lerp(-40.0f * dot(Top, 0.3333f), 14.0f * (Top.z - Top.x), Day));
		Out.Zenith += Top * Blue;
		SumZenith += Blue;
		Out.Mean += (Low + High + Top) / 24.0f;
		float3 Shine = exp(9.0f * float3(dot(Low, 0.3333f), dot(High, 0.3333f), dot(Top, 0.3333f)));
		Out.Bright += Low * Shine.x + High * Shine.y + Top * Shine.z;
		SumBright += Shine.x + Shine.y + Shine.z;
	}
	Out.Middle /= SumMiddle;
	Out.Zenith /= SumZenith;
	Out.Bright /= SumBright;
	return Out;
}

GwPalette GwMix(GwPalette A, GwPalette B, float Share)
{
	A.Zenith = lerp(A.Zenith, B.Zenith, Share);
	A.Middle = lerp(A.Middle, B.Middle, Share);
	A.Horizon = lerp(A.Horizon, B.Horizon, Share);
	A.East = lerp(A.East, B.East, Share);
	A.North = lerp(A.North, B.North, Share);
	A.Bright = lerp(A.Bright, B.Bright, Share);
	A.Mean = lerp(A.Mean, B.Mean, Share);
	return A;
}

float3 GwClearSky(GwPalette Colors, float3 Look)
{
	float2 Side = Look.xz / max(length(Look.xz), 0.001f);
	float3 Low = max(Colors.Horizon * 0.4f, Colors.Horizon + (Colors.East * Side.x + Colors.North * Side.y) * 0.8f);
	float3 Out = lerp(Low, Colors.Middle, smoothstep(-0.05f, 0.32f, Look.y));
	return lerp(Out, Colors.Zenith, smoothstep(0.35f, 1.0f, Look.y));
}

// How far the look goes until it is Height above the ground; the layer bends down to the horizon like the earth
float GwReach(float Up, float Height)
{
	const float Round = 45.0f;
	return sqrt(Round * Round * Up * Up + 2.0f * Round * Height) - Round * Up;
}

// How high the cloud stands over the place, in thicknesses of the layer; under 0 = clear
float GwHeap(float2 Place, float Base, bool Fine)
{
	float2 P = Place * GW_CLOUD_SIZE;
	float Sum = GwNoise2(P) * 0.56f;
	P = mul(GwTurn2, P) * 2.17f + 7.3f;
	Sum += GwNoise2(P) * 0.28f;
	if (Fine)
	{
		P = mul(GwTurn2, P) * 2.23f + 3.1f;
		Sum += GwNoise2(P) * 0.16f;
	}
	else
		Sum += 0.08f;
	return (Sum - Base) * 3.4f;
}

// The palette of a blue sky is blue all over, clouds in the sun are not; warm evening light stays
float3 GwWhiter(float3 Color, float Share)
{
	float Blue = saturate((Color.z - Color.x) * 3.0f / max(Color.z, 0.0001f));
	return lerp(Color, dot(Color, float3(0.3f, 0.59f, 0.11f)) * float3(1.03f, 1.0f, 0.98f), Blue * Share);
}

// Rounder than GwNoise2: slopes instead of heights in the corners, about -0.7..0.7. Out: value, slope along x and y
float3 GwSwell(float2 P)
{
	float2 Cell = floor(P), F = P - Cell;
	float2 S = F * F * F * (F * (F * 6.0f - 15.0f) + 10.0f), D = 30.0f * F * F * (F * (F - 2.0f) + 1.0f);
	// a slope for each corner, all four at once
	float4 X = frac(float4(Cell.x, Cell.x + 1.0f, Cell.x, Cell.x + 1.0f) * 0.1031f);
	float4 Y = frac(float4(Cell.yy, Cell.yy + 1.0f) * 0.1030f), Z = frac(X + Y * 7.13f);
	float4 Mix = X * (Y + 33.33f) + Y * (Z + 33.33f) + Z * (X + 33.33f);
	float4 GX = frac((X + Y + 2.0f * Mix) * (Z + Mix)) * 2.0f - 1.0f;
	float4 GY = frac((X + Z + 2.0f * Mix) * (Y + Mix)) * 2.0f - 1.0f;
	float4 V = GX * float4(F.x, F.x - 1.0f, F.x, F.x - 1.0f) + GY * float4(F.yy, F.yy - 1.0f);
	float4 Share = float4((1.0f - S.x) * (1.0f - S.y), S.x * (1.0f - S.y), (1.0f - S.x) * S.y, S.x * S.y);
	return float3(dot(V, Share), dot(GX, Share) + D.x * lerp(V.y - V.x, V.w - V.z, S.y), dot(GY, Share) + D.y * lerp(V.z - V.x, V.w - V.y, S.x)) * 1.12f;
}

// What changes slowly from place to place: how the rolls are bent, and where the whole layer hangs lower
float3 GwBend(float2 Place)
{
	float2 P = Place * GW_STORM_SIZE;
	float2 Bend = float2(GwSwell(P * 0.6f + 3.0f).x, GwSwell(P * 0.6f + 31.0f).x) * 0.9f;
	return float3(Bend, GwSwell((P + Bend) * 0.45f + 9.0f).x);
}

// How far the closed layer hangs down over the place, 0..1: round heavy rolls with narrow gaps between them
// Slope = how much lower it hangs here than a bit further to the light
float GwBelly(float2 Place, float3 Bend, out float Slope)
{
	float2 P = Place * GW_STORM_SIZE + Bend.xy;
	float2 Side = float2(0.8f, 0.6f) * (0.13f * GW_STORM_SIZE);
	float3 A = GwSwell(P);
	float RoundA = sqrt(A.x * A.x + 0.01f);
	Slope = -dot(A.yz, Side) * A.x / RoundA * 1.05f;
	P = mul(GwTurn2, P) * 2.13f + 5.7f;
	Side = mul(GwTurn2, Side) * 2.13f;
	float3 B = GwSwell(P);
	float RoundB = sqrt(B.x * B.x + 0.006f);
	Slope -= dot(B.yz, Side) * B.x / RoundB * 0.55f;
	return saturate(0.12f + Bend.z * 0.42f + RoundA * 1.05f + RoundB * 0.55f);
}

float3 GwUnderClouds(float3 Color, float Closed)
{
	return lerp(Color, dot(Color, float3(0.3f, 0.59f, 0.11f)) * float3(0.97f, 1.0f, 1.04f), 0.85f * Closed);
}

struct GwCloudLook
{
	float3 Color; // already weighted by Cover
	float Cover;
};

// Look = straight into the sky, Sun = to the sun or the moon, Grain = 0..1, another for each pixel
GwCloudLook GwClouds(GwPalette Colors, float3 Look, float3 Sun, float Cover, float Storm, float Shine, float Grain, float Pixel, float Time)
{
	GwCloudLook Out = (GwCloudLook)0;
	if (Look.y < 0.004f)
		return Out;

	float Near = GwReach(Look.y, 1.0f), Far = GwReach(Look.y, 1.0f + GW_CLOUD_THICK);
	float2 Drift = Time * GW_WIND;
	float Toward = saturate(dot(Look, Sun));

	// under a closed sky all light comes from everywhere
	float Closed = smoothstep(0.66f, 0.80f, Cover);
	// and the red of a sunset does not come through
	Colors.Bright = GwUnderClouds(Colors.Bright, Closed);
	Colors.Middle = GwUnderClouds(Colors.Middle, Closed);
	Colors.Mean = GwUnderClouds(Colors.Mean, Closed);
	float3 Lit = lerp(max(Colors.Bright, Colors.Mean * 1.3f) * lerp(1.0f, 1.18f, Shine), Colors.Mean * lerp(1.32f, 1.5f, Storm), Closed);
	float3 Dull = lerp(lerp(Colors.Middle, Colors.Mean, 0.6f) * lerp(0.72f, 0.88f, Shine), Colors.Mean * lerp(0.74f, 0.46f, Storm), Closed);
	Lit = GwWhiter(Lit, Shine * 0.9f);
	Dull = GwWhiter(Dull, Shine * 0.55f);
	Lit *= 1.0f + Shine * 0.45f * pow(Toward, 6.0f) * (1.0f - Closed);

	float3 Sum = 0.0f;
	float Through = 1.0f;
	int Steps = (int)(GW_CLOUD_STEPS * lerp(2.2f, 1.0f, smoothstep(0.1f, 0.6f, Look.y)));
	float Step = (Far - Near) / Steps;
	Grain = 0.5f + (Grain - 0.5f) * 0.25f; // all of it would show as a pattern on the edges
	float2 SunStep = Sun.xz / max(Sun.y, 0.25f) * GW_CLOUD_THICK;
	// wide fields of many and of few clouds
	float Field = GwNoise2((Look.xz * lerp(Near, Far, 0.5f) + Drift) * GW_CLOUD_SIZE * 0.31f + 40.0f) - 0.5f;
	float Base = lerp(0.80f, 0.12f, Cover) - Field * 0.34f * (1.0f - Cover);
	Base += 0.30f * (1.0f - smoothstep(0.0f, 0.28f, Cover)); // a clear day is clear
	if (Base > 1.0f)
		Steps = 0;
	// curls smaller than a slice would come out as stripes
	float Smooth = 1.0f - smoothstep(0.5f, 1.3f, Step * 12.0f);
	float Coarse = (1.0f - smoothstep(0.15f, 0.5f, Pixel * Near * 8.0f)) * (1.0f - smoothstep(0.6f, 1.8f, Step * 28.7f));
	[branch]
	if (Closed > 0.0f)
	{
		int Slices = (int)lerp(GW_STORM_STEPS * 1.5f, GW_STORM_STEPS, smoothstep(0.1f, 0.6f, Look.y));
		float Low = GwReach(Look.y, 1.0f - GW_STORM_DEEP), Slice = (Near - Low) / Slices;
		float Clear = 1.0f;
		float3 BendLow = GwBend(Look.xz * Low + Drift), BendTop = GwBend(Look.xz * Near + Drift);
		float2 Curly = 1.0f - smoothstep(0.5f, 1.6f, Slice * float2(10.0f, 24.0f));
		[loop]
		for (int k = 0; k < Slices + 2 && Clear > 0.03f; ++k)
		{
			float2 Place = Look.xz * (Low + Slice * (k + Grain)) + Drift;
			float High = (k + Grain) / Slices;
			float Slope;
			float Belly = GwBelly(Place, lerp(BendLow, BendTop, saturate(High)), Slope);
			float Deep = High - 1.0f + Belly;
			[branch]
			if (Deep > -0.2f)
			{
				float3 P = float3(Place, High * GW_STORM_DEEP - Time * 0.003f) * 4.3f;
				float Curl = GwNoise(P) * 0.6f;
				P = mul(GwTurn, P) * 2.3f;
				Curl += lerp(0.5f, GwNoise(P), Curly.x) * 0.34f;
				P = mul(GwTurn, P) * 2.4f;
				float Third = 0.5f;
				[branch]
				if (Curly.y > 0.01f)
					Third = lerp(0.5f, GwNoise(P), Curly.y);
				Curl += Third * 0.24f - 0.59f;
				float Thick = saturate((Deep + Curl * 0.55f) * 2.6f);
				[branch]
				if (Thick > 0.0f)
				{
					float Light = lerp(-0.12f, -0.3f, Storm) + 1.35f * saturate(High) + clamp(Slope * 1.3f, -0.35f, 0.3f) + Curl * 0.75f;
					Light = (Light - 0.45f) * lerp(2.3f, 3.0f, Storm); // bent below, so that no part is flat black or white
					float Stop = 1.0f - exp(-Thick * 30.0f / Slices);
					Sum += lerp(Dull, Lit, 0.5f + 0.5f * Light * rsqrt(1.0f + Light * Light)) * Stop * Clear;
					Clear *= 1.0f - Stop;
				}
			}
		}
		Sum = (Sum + lerp(Dull, Lit, 0.9f) * Clear) * Closed;
		Through = 1.0f - Closed;
	}
	[loop]
	for (int i = 0; i < Steps && Through > 0.03f; ++i)
	{
		float Way = Near + Step * (i + Grain);
		float High = (i + Grain) / Steps;
		float2 Place = Look.xz * Way + Drift;
		float Heap = GwHeap(Place, Base, true);
		[branch]
		if (Heap > High - 0.55f)
		{
			// curls eat into the heap, more at its top and edge
			float3 P = float3(Place, High * GW_CLOUD_THICK * 1.3f - Time * 0.004f) * 5.2f;
			float Curl = GwNoise(P) * 0.5f;
			P = mul(GwTurn, P) * 2.3f;
			Curl += lerp(0.5f, GwNoise(P), Smooth) * 0.28f;
			P = mul(GwTurn, P) * 2.4f;
			Curl += lerp(0.5f, GwNoise(P), Coarse) * 0.22f;
			float Thick = saturate((Heap - High - (Curl - 0.42f) * 1.25f) * 1.7f) * smoothstep(0.0f, 0.12f, High + 0.03f);
			if (Thick > 0.0f)
			{
				// what stands between here and the sun
				float Shadow = 0.0f;
				[branch]
				if (Closed < 1.0f)
					Shadow = saturate(GwHeap(Place + SunStep * 0.22f, Base, false) - High - 0.22f) + saturate(GwHeap(Place + SunStep * 0.88f, Base, false) - High - 0.88f);
				Shadow += Thick * 0.35f + saturate(Heap - High) * 0.5f;
				float Light = exp(-1.5f * Shadow);
				Light = lerp(Light, 0.95f - 0.30f * saturate(Heap * 0.5f) - 0.55f * GwNoise2(Place * 0.45f + 11.0f) + 0.25f * High + (0.5f - Curl) * 0.8f, lerp(0.25f, 1.0f, Closed));
				float3 Color = lerp(Dull, Lit, saturate(Light));
				float Stop = 1.0f - exp(-Thick * Step * lerp(26.0f, 14.0f, Closed));
				Sum += Color * Stop * Through;
				Through *= 1.0f - Stop;
				if (Through < 0.03f)
					break;
			}
		}
	}
	Out.Cover = 1.0f - Through;
	Out.Color = Sum;

	// thin ice clouds high above, combed by the wind
	float Ice = GW_CIRRUS * lerp(0.3f, 1.0f, Shine) * lerp(0.4f, 1.0f, smoothstep(0.0f, 0.3f, Cover)) * (1.0f - Closed) * smoothstep(0.05f, 0.25f, Look.y);
	[branch]
	if (Ice * Through > 0.01f)
	{
		float2 P = mul(GwTurn2, Look.xz * GwReach(Look.y, 2.6f) + Drift * 1.6f);
		float Patch = smoothstep(0.42f, 0.75f, GwNoise2(P * 0.45f + 3.0f));
		P += (float2(GwNoise2(P * 0.9f + 5.0f), GwNoise2(P * 0.9f + 25.0f)) - 0.5f) * 0.6f;
		P *= float2(0.55f, 1.0f);
		float Comb = GwNoise2(P * 1.3f) * 0.38f;
		P = mul(GwTurn2, P + (GwNoise2(P * 3.0f) - 0.5f) * 0.12f);
		Comb += GwNoise2(P * float2(2.6f, 4.1f) + 9.0f) * 0.28f + GwNoise2(P * float2(6.3f, 11.0f)) * 0.20f + GwNoise2(P * float2(17.0f, 27.0f)) * 0.14f;
		float Veil = smoothstep(0.42f, 0.85f, Comb) * Patch * Ice * Through;
		Out.Color += max(lerp(Colors.Mean, Lit, 0.8f), GwClearSky(Colors, Look) * 1.12f) * Veil; // never a dark spot on the blue
		Out.Cover += Veil;
	}

	// under the far edge of a storm it is lighter
	Out.Color *= 1.0f + 0.30f * Closed * exp(-Look.y * 9.0f);

	// far clouds drown in the air
	float Clean = exp(-max(Near - 2.0f, 0.0f) * lerp(0.13f, 0.27f, Closed));
	Out.Color *= Clean;
	Out.Cover *= Clean;
	return Out;
}
#endif
