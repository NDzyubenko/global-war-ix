#include "common.hlsli"
#include "sload.hlsli"

// [GW IX] The pictures of far trees were baked with green leaves: they wither like the near ones (gen_gw_gamma_autumn.py)
float3 GwAutumn(float3 Color)
{
	float Luma = dot(Color, float3(0.3f, 0.59f, 0.11f));
	float Green = saturate((Color.y - Color.x) / max(Color.y, 0.004f) * 4.0f);
	return lerp(Luma, Color, 0.5f) * lerp(1.0f, float3(1.02f, 0.86f, 0.74f), Green) * 0.95f;
}

void sample_Textures(inout float4 D, inout float4 H, float2 tc1, float2 tc0, float4 af)
{
    float4 D1 = s_base.SampleLevel(smp_base, tc1, 0.0f);
    float4 D0 = s_base.SampleLevel(smp_base, tc0, 0.0f);
    float4 H0 = s_hemi.SampleLevel(smp_base, tc0, 0.0f);
    float4 H1 = s_hemi.SampleLevel(smp_base, tc1, 0.0f);

    H0.xyz = H0.rgb * 2.0f - 1.0f;
    H1.xyz = H1.rgb * 2.0f - 1.0f;

    D = lerp(D0, D1, af.w);
    D.w *= af.z;
    H = lerp(H0, H1, af.w);
    H.w *= af.x;
}

void main(in p_bilbord I, out IXRayGbufferPack O)
{
    float4 D, H;
    sample_Textures(D, H, I.tc1, I.tc0, I.af);
    float3 N = normalize(H.xyz);

    clip(D.w - def_aref);

    float Sun = saturate(H.w * 2.0f);

    IXRayMaterial M = (IXRayMaterial)NULL;
    M.Depth = I.position.z;

    M.Point = I.position.xyz;
    M.Color = float4(GwAutumn(D.xyz), D.w);

    M.Sun = Sun;
    M.Hemi = H.w;

    M.Normal = N.xyz;

#ifdef USE_LEGACY_LIGHT
    M.Material = L_material.w;
    M.Gloss = def_gloss;
#else
    M.AO = 1.0f;
    M.SSS = 0.0f;
	
    M.Roughness = 1.0f;
    M.Metalness = 0.0f;
	M.Specular = 0.0f;
#endif

	M.MaterialID = FOLIAGE_ID;
	
#ifndef DISABLE_MOTION_VECTORS
    O.Velocity = I.hpos_curr.xy / I.hpos_curr.w - I.hpos_old.xy / I.hpos_old.w;
#endif
	
    GbufferPack(O, M);
}

