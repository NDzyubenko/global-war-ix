#ifndef gw_water_rain_h_included
#define gw_water_rain_h_included
// [GW IX] Rain on open water: every drop makes a splash and a ring that spreads and dies out.
#define GW_DROPS 1.0f        // share of the places that a downpour hits; 0 = none
#define GW_RING_SLOPE 0.55f  // steepness of the rings
#define GW_RING_LIGHT 0.60f  // how much the rings and splashes shine

float2 GwDropCell(float2 P)
{
	float3 Q = frac(P.xyx * float3(0.1031f, 0.1030f, 0.0973f));
	Q += dot(Q, Q.yzx + 33.33f);
	return frac((Q.xx + Q.yz) * Q.zy);
}

// One drop in each cell of the grid. xy = slope of the water, z = light of the crest and the splash
float3 GwDropLayer(float2 P, float Size, float Life, float Seed, float Rain, float2 Pixel)
{
	float2 Cell = floor(P / Size);
	float2 Chance = GwDropCell(Cell + Seed);
	float Clock = timers.x / Life + Chance.x;
	float Age = frac(Clock);
	// a new place for each next drop
	float Turn = fmod(floor(Clock), 64.0f);
	float2 Place = GwDropCell(Cell + Seed + Turn * 17.0f);
	if (frac(Chance.y + Turn * 0.618f) > Rain)
		return 0.0f;

	float2 To = P - (Cell + 0.3f + 0.4f * Place) * Size;
	float Distance = length(To);
	float Width = Size * 0.032f;
	// rings thinner than a pixel would only flicker
	float2 Dir = To / max(Distance, 0.0001f);
	// the whole ring fades at once, or its far and near sides vanish first and leave spots
	float Fine = 1.0f - smoothstep(0.6f, 1.8f, max(Pixel.x, Pixel.y) / Width);

	float From = (Distance - Size * 0.29f * sqrt(Age)) / Width;
	float Fade = (1.0f - Age) * smoothstep(0.0f, 0.05f, Age);
	// a second, weaker ring runs behind the first one
	float Behind = From + 5.0f;
	float Wave = exp(-From * From * 0.5f) * Fade * Fine;
	float Wave2 = exp(-Behind * Behind * 0.5f) * 0.5f * Fade * Fine * smoothstep(0.15f, 0.4f, Age);

	// the splash itself: far away it covers less than a pixel, so it is dimmed instead of flickering
	float Radius = 0.010f + 0.015f * Size;
	float2 Blur = max(Pixel * 0.7f, Radius);
	float2 Near = To / Blur;
	float Splash = exp(-dot(Near, Near) * 1.5f) * (Radius * Radius) / (Blur.x * Blur.y) * saturate(1.0f - Age * 6.0f);

	return float3(Dir * (-From * Wave - Behind * Wave2), (Wave + Wave2) * 0.5f + Splash * 1.8f);
}

// The same on a grid turned by the angle with this cosine and sine, so that the grids do not show
float3 GwDropTurned(float2 P, float2 Turn, float Size, float Life, float Seed, float Rain, float2 PixelX, float2 PixelY)
{
	float2x2 To = float2x2(Turn.x, Turn.y, -Turn.y, Turn.x);
	float3 Drop = GwDropLayer(mul(To, P), Size, Life, Seed, Rain, abs(mul(To, PixelX)) + abs(mul(To, PixelY)));
	return float3(mul(Drop.xy, To), Drop.z);
}

// P = place in the world, metres; PixelX, PixelY = how far the next pixel is on the water
float3 GwWaterRain(float2 P, float2 PixelX, float2 PixelY, float Rain)
{
	Rain = saturate(Rain * GW_DROPS);
	return GwDropTurned(P, float2(1.0f, 0.0f), 0.26f, 0.6f, 0.0f, Rain, PixelX, PixelY)
		+ GwDropTurned(P + 3.1f, float2(0.8f, 0.6f), 0.38f, 0.8f, 71.0f, Rain, PixelX, PixelY)
		+ GwDropTurned(P + 7.7f, float2(0.6f, -0.8f), 0.62f, 1.1f, 143.0f, Rain, PixelX, PixelY);
}
#endif
