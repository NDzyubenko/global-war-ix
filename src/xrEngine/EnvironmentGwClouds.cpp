// [GW] How many clouds the weather has. The sky shader draws them (gw_clouds.hlsli), the light and the water follow.
// New weather crosses the sky from one side to the other within a game hour, as long as the engine takes to change
// the light and the rain.
#include "stdafx.h"
#include "Environment.h"
#include "IGame_Level.h"

namespace
{
	struct SLook { const char* Name; float Fewest, Most, Dark; };
	// part of the weather's name, the first match counts
	constexpr SLook Looks[] =
	{
		{"thunder", 1.f, 1.f, 1.f}, {"storm", 1.f, 1.f, 1.f}, {"rain", 0.9f, 0.98f, 0.4f}, {"foggy", 0.8f, 0.95f, 0.1f},
		{"cloudy", 0.74f, 0.92f, 0.1f}, {"partly", 0.26f, 0.42f, 0.f}, {"clear", 0.f, 0.12f, 0.f},
	};
	constexpr double LookLasts = 3. * 3600.;				// game seconds that one share of clouds lasts
	constexpr float Cross = 3600.f, CrossRain = 2400.f;		// game seconds of a change; rain does not wait for its clouds
	constexpr double Leap = 1800.;							// game seconds within a frame: the player slept, or a save was loaded
	constexpr u32 Settle = 3000;							// ms after the start of a level: its weather is still being set

	struct SClouds { float Share, Dark; };
	bool Same(const SClouds& A, const SClouds& B) { return fsimilar(A.Share, B.Share) && fsimilar(A.Dark, B.Dark); }

	// the same time and weather always give the same sky, so a loaded save looks as it did
	bool Wanted(const char* Weather, double Now, SClouds& Result)
	{
		for (u32 i = 0; i < std::size(Looks); ++i)
		{
			if (strstr(Weather, Looks[i].Name))
			{
				const double Turn = std::floor(Now / LookLasts) * 0.618034 + (i + 1) * 0.37;
				Result.Share = Looks[i].Fewest + (Looks[i].Most - Looks[i].Fewest) * float(Turn - std::floor(Turn));
				Result.Dark = Looks[i].Dark;
				return true;
			}
		}
		return false; // caves and scripted weather keep what there was
	}
}

void CEnvironment::GwUpdateClouds()
{
	static IGame_Level* LastLevel = nullptr;
	static u32 LevelStart = 0;
	static double LastTime = 0., Started = 0.;
	static SClouds From = {0.35f, 0.f}, To = {0.35f, 0.f};

	if (!g_pGameLevel || !CurrentWeatherName.size())
	{
		LastLevel = nullptr;
		return;
	}
	if (LastLevel != g_pGameLevel || Device.dwPrecacheFrame)
	{
		LastLevel = g_pGameLevel;
		LevelStart = Device.dwTimeGlobal;
	}

	const double Now = double(g_pGameLevel->GetEnvironmentGameTime()) / 1000.;
	const bool Jump = Device.dwTimeGlobal - LevelStart < Settle || Now < LastTime || Now - LastTime > Leap;
	LastTime = Now;

	float Over = Jump ? 1.f : float((Now - Started) / (To.Share >= 0.9f ? CrossRain : Cross));
	if (Over >= 1.f) // the next change waits for the end of this one
	{
		Over = 1.f;
		SClouds New = To;
		Wanted(CurrentWeatherName.c_str(), Now, New);
		if (Jump)
		{
			From = To = New;
			Started = Now - Cross;
		}
		else if (!Same(New, To))
		{
			From = To;
			To = New;
			Started = Now;
			Over = 0.f;
		}
	}
	GwClouds.set(From.Share, To.Share, From.Dark + (To.Dark - From.Dark) * Over, Over);
}
