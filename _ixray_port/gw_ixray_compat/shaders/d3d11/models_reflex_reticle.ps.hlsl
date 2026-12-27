/*
	=====================================================================
	Addon      : Parallax Reflex Sights
	Link       : https://www.moddb.com/mods/stalker-anomaly/addons/parallax-reflex-sights
	Authors    : LVutner, party_50
	Date       : 06.02.2024
	Last Edit  : 06.02.2024
	=====================================================================
*/

#include "common.hlsli"

uniform float4 m_affects;
uniform float4 scaled_screen_res;
uniform float4 gw_reticle; // [GW] x - shape (0 = as the sight is made), y - colour (0 = as made), z - 1 for a holographic sight

// [GW] reticles drawn by formula: always sharp, whatever the size on screen
static const float3 GW_TINT[6] = { float3(1, 0.05, 0.02), float3(1, 0.03, 0.02), float3(0.05, 1, 0.1), float3(1, 0.8, 0.05), float3(0.05, 0.85, 1), float3(1, 1, 1) };

float gw_line(float2 p, float2 a, float2 b, float w)
{
	float2 pa = p - a, ba = b - a;
	return length(pa - ba * saturate(dot(pa, ba) / dot(ba, ba))) - w;
}

float gw_shape(float2 p, int shape)
{
	const float W = 0.0019; // half of the line width
	float dot_ = length(p) - 0.0068;
	if (shape == 1) // dot
		return dot_;
	if (shape == 2) // chevron, its tip is the point of aim
	{
		p.x = abs(p.x);
		return gw_line(p, float2(0, 0), float2(0.027, 0.033), W * 1.2);
	}
	if (shape == 3) // cross with a gap
	{
		p = abs(p);
		p = p.x > p.y ? p.xy : p.yx;
		return min(gw_line(p, float2(0.018, 0), float2(0.062, 0), W), length(p) - 0.0030);
	}
	if (shape == 4) // circle and dot
		return min(abs(length(p) - 0.062) - W, dot_);
	// circle with ticks and a dot
	float2 q = abs(p);
	q = q.x > q.y ? q.xy : q.yx;
	return min(min(abs(length(p) - 0.088) - W, gw_line(q, float2(0.076, 0), float2(0.108, 0), W)), length(p) - 0.0036);
}

// Important:
// In perfect world OFFSET constants should be 0, but most of reflex sight lenses
// are not actually parallel to screen, so we compensate it. For PROJECT_DISTANCE=100
// offset values should be at least 0.005 even for perfect models and position configs due
// to normal vectors resolution.
//
// If you want the most realistic look, set PROJECT_DISTANCE to some high value (like 100.0),
// increase SIZE_FACTOR to something like 20.0, set OFFSET_X and OFFSET_Y to 0.005.
// Then you will have to adjust models so that mark texture point is exactly in center
// and edit aim position in configs.


#define OFFSET 0.05				// (default 0.05) Normal vector coordinate max absolute value which is considered 0
#define PROJECT_DISTANCE 20.0	// (default 20.0) Distance to projected mark
#define SIZE_FACTOR 4.0			// (default 4.0) Mark size factor

// Vertex to Pixel struct
struct vf
{
    float2 tc0 : TEXCOORD0;
	
    float3 v_pos : TEXCOORD1;
    float3 v_nrm : TEXCOORD2;
	
#ifndef DISABLE_MOTION_VECTORS
    float4 hpos_curr : TEXCOORD3;
    float4 hpos_old  : TEXCOORD4;
#endif
};

// This gives us cotangent basis that can be used instead of TBN.
// It is useful when tangents of your mesh are broken, or not available.
// Source: http://www.thetenthplanet.de/archives/1180
float3x3 cotangent_frame(float3 N, float3 P, float2 uv)
{
    // Get edge vectors of the pixel triangle
    float3 dp1 = ddx(P);
    float3 dp2 = ddy(P);
    float2 duv1 = ddx(uv);
    float2 duv2 = ddy(uv);

    // Solve the linear system
    float3 dp2perp = cross(dp2, N);
    float3 dp1perp = cross(N, dp1);
    float3 T = dp2perp * duv1.x + dp1perp * duv2.x;
    float3 B = dp2perp * duv1.y + dp1perp * duv2.y;

    // Construct a scale-invariant frame
    float invmax = rsqrt(max(dot(T, T), dot(B, B)));
    return float3x3(T * invmax, B * invmax, N);
}

float3 offset_normal(float3 N)
{
	N.xy = N.xy > 0 ? max(N.xy, OFFSET) - OFFSET : min(N.xy, -OFFSET) + OFFSET;
	N.z += N.z > 0 ? EPS : -EPS;
	
	return normalize(N);
}

