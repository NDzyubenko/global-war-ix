-- [GW IX] fog lit by the sky: particles\blend shines by itself and is white at night
function normal(shader, t_base, t_second, t_detail)
    shader:begin("particle", "particle_gw_fog")
        :sorting(3, true)
        :blend(true, blend.srcalpha, blend.invsrcalpha)
        :aref(false, 0)
        :zb(true, false)
        :fog(false)

    shader:dx10texture("s_base", t_base)
    shader:dx10texture("s_position", "$user$position")
    shader:dx10texture("env_s0", "$user$env_s0")
    shader:dx10texture("env_s1", "$user$env_s1")

    shader:dx10sampler("smp_base")
    shader:dx10sampler("smp_linear")
    shader:dx10sampler("smp_nofilter")
end
