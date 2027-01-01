#include "stdafx.h"
#include "xrCDB.h"
#include "override/Model.h"
#include "API/xrAPI.h"
namespace Opcode 
{
#	include <OPC_TreeBuilders.h>
#	include <OPC_Model.h>
}

using namespace CDB;
using namespace Opcode;

static_assert(sizeof(IceMaths::IndexedTriangle) == sizeof(CDB::TRI));

XRCORE_API IReader* CDB::GetModelCache(string_path LevelName, u32 crc)
{
	IReader* pReaderCache = nullptr;

	if (FS.exist("$app_data_root$", LevelName))
	{
		pReaderCache = FS.r_open("$app_data_root$", LevelName);

		if (pReaderCache->length() <= 8 || pReaderCache->r_u32() != CDB_MODEL_CACHE_VERSION || pReaderCache->r_u32() != crc)
		{
			FS.r_close(pReaderCache);
		}
	}

	return pReaderCache;
}

IReader* CDB::GetModelCache(const xr_stack_string_path& LevelName, u32 crc)
{
	IReader* pReaderCache = nullptr;

	if (FS.exist("$app_data_root$", LevelName.c_str()))
	{
		pReaderCache = FS.r_open("$app_data_root$", LevelName.c_str());

		if (pReaderCache->length() <= 8 || pReaderCache->r_u32() != CDB_MODEL_CACHE_VERSION || pReaderCache->r_u32() != crc)
		{
			FS.r_close(pReaderCache);
		}
	}

	return pReaderCache;
}

CDB::MODEL::~MODEL()
{
	if (S_READY != status.load())
		load_task.wait();

	map_task.wait();
	xr_delete(tree);
	gw_map_close();
}

void MODEL::build(Fvector* V, size_t Vcnt, TRI* T, size_t Tcnt, build_callback* bc, void* bcp, void* pRW, bool RWMode, bool UseDelay)
{
	R_ASSERT((Vcnt >= 4) && (Tcnt >= 2));

	if (status.load() != S_INIT)
		return;

	status.store(S_BUILD);

	auto LoaderLamda = [=]()
	{
		PROF_START_THREAD("build cform");

		// verts
		if (verts.empty())
		{
			verts.resize(Vcnt);
			CopyMemory(verts.data(), V, Vcnt * sizeof(Fvector));
		}

		// tris
		if (tris.empty())
		{
			tris.resize(Tcnt);
			CopyMemory(tris.data(), T, Tcnt * sizeof(TRI));
		}

		// callback
		if (bc)
			bc(verts.data(), Vcnt, tris.data(), Tcnt, bcp);

		tree = new CDB_Model();

		if (pRW != nullptr && RWMode)
		{
			if (tree->Restore((IReader*)pRW))
			{
				Msg("* Collision DB cache found...");
				gw_map_write();
				status.store(S_READY);
				PROF_STOP_THREAD();
				return;
			}
			else
				Msg("* Collision DB cache missing, rebuilding...");
		}

		// Build a non quantized no-leaf tree
		OPCODECREATE OPCC;

		OPCC.mIMesh = new MeshInterface();
		OPCC.mIMesh->SetNbTriangles(tris.size());
		OPCC.mIMesh->SetNbVertices(verts.size());
		OPCC.mIMesh->SetPointers((IceMaths::IndexedTriangle*)tris.data(), (IceMaths::Point*)verts.data());
		OPCC.mIMesh->SetStrides(sizeof(CDB::TRI), sizeof(Fvector));
		OPCC.mSettings.mRules = SplittingRules::SPLIT_SPLATTER_POINTS | SplittingRules::SPLIT_GEOM_CENTER;
		OPCC.mNoLeaf = true;
		OPCC.mQuantized = false;

		if (!tree->Build(OPCC))
		{
			status.store(S_READY);
			verts.clear();
			tris.clear();
			xr_delete(tree);
#ifdef DEBUG
			Msg("! Collision build failed");
#endif
			PROF_STOP_THREAD();
			return;
		}

		// Write cache
		if (!RWMode && pRW)
		{
			tree->Store((IWriter*)pRW);
			FS.w_close((IWriter*&)pRW);
		}
#ifdef DEBUG
		Msg("+ Collision build succeeded");
#endif
		gw_map_write();
		status.store(S_READY);
		PROF_STOP_THREAD();
	};

	if (UseDelay)
	{
		load_task.run(LoaderLamda);
	}
	else
	{
		LoaderLamda();
	}
}

u32 MODEL::memory()
{
	if (S_READY != status.load())
	{
		Msg("! xrCDB: model still isn't ready");
		return 0;
	}
	u32 V = verts.size() * sizeof(Fvector);
	u32 T = tris.size() * sizeof(TRI);
	return tree->GetUsedBytes()+V+T+sizeof(*this)+sizeof(*tree);
}

