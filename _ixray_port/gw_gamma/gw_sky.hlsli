#ifndef gw_sky_h_included
#define gw_sky_h_included
// [GW IX] The sky is a painted cube of 1024 texels a side: on a big screen each texel covers several pixels and its
// packing shows as squares. Here the picture is drawn smooth, its lost detail is grown back, and the stars, single
// texels in the picture, are wiped off and drawn anew, sharp at any resolution.
#define GW_STARS 1.0f         // brightness of the stars; 0 = none
#define GW_TWINKLE 0.35f      // how much they flicker
#define GW_MILKY_WAY 0.10f   // brightness of the Milky Way
#define GW_CLOUD_DETAIL 0.55f // fine detail of the clouds
#define GW_SKY_TEXELS 1024.0f // for a cube of another size it only changes how soft the picture is

float GwHash(float3 P)
{
	P = frac(P * 0.1031f);
	P += dot(P, P.zyx + 31.32f);
	return frac((P.x + P.y) * P.z);
}

float3 GwHash3(float3 P)
{
	P = frac(P * float3(0.1031f, 0.1030f, 0.0973f));
	P += dot(P, P.yxz + 33.33f);
	return frac((P.xxy + P.yxx) * P.zyx);
}

float GwNoise(float3 P)
{
	float3 Cell = floor(P), F = P - Cell;
	F = F * F * (3.0f - 2.0f * F);
	float2 E = float2(0.0f, 1.0f);
	float4 Near = float4(GwHash(Cell), GwHash(Cell + E.yxx), GwHash(Cell + E.xyx), GwHash(Cell + E.yyx));
	float4 Far = float4(GwHash(Cell + E.xxy), GwHash(Cell + E.yxy), GwHash(Cell + E.xyy), GwHash(Cell + E.yyy));
	float4 Z = lerp(Near, Far, F.z);
	float2 Y = lerp(Z.xy, Z.zw, F.y);
	return lerp(Y.x, Y.y, F.x);
}

// A place on the cube: the axis of the face, its two sides and the coordinates on them, -1..1
struct GwFace
{
	float3 Axis, U, V;
	float2 At;
	float Low; // the lowest V: under the horizon the picture is black
};

GwFace GwFaceOf(float3 Look)
{
	GwFace Out;
	float3 Size = abs(Look);
	Out.Low = -2.0f;
	if (Size.y >= Size.x && Size.y >= Size.z)
	{
		Out.Axis = float3(0.0f, Look.y < 0.0f ? -1.0f : 1.0f, 0.0f);
		Out.U = float3(1.0f, 0.0f, 0.0f);
		Out.V = float3(0.0f, 0.0f, 1.0f);
	}
	else
	{
		bool Side = Size.x > Size.z;
		Out.Axis = Side ? float3(Look.x < 0.0f ? -1.0f : 1.0f, 0.0f, 0.0f) : float3(0.0f, 0.0f, Look.z < 0.0f ? -1.0f : 1.0f);
		Out.U = Side ? float3(0.0f, 0.0f, 1.0f) : float3(1.0f, 0.0f, 0.0f);
		Out.V = float3(0.0f, 1.0f, 0.0f);
		Out.Low = -1.0f + 1.0f / GW_SKY_TEXELS;
	}
	Look /= max(Size.x, max(Size.y, Size.z));
	Out.At = float2(dot(Look, Out.U), dot(Look, Out.V));
	return Out;
}

float3 GwTexel(TextureCube Sky, SamplerState Smooth, GwFace Face, float2 At)
{
	return Sky.SampleLevel(Smooth, Face.Axis + Face.U * At.x + Face.V * max(At.y, Face.Low), 0.0f).xyz;
}

// Look = the place in the stretched cube. Returns the picture without its stars; w = how uneven it is here
float4 GwSkyPicture(TextureCube Sky, SamplerState Smooth, float3 Look)
{
	GwFace Face = GwFaceOf(Look);
	const float Texel = 2.0f / GW_SKY_TEXELS;

	// cubic B-spline out of four linear samples
	float2 At = (Face.At * 0.5f + 0.5f) * GW_SKY_TEXELS - 0.5f;
	float2 F = frac(At);
	float2 Base = At - F;
	float2 W0 = (1.0f - F) * (1.0f - F) * (1.0f - F) / 6.0f;
	float2 W1 = (4.0f - 6.0f * F * F + 3.0f * F * F * F) / 6.0f;
	float2 W3 = F * F * F / 6.0f;
	float2 W2 = 1.0f - W0 - W1 - W3;
	float2 Low = W0 + W1, High = W2 + W3;
	float2 A = (Base - 0.5f + W1 / Low) * Texel - 1.0f;
	float2 B = (Base + 1.5f + W3 / High) * Texel - 1.0f;
	float3 Middle = (GwTexel(Sky, Smooth, Face, A) * Low.x + GwTexel(Sky, Smooth, Face, float2(B.x, A.y)) * High.x) * Low.y
		+ (GwTexel(Sky, Smooth, Face, float2(A.x, B.y)) * Low.x + GwTexel(Sky, Smooth, Face, B) * High.x) * High.y;

	// what lies around: a star is brighter than one of the two sides in every direction, a cloud is not
	float3 Around = 0.0f, Roof = 0.0f, Least = 1.0f, Most = 0.0f;
	static const float2 Ways[4] = { float2(4.2f, 1.0f), float2(2.2f, 3.7f), float2(-1.0f, 4.2f), float2(-3.7f, 2.2f) };
	[unroll]
	for (int i = 0; i < 4; ++i)
	{
		float3 One = GwTexel(Sky, Smooth, Face, Face.At + Ways[i] * Texel);
		float3 Two = GwTexel(Sky, Smooth, Face, Face.At - Ways[i] * Texel);
		Around += (One + Two) * 0.125f;
		Roof = max(Roof, min(One, Two));
		Least = min(Least, min(One, Two));
		Most = max(Most, max(One, Two));
	}
	// only the dark sky has stars; its ring may catch another star, so there the lower half counts
	float Dark = 1.0f - smoothstep(0.06f, 0.16f, dot(Roof, 0.3333f));
	Middle = lerp(Middle, min(Middle, Roof), Dark);
	Around = lerp(Around, min(Around, Roof), Dark);
	Most = lerp(Most, Roof, Dark);

	// flat places: the steps of the packed colours are smoothed away, edges stay
	float Step = max(Most.x - Least.x, max(Most.y - Least.y, Most.z - Least.z));
	Middle = lerp(Around, Middle, smoothstep(0.03f, 0.09f, Step));
	// detail belongs to the clouds: beside them it would be dark spots on a clear sky
	float Cloudy = dot(Middle - Least, 0.3333f) / max(dot(Most - Least, 0.3333f), 0.01f);
	return float4(Middle, saturate((Step - 0.03f) * 4.0f) * smoothstep(0.3f, 0.8f, Cloudy));
}

