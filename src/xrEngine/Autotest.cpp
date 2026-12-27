#include "stdafx.h"
#include "Autotest.h"
#include "Render.h"
#include "IGame_Level.h"
#include "Stats.h"
#include "../xrCore/FullCommandLine.h"

#include "IGame_Persistent.h"
#include "IGame_Menu.h"
#include "XR_IOConsole.h"

#ifdef IXR_WINDOWS
#include <dbghelp.h>
#include <mmsystem.h>
#include <atomic>
#pragma comment(lib, "dbghelp.lib")
#pragma comment(lib, "winmm.lib")
#endif

#include "../Include/xrRender/RenderDeviceRender.h"
#include "../xrRHI/RHI.h"
#ifdef IXR_WINDOWS
extern bool g_BorderlessWindow;
#endif

extern int fps_limit, main_menu_fps_limit;

namespace
{
	struct Sample
	{
		float	calc, dump, total, FrameMilliseconds;
		u32		calls, verts, polys, dips;
		u32		hash;
		u32 DeviceFrame;
	};

	u32					s_target	= 120;
	u32					s_warmup	= 150;
	u32					s_timeout	= 300;
	bool				s_hash		= false;
	string_path			s_out		= { 0 };
	xr_string			s_cmd;
	xr_string			s_post_cmd;
	bool				s_post_pending = false;
	string_path			s_shot		= { 0 };
	u32					s_shot_every = 0;

	bool				s_started	= false;
	bool				s_done		= false;
	u32					s_seen		= 0;
	u32					s_errors	= 0;
	CTimer				s_clock;
	CTimer FrameIntervalTimer;
	float FrameMilliseconds = 0.f;
	xr_vector<Sample>	s_samples;
	xr_vector<u8>		s_pixels;

#ifdef IXR_WINDOWS
	// -autotest_hitch 25: stacks of the main thread, one a millisecond, while a frame lasts longer than 25 ms -> logs/hitch.txt
	struct HitchSample { u32 Frame, Count; void* Pc[60]; };
	xr_vector<HitchSample> s_hitch;
	std::atomic<u64> s_hitch_start{ 0 };
	std::atomic<u32> s_hitch_frame{ 0 };
	std::atomic<bool> s_hitch_stop{ false };
	HANDLE s_hitch_main = nullptr;
	u32 s_hitch_ms = 0;
	bool s_hitch_play = false;	// the user's own game: only real freezes, a report after each of the first ones

	u32 HitchWalk(CONTEXT& Ctx, void** Pc, u32 Max)
	{
		u32 n = 0;
		__try
		{
			while (n < Max && Ctx.Rip)
			{
				Pc[n++] = (void*)Ctx.Rip;
				DWORD64 Base = 0;
				if (PRUNTIME_FUNCTION Fn = RtlLookupFunctionEntry(Ctx.Rip, &Base, nullptr))
				{
					void* Data = nullptr; DWORD64 Establisher = 0;
					RtlVirtualUnwind(UNW_FLAG_NHANDLER, Base, Ctx.Rip, Fn, &Ctx, &Data, &Establisher, nullptr);
				}
				else
				{
					Ctx.Rip = *(DWORD64*)Ctx.Rsp;
					Ctx.Rsp += 8;
				}
			}
		}
		__except (EXCEPTION_EXECUTE_HANDLER) {}
		return n;
	}

