#ifndef gw_look_h_included
#define gw_look_h_included
// [GW IX] The player's own settings (options, tab Video) and the clouds of the present weather; the engine sets them all
uniform float4 gw_look;      // x: 1 = made clouds, 0 = the painted sky; y: haze over water; z: rain puddles; w: height of the grass
uniform float4 gw_clouds;    // share of the sky under clouds before the change of weather and after it, their darkness, how much of the change is over
uniform float4 gw_color;     // exposure, saturation, strength of our palette, sharpness; 1 = as we made it
uniform float4 gw_color_rgb;
uniform float4 gw_screen;    // brightness, contrast, 1 / gamma of the options
#endif
