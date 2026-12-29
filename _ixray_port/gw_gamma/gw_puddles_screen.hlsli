// [GW IX] how gw_puddles.hlsli reads the picture
float GwDepth(float2 Uv)
{
	return s_position.Load(int3(Uv * pos_decompression_params2.xy, 0)).x;
}

float3 GwPoint(float2 Uv, float Depth)
{
	return GbufferGetPointRealJitter(Uv, Depth);
}

float2 GwProject(float3 Point)
{
	float4 P = mul(m_P, float4(Point, 1.0f));
	return (P.xy / P.w + m_taa_jitter.xy) * float2(0.5f, -0.5f) + 0.5f;
}

#include "gw_puddles.hlsli"
