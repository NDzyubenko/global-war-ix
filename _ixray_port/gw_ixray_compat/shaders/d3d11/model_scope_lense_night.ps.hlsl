#include "common.hlsli"
#include "scope_ui.hlsli"
#include "gw_scope.hlsli"
#include "pnv.hlsli"

uniform float4 m_hud_params;
#include "scope_lens.hlsli"
float ScopePostprocessActive;


struct v2p
{
    float2 tc0: TEXCOORD0;
    float3 tc1: TEXCOORD1;
    float4 c0: COLOR0;
};

float4 main(v2p I, float4 pos2d : SV_POSITION) : SV_Target
{
    if (m_hud_params.y * m_hud_params.a < 0.0001f && gw_reticle.x < 9.5f)
	{
		return 0.0f;
	}
	
    float4 t_base = s_base.Sample(smp_base, I.tc0);
	t_base.xyz = detonemap(t_base.xyz);
	
    float4 t_vp2 = SampleScopeScene(I.tc0, pos2d.xy);
	
	// A configured PPE profile has already processed the snapshot, as in a 2D scope.
	// Apply the material NVG only for scopes without an active PPE effect.
	[branch]
	if (ScopePostprocessActive < 0.5f && m_zoom_deviation.z > 0.0f)
	{
		t_vp2.xyz = LinearToGamma(t_vp2.xyz) * 3.5f; t_vp2.xyz /= t_vp2.xyz + 1.0f;
		t_vp2.xyz = calc_night_vision_effect(I.tc0, t_vp2, float3(1.0, 2.0, 1.0)).xyz;
		if (gw_reticle.x > 9.5f)
			t_vp2.xyz *= 0.85f / (1.0f + dot(t_vp2.xyz, float3(0.3f, 0.6f, 0.1f)) * 1.3f); // [GW] does not blind by day
		t_vp2.xyz = GammaToLinear(t_vp2.xyz);
	}
	
	t_vp2.xyz = ApplyScopeUI(t_vp2.xyz, pos2d.xy);
	const bool gw = gw_reticle.x > 9.5f; // [GW] our own mark instead of the one in the texture
	if (gw)
		t_vp2.xyz = GwScope(t_vp2.xyz, pos2d.xy) * smoothstep(0.500f, 0.455f, length(I.tc0 - 0.5f));

	float alpha = m_hud_params.y * m_hud_params.a;
	if (gw)
		return GwScopeGlass(GwScopePaint(t_vp2.xyz), I.tc0, alpha);
	t_vp2 *= saturate(alpha * 2.0f - 1.0f);

    float3 final = lerp(t_vp2.xyz, t_base.xyz, t_base.a);
    return float4(final.xyz, saturate(alpha * 2.0f));
}

