// [GW compat] -gw_vram: what lies in the video memory. Every texture and buffer made through the D3D11 device
// (ours, DLSS, the menu) is counted while it lives. Nothing is installed without the switch.
#include "RHI.h"

#ifdef IXR_WINDOWS
#include <d3d11.h>
#include <dxgi1_4.h>
#include <mutex>
#include <map>
#include <string>
#include <vector>
#include <algorithm>
#include <atomic>

namespace
{
	struct Sum { u64 Bytes = 0; u32 Count = 0; };
	std::mutex Lock;
	std::map<std::string, Sum> Kinds, Shapes;
	u64 Live = 0, Peak = 0;
	IDXGIAdapter3* Adapter = nullptr;

	// {6F0B6B6E-7C1D-4E0F-9A57-47574D454D31}
	const GUID Tag = { 0x6f0b6b6e, 0x7c1d, 0x4e0f, { 0x9a, 0x57, 0x47, 0x57, 0x4d, 0x45, 0x4d, 0x31 } };

	void Add(const std::string& Kind, const std::string& Shape, s64 Bytes, int Count)
	{
		std::lock_guard Guard(Lock);
		for (auto [Map, Key] : { std::pair{ &Kinds, &Kind }, std::pair{ &Shapes, &Shape } })
		{
			Sum& S = (*Map)[*Key];
			S.Bytes += Bytes;
			S.Count += Count;
			if (!S.Count)
			{
				Map->erase(*Key);
			}
		}
		Live += Bytes;
		Peak = std::max(Peak, Live);
	}

	// lies in the private data of a resource and goes when the resource goes
	struct Note final : IUnknown
	{
		std::atomic<ULONG> Refs{ 1 };
		std::string Kind, Shape;
		u64 Bytes;
		Note(std::string K, std::string S, u64 B) : Kind(std::move(K)), Shape(std::move(S)), Bytes(B) { Add(Kind, Shape, s64(B), 1); }
		~Note() { Add(Kind, Shape, -s64(Bytes), -1); }
		HRESULT STDMETHODCALLTYPE QueryInterface(REFIID Id, void** Out) override
		{
			if (Id == __uuidof(IUnknown)) { *Out = this; AddRef(); return S_OK; }
			*Out = nullptr;
			return E_NOINTERFACE;
		}
		ULONG STDMETHODCALLTYPE AddRef() override { return ++Refs; }
		ULONG STDMETHODCALLTYPE Release() override { const ULONG N = --Refs; if (!N) delete this; return N; }
	};

	void Mark(ID3D11DeviceChild* Object, std::string Kind, std::string Shape, u64 Bytes)
	{
		Note* N = new Note(std::move(Kind), std::move(Shape), Bytes);
		Object->SetPrivateDataInterface(Tag, N);
		N->Release();
	}

	u32 Bits(DXGI_FORMAT F)	// of a pixel
	{
		if (F >= 1 && F <= 4) return 128;
		if (F >= 5 && F <= 8) return 96;
		if (F >= 9 && F <= 22) return 64;
		if (F >= 23 && F <= 47) return 32;
		if (F >= 48 && F <= 59) return 16;
		if (F >= 60 && F <= 65) return 8;
		if ((F >= 70 && F <= 72) || (F >= 79 && F <= 81)) return 4;
		if (F >= 73 && F <= 78) return 8;
		if (F >= 82 && F <= 84) return 8;
		if (F == 85 || F == 86) return 16;
		if (F >= 94 && F <= 99) return 8;
		return 32;
	}

	const char* Use(D3D11_USAGE U)
	{
		return U == D3D11_USAGE_STAGING ? "staging (not in video memory)" : U == D3D11_USAGE_DYNAMIC ? "dynamic" : "";
	}

	using Buffer_t = HRESULT(STDMETHODCALLTYPE*)(ID3D11Device*, const D3D11_BUFFER_DESC*, const D3D11_SUBRESOURCE_DATA*, ID3D11Buffer**);
	using Tex2_t = HRESULT(STDMETHODCALLTYPE*)(ID3D11Device*, const D3D11_TEXTURE2D_DESC*, const D3D11_SUBRESOURCE_DATA*, ID3D11Texture2D**);
	using Tex3_t = HRESULT(STDMETHODCALLTYPE*)(ID3D11Device*, const D3D11_TEXTURE3D_DESC*, const D3D11_SUBRESOURCE_DATA*, ID3D11Texture3D**);
	Buffer_t OldBuffer;
	Tex2_t OldTex2;
	Tex3_t OldTex3;

	HRESULT STDMETHODCALLTYPE NewBuffer(ID3D11Device* D, const D3D11_BUFFER_DESC* Desc, const D3D11_SUBRESOURCE_DATA* Init, ID3D11Buffer** Out)
	{
		const HRESULT R = OldBuffer(D, Desc, Init, Out);
		if (SUCCEEDED(R) && Out && *Out)
		{
			const char* K = Desc->BindFlags & D3D11_BIND_VERTEX_BUFFER ? "vertices" : Desc->BindFlags & D3D11_BIND_INDEX_BUFFER ? "indices" :
				Desc->BindFlags & D3D11_BIND_CONSTANT_BUFFER ? "constants" : "other buffers";
			string256 Name;
			sprintf_s(Name, "buffer %s %s", K, Use(Desc->Usage));
			string256 Shape;
			u32 Up = 1;
			while (Up < Desc->ByteWidth) Up <<= 1;
			sprintf_s(Shape, "%s up to %u KB", Name, Up >> 10);
			Mark(*Out, Name, Shape, Desc->ByteWidth);
		}
		return R;
	}