//------------------------------------------------------------------------------
// Collision of a large level as a mapped file
//------------------------------------------------------------------------------
namespace
{
	constexpr u32 GW_MAP_MAGIC = 0x314D4347;			// "GCM1"
	constexpr u64 GW_MAP_BASE = 0x200000000000ull;		// the tree keeps addresses, so the file always lies here
	constexpr size_t GW_MAP_ALIGN = 65536;
	constexpr u32 GW_BLOCK_TRIS = 4096;
	constexpr u32 GW_BLOCK_NODES = 2048;
	constexpr float GW_NEAR = 220.f;					// metres to bring ahead of need
	constexpr float GW_FAR = 420.f;						// metres to let go at

	struct SGwMapHeader
	{
		u32 Magic, NodeSize;
		u64 Key, Base, Size;
		u64 Verts, Tris, Nodes, Blocks;
		u64 VertsAt, TrisAt, NodesAt, BlocksAt;
		u64 ModelCode;
		Fbox Bounds;
	};

	struct SGwBlock			// a run of bytes and the ground it belongs to
	{
		u64 At, Size;
		float MinX, MinZ, MaxX, MaxZ;
	};

	size_t GwAlign(size_t Value) { return (Value + GW_MAP_ALIGN - 1) / GW_MAP_ALIGN * GW_MAP_ALIGN; }

	// std::vector over borrowed memory: the engine takes these arrays as xr_vector in some seventy places
	template <class T>
	void GwBorrow(xr_vector<T>& Vector, T* Data, size_t Count)
	{
		static_assert(sizeof(xr_vector<T>) == 3 * sizeof(T*));
		T* Raw[3] = { Data, Data ? Data + Count : nullptr, Data ? Data + Count : nullptr };
		std::memcpy(reinterpret_cast<void*>(&Vector), Raw, sizeof(Raw));
	}
}

void MODEL::gw_map_write_when_built(const char* File, u64 Key, const Fbox& Bounds)
{
	map_write_name = File;
	map_write_key = Key;
	map_write_bounds = Bounds;
}

