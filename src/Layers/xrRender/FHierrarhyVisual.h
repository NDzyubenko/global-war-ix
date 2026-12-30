// FHierrarhyVisual.h: interface for the FHierrarhyVisual class.
//
//////////////////////////////////////////////////////////////////////

#ifndef FHierrarhyVisualH
#define FHierrarhyVisualH

#pragma once

#include "FBasicVisual.h"

class  FHierrarhyVisual : public dxRender_Visual
{
public:
	xr_vector<dxRender_Visual*>		children;
	bool							bDontDelete;
	struct GWTile*					Tile = nullptr;		// [GW compat] level geometry in tiles, gw_tiles.h
public:
    				FHierrarhyVisual();
	virtual 		~FHierrarhyVisual();

	virtual void	Load			(const char* N, IReader *data, u32 dwFlags);
	virtual void	Copy			(dxRender_Visual *pFrom);
	virtual void	Release			();
};

#endif //FHierrarhyVisualH
