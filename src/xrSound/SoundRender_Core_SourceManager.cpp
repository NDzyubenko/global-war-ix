#include "stdafx.h"


#include "SoundRender_Core.h"
#include "SoundRender_Source.h"

CSoundRender_Source*	CSoundRender_Core::i_create_source		(const char* name)
{
	// Search
	string256			id;
	xr_strcpy(id,name)	;
	_strlwr				(id);
	if (strext(id))		*strext(id) = 0;
	if (const auto It = m_gw_sources.find(id); It != m_gw_sources.end())
		return It->second;

	// Load a _new one
	CSoundRender_Source* S	= new CSoundRender_Source	();
	S->load					(id);
	s_sources.push_back		(S);
	m_gw_sources.emplace	(id, S);
	return S;
}

void					CSoundRender_Core::i_destroy_source		(CSoundRender_Source*  S)
{
	// No actual destroy at all
}