	// The walk takes a system lock to find a function's unwind data. Should the main thread be stopped while it holds that lock,
	// both would wait forever: this lets it go. For the user's own games, a test can just be started again
	std::atomic<u32> s_hitch_walk{ 0 };
	DWORD WINAPI HitchGuard(void*)
	{
		SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_HIGHEST);
		for (u32 Last = 0, Same = 0; !s_hitch_stop; Sleep(20))
		{
			const u32 Walk = s_hitch_walk;
			Same = Walk && Walk == Last ? Same + 1 : 0;
			Last = Walk;
			if (Same < 5)
				continue;
			s_hitch_stop = true;
			ResumeThread(s_hitch_main);
		}
		return 0;
	}

	DWORD WINAPI HitchThread(void*)
	{
		LARGE_INTEGER Freq, Now;
		QueryPerformanceFrequency(&Freq);
		SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_TIME_CRITICAL);
		while (!s_hitch_stop)
		{
			Sleep(s_hitch_play ? 5 : 1);
			QueryPerformanceCounter(&Now);
			const u64 Start = s_hitch_start;
			if (!Start || u64(Now.QuadPart) < Start || (u64(Now.QuadPart) - Start) * 1000 / u64(Freq.QuadPart) < s_hitch_ms || s_hitch.size() >= s_hitch.capacity())
				continue;
			HitchSample& S = s_hitch.emplace_back();
			S.Count = 0;
			S.Frame = s_hitch_frame;
			CONTEXT Ctx;
			Ctx.ContextFlags = CONTEXT_FULL;
			s_hitch_walk = (u32)s_hitch.size();
			if (SuspendThread(s_hitch_main) == DWORD(-1))
			{
				s_hitch_walk = 0;
				continue;
			}
			S.Count = GetThreadContext(s_hitch_main, &Ctx) ? HitchWalk(Ctx, S.Pc, 60) : 0;
			ResumeThread(s_hitch_main);
			s_hitch_walk = 0;
		}
		return 0;
	}

	void HitchBegin()
	{
		s_hitch.reserve(s_hitch_play ? 12000 : 30000);
		DuplicateHandle(GetCurrentProcess(), GetCurrentThread(), GetCurrentProcess(), &s_hitch_main, 0, FALSE, DUPLICATE_SAME_ACCESS);
		timeBeginPeriod(1);
		CloseHandle(CreateThread(nullptr, 0, HitchThread, nullptr, 0, nullptr));
		if (s_hitch_play)
			CloseHandle(CreateThread(nullptr, 0, HitchGuard, nullptr, 0, nullptr));
	}

	void HitchReport()
	{
		s_hitch_stop = true;
		Sleep(20);
		if (s_hitch_play && s_hitch.empty())
			return;
		string_path Path;
		FS.update_path(Path, "$logs$", s_hitch_play ? "freeze.txt" : "hitch.txt");
		IWriter* W = FS.w_open(Path);
		if (!W)
			return;
		HANDLE Process = GetCurrentProcess();
		SymSetOptions(SYMOPT_UNDNAME | SYMOPT_DEFERRED_LOADS | SYMOPT_LOAD_LINES);
		SymInitialize(Process, nullptr, TRUE);
		SymRefreshModuleList(Process);
		xr_map<void*, xr_string> Names;
		for (const HitchSample& S : s_hitch)
		{
			xr_string Line = xr_string(std::to_string(S.Frame).c_str());
			for (u32 i = 0; i < S.Count; ++i)
			{
				auto [It, New] = Names.try_emplace(S.Pc[i]);
				if (New)
				{
					alignas(SYMBOL_INFO) char Buffer[sizeof(SYMBOL_INFO) + 512] = {};
					SYMBOL_INFO* Info = (SYMBOL_INFO*)Buffer;
					Info->SizeOfStruct = sizeof(SYMBOL_INFO);
					Info->MaxNameLen = 500;
					DWORD64 Shift = 0;
					It->second = SymFromAddr(Process, DWORD64(S.Pc[i]), &Shift, Info) ? Info->Name : "?";
					IMAGEHLP_LINE64 Src = { sizeof(IMAGEHLP_LINE64) };
					DWORD Shift2 = 0;
					if (SymGetLineFromAddr64(Process, DWORD64(S.Pc[i]), &Shift2, &Src))
						It->second += (xr_string(":") + std::to_string(Src.LineNumber).c_str());
				}
				Line += "\t";
				Line += It->second;
			}
			W->w_string(Line.c_str());
		}
		FS.w_close(W);
		Msg("~ [autotest] hitch samples=%u out=%s", (u32)s_hitch.size(), Path);
	}
#endif

	void OnLog(const char* line)
	{
		if (line && strstr(line, "[error]"))
			s_errors++;
	}

	u32 ReadParam(const char* key, u32 def)
	{
		const char* p = strstr(FullCommandLine(), key);
		if (!p)
			return def;

		u32 value = def;
		if (1 != sscanf(p + xr_strlen(key), "%u", &value))
			return def;

		return value;
	}

	bool Readback(u32& w, u32& h, u32& pitch)
	{
		IRHIRenderTargetView* rtv = GRHI->DevicePtr->SwapChainRTV;
		if (!rtv)
			return false;

		if (s_pixels.empty())
			s_pixels.resize(size_t(Device.TargetWidth + 64) * size_t(Device.TargetHeight + 64) * 4);

		w = h = pitch = 0;
		return GRHI->DevicePtr->ReadRenderTargetPixels(rtv, s_pixels.data(), (u32)s_pixels.size(), w, h, pitch);
	}

