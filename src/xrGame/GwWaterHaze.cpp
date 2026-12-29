// [GW] Haze over water on every level. It gathers in the evening, lies till the morning and is gone by day; some nights
// have less of it. Foggy weather keeps it all day, rain washes it away. The particle is lit by the sky (particle_gw_fog.ps),
// the player sets its amount with r4_water_haze.
// The places: configs\environment\gw_water_haze\<level>.txt ("x y z" on a line) if there is one, else every open water
// surface that the collision model of the level has.
#include "StdAfx.h"
#include "GwWaterHaze.h"
#include "Level.h"
#include "ParticlesObject.h"
#include "../xrEngine/GameMtlLib.h"
#include "../xrEngine/Environment.h"
#include "../xrEngine/IGame_Persistent.h"

namespace
{
	constexpr const char* HazeParticles = "semitone\\environmental\\fog\\ground_fog_3";
	constexpr float Near = 98.f, Far = 106.f;	// metres: a patch comes and goes unseen, the shader hides haze from 85 m on
	constexpr size_t MaxPatches = 120;			// at a time
	constexpr u32 Step = 1000;					// ms between checks of the patches
	constexpr float FadeTime = 20.f;			// seconds from no haze to full haze
	constexpr float Grid = Far;					// metres, side of a cell of the index; not less than Far
	constexpr float Patch = 18.f;				// metres between patches over water, as thick as on the Marsh
	constexpr float LeastWater = 14.f;			// square metres of water that a patch needs
	constexpr float Evening = 20.f, Night = 22.f, Morning = 8.f, Day = 11.f; // hours: gathers, is full, melts, is gone
	constexpr float Nights[] = {0.5f, 0.75f, 1.f, 1.f}; // how much haze a night can have, one of these for each night

	struct SPatch { u32 Id; xr_shared_ptr<CParticlesObject> Object; };

	bool Ready = false;
	xr_vector<Fvector> Places;
	xr_hash_map<u64, xr_vector<u32>> Index;
	xr_vector<bool> Taken;
	xr_vector<SPatch> Live;
	u32 NextCheck = 0;
	float Shown = -1.f;

	u64 Key(int X, int Z) { return (u64(u32(X)) << 32) | u32(Z); }
	u64 CellOf(const Fvector& P, int DX = 0, int DZ = 0) { return Key(iFloor(P.x / Grid) + DX, iFloor(P.z / Grid) + DZ); }

	bool ReadPlaces()
	{
		string_path Name, Path;
		xr_sprintf(Name, "environment\\gw_water_haze\\%s.txt", *Level().name());
		if (!FS.exist(Path, "$game_config$", Name))
		{
			return false;
		}
		IReader* File = FS.r_open(Path);
		if (!File)
		{
			return false;
		}
		string256 Line;
		while (!File->eof())
		{
			File->r_string(Line, sizeof(Line));
			Fvector P;
			if (sscanf(Line, "%f %f %f", &P.x, &P.y, &P.z) == 3)
			{
				Places.push_back(P);
			}
		}
		FS.r_close(File);
		return true;
	}

	// water under a roof has no haze: pipes, cellars, laboratories
	bool UnderSky(const Fvector& P)
	{
		static const Fvector Ways[] = {{0.f, 1.f, 0.f}, {0.6f, 0.8f, 0.f}, {-0.6f, 0.8f, 0.f}, {0.f, 0.8f, 0.6f}, {0.f, 0.8f, -0.6f}};
		const Fvector From = {P.x, P.y + 0.3f, P.z};
		for (const Fvector& Way : Ways)
		{
			if (!Level().ObjectSpace.RayTest(From, Way, 120.f, collide::rqtStatic, nullptr, nullptr))
			{
				return true;
			}
		}
		return false;
	}

	void FindWater()
	{
		struct SWater { Fvector Sum = {0.f, 0.f, 0.f}; float Area = 0.f; };
		xr_map<std::tuple<int, int, int>, SWater> Cells; // sorted: the patches are the same after every load

		const xr_vector<CDB::TRI>& Tris = Level().ObjectSpace.GetStaticTris();
		const xr_vector<Fvector>& Verts = Level().ObjectSpace.GetStaticVerts();
		const u32 Count = u32(Tris.size());
		for (u32 i = 0; i < Count; ++i)
		{
			const SGameMtl* Material = GMLib.GetMaterialByIdx(Tris[i].material);
			// by name: the flag flLiquid is on the floor tiles too, and radioactive water lacks it
			if (!Material || !strstr(Material->m_Name.c_str(), "water"))
			{
				continue;
			}
			const Fvector& A = Verts[Tris[i].verts[0]];
			const Fvector& B = Verts[Tris[i].verts[1]];
			const Fvector& C = Verts[Tris[i].verts[2]];
			Fvector AB, AC, N;
			AB.sub(B, A);
			AC.sub(C, A);
			N.crossproduct(AB, AC);
			const float Twice = N.magnitude();
			if (Twice < EPS || std::abs(N.y) < 0.9f * Twice)
			{
				continue;
			}
			// the surface in pieces of up to three metres
			const float Longest = std::max({AB.magnitude(), AC.magnitude(), B.distance_to(C)});
			const int Parts = std::min(iCeil(Longest / 3.f), 400);
			const float Area = Twice * 0.5f / float(Parts * Parts);
			for (int u = 0; u < Parts; ++u)
			{
				for (int v = 0; v < (Parts - u) * 2 - 1; ++v)
				{
					const float Shift = v & 1 ? 2.f / 3.f : 1.f / 3.f;
					const float U = (float(u) + Shift) / float(Parts), V = (float(v / 2) + Shift) / float(Parts);
					Fvector P = A;
					P.mad(AB, U).mad(AC, V);
					SWater& Cell = Cells[{iFloor(P.x / Patch), iFloor(P.z / Patch), iFloor(P.y / 2.f)}];
					Cell.Sum.mad(P, Area);
					Cell.Area += Area;
				}
			}
		}
		for (auto& [Where, Cell] : Cells)
		{
			Fvector P = Cell.Sum;
			P.div(Cell.Area);
			if (Cell.Area >= LeastWater && UnderSky(P))
			{
				// not in rows, each at its own height
				const u32 Seed = u32(std::get<0>(Where)) * 73856093u ^ u32(std::get<1>(Where)) * 19349663u;
				P.x += (float(Seed % 97) / 96.f - 0.5f) * 3.f;
				P.z += (float(Seed / 97 % 89) / 88.f - 0.5f) * 3.f;
				P.y += 0.4f + float(Seed / 8633 % 83) / 82.f * 0.4f;
				Places.push_back(P);
			}
		}
	}