#ifdef IXR_WINDOWS
void MODEL::gw_map_write()
{
	if (map_write_name.empty() || !tree || !tree->GetTree())
		return;

	const AABBNoLeafNode* Nodes = tree->GetTree()->GetNodes();
	SGwMapHeader H = {};
	H.Magic = GW_MAP_MAGIC;
	H.NodeSize = sizeof(AABBNoLeafNode);
	H.Key = map_write_key;
	H.Base = GW_MAP_BASE;
	H.Verts = verts.size();
	H.Tris = tris.size();
	H.Nodes = tree->GetTree()->GetNbNodes();
	H.ModelCode = tree->GetCode();
	H.Bounds = map_write_bounds;
	H.VertsAt = GW_MAP_ALIGN;
	H.TrisAt = GwAlign(H.VertsAt + H.Verts * sizeof(Fvector));
	H.NodesAt = GwAlign(H.TrisAt + H.Tris * sizeof(TRI));
	H.BlocksAt = GwAlign(H.NodesAt + H.Nodes * sizeof(AABBNoLeafNode));

	xr_vector<SGwBlock> Blocks;
	for (size_t Start = 0; Start < tris.size(); Start += GW_BLOCK_TRIS)
	{
		const size_t End = std::min(Start + GW_BLOCK_TRIS, tris.size());
		SGwBlock B = { H.TrisAt + Start * sizeof(TRI), (End - Start) * sizeof(TRI), flt_max, flt_max, -flt_max, -flt_max };
		u32 First = u32(-1), Last = 0;
		for (size_t i = Start; i < End; ++i)
		{
			for (u32 v : tris[i].verts)
			{
				First = std::min(First, v);
				Last = std::max(Last, v);
				B.MinX = std::min(B.MinX, verts[v].x);
				B.MaxX = std::max(B.MaxX, verts[v].x);
				B.MinZ = std::min(B.MinZ, verts[v].z);
				B.MaxZ = std::max(B.MaxZ, verts[v].z);
			}
		}
		Blocks.push_back(B);
		if (Last - First < GW_BLOCK_TRIS * 8)		// points in the order of the triangles
		{
			B.At = H.VertsAt + First * sizeof(Fvector);
			B.Size = (Last - First + 1) * sizeof(Fvector);
			Blocks.push_back(B);
		}
	}
	for (size_t Start = 0; Start < H.Nodes; Start += GW_BLOCK_NODES)
	{
		const size_t End = std::min<size_t>(Start + GW_BLOCK_NODES, H.Nodes);
		SGwBlock B = { H.NodesAt + Start * sizeof(AABBNoLeafNode), (End - Start) * sizeof(AABBNoLeafNode), flt_max, flt_max, -flt_max, -flt_max };
		bool Upper = false;							// the top of the tree is always wanted
		for (size_t i = Start; i < End; ++i)
		{
			const auto& Box = Nodes[i].mAABB;
			Upper |= Box.mExtents.x > 300.f || Box.mExtents.z > 300.f;
			B.MinX = std::min(B.MinX, Box.mCenter.x);
			B.MaxX = std::max(B.MaxX, Box.mCenter.x);
			B.MinZ = std::min(B.MinZ, Box.mCenter.z);
			B.MaxZ = std::max(B.MaxZ, Box.mCenter.z);
		}
		if (Upper)
		{
			B.MinX = B.MinZ = -flt_max;
			B.MaxX = B.MaxZ = flt_max;
		}
		Blocks.push_back(B);
	}
	H.Blocks = Blocks.size();
	H.Size = H.BlocksAt + H.Blocks * sizeof(SGwBlock);

	xr_string Temp = map_write_name + ".tmp";
	VerifyPath(Temp.c_str());
	HANDLE F = CreateFileA(Temp.c_str(), GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, FILE_FLAG_SEQUENTIAL_SCAN, nullptr);
	if (F == INVALID_HANDLE_VALUE)
	{
		Msg("! [GW] mapped collision: can't write [%s], error %u", Temp.c_str(), u32(GetLastError()));
		return;
	}

	bool Ok = true;
	auto Put = [&](u64 At, const void* Data, u64 Size)
	{
		LARGE_INTEGER Where;
		Where.QuadPart = At;
		Ok = Ok && SetFilePointerEx(F, Where, nullptr, FILE_BEGIN);
		for (u64 Done = 0; Ok && Done < Size;)
		{
			DWORD Wrote = 0;
			const DWORD Part = DWORD(std::min<u64>(Size - Done, 16u << 20));
			Ok = WriteFile(F, static_cast<const u8*>(Data) + Done, Part, &Wrote, nullptr) && Wrote == Part;
			Done += Part;
		}
	};
	Put(H.VertsAt, verts.data(), H.Verts * sizeof(Fvector));
	Put(H.TrisAt, tris.data(), H.Tris * sizeof(TRI));

	const size_t From = reinterpret_cast<size_t>(Nodes);
	const size_t To = size_t(GW_MAP_BASE + H.NodesAt);
	xr_vector<AABBNoLeafNode> Part;
	for (size_t Start = 0; Start < H.Nodes; Start += 262144)
	{
		const size_t Count = std::min<size_t>(262144, H.Nodes - Start);
		Part.assign(Nodes + Start, Nodes + Start + Count);
		for (auto& Node : Part)
		{
			if (!Node.HasPosLeaf())
				Node.mPosData = Node.mPosData - From + To;
			if (!Node.HasNegLeaf())
				Node.mNegData = Node.mNegData - From + To;
		}
		Put(H.NodesAt + Start * sizeof(AABBNoLeafNode), Part.data(), Count * sizeof(AABBNoLeafNode));
	}
	Put(H.BlocksAt, Blocks.data(), H.Blocks * sizeof(SGwBlock));
	Put(0, &H, sizeof(H));							// last: a broken write leaves no header
	CloseHandle(F);

	if (Ok)
		Ok = MoveFileExA(Temp.c_str(), map_write_name.c_str(), MOVEFILE_REPLACE_EXISTING);
	if (Ok)
		Msg("* [GW] mapped collision written: %u triangles, %u MB, the next start takes it from the disk by pieces", u32(H.Tris), u32(H.Size >> 20));
	else
	{
		Msg("! [GW] mapped collision was not written, error %u", u32(GetLastError()));
		DeleteFileA(Temp.c_str());
	}
}