#ifdef IXR_WINDOWS
	// -gw_video: frames go to a ring in shared memory while the recorder (tools/gwcap.cpp) asks for them
	struct VideoRing { volatile LONG On, Written; u32 Slots, Size; struct { u64 Time; u32 W, H; } Head[16]; };
	void VideoFrame()
	{
		static bool Tried = false;
		static VideoRing* Ring = nullptr;
		if (!Tried)
		{
			Tried = true;
			const u32 Slots = 12, Size = 1920 * 1080 * 4;
			if (strstr(FullCommandLine(), "-gw_video"))
				if (HANDLE Map = CreateFileMappingA(INVALID_HANDLE_VALUE, nullptr, PAGE_READWRITE, 0, 4096 + Slots * Size, "gw_video_ring"))
					if ((Ring = (VideoRing*)MapViewOfFile(Map, FILE_MAP_ALL_ACCESS, 0, 0, 0)) != nullptr)
						Ring->Size = Size, Ring->Slots = Slots;
		}
		if (!Ring || !Ring->On)
			return;
		LARGE_INTEGER Now, Freq;
		QueryPerformanceCounter(&Now);
		QueryPerformanceFrequency(&Freq);
		u32 w, h, pitch;
		if (!Readback(w, h, pitch) || w * h * 4 > Ring->Size)
			return;
		const u32 Slot = u32(Ring->Written) % Ring->Slots;
		u8* To = (u8*)Ring + 4096 + size_t(Slot) * Ring->Size;
		for (u32 y = 0; y < h; ++y)
			CopyMemory(To + size_t(y) * w * 4, s_pixels.data() + size_t(y) * pitch, w * 4);
		Ring->Head[Slot].Time = u64(double(Now.QuadPart) * 1e7 / double(Freq.QuadPart));
		Ring->Head[Slot].W = w;
		Ring->Head[Slot].H = h;
		InterlockedIncrement(&Ring->Written);
	}
#endif

	u32 Hash(u32 w, u32 h, u32 pitch)
	{
		u32 crc = 0;
		for (u32 y = 0; y < h; ++y)
			crc = crc32(s_pixels.data() + size_t(y) * pitch, size_t(w) * 4, crc);

		return crc;
	}

	// Swapchain is DXGI_FORMAT_B8G8R8A8_UNORM, which is TGA's native byte order.
	void WriteTGA(u32 frame, u32 w, u32 h, u32 pitch)
	{
		string_path name;
		xr_sprintf(name, "%s_%04u.tga", s_shot, frame);

		IWriter* W = FS.w_open(name);
		if (!W)
			return;

		u8 hdr[18] = { 0 };
		hdr[2]	= 2;
		hdr[12]	= u8(w & 0xff);		hdr[13] = u8(w >> 8);
		hdr[14]	= u8(h & 0xff);		hdr[15] = u8(h >> 8);
		hdr[16]	= 32;
		hdr[17]	= 8 | 0x20;

		W->w(hdr, sizeof(hdr));

		// Nothing writes swapchain alpha, so it reads back as 0 and every viewer shows the
		// dump as fully transparent. Force it opaque.
		xr_vector<u8> row(size_t(w) * 4);
		for (u32 y = 0; y < h; ++y)
		{
			CopyMemory(row.data(), s_pixels.data() + size_t(y) * pitch, row.size());
			for (size_t x = 3; x < row.size(); x += 4)
				row[x] = 0xff;

			W->w(row.data(), (u32)row.size());
		}

		FS.w_close(W);
		Msg("~ [autotest] %s", name);
	}

	float TakeTimer(CStatTimer& T)
	{
		float ms = T.GetElapsed_ms_f();
		T.FrameStart();
		return ms;
	}

	float Median(xr_vector<float>& v)
	{
		if (v.empty())
			return 0.f;

		std::sort(v.begin(), v.end());
		return v[v.size() / 2];
	}

	void Report()
	{
		xr_vector<float> calc, dump, total;
		calc.reserve(s_samples.size());
		dump.reserve(s_samples.size());
		total.reserve(s_samples.size());

		for (const Sample& S : s_samples)
		{
			calc.push_back(S.calc);
			dump.push_back(S.dump);
			total.push_back(S.total);
		}

		if (IWriter* W = FS.w_open(s_out))
		{
			W->w_string("frame,calc_ms,dump_ms,total_ms,calls,verts,polys,static_dips,hash,frame_ms,device_frame");
			for (u32 i = 0; i < s_samples.size(); ++i)
			{
				const Sample& S = s_samples[i];
				string512 line;
				xr_sprintf(line, "%u,%.4f,%.4f,%.4f,%u,%u,%u,%u,%08x,%.4f,%u",
					i, S.calc, S.dump, S.total, S.calls, S.verts, S.polys, S.dips, S.hash, S.FrameMilliseconds, S.DeviceFrame);
				W->w_string(line);
			}
			FS.w_close(W);
		}

		Msg("~ [autotest] frames=%u errors=%u out=%s", (u32)s_samples.size(), s_errors, s_out);
		Msg("~ [autotest] median calc=%.3fms dump=%.3fms total=%.3fms",
			Median(calc), Median(dump), Median(total));


		if (!s_samples.empty())
		{
			const Sample& S = s_samples.back();
			Msg("~ [autotest] last calls=%u verts=%u polys=%u static_dips=%u hash=%08x",
				S.calls, S.verts, S.polys, S.dips, S.hash);
		}

		Msg("~ [autotest] RESULT: %s", Autotest::Verdict() ? "FAIL" : "PASS");
	}

	// Engine shutdown with a level still loaded null-derefs g_btnHint in CUIGameCustom::UnLoad,
	// which would replace the verdict with an access violation. The report is already written.
	[[noreturn]] void Finish()
	{
		Report();
#ifdef IXR_WINDOWS
		if (s_hitch_ms)
			HitchReport();
#endif
		int code = Autotest::Verdict();
		xrLogger::FlushLog();
		xrLogger::CloseLog();
#ifdef IXR_WINDOWS
		// exit() waits forever in the render's screenshot service: its task threads are gone by then
		TerminateProcess(GetCurrentProcess(), code);
#endif
		exit(code);
	}
}

