#include "common.hlsli"
// [GW IX] particle.ps for fog: as dark as the sky above it, never brighter than the plain particle

#define GW_FOG_LIGHT 0.8f // how much of the sky's light the fog gives back
#define GW_FOG_NEAR 60.0f // metres: from here the fog thins out
#define GW_FOG_FAR 85.0f  // and here it ends, so that patches come and go unseen

#define GW_FOG_THICK 1.5f // 1 = as thick as the particle is painted; the tall grass hides thin fog

uniform float test_exp_to_shaders_1; // how thick the fog is, from gw_marsh_fog.script

struct v2p
{
    float2 tc : TEXCOORD0;
    float4 c : COLOR0;

    float3 tctexgen : TEXCOORD1;
    float4 hpos : SV_POSITION;
    float fog : FOG;
};

float3 SkyFrom(float3 Direction)
{
    return lerp(env_s0.SampleLevel(smp_linear, Direction, 0.0f).xyz, env_s1.SampleLevel(smp_linear, Direction, 0.0f).xyz, L_hemi_color.w);
}

float3 FogLight()
{
    float3 Sky = SkyFrom(float3(0.0f, 1.0f, 0.0f)) * 0.4f;
    Sky += (SkyFrom(float3(1.0f, 0.3f, 0.0f)) + SkyFrom(float3(-1.0f, 0.3f, 0.0f))) * 0.15f;
    Sky += (SkyFrom(float3(0.0f, 0.3f, 1.0f)) + SkyFrom(float3(0.0f, 0.3f, -1.0f))) * 0.15f;
    float3 Light = Sky * L_hemi_color.xyz * GW_FOG_LIGHT + L_ambient.xyz + L_sun_color.xyz * 0.25f;
    return Light * rcp(max(1.0f, max(Light.x, max(Light.y, Light.z))));
}

void main(v2p I, out IXRayForward O)
{
    float4 result = I.c * s_base.Sample(smp_base, I.tc);

#if defined(USE_SOFT_PARTICLES) && !defined(DISABLE_SOFT_PARTICLES)
    float3 Point = GbufferGetPoint(I.hpos.xy);
    float spaceDepth = Point.z - I.tctexgen.z;
    result *= Contrast(saturate(spaceDepth * 1.3f), 2.0f);
#endif

    result.w = saturate(result.w * GW_FOG_THICK) * saturate(test_exp_to_shaders_1) * (1.0f - smoothstep(GW_FOG_NEAR, GW_FOG_FAR, length(I.tctexgen)));
    result.xyz *= FogLight();
    result.xyz = lerp(fog_color.xyz, result.xyz, I.fog);
    O.Color.xyz = GammaToLinear(result.xyz);

#ifdef USE_PBR
    O.Color.w = result.w;
#else
    O.Color.w = GammaToLinear(result.w);
#endif

    clip(O.Color.w - EPS);

#ifndef DISABLE_MOTION_VECTORS
    O.Velocity = 0.0f;
#endif
}
