#include "stdafx.h"
#include "r4.h"
#include "gw_tiles.h"
#include "../xrRender/FHierrarhyVisual.h"
#include "../xrRender/dxRenderDeviceRender.h"
#include "../../xrEngine/Fmesh.h"
#include <thread>
#include <mutex>
#include <condition_variable>
#include <algorithm>
#include <chrono>
#include <ranges>

float ps_gw_tile_dist = 300.f;
int ps_gw_tiles = 1;

namespace
{
	constexpr u32 Magic = 0x4c545747;	// GWTL
	constexpr u32 Version = 1;
	constexpr u32 None = u32(-1);
	constexpr u32 FramesToKeep = 16;	// captures of earlier frames may still draw a hidden tile
	constexpr float DropFactor = 1.25f;

	enum class State : u8 { Empty, Queued, Ready, Shown, Hidden };

	struct Part
	{
		u32 Kind;		// 0 VB, 1 IB of level.geom, 2 VB, 3 IB of level.geomx
		u32 Id;
		u32 Offset;		// inside the data of the tile
		u32 Size;
		IRHIBuffer* Buffer = nullptr;
		void* Native = nullptr;
	};

	struct Tile : GWTile
	{
		Fbox Box;
		dxRender_Visual* Far = nullptr;
		FHierrarhyVisual* Near = nullptr;
		u64 Offset = 0;
		u32 Size = 0;
		xr_vector<Part> Parts;
		State Now = State::Empty;	// main thread only
		u32 HiddenFrame = 0;
		float Distance = 0;
	};

	xr_vector<Tile*> Tiles;
	FILE* File = nullptr;
	bool First = false;

	std::mutex Lock;
	std::condition_variable Wake;
	xr_vector<Tile*> Queue;			// sorted by the main thread, the nearest is the last
	xr_vector<Tile*> Done;
	bool Stop = false;
	std::thread Worker;

	u64 BytesShown = 0;
	u32 CountLoaded = 0, CountDropped = 0, CountFailed = 0;

	void Read(Tile& T, xr_vector<u8>& Data)
	{
		Data.resize(T.Size);
		if (_fseeki64(File, s64(T.Offset), SEEK_SET) || fread(Data.data(), 1, T.Size, File) != T.Size)
		{
			return;
		}
		for (Part& P : T.Parts)
		{
			P.Native = GRHI->CreateNativeBuffer(P.Kind & 1 ? ERHI_BUFFER_TYPE::INDEX : ERHI_BUFFER_TYPE::VERTEX, Data.data() + P.Offset, P.Size);
		}
	}

	void WorkerLoop()
	{
		xr_vector<u8> Data;
		std::unique_lock Guard(Lock);
		for (;;)
		{
			Wake.wait(Guard, [] { return Stop || !Queue.empty(); });
			if (Stop)
			{
				return;
			}
			Tile* T = Queue.back();
			Queue.pop_back();
			Guard.unlock();
			Read(*T, Data);
			Guard.lock();
			Done.push_back(T);
			Wake.notify_all();
		}
	}

	void DropNative(Tile& T)
	{
		for (Part& P : T.Parts)
		{
			GRHI->ReleaseNativeBuffer(P.Native);
			P.Native = nullptr;
		}
	}

	void Install(Tile& T)
	{
		const bool Whole = std::ranges::all_of(T.Parts, [](const Part& P) { return P.Native != nullptr; });
		if (!Whole)
		{
			// out of video memory or a damaged file: the far mesh stays, tried again after a drop
			if (!CountFailed++)
			{
				Msg("! level.tiles: a tile could not be loaded, its far mesh stays");
			}
			DropNative(T);
			T.Now = State::Empty;
			return;
		}
		for (Part& P : T.Parts)
		{
			GRHI->SwapNativeBuffer(P.Buffer, P.Native);
			P.Native = nullptr;
		}
		T.Now = State::Hidden;	// shown below if it is still wanted
		T.HiddenFrame = Device.dwFrame;
		BytesShown += T.Size;
		++CountLoaded;
	}

	void Remove(Tile& T)
	{
		for (Part& P : T.Parts)
		{
			GRHI->ReleaseNativeBuffer(GRHI->SwapNativeBuffer(P.Buffer, nullptr));
		}
		T.Now = State::Empty;
		BytesShown -= T.Size;
		++CountDropped;
	}

	float DistanceTo(const Fbox& Box, const Fvector& P)
	{
		const float X = std::max({ Box.min.x - P.x, 0.f, P.x - Box.max.x });
		const float Z = std::max({ Box.min.z - P.z, 0.f, P.z - Box.max.z });
		return _sqrt(X * X + Z * Z);
	}
}