namespace Autotest
{
	// [GW] the user's own play: which code held a frame for longer than 150 ms. A line in the log at once
	// (tells what happened around it), stacks in logs/freeze.txt when the game is closed. -gw_no_freeze_log turns it off
	void PlayFrame()
	{
#ifdef IXR_WINDOWS
		static bool First = true;
		if (First)
		{
			First = false;
			if (strstr(FullCommandLine(), "-gw_no_freeze_log"))
				return;
			s_hitch_play = true;
			if (const char* P = strstr(FullCommandLine(), "-gw_freeze_ms "))
				s_hitch_ms = std::max(10, atoi(P + 14));
			else
				s_hitch_ms = 150;
			HitchBegin();
		}
		if (!s_hitch_play)
			return;
		LARGE_INTEGER Now, Freq;
		QueryPerformanceCounter(&Now);
		QueryPerformanceFrequency(&Freq);
		if (const u64 Start = s_hitch_start)
		{
			const u32 Ms = u32((u64(Now.QuadPart) - Start) * 1000 / u64(Freq.QuadPart));
			if (Ms > s_hitch_ms)
				Msg("~ [freeze] frame %u lasted %u ms, game time %u s", s_hitch_frame.load(), Ms, Device.dwTimeGlobal / 1000);
		}
		s_hitch_frame = Device.dwFrame;
		s_hitch_start = g_pGameLevel && !Device.dwPrecacheFrame && g_loading_events.empty() && !Device.Paused() ? u64(Now.QuadPart) : 0;
#endif
	}

	void PlayEnd()
	{
#ifdef IXR_WINDOWS
		if (s_hitch_play)
			HitchReport();
#endif
	}

	bool Active()
	{
		return Core.ParamsData.test(ECoreParams::autotest);
	}