// Detail finer than a texel, only where the picture itself is uneven
float GwCloudDetail(float3 Look, float Uneven, float Pixel)
{
	float Out = 0.0f, Size = 90.0f, Weight = 0.5f;
	[unroll]
	for (int i = 0; i < 3; ++i)
	{
		Out += (GwNoise(Look * Size) - 0.5f) * Weight * (1.0f - smoothstep(0.25f, 0.6f, Size * Pixel));
		Size *= 2.1f;
		Weight *= 0.62f;
	}
	return 1.0f + Out * Uneven * GW_CLOUD_DETAIL;
}

// One grid of stars. Cells = how many on half a face, Share = how many of them hold a star
float3 GwStarGrid(GwFace Face, float Cells, float Share, float Light, float Size, float Pixel, float Low, float Time)
{
	float2 At = Face.At * Cells;
	float2 Cell = floor(At);
	float3 Key = float3(Cell + 311.0f, dot(Face.Axis, float3(1.0f, 2.0f, 3.0f)) * 17.0f + Cells);
	float3 Where = GwHash3(Key), Kind = GwHash3(Key + 57.0f);
	if (Kind.x > Share)
		return 0.0f;
	// never smaller than a pixel: smaller ones get paler, so that they do not blink when the head turns
	float Wide = max(Size, Pixel * 0.75f);
	float Bright = lerp(0.16f, 1.0f, pow(Kind.y, 5.0f)) * Light;
	float2 To = (Cell + 0.2f + 0.6f * Where.xy - At) / Cells;
	float Far = dot(To, To) / (Wide * Wide);
	float Shape = exp(-Far) + 0.05f * Bright * exp(-Far * 0.08f);
	float Flicker = 1.0f + GW_TWINKLE * (1.0f + 1.5f * Low) * sin(Time * lerp(3.0f, 9.0f, Where.z) + Kind.z * 40.0f) * sin(Time * lerp(1.0f, 2.3f, Kind.z) + Where.z * 40.0f);
	float3 Tint = Kind.z < 0.35f ? float3(1.0f, 0.86f, 0.70f) : (Kind.z < 0.7f ? float3(1.0f, 0.98f, 0.95f) : float3(0.74f, 0.85f, 1.0f));
	return Tint * Shape * Bright * max(Flicker, 0.0f) * saturate(1.6f * Size / Wide);
}

// Look = straight into the sky; Pixel = the size of a pixel there
float3 GwStars(float3 Look, float Pixel, float Time)
{
	Look = normalize(Look);
	float Up = smoothstep(0.02f, 0.30f, Look.y); // air near the horizon swallows them
	if (Up <= 0.0f)
		return 0.0f;

	// a band across the sky, uneven, with dark clouds of dust in the middle
	float Across = dot(Look, normalize(float3(0.62f, 0.35f, -0.70f)));
	float Band = exp(-Across * Across * 22.0f);
	float Cloud = GwNoise(Look * 5.0f) * 0.5f + GwNoise(Look * 11.0f) * 0.3f + GwNoise(Look * 27.0f) * 0.2f;
	float Dust = smoothstep(0.42f, 0.68f, GwNoise(Look * 7.0f + 9.0f) * 0.6f + GwNoise(Look * 19.0f) * 0.4f) * exp(-Across * Across * 160.0f);
	float Glow = Band * smoothstep(0.25f, 0.75f, Cloud) * (1.0f - 0.75f * Dust);

	GwFace Face = GwFaceOf(Look);
	float3 Out = GwStarGrid(Face, 9.0f, 0.40f, 1.30f, 0.00135f, Pixel, 1.0f - Up, Time);
	Out += GwStarGrid(Face, 27.0f, 0.55f, 0.85f, 0.00100f, Pixel, 1.0f - Up, Time);
	Out += GwStarGrid(Face, 83.0f, lerp(0.30f, 0.9f, Glow), 0.50f, 0.00075f, Pixel, 1.0f - Up, Time);
	Out += float3(0.80f, 0.88f, 1.0f) * Glow * GW_MILKY_WAY;
	return min(Out * Up * GW_STARS, 1.0f);
}

// how much of the stars the picture lets through: clouds are brighter than the clear night sky
float GwStarsSeen(float3 Picture)
{
	return 1.0f - smoothstep(0.045f, 0.14f, max(Picture.x, max(Picture.y, Picture.z)));
}
#endif