bool MODEL::gw_map_open(const char* File, u64 Key, Fbox& Bounds)
{
	if (status.load() != S_INIT)
	{
		Msg("! [GW] mapped collision: the model is in use already (%u)", u32(status.load()));
		return false;
	}

	HANDLE F = CreateFileA(File, GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING, FILE_FLAG_RANDOM_ACCESS, nullptr);
	if (F == INVALID_HANDLE_VALUE)
	{
		Msg("* [GW] mapped collision: can't open the file, error %u; it will be made", u32(GetLastError()));
		return false;
	}

	map_file = F;
	SGwMapHeader H = {};
	DWORD Read = 0;
	LARGE_INTEGER Size = {};
	const bool Fits = ReadFile(F, &H, sizeof(H), &Read, nullptr) && Read == sizeof(H) && GetFileSizeEx(F, &Size)
		&& H.Magic == GW_MAP_MAGIC && H.NodeSize == sizeof(AABBNoLeafNode) && H.Key == Key && H.Base == GW_MAP_BASE && H.Size == u64(Size.QuadPart);
	if (!Fits)
	{
		Msg("* [GW] mapped collision will be made anew: key %016llx, in the file %016llx, size %llu, in the file %llu", Key, H.Key, u64(Size.QuadPart), H.Size);
		gw_map_close();
		return false;
	}

	map_section = CreateFileMappingA(F, nullptr, PAGE_READONLY, 0, 0, nullptr);
	if (map_section)
		map_view = MapViewOfFileEx(map_section, FILE_MAP_READ, 0, 0, 0, reinterpret_cast<void*>(GW_MAP_BASE));
	if (!map_view)
	{
		Msg("! [GW] mapped collision: no room at its address, error %u; read as usual", u32(GetLastError()));
		gw_map_close();
		return false;
	}

	u8* Base = static_cast<u8*>(map_view);
	verts.clear();
	verts.shrink_to_fit();
	tris.clear();
	tris.shrink_to_fit();
	GwBorrow(verts, reinterpret_cast<Fvector*>(Base + H.VertsAt), H.Verts);
	GwBorrow(tris, reinterpret_cast<TRI*>(Base + H.TrisAt), H.Tris);
	tree = new CDB_Model();
	tree->SetCode(udword(H.ModelCode));
	tree->GetTree()->Borrow(reinterpret_cast<AABBNoLeafNode*>(Base + H.NodesAt), udword(H.Nodes));
	map_near.assign(H.Blocks, 0);
	Bounds = H.Bounds;
	status.store(S_READY);
	Msg("* [GW] mapped collision: %u triangles, %u MB on the disk, in pieces around the player", u32(H.Tris), u32(H.Size >> 20));
	return true;
}

void MODEL::gw_map_close()
{
	if (map_view)
	{
		GwBorrow<Fvector>(verts, nullptr, 0);
		GwBorrow<TRI>(tris, nullptr, 0);
		UnmapViewOfFile(map_view);
	}
	if (map_section)
		CloseHandle(map_section);
	if (map_file)
		CloseHandle(map_file);
	map_view = map_section = map_file = nullptr;
}

void MODEL::gw_map_stream(const Fvector& Eye)
{
	if (!map_view || map_busy.load() || map_eye.distance_to_sqr(Eye) < 20.f * 20.f)
		return;

	map_eye = Eye;
	map_busy.store(1);
	map_task.run([this, Eye]()
	{
		struct SRange { void* Address; SIZE_T Bytes; };		// WIN32_MEMORY_RANGE_ENTRY, Windows 8 and later
		using TPrefetch = BOOL(WINAPI*)(HANDLE, ULONG_PTR, SRange*, ULONG);
		static const TPrefetch Prefetch = reinterpret_cast<TPrefetch>(GetProcAddress(GetModuleHandleA("kernel32.dll"), "PrefetchVirtualMemory"));

		u8* Base = static_cast<u8*>(map_view);
		const SGwMapHeader& H = *reinterpret_cast<const SGwMapHeader*>(Base);
		const SGwBlock* Blocks = reinterpret_cast<const SGwBlock*>(Base + H.BlocksAt);
		xr_vector<SRange> Wanted;
		for (size_t i = 0; i < H.Blocks; ++i)
		{
			const SGwBlock& B = Blocks[i];
			const float X = std::max({ B.MinX - Eye.x, Eye.x - B.MaxX, 0.f });
			const float Z = std::max({ B.MinZ - Eye.z, Eye.z - B.MaxZ, 0.f });
			const float Distance = _sqrt(X * X + Z * Z);
			if (Distance < GW_NEAR && !map_near[i])
			{
				map_near[i] = 1;
				Wanted.push_back({ Base + B.At, SIZE_T(B.Size) });
			}
			else if (Distance > GW_FAR && map_near[i])
			{
				map_near[i] = 0;
				VirtualUnlock(Base + B.At, SIZE_T(B.Size));		// not locked: Windows only takes the pages out of our memory
			}
		}
		if (Prefetch && !Wanted.empty())
			Prefetch(GetCurrentProcess(), Wanted.size(), Wanted.data(), 0);
		map_busy.store(0);
	});
}
#else
void MODEL::gw_map_write() {}
bool MODEL::gw_map_open(const char*, u64, Fbox&) { return false; }
void MODEL::gw_map_close() {}
void MODEL::gw_map_stream(const Fvector&) {}
#endif