	void FrameBegin()
	{
		// Frame-to-frame time includes the preceding frame's wait for game tasks.
		if (s_started)
		{
			FrameMilliseconds = FrameIntervalTimer.GetElapsed_ms_f();
		}
		FrameIntervalTimer.Start();
#ifdef IXR_WINDOWS
		if (s_hitch_ms)
		{
			LARGE_INTEGER Now;
			QueryPerformanceCounter(&Now);
			s_hitch_frame = Device.dwFrame;
			s_hitch_start = g_pGameLevel && !Device.dwPrecacheFrame && g_loading_events.empty() ? u64(Now.QuadPart) : 0;
		}
#endif

		// FrameEnd runs inside Device.End(), before the game thread of that frame is waited for.
		// Commands such as save call scripts and must not overlap with it.
		if (s_post_pending)
		{
			s_post_pending = false;
			Msg("~ [autotest] post: %s", s_post_cmd.c_str());
			Console->Execute(s_post_cmd.c_str());
		}

		if (!s_started)
		{
			s_started	= true;
			s_target	= ReadParam("-autotest_frames ", 120);
			s_warmup	= ReadParam("-autotest_warmup ", 150);
			s_timeout	= ReadParam("-autotest_timeout ", 300);
#ifdef IXR_WINDOWS
			s_hitch_ms	= ReadParam("-autotest_hitch ", 0);
			if (s_hitch_ms)
				HitchBegin();
#endif
			s_hash		= !!strstr(FullCommandLine(), "-autotest_hash");

			string_path leaf;
			const char* name = strstr(FullCommandLine(), "-autotest_out ");
			if (name && 1 == sscanf(name + xr_strlen("-autotest_out "), "%259[^ ]", leaf))
				xr_strcpy(s_out, leaf);
			else
				FS.update_path(s_out, "$logs$", "autotest.csv");

			s_shot_every = ReadParam("-autotest_shot ", strstr(FullCommandLine(), "-autotest_shot") ? 1 : 0);
			if (s_shot_every)
				FS.update_path(s_shot, "$logs$", "autotest");

			if (const char* cmd = strstr(FullCommandLine(), "-autotest_cmd "))
				s_cmd = cmd + xr_strlen("-autotest_cmd ");

			if (const char* pc = strstr(FullCommandLine(), "-autotest_post_cmd "))
				s_post_cmd = pc + xr_strlen("-autotest_post_cmd ");

			if (const auto Tail = s_post_cmd.find(" -autotest"); Tail != xr_string::npos)
			{
				s_post_cmd.resize(Tail);
			}

			ignore_error_window = true;

			psDeviceFlags.set(rsFullscreen, FALSE);
#ifdef IXR_WINDOWS
			// [GW compat] rs_fullscreen is borderless fullscreen now; a hidden borderless window has no size
			g_BorderlessWindow = false;
#endif

			Msg("~ [autotest] frames=%u warmup=%u", s_target, s_warmup);

			s_samples.reserve(s_target);
			xrLogger::AddLogCallback(OnLog);
			psDeviceFlags.set(rsDeviceActive, TRUE);
			fps_limit = main_menu_fps_limit = 0;
			s_clock.Start();
		}

		SDL_HideWindow(g_AppInfo.Window);

		g_bEnableStatGather = true;

		// CStats::Show() owns the timer FrameEnd/FrameStart cycle and would consume the
		// accumulators before FrameEnd() reads them; keep all three of its triggers off.
		psDeviceFlags.set(rsStatistic, FALSE);
		psDeviceFlags.set(rsCameraPos, FALSE);
		if (Device.Statistic)
			Device.Statistic->errors.clear();

		if (!s_cmd.empty() && g_pGamePersistent && g_pGamePersistent->m_pMainMenu &&
			g_pGamePersistent->m_pMainMenu->IsActive() && g_loading_events.empty())
		{
			Console->Execute("keypress_on_start 0");

			// ';' separates commands so a run can toggle settings before starting the level
			for (char* p = s_cmd.data(); *p; )
			{
				char* sep = strchr(p, ';');
				if (sep)
					*sep = 0;

				while (' ' == *p)
					++p;

				Msg("~ [autotest] %s", p);
				Console->Execute(p);

				p = sep ? sep + 1 : p + xr_strlen(p);
			}

			s_cmd.clear();
		}
	}

	void FrameEnd()
	{
		if (!Device.Statistic || !Device.m_pRender)
			return;

#ifdef IXR_WINDOWS
		VideoFrame();
#endif
		CStats& St = *Device.Statistic;

		Sample S = { 0 };
		S.calc	= TakeTimer(St.RenderCALC);
		S.dump	= TakeTimer(St.RenderDUMP);
		S.total	= TakeTimer(St.RenderTOTAL_Real);
		S.FrameMilliseconds = FrameMilliseconds;
		S.DeviceFrame = Device.dwFrame;

		if (s_done)
			return;

		if (s_clock.GetElapsed_sec() > float(s_timeout))
		{
			Msg("~ [autotest] timed out after %us with %u/%u frames", s_timeout, (u32)s_samples.size(), s_target);
			s_done = true;
			Finish();
		}

		if (!g_pGameLevel || Device.dwPrecacheFrame || !g_loading_events.empty())
			return;

		if (s_seen == s_warmup && !s_post_cmd.empty())
		{
			s_post_pending = true;
		}

		if (s_seen++ < s_warmup)
			return;

		Device.m_pRender->GetCacheStats(S.calls, S.verts, S.polys, S.dips);

		const u32 index = (u32)s_samples.size();
		const bool shot = s_shot_every && 0 == (index % s_shot_every);

		if (s_hash || shot)
		{
			u32 w, h, pitch;
			if (Readback(w, h, pitch))
			{
				if (s_hash)
					S.hash = Hash(w, h, pitch);
				if (shot)
					WriteTGA(index, w, h, pitch);
			}
		}

		s_samples.push_back(S);

		if (s_samples.size() >= s_target)
		{
			s_done = true;
			Finish();
		}
	}

	int Verdict()
	{
		if (!Active())
			return 0;

		if (s_errors || s_samples.size() < s_target)
			return 1;

		return 0;
	}
}