	HRESULT STDMETHODCALLTYPE NewTex2(ID3D11Device* D, const D3D11_TEXTURE2D_DESC* Desc, const D3D11_SUBRESOURCE_DATA* Init, ID3D11Texture2D** Out)
	{
		const HRESULT R = OldTex2(D, Desc, Init, Out);
		if (SUCCEEDED(R) && Out && *Out)
		{
			D3D11_TEXTURE2D_DESC T;
			(*Out)->GetDesc(&T);
			const u32 B = Bits(T.Format);
			const bool Block = (T.Format >= 70 && T.Format <= 84) || (T.Format >= 94 && T.Format <= 99);
			u64 Bytes = 0;
			for (u32 M = 0; M < T.MipLevels; ++M)
			{
				u64 W = std::max(1u, T.Width >> M), H = std::max(1u, T.Height >> M);
				if (Block) { W = (W + 3) & ~u64(3); H = (H + 3) & ~u64(3); }
				Bytes += W * H * B / 8;
			}
			Bytes *= T.ArraySize * std::max(1u, T.SampleDesc.Count);
			const bool Target = T.BindFlags & (D3D11_BIND_RENDER_TARGET | D3D11_BIND_DEPTH_STENCIL | D3D11_BIND_UNORDERED_ACCESS);
			string256 Name, Shape;
			sprintf_s(Name, "%s %s", Target ? "targets" : Block ? "pictures, packed" : "pictures, not packed", Use(T.Usage));
			sprintf_s(Shape, "%s %ux%u array %u mips %u format %u", Name, T.Width, T.Height, T.ArraySize, T.MipLevels, u32(T.Format));
			Mark(*Out, Name, Shape, Bytes);
		}
		return R;
	}

	HRESULT STDMETHODCALLTYPE NewTex3(ID3D11Device* D, const D3D11_TEXTURE3D_DESC* Desc, const D3D11_SUBRESOURCE_DATA* Init, ID3D11Texture3D** Out)
	{
		const HRESULT R = OldTex3(D, Desc, Init, Out);
		if (SUCCEEDED(R) && Out && *Out)
		{
			string256 Shape;
			sprintf_s(Shape, "volume %ux%ux%u format %u", Desc->Width, Desc->Height, Desc->Depth, u32(Desc->Format));
			Mark(*Out, "volumes", Shape, u64(Desc->Width) * Desc->Height * Desc->Depth * Bits(Desc->Format) / 8 * (Desc->MipLevels == 1 ? 7 : 8) / 7);
		}
		return R;
	}

	template<class T> void Patch(void** Table, int Index, T New, T& Old)
	{
		DWORD Was;
		if (Table[Index] == (void*)New || !VirtualProtect(Table + Index, sizeof(void*), PAGE_READWRITE, &Was))
		{
			return;
		}
		Old = (T)Table[Index];
		Table[Index] = (void*)New;
		VirtualProtect(Table + Index, sizeof(void*), Was, &Was);
	}
}

void GWVideoMemoryInstall(void* Device)
{
	if (!Device || !strstr(GetCommandLineA(), "-gw_vram"))
	{
		return;
	}
	void** Table = *(void***)Device;	// IUnknown 3, CreateBuffer, Texture1D, Texture2D, Texture3D
	Patch(Table, 3, &NewBuffer, OldBuffer);
	Patch(Table, 5, &NewTex2, OldTex2);
	Patch(Table, 6, &NewTex3, OldTex3);
	IDXGIDevice* Dxgi = nullptr;
	if (SUCCEEDED(((IUnknown*)Device)->QueryInterface(__uuidof(IDXGIDevice), (void**)&Dxgi)))
	{
		IDXGIAdapter* A = nullptr;
		if (SUCCEEDED(Dxgi->GetAdapter(&A)))
		{
			A->QueryInterface(__uuidof(IDXGIAdapter3), (void**)&Adapter);
			A->Release();
		}
		Dxgi->Release();
	}
}

RHI_API void GWVideoMemoryReport(const char* Where)
{
	if (!OldBuffer)
	{
		Msg("* [vram] start the game with -gw_vram");
		return;
	}
	DXGI_QUERY_VIDEO_MEMORY_INFO Near{}, Far{};
	if (Adapter)
	{
		Adapter->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_LOCAL, &Near);
		Adapter->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_NON_LOCAL, &Far);
	}
	std::lock_guard Guard(Lock);
	Msg("* [vram] %s: the game holds %u MB of the card (may take %u MB), %u MB of the ordinary memory; counted %u MB, at most %u MB",
		Where, u32(Near.CurrentUsage >> 20), u32(Near.Budget >> 20), u32(Far.CurrentUsage >> 20), u32(Live >> 20), u32(Peak >> 20));
	auto Print = [](const std::map<std::string, Sum>& Map, size_t Limit)
	{
		std::vector<std::pair<std::string, Sum>> List(Map.begin(), Map.end());
		std::ranges::sort(List, [](const auto& A, const auto& B) { return A.second.Bytes > B.second.Bytes; });
		for (size_t i = 0; i < std::min(Limit, List.size()); ++i)
		{
			Msg("* [vram]   %7.1f MB  %5u x %s", List[i].second.Bytes / 1048576., List[i].second.Count, List[i].first.c_str());
		}
	};
	Print(Kinds, 20);
	Msg("* [vram]  by shape");
	Print(Shapes, 45);
}
#else
void GWVideoMemoryInstall(void*) {}
RHI_API void GWVideoMemoryReport(const char*) {}
#endif
