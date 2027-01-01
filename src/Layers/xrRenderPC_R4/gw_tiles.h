#pragma once
// [GW compat] Level geometry in tiles. A level that comes with a "level.tiles" file keeps only
// stubs of the tiled vertex and index buffers in level.geom / level.geomx: the data of a tile is
// read by a worker thread when the camera comes near and dropped when it goes away. A tile that
// is not in memory is shown by its far visual, one simplified mesh per material that stays loaded.
#include <atomic>

class dxRender_Visual;

struct GWTile
{
	std::atomic<dxRender_Visual*> Instead{ nullptr };	// drawn in place of the children, null = the tile itself
};

class CRender;
void GWTilesLoad(CRender& Render);		// after the visuals
void GWTilesUnload();					// before the buffers go
void GWTilesUpdate(CRender& Render);	// main thread, start of the frame
void GWTilesInfo();
extern int ps_gw_tex_budget;	// MB of pictures in the video memory, 0 = by the card, -1 = no limit
void GWTexturesInfo();
void GWVideoMemoryPrint(const char* Where);	// -gw_vram: kinds, shapes and the biggest textures by name

extern float ps_gw_tile_dist;			// tiles closer than this are loaded whole
extern int ps_gw_tiles;					// 0: every tile stays in memory, 1: by distance, 2: only far ones (to look at them)
