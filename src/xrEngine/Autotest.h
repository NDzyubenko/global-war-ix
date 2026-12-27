#pragma once

namespace Autotest
{
	ENGINE_API bool	Active();
	ENGINE_API void	FrameBegin();
	ENGINE_API void	FrameEnd();
	ENGINE_API int	Verdict();
	void			PlayFrame();	// [GW] outside of tests: records what caused a freeze
	void			PlayEnd();
}
