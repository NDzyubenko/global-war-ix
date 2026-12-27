#include "stdafx.h"

#include "SoundRender_Core.h"
#include "SoundRender_Source.h"
#include "ogg_utils.h"

void CSoundRender_Source::decompress(u32 line, OggVorbis_File* ovf)
{
	VERIFY	(ovf);
	// decompression of one cache-line
	u32		line_size		= SoundRender->cache.get_linesize();
	char*	dest			= (char*)SoundRender->cache.get_dataptr	(CAT,line);
	u32		buf_offs		= (line*line_size) / 2 / m_wformat.nChannels;
	u32		line_offs		= line*line_size;
	u32		left_file		= (dwBytesTotal > line_offs) ? dwBytesTotal - line_offs : 0;
	u32		left			= (u32)std::min(left_file,line_size);

	// seek
	u32	cur_pos				= u32(ov_pcm_tell(ovf));
	if (cur_pos!=buf_offs)
		ov_pcm_seek			(ovf,buf_offs);

	// decompress
	i_decompress_fr(ovf,dest,left);
}

// format, length and the X-Ray comment: everything the game asks of a sound before it is played
void CSoundRender_Source::ReadInfo(OggVorbis_File* ovf, bool Quiet)
{
	vorbis_info* ovi		= ov_info(ovf, -1);
	//R_ASSERT3				(ovi->rate==44100, "Invalid source rate:", pname.c_str());

#ifdef DEBUG
	if(ovi->channels==2)
	{
		if (!Quiet) Msg("stereo sound source [%s]", pname.c_str());
	}
#endif // #ifdef DEBUG

	m_wformat.nSamplesPerSec	= (ovi->rate); //44100;
	m_wformat.wFormatTag		= WAVE_FORMAT_PCM;
	m_wformat.nChannels			= u16(ovi->channels);
	m_wformat.wBitsPerSample	= 16;

	m_wformat.nBlockAlign		= (m_wformat.nChannels * m_wformat.wBitsPerSample) / 8;
	m_wformat.nAvgBytesPerSec	= m_wformat.nSamplesPerSec * m_wformat.nBlockAlign;

	s64 pcm_total				= ov_pcm_total(ovf,-1);
	dwBytesTotal				= u32(pcm_total*m_wformat.nBlockAlign); 
	fTimeTotal					= s_f_def_source_footer + dwBytesTotal/float(m_wformat.nAvgBytesPerSec);

	vorbis_comment*	ovm		= ov_comment(ovf,-1);
	const bool bXRayComment = ovm->comments && ovm->comment_lengths[0] >= int(sizeof(u32) + 2 * sizeof(float) + sizeof(u32));
	if (ovm->comments && !bXRayComment)
	{
		if (!Quiet) Msg("~ Missing X-Ray ogg-comment, defaults used, file: %s", pname.c_str());
	}
	else if (ovm->comments)
	{
		IReader F			(ovm->user_comments[0],ovm->comment_lengths[0]);
		u32 vers			= F.r_u32	();
		const u32 NeedSize	= (vers == 0x0001) ? 16 : (vers == 0x0002) ? 20 : (vers == OGG_COMMENT_VERSION) ? 24 : 0;
		if (NeedSize == 0 || u32(ovm->comment_lengths[0]) < NeedSize)
		{
			vers			= u32(-1);
		}
        if (vers==0x0001){
			m_fMinDist		= F.r_float	();
			m_fMaxDist		= F.r_float	();
	        m_fBaseVolume	= 1.0f;
			m_uGameType		= F.r_u32	();
			m_fMaxAIDist	= m_fMaxDist;
		}else if (vers==0x0002){
			m_fMinDist		= F.r_float	();
			m_fMaxDist		= F.r_float	();
			m_fBaseVolume	= F.r_float	();
			m_uGameType		= F.r_u32	();
			m_fMaxAIDist	= m_fMaxDist;
		}else if (vers==OGG_COMMENT_VERSION){
			m_fMinDist		= F.r_float	();
			m_fMaxDist		= F.r_float	();
            m_fBaseVolume	= F.r_float	();
			m_uGameType		= F.r_u32	();
			m_fMaxAIDist	= F.r_float	();
		}else{
			if (!Quiet) Msg("! Invalid ogg-comment version, file: %s", pname.c_str());
		}
	}else{
		if (!Quiet) Msg("~ Missing ogg-comment, file: %s", pname.c_str());
	}
}

struct SGWSoundInfo
{
	u32		Size = 0;
	s64		Modif = 0;
	u32		Rate = 0, Channels = 0, Bytes = 0, GameType = 0;
	float	Volume = 1.f, MinDist = 1.f, MaxDist = 300.f, MaxAIDist = 300.f;