void main(in vf I, out IXRayForward O)
{
    // Derive view direction from view space position
    float3 V = -I.v_pos;
    
    // Build cotangent frame
    // Important: In theory, you don't need to do this. It should be possible to pass TBN straight from VS
    float3x3 TBN = cotangent_frame(offset_normal(I.v_nrm), I.v_pos, I.tc0.xy);
    
    // Transform view direction to tangent space, and normalize (Just in case)
    float3 V_tangent = normalize(float3(dot(V, TBN[0]), dot(V, TBN[1]), dot(V, TBN[2])));
	
    // Calculate texture coordinates used to fetch the mark texture
    // Important: PROJECT_DISTANCE can be positive or negative, 0 = no projection at all
    float2 parallax_tc = I.tc0 - V_tangent.xy * PROJECT_DISTANCE;
	
	// Upscaling the texture
	parallax_tc.x = (parallax_tc.x + (SIZE_FACTOR - 1) / 2) / SIZE_FACTOR;
	parallax_tc.y = (parallax_tc.y + (SIZE_FACTOR - 1) / 2) / SIZE_FACTOR;
	if (gw_reticle.z < 0.5 && gw_reticle.x < 0.5) // [GW] a finer mark in open sights and tubes
		parallax_tc = (parallax_tc - 0.5) * 1.6 + 0.5;
	
#ifdef MARK_ADJUST
	parallax_tc = mark_adjust(parallax_tc);
#endif

    // Fetch the mark texture
    // Important: We do not want texture to repeat itself, so we use sampler with CLAMP address
    // Important2: We do not want to sample mip levels of the mark texture, let's keep this thing sharp as fuck
	
    float4 mark_texture = s_base.SampleLevel(smp_rtlinear, parallax_tc, 0.0);
	int gw_shape_id = (int)(gw_reticle.x + 0.5), gw_tint_id = (int)(gw_reticle.y + 0.5);
	const float aa = 4.95 / scaled_screen_res.y; // a pixel in the units of gw_shape
	float2 m = parallax_tc - 0.5;
	float2 jx = ddx(m), jy = ddy(m);

	// [GW] laser look: a body of light with a white-hot heart, and glow around it that only adds light
	float core;  // coverage of the mark itself
	float heart; // 0 at its edge, 1 in the middle
	float halo;
	float3 tint;
	if (gw_shape_id > 0)
	{
		// The plane of the mark is mirrored, upside down or stretched in some models. Go back from its texture space
		// to screen pixels: the mark is upright and has the same size in every sight
		float det = jx.x * jy.y - jx.y * jy.x;
		det = abs(det) < 1e-12 ? 1e-12 : det;
		float2 px = float2(m.x * jy.y - m.y * jy.x, m.y * jx.x - m.x * jx.y) / det; // m = jx * px.x + jy * px.y
		float d = gw_shape(px * aa, gw_shape_id); // y down
		core = saturate(0.5 - d / aa);
		heart = max(0.30 * smoothstep(0.0, 0.0020, -d), 0.40 * smoothstep(0.0020, 0.0065, -d)); // a line, a dot
		float o = max(d, 0);
		halo = 0.40 * exp(-o / 0.0032) + 0.05 * exp(-o / 0.013);
		tint = GW_TINT[0];
	}
	else
	{
		core = mark_texture.w;
		heart = smoothstep(0.55, 1.0, core) * 0.15;
		// the glow of a mark from a texture: its neighbourhood at two distances
		float4 near_ = 0, far_ = 0;
		[unroll] for (int k = 0; k < 8; ++k)
		{
			float2 o;
			sincos(k * 0.7853982 + 0.39, o.y, o.x);
			float4 a = s_base.SampleLevel(smp_rtlinear, parallax_tc + (jx * o.x + jy * o.y) * (0.0038 / aa), 0.0);
			float4 b = s_base.SampleLevel(smp_rtlinear, parallax_tc + (jx * o.y - jy * o.x) * (0.0095 / aa), 0.0);
			near_ += float4(a.xyz * a.w, a.w);
			far_ += float4(b.xyz * b.w, b.w);
		}
		halo = saturate(near_.w / 8) * 0.40 + saturate(far_.w / 8) * 0.12;
		float4 sum = near_ + far_ + float4(mark_texture.xyz * core, core) * 4;
		tint = sum.xyz / max(sum.w, 0.001);
	}
	if (gw_tint_id > 0)
		tint = GW_TINT[gw_tint_id];

	float3 light = GammaToLinear(tint);
	mark_texture.xyz = lerp(light, 1.0, heart) * core * 1.5 + light * halo * (1 - core) * 1.3;
	float mask = saturate(core + halo * 0.9); // the glow dims what is behind it as well, or it would wash out against the sky

    const float MARK_MAX_STAGE = 0.34;

    float mark_visibility = 1.0;

    if (m_affects.x >= MARK_MAX_STAGE)
    {
        mark_visibility = 0.0;
    }
    else if (m_affects.x > 0.1)
    {
        float stage = m_affects.x / MARK_MAX_STAGE;

        float off_chance = stage * stage;

        float flicker_rate = 5.0 + 25.0 * stage;
        float flicker = frac(timers.z * flicker_rate + m_affects.y);

        if (flicker < off_chance)
            mark_visibility = 0.0;
    }


    mark_texture.xyz *= mark_visibility;
    // [GW] the mark covers what is behind it instead of only adding light: it keeps its colour against the sky
    mark_texture.w = 1.0 - 0.95 * mask * mark_visibility;

    O.Color = mark_texture;
	
#ifndef DISABLE_MOTION_VECTORS
    float Fade = saturate(max(mark_texture.x, max(mark_texture.y, mark_texture.z)) * 2.0f);
    
    O.Velocity.xy = I.hpos_curr.xy / I.hpos_curr.w - I.hpos_old.xy / I.hpos_old.w;
    O.Velocity.w = 1.0f - Fade; 
    O.Velocity.xy *= Fade / SIZE_FACTOR;
    O.Velocity.z = 1.0f;
#endif
}

