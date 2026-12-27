#ifndef gw_water_rain_h_included
#define gw_water_rain_h_included
// [GW IX] Rain on open water. A drop hits: a crown of spray opens, a thin jet jumps up and falls back, tight ripples run
// out and die within a hand's breadth. The spray stands upright: the shader draws it over the water that it hides.
#define GW_DROPS 1.0f          // share of the places that a downpour hits; 0 = none
#define GW_SPRAY 0.9f          // how white the spray is
#define GW_SPRAY_HEIGHT 0.055f // metres, the tallest jets
#define GW_RIPPLE 0.5f         // steepness of the ripples
#define GW_ROUGH 0.10f         // how much a downpour roughens the whole water

float2 GwDropCell(float2 P)
{
	float3 Q = frac(P.xyx * float3(0.1031f, 0.1030f, 0.0973f));
	Q += dot(Q, Q.yzx + 33.33f);
	return frac((Q.xx + Q.yz) * Q.zy);
}

struct GwRain
{
	float2 Slope; // of the water
	float Spray;  // 0..1, how much white water covers the pixel
};

// A soft stroke of the given half width, never thinner than the pixel: thinner ones get paler instead
float GwStroke(float From, float Half, float Pixel)
{
	float Wide = max(Half, Pixel * 0.6f);
	From /= Wide;
	return exp(-From * From) * Half / Wide;
}

// The drop of one cell, seen at P. Away = level direction from the eye, Rise = metres up for each metre away
void GwDrop(float2 Cell, float2 P, float Size, float Life, float Seed, float Rain, float2 Away, float Rise, float2 Pixel, inout GwRain Out)
{
	float2 Chance = GwDropCell(Cell + Seed);
	float Clock = timers.x / Life + Chance.x;
	float Turn = fmod(floor(Clock), 64.0f);
	float2 Place = GwDropCell(Cell + Seed + 11.0f + Turn * 17.0f);
	float2 Kind = GwDropCell(Cell + Seed + 29.0f + Turn * 13.0f);
	if (Kind.x > Rain)
		return;

	float Time = frac(Clock) * Life;
	float Big = lerp(0.45f, 1.0f, Kind.y * Kind.y);
	float2 To = P - (Cell + 0.15f + 0.7f * Place) * Size;

	// ripples: a short train of waves behind a front that slows down
	float Distance = length(To);
	float Wave = 0.011f + 0.007f * Big;
	float Front = 0.012f + 0.30f * Time * (1.0f - 0.45f * Time / Life);
	float Behind = (Front - Distance) / Wave;
	float Train = smoothstep(-0.6f, 0.3f, Behind) * exp(-max(Behind, 0.0f) * 0.75f);
	float Calm = 1.0f - Time / Life;
	float Fine = 1.0f - smoothstep(0.25f, 0.6f, max(Pixel.x, Pixel.y) / Wave);
	Out.Slope += To / max(Distance, 0.001f) * cos(Behind * 6.2832f) * Train * Calm * Calm * Fine * Big;

	// spray: X across the view, Y up
	float Y = dot(To, Away) * Rise;
	float X = dot(To, float2(-Away.y, Away.x)) - Y * (Place.x - 0.5f) * 0.7f; // no two lean alike
	float Dot = Pixel.x;
	if (Y < -Dot || Y > GW_SPRAY_HEIGHT * 1.3f)
		return;
	float Foot = smoothstep(-Dot, Dot * 0.5f, Y);

	// the crown opens during the first moments
	float Open = saturate(Time / 0.09f);
	float Tall = 0.022f * Big * sin(3.1416f * min(1.0f, Time / 0.13f));
	float Crown = 0.0f;
	if (Time < 0.13f)
	{
		float Side = 0.004f + 0.012f * Open * Big + Y * 0.55f;
		Crown = GwStroke(abs(X) - Side, 0.0022f, Dot) + 0.5f * exp(-X * X / (Side * Side)) * (1.0f - Open);
		Crown *= 1.0f - smoothstep(Tall * 0.6f, Tall + Dot, Y);
	}

	// the jet: up and down again, with a bead that comes off its top
	float Jump = (Time - 0.05f) / 0.24f;
	float Jet = 0.0f;
	if (Jump > 0.0f && Jump < 1.0f)
	{
		float Top = GW_SPRAY_HEIGHT * Big * 4.0f * Jump * (1.0f - Jump);
		Jet = GwStroke(X, lerp(0.0022f, 0.0036f, Place.y) * (1.2f - 0.7f * saturate(Y / max(Top, 0.001f))), Dot) * (1.0f - smoothstep(Top * 0.75f, Top + Dot, Y));
		float2 Bead = float2(X, Y - Top * 1.12f);
		Jet = max(Jet, GwStroke(length(Bead), 0.0038f, Dot) * saturate(Jump * 4.0f));
	}
	Out.Spray = max(Out.Spray, saturate(max(Crown * 0.8f, Jet)) * Foot);
}