	void Get(const CSoundRender_Source& S)
	{
		Rate = S.m_wformat.nSamplesPerSec; Channels = S.m_wformat.nChannels; Bytes = S.dwBytesTotal; GameType = S.m_uGameType;
		Volume = S.m_fBaseVolume; MinDist = S.m_fMinDist; MaxDist = S.m_fMaxDist; MaxAIDist = S.m_fMaxAIDist;
	}
	void Set(CSoundRender_Source& S) const
	{
		ZeroMemory(&S.m_wformat, sizeof(WAVEFORMATEX));
		S.m_wformat.nSamplesPerSec = Rate; S.m_wformat.wFormatTag = WAVE_FORMAT_PCM; S.m_wformat.nChannels = u16(Channels); S.m_wformat.wBitsPerSample = 16;
		S.m_wformat.nBlockAlign = (S.m_wformat.nChannels * S.m_wformat.wBitsPerSample) / 8;
		S.m_wformat.nAvgBytesPerSec = S.m_wformat.nSamplesPerSec * S.m_wformat.nBlockAlign;
		S.dwBytesTotal = Bytes; S.m_uGameType = GameType;
		S.fTimeTotal = s_f_def_source_footer + Bytes / float(S.m_wformat.nAvgBytesPerSec);
		S.m_fBaseVolume = Volume; S.m_fMinDist = MinDist; S.m_fMaxDist = MaxDist; S.m_fMaxAIDist = MaxAIDist;
	}
	// in a background thread; reads only the beginning and the end of the file
	bool Read(const SGWLooseFile& F)
	{
#ifdef IXR_WINDOWS
		FILE* H = _wfopen(Platform::ANSI_TO_TCHAR_U8(F.Real.c_str()), L"rb");
		if (!H)
			return false;
		ov_callbacks C;
		C.read_func = [](void* P, size_t A, size_t B, void* D) { return fread(P, A, B, (FILE*)D); };
		C.seek_func = [](void* D, ogg_int64_t O, int W) { return _fseeki64((FILE*)D, O, W); };
		C.close_func = nullptr;
		C.tell_func = [](void* D) { return (long)_ftelli64((FILE*)D); };
		OggVorbis_File Ovf;
		bool Good = false;
		if (!ov_open_callbacks(H, &Ovf, nullptr, 0, C))
		{
			if (vorbis_info* I = ov_info(&Ovf, -1); I && I->rate > 0 && I->channels > 0)
			{
				CSoundRender_Source S;
				S.ReadInfo(&Ovf, true);
				Get(S);
				Size = F.Size;
				Modif = F.Modif;
				Good = Bytes && MaxAIDist >= 0.1f && MaxDist >= 0.1f;
			}
			ov_clear(&Ovf);
		}
		fclose(H);
		return Good;
#else
		return false;
#endif
	}
};

namespace
{
	constexpr u32 GWInfoVersion = 0x47570001;
	xrSRWLock GWInfoLock;
	std::unordered_map<std::string, SGWSoundInfo> GWInfo;
	xr_vector<std::thread> GWInfoThreads;
	xr_vector<SGWLooseFile> GWInfoFiles;
	std::atomic<u32> GWInfoNext{ 0 }, GWInfoLeft{ 0 };
	std::atomic<bool> GWInfoStop{ false };

	void GWInfoSave()
	{
		string_path Path;
		FS.update_path(Path, "$app_data_root$", "gw_sounds.cache");
		IWriter* W = FS.w_open(Path);
		if (!W)
			return;
		xrSRWLockGuard g(GWInfoLock, true);
		W->w_u32(GWInfoVersion);
		W->w_u32((u32)GWInfo.size());
		for (const auto& [Name, I] : GWInfo)
		{
			W->w_stringZ(Name.c_str());
			W->w(&I, sizeof(I));
		}
		FS.w_close(W);
	}

	void GWInfoLoop()
	{
#ifdef IXR_WINDOWS
		SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_BELOW_NORMAL);
#endif
		while (!GWInfoStop)
		{
			const u32 i = GWInfoNext++;
			if (i >= GWInfoFiles.size())
				break;
			SGWSoundInfo I;
			if (!I.Read(GWInfoFiles[i]))
				continue;
			xrSRWLockGuard g(GWInfoLock);
			GWInfo[GWInfoFiles[i].Name.c_str()] = I;
		}
		if (0 == --GWInfoLeft)
		{
			GWInfoSave();
			Msg("~ [GW] sound list: %u new files read, %u known", (u32)std::min<size_t>(GWInfoNext, GWInfoFiles.size()), (u32)GWInfo.size());
		}
	}
}