void GWTilesLoad(CRender& Render)
{
	GWTilesUnload();
	string_path Name;
	const CLocatorAPI::file* Desc = FS.exist(Name, "$level$", "level.tiles");
	if (!Desc)
	{
		return;
	}
	// read from the disk directly: a file of an addon lies elsewhere, one in an archive can not be used
	R_ASSERT3(Desc->vfs == u32(-1), "level.tiles must not be packed into an archive", Name);
	const char* OnDisk = Desc->wrap ? Desc->wrap : Name;
	File = fopen(OnDisk, "rb");
	R_ASSERT3(File, "Can't open the geometry of the level", OnDisk);

	auto Get = [](void* To, size_t Size)
	{
		R_ASSERT2(fread(To, 1, Size, File) == Size, "level.tiles is cut short");
	};
	u32 Head[4];
	Get(Head, sizeof(Head));	// magic, version, tiles, size of the table
	R_ASSERT2(Head[0] == Magic && Head[1] == Version, "level.tiles is of another version");
	for (u32 i = 0; i < Head[2]; ++i)
	{
		struct { Fbox Box; u32 Near, Far; u64 Offset; u32 Size, Parts; } Record;
		static_assert(sizeof(Record) == 48);
		Get(&Record, sizeof(Record));
		auto* T = new Tile();
		Tiles.push_back(T);
		T->Box = Record.Box;
		T->Offset = Record.Offset;
		T->Size = Record.Size;
		auto* Near = static_cast<dxRender_Visual*>(Render.getVisual(int(Record.Near)));
		R_ASSERT2(Near->Type == MT_HIERRARHY, "level.tiles does not belong to this level");
		T->Near = static_cast<FHierrarhyVisual*>(Near);
		T->Far = static_cast<dxRender_Visual*>(Render.getVisual(int(Record.Far)));
		T->Instead = T->Far;
		T->Near->Tile = T;
		for (u32 k = 0; k < Record.Parts; ++k)
		{
			u32 Raw[4];
			Get(Raw, sizeof(Raw));
			Part P{ Raw[0], Raw[1], Raw[2], Raw[3] };
			R_ASSERT2(u64(P.Offset) + P.Size <= T->Size, "level.tiles is damaged");
			P.Buffer = P.Kind & 1 ? Render.getIB(int(P.Id), P.Kind > 1) : Render.getVB(int(P.Id), P.Kind > 1);
			T->Parts.push_back(P);
		}
	}
	First = true;
	Stop = false;
	Worker = std::thread(WorkerLoop);
	Msg("* level.tiles: %u tiles", u32(Tiles.size()));
}

void GWTilesUnload()
{
	if (Worker.joinable())
	{
		{
			std::lock_guard Guard(Lock);
			Stop = true;
		}
		Wake.notify_all();
		Worker.join();
	}
	Queue.clear();
	Done.clear();
	for (Tile* T : Tiles)
	{
		DropNative(*T);
		T->Near->Tile = nullptr;
		xr_delete(T);
	}
	Tiles.clear();
	if (File)
	{
		fclose(File);
		File = nullptr;
	}
	BytesShown = 0;
	CountLoaded = CountDropped = CountFailed = 0;
}