void GwDropLayer(float2 P, float2 Turn, float Size, float Life, float Seed, float Rain, float2 Away, float Rise, float2 PixelX, float2 PixelY, inout GwRain Out)
{
	// each layer has its own grid, turned, so that the grids do not show
	float2x2 To = float2x2(Turn.x, Turn.y, -Turn.y, Turn.x);
	P = mul(To, P + Seed * 0.37f);
	Away = mul(To, Away);
	float2 Pixel = float2(length(PixelX), length(PixelY));

	GwRain Layer = (GwRain)0;
	float2 Cell = floor(P / Size);
	GwDrop(Cell, P, Size, Life, Seed, Rain, Away, Rise, Pixel, Layer);
	Layer.Slope = mul(Layer.Slope, To);
	Out.Slope += Layer.Slope;
	Out.Spray = max(Out.Spray, Layer.Spray);

	// tall spray can stand in a cell nearer to the eye
	float2 Last = Cell;
	[unroll]
	for (int i = 1; i <= 2; ++i)
	{
		float2 Near = floor((P - Away * min(Size * 0.8f, GW_SPRAY_HEIGHT * 0.6f / Rise) * i) / Size);
		[branch]
		if (any(Near != Last))
		{
			Layer = (GwRain)0;
			GwDrop(Near, P, Size, Life, Seed, Rain, Away, Rise, Pixel, Layer);
			Out.Spray = max(Out.Spray, Layer.Spray);
		}
		Last = Near;
	}
}

float GwRough(float2 P)
{
	float2 Cell = floor(P), F = P - Cell;
	F = F * F * (3.0f - 2.0f * F);
	return lerp(lerp(GwDropCell(Cell).x, GwDropCell(Cell + float2(1.0f, 0.0f)).x, F.x), lerp(GwDropCell(Cell + float2(0.0f, 1.0f)).x, GwDropCell(Cell + 1.0f).x, F.x), F.y) - 0.5f;
}

// P = place in the world, metres; Look = from the eye to it; PixelX, PixelY = how far the next pixel is on the water
GwRain GwWaterRain(float2 P, float3 Look, float2 PixelX, float2 PixelY, float Rain)
{
	GwRain Out = (GwRain)0;
	Rain = saturate(Rain * GW_DROPS);
	float Level = max(length(Look.xz), 0.001f);
	float2 Away = Look.xz / Level;
	float Rise = clamp(-Look.y / Level, 0.03f, 20.0f);

	GwDropLayer(P, float2(1.0f, 0.0f), 0.17f, 0.47f, 0.0f, Rain, Away, Rise, PixelX, PixelY, Out);
	GwDropLayer(P, float2(0.8f, 0.6f), 0.21f, 0.55f, 71.0f, Rain, Away, Rise, PixelX, PixelY, Out);
	GwDropLayer(P, float2(0.6f, -0.8f), 0.26f, 0.62f, 143.0f, Rain, Away, Rise, PixelX, PixelY, Out);
	Out.Slope *= GW_RIPPLE;

	// what is left of thousands of older drops
	float2 Q = P * 22.0f;
	float2 Drift = float2(timers.x * 2.3f, -timers.x * 1.7f);
	float Seen = 1.0f - smoothstep(0.3f, 1.0f, max(length(PixelX), length(PixelY)) * 22.0f);
	Out.Slope += float2(GwRough(Q + Drift) + GwRough(Q * 1.7f - Drift.yx), GwRough(Q + 37.0f - Drift) + GwRough(Q * 1.7f + 51.0f + Drift.yx)) * GW_ROUGH * Rain * lerp(0.35f, 1.0f, Seen);
	Out.Spray *= GW_SPRAY;
	return Out;
}

// The near and the far sides of a ripple mirror different parts of the sky
float GwRippleShade(GwRain Rain, float3 Look)
{
	return 1.0f + clamp(dot(Rain.Slope, normalize(Look.xz + 0.0001f)) * 3.0f, -0.6f, 1.2f);
}
#endif