void GW_SoundInfoBegin()
{
	if (!GWInfoThreads.empty() || !GWInfo.empty())
		return;
	string_path Path;
	FS.update_path(Path, "$app_data_root$", "gw_sounds.cache");
	if (IReader* R = FS.exist(Path) ? FS.r_open(Path) : nullptr)
	{
		if (R->length() > 8 && R->r_u32() == GWInfoVersion)
		{
			for (u32 n = R->r_u32(); n && R->elapsed() > int(sizeof(SGWSoundInfo)); --n)
			{
				string_path Name;
				R->r_stringZ(Name, sizeof(Name));
				if (R->elapsed() < int(sizeof(SGWSoundInfo)))
					break;
				SGWSoundInfo I;
				R->r(&I, sizeof(I));
				if (I.Rate && I.Channels && I.Bytes)
					GWInfo[Name] = I;
			}
		}
		FS.r_close(R);
	}
	GW_ListLooseFiles(".ogg", GWInfoFiles);
	std::erase_if(GWInfoFiles, [](const SGWLooseFile& F)
	{
		const auto It = GWInfo.find(F.Name.c_str());
		return It != GWInfo.end() && It->second.Size == F.Size && It->second.Modif == F.Modif;
	});
	if (GWInfoFiles.empty())
	{
		Msg("~ [GW] sound list: %u known", (u32)GWInfo.size());
		return;
	}
	// voices first: they are what comes by the hundred
	std::stable_partition(GWInfoFiles.begin(), GWInfoFiles.end(), [](const SGWLooseFile& F) { return strstr(F.Name.c_str(), "characters_voice") != nullptr; });
	const u32 Count = std::clamp(std::thread::hardware_concurrency() / 2, 2u, 6u);
	GWInfoLeft = Count;
	for (u32 i = 0; i < Count; ++i)
		GWInfoThreads.emplace_back(GWInfoLoop);
}

void GW_SoundInfoEnd()
{
	GWInfoStop = true;
	for (std::thread& T : GWInfoThreads)
		T.join();
	GWInfoThreads.clear();
}

static bool GW_SoundInfoFind(const char* Path, SGWSoundInfo& Out)
{
	const CLocatorAPI::file* F = FS.exist(Path);
	if (!F || F->vfs != 0xffffffff)
		return false;
	xrSRWLockGuard g(GWInfoLock, true);
	const auto It = GWInfo.find(Path);
	if (It == GWInfo.end() || It->second.Size != F->size_real || It->second.Modif != s64(F->modif))
		return false;
	Out = It->second;
	return true;
}

bool CSoundRender_Source::LoadWave	(const char* pName)
{
	PROF_EVENT("Sound: Load ogg");
	pname					= pName;
	ZeroMemory				(&m_wformat, sizeof(WAVEFORMATEX));

	// Load file into memory and parse WAV-format
	m_wave					= FS.r_open(pname.c_str());
	R_ASSERT3				(m_wave && m_wave->length(),"Can't open wave file:",pname.c_str());

	ov_callbacks			ovc;
	ovc.read_func			= ov_read_func;
	ovc.seek_func			= ov_seek_func;
	ovc.close_func			= ov_close_func;
	ovc.tell_func			= ov_tell_func;
	const int open_res		= ov_open_callbacks(m_wave, &m_ovf, nullptr, 0, ovc);

	vorbis_info* ovi		= open_res == 0 ? ov_info(&m_ovf, -1) : nullptr;
	// [GW compat] an unreadable ogg must not throw: it happens inside an NPC's script net_spawn
	// (add_sound) and the exception through Lua leaves that NPC half spawned (stands, doesn't shoot)
	if (!ovi)
	{
		Msg("! [GW compat] can't decode sound '%s' (%d)", pname.c_str(), open_res);
		if (open_res == 0) ov_clear(&m_ovf);
		FS.r_close(m_wave);
		m_wave = nullptr;
		return false;
	}
	ReadInfo				(&m_ovf, false);
	R_ASSERT3((m_fMaxAIDist>=0.1f)&&(m_fMaxDist>=0.1f),"Invalid max distance.", pname.c_str());

	if (m_wave)
	{
		FS.r_close(m_wave);
		ov_clear(&m_ovf);
	}
	return true;
}

void CSoundRender_Source::load(const char* name)
{
	string_path			fn,N;
	xr_strcpy				(N,name);
	_strlwr				(N);
	if (strext(N))		*strext(N) = 0;

	fname				= N;

	xr_strconcat(fn,N,".ogg");
	if (!FS.exist("$level$",fn))	FS.update_path	(fn,"$game_sounds$",fn);

	if (!FS.exist(fn)) {
		FS.update_path(fn,"$game_sounds$", "$no_sound.ogg");
		Msg("! Can't find sound '%s'", fname.c_str());
	}

	if (SGWSoundInfo Known; GW_SoundInfoFind(fn, Known))	// the file itself is opened when the sound is played
	{
		pname = fn;
		Known.Set(*this);
	}
	else if (!LoadWave(fn))	// [GW compat] retry once (a transient read failure), then play silence
	{
		if (!LoadWave(fn))
		{
			FS.update_path(fn, "$game_sounds$", "$no_sound.ogg");
			LoadWave(fn);
		}
	}
	SoundRender->cache.cat_create	(CAT, dwBytesTotal);
}

void CSoundRender_Source::unload()
{
	SoundRender->cache.cat_destroy	(CAT);
    fTimeTotal						= 0.0f;
    dwBytesTotal					= 0;
}