	void Prepare()
	{
		Ready = true;
		const bool FromFile = ReadPlaces();
		if (!FromFile)
		{
			FindWater();
		}
		Taken.assign(Places.size(), false);
		for (u32 i = 0; i < Places.size(); ++i)
		{
			Index[CellOf(Places[i])].push_back(i);
		}
		Msg("* [GW] water haze: %u places on %s (%s)", u32(Places.size()), *Level().name(), FromFile ? "from the list" : "found");
	}

	// the same night always has the same haze, so a loaded save looks as it did
	float HazeOfNight()
	{
		const s64 Number = (s64(Level().GetEnvironmentGameTime() / 1000) - 43200) / 86400;
		const double Turn = double(Number) * 0.618034;
		return Nights[int((Turn - std::floor(Turn)) * std::size(Nights))];
	}

	float Density()
	{
		const shared_str Name = g_pGamePersistent->Environment().GetWeather();
		const char* Weather = Name.size() ? *Name : "";
		if (strstr(Weather, "rain") || strstr(Weather, "storm") || strstr(Weather, "thunder"))
		{
			return 0.f;
		}
		if (strstr(Weather, "foggy"))
		{
			return 1.f;
		}
		const float Hour = Level().GetEnvironmentGameDayTimeSec() / 3600.f;
		float Share = 1.f;
		if (Hour >= Day && Hour < Evening)
		{
			return 0.f;
		}
		if (Hour >= Evening && Hour < Night)
		{
			Share = (Hour - Evening) / (Night - Evening);
		}
		else if (Hour >= Morning && Hour < Day)
		{
			Share = (Day - Hour) / (Day - Morning);
		}
		return Share * HazeOfNight();
	}

	void Remove(size_t Number)
	{
		// at once: these particles do not grow old, a deferred stop would never end them
		SPatch& Gone = Live[Number];
		Gone.Object->Stop(false);
		Gone.Object->Destroy();
		Taken[Gone.Id] = false;
		Gone = Live.back();
		Live.pop_back();
	}
}

void GwWaterHaze::Update()
{
	if (g_dedicated_server || !Level().CurrentViewEntity() || Device.dwPrecacheFrame)
	{
		return;
	}
	if (!Ready)
	{
		Prepare();
	}
	if (Places.empty())
	{
		return;
	}

	// a player who speeds the day up sees the haze keep pace
	const float Wanted = Density();
	const float Most = Device.fTimeDelta / FadeTime * std::max(1.f, Level().GetEnvironmentTimeFactor() / 100.f);
	Shown = Shown < 0.f ? Wanted : Shown + std::clamp(Wanted - Shown, -Most, Most);
	g_pGamePersistent->Environment().GwWaterHaze = Shown;

	if (Device.dwTimeGlobal < NextCheck)
	{
		return;
	}
	NextCheck = Device.dwTimeGlobal + Step;

	const Fvector Camera = Device.vCameraPosition;
	for (size_t i = Live.size(); i-- > 0;)
	{
		if (Shown <= 0.f || Camera.distance_to_sqr(Places[Live[i].Id]) > _sqr(Far))
		{
			Remove(i);
		}
		else if (!Live[i].Object->IsPlaying())
		{
			Live[i].Object->play_at_pos(Places[Live[i].Id]);
		}
	}
	if (Shown <= 0.f)
	{
		return;
	}
	for (int X = -1; X <= 1; ++X)
	{
		for (int Z = -1; Z <= 1; ++Z)
		{
			const auto Cell = Index.find(CellOf(Camera, X, Z));
			if (Cell == Index.end())
			{
				continue;
			}
			for (const u32 Id : Cell->second)
			{
				if (Live.size() >= MaxPatches)
				{
					return;
				}
				if (!Taken[Id] && Camera.distance_to_sqr(Places[Id]) < _sqr(Near))
				{
					auto Object = ::Particles::Details::Create(HazeParticles, false);
					Object->play_at_pos(Places[Id]);
					Live.push_back({Id, Object});
					Taken[Id] = true;
				}
			}
		}
	}
}

void GwWaterHaze::Clear()
{
	while (!Live.empty())
	{
		Remove(Live.size() - 1);
	}
	Places.clear();
	Index.clear();
	Taken.clear();
	Ready = false;
	NextCheck = 0;
	Shown = -1.f;
	if (g_pGamePersistent)
	{
		g_pGamePersistent->Environment().GwWaterHaze = 0.f;
	}
}