void GWTilesUpdate(CRender& Render)
{
	static const bool Count = strstr(Core.Params, "-gw_vram");
	if (static u32 Next = 30000; Count && g_pGameLevel && Device.dwTimeContinual > Next)
	{
		Next = Device.dwTimeContinual + 20000;
		GWVideoMemoryPrint("play");
	}
	if (Tiles.empty() || !g_pGameLevel || !_valid(Device.vCameraPosition))
	{
		return;
	}
	PROF_EVENT("Render.Tiles");
	const Fvector Eye = Device.vCameraPosition;
	if (First && Eye.square_magnitude() < EPS)
	{
		return;	// the camera is not placed yet
	}

	xr_vector<Tile*> Wanted;
	auto Sort = [&]
	{
		// a scope brings what it looks at closer
		const float Zoom = clampr(Device.fFOV / 60.f, 0.2f, 1.f);
		for (Tile* T : Tiles)
		{
			T->Distance = DistanceTo(T->Box, Eye);
			if (Zoom < 0.9f && T->Distance > EPS)
			{
				Fvector To, Centre;
				T->Box.getcenter(Centre);
				To.sub(Centre, Eye);
				const float Length = To.magnitude();
				Fvector Size;
				T->Box.getsize(Size);
				const float Along = To.dotproduct(Device.vCameraDirection);
				const float Aside = _sqrt(std::max(0.f, Length * Length - Along * Along));
				if (Along > 0 && Aside < Size.magnitude() * 0.5f + Along * Zoom * 0.7f)
				{
					T->Distance *= Zoom;
				}
			}
		}
	};
	auto IsWanted = [](const Tile& T, float Factor)
	{
		return ps_gw_tiles == 0 || (ps_gw_tiles == 1 && T.Distance < ps_gw_tile_dist * Factor);
	};
	Sort();

	xr_vector<Tile*> Ready;
	auto Exchange = [&]
	{
		std::lock_guard Guard(Lock);
		Ready.swap(Done);
		// what waits and is no longer wanted leaves the queue
		std::erase_if(Queue, [&](Tile* T)
		{
			if (IsWanted(*T, DropFactor))
			{
				return false;
			}
			T->Now = State::Empty;
			return true;
		});
		for (Tile* T : Tiles)
		{
			if (T->Now == State::Empty && IsWanted(*T, 1.f))
			{
				T->Now = State::Queued;
				Queue.push_back(T);
			}
		}
		std::ranges::sort(Queue, [](const Tile* A, const Tile* B) { return A->Distance > B->Distance; });
	};
	Exchange();
	Wake.notify_all();

	if (First)
	{
		// the first look at the level: everything near is there at once
		First = false;
		std::unique_lock Guard(Lock);
		const bool Whole = Wake.wait_for(Guard, std::chrono::seconds(ps_gw_tiles == 0 ? 60 : 15), []
		{
			return Queue.empty() && std::ranges::none_of(Tiles, [](const Tile* T)
			{
				return T->Now == State::Queued && std::ranges::find(Done, T) == Done.end();
			});
		});
		Ready.insert(Ready.end(), Done.begin(), Done.end());
		Done.clear();
		Msg("* level.tiles: %u tiles around the camera%s", u32(Ready.size()), Whole ? "" : ", the rest is still loading");
	}

	bool Changed = false;
	for (Tile* T : Ready)
	{
		Install(*T);
	}
	for (Tile* T : Tiles)
	{
		if (T->Now == State::Hidden)
		{
			if (IsWanted(*T, 1.f))
			{
				T->Now = State::Shown;
				T->Instead = nullptr;
				Changed = true;
			}
			else if (Device.dwFrame - T->HiddenFrame > FramesToKeep)
			{
				Remove(*T);
			}
		}
		else if (T->Now == State::Shown && !IsWanted(*T, DropFactor))
		{
			T->Now = State::Hidden;
			T->HiddenFrame = Device.dwFrame;
			T->Instead = T->Far;
			Changed = true;
		}
	}
	if (Changed)
	{
		// the state cache may remember an empty buffer under the same name
		RCache.ForgetGeometry();
	}
}

void GWTilesInfo()
{
	u32 Shown = 0, Waiting = 0;
	u64 All = 0;
	for (const Tile* T : Tiles)
	{
		Shown += T->Now == State::Shown;
		Waiting += T->Now == State::Queued;
		All += T->Size;
	}
	Msg("* tiles: %u of %u whole, %u waiting, %u MB of %u MB in memory; loaded %u, dropped %u, failed %u",
		Shown, u32(Tiles.size()), Waiting, u32(BytesShown >> 20), u32(All >> 20), CountLoaded, CountDropped, CountFailed);
}

RHI_API void GWVideoMemoryReport(const char* Where);	// xrRHI/GWVideoMemory.cpp

void GWVideoMemoryPrint(const char* Where)
{
	GWVideoMemoryReport(Where);
	GWTexturesInfo();
	GWTilesInfo();
	auto& Textures = dxRenderDeviceRender::Instance().Resources->_GetTextures();
	xr_vector<std::pair<u32, CTexture*>> List;
	xr_map<xr_string, std::pair<u64, u32>> Folders;
	for (auto& [Name, T] : Textures)
	{
		const u32 Size = T->flags.MemoryUsage;
		List.emplace_back(Size, T);
		const char* End = strchr(Name, '\\');
		auto& Folder = Folders[End ? xr_string(Name, End - Name) : xr_string("-")];
		Folder.first += Size;
		++Folder.second;
	}
	xr_vector<std::pair<xr_string, std::pair<u64, u32>>> Sorted(Folders.begin(), Folders.end());
	std::ranges::sort(Sorted, [](const auto& A, const auto& B) { return A.second.first > B.second.first; });
	std::ranges::sort(List, [](const auto& A, const auto& B) { return A.first > B.first; });
	Msg("* [vram]  textures by folder");
	for (size_t i = 0; i < std::min<size_t>(40, Sorted.size()); ++i)
	{
		Msg("* [vram]   %7.1f MB  %4u x %s", Sorted[i].second.first / 1048576., Sorted[i].second.second, Sorted[i].first.c_str());
	}
	Msg("* [vram]  the biggest textures");
	for (size_t i = 0; i < std::min<size_t>(70, List.size()); ++i)
	{
		Msg("* [vram]   %7.1f MB  %s", List[i].first / 1048576., List[i].second->cName.c_str());
	}
}
