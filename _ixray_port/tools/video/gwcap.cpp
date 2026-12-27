// gwcap.exe <process id> <folder> : records the window of a process. <folder>/cmd.txt "rec name" starts name.mp4, "stop" ends it, "quit" leaves
#include <windows.h>
#include <d3d11_4.h>
#include <dxgi1_2.h>
#include <mfapi.h>
#include <mfidl.h>
#include <mfreadwrite.h>
#include <mferror.h>
#include <codecapi.h>
#include <mmdeviceapi.h>
#include <audioclient.h>
#include <audioclientactivationparams.h>
#include <winrt/Windows.Foundation.h>
#include <winrt/Windows.Foundation.Metadata.h>
#include <winrt/Windows.Graphics.Capture.h>
#include <winrt/Windows.Graphics.DirectX.h>
#include <winrt/Windows.Graphics.DirectX.Direct3D11.h>
#include <windows.graphics.capture.interop.h>
#include <windows.graphics.directx.direct3d11.interop.h>
#include <wrl/implements.h>
#include <string>
#include <mutex>
#include <thread>
#include <atomic>
#include <fstream>
#pragma comment(lib,"d3d11") 
#pragma comment(lib,"dxgi")
#pragma comment(lib,"mfplat")
#pragma comment(lib,"mfreadwrite")
#pragma comment(lib,"mfuuid")
#pragma comment(lib,"mmdevapi")
#pragma comment(lib,"windowsapp")
#pragma comment(lib,"user32")
#pragma comment(lib,"winmm")
using winrt::com_ptr; using winrt::check_hresult;
namespace WC = winrt::Windows::Graphics::Capture;
static HWND g_wnd; static DWORD g_pid;
static BOOL CALLBACK Enum(HWND h, LPARAM){ DWORD p=0; GetWindowThreadProcessId(h,&p); RECT r; GetClientRect(h,&r); if(!IsWindowVisible(h)||r.right<800) return TRUE;
	char n[MAX_PATH]={}; DWORD k=MAX_PATH; HANDLE q=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION,0,p); if(!q) return TRUE; QueryFullProcessImageNameA(q,0,n,&k); CloseHandle(q); std::string s=n; if(s.size()<12||_stricmp(s.c_str()+s.size()-12,"xrEngine.exe")) return TRUE; g_pid=p; g_wnd=h; return FALSE; }
static LONGLONG Now(){ LARGE_INTEGER c,f; QueryPerformanceCounter(&c); QueryPerformanceFrequency(&f); return LONGLONG(double(c.QuadPart)*1e7/double(f.QuadPart)); }
constexpr UINT W=1920,H=1080,FPS=60;
struct Rec { com_ptr<IMFSinkWriter> w; DWORD v=0,a=0; LONGLONG start=0; LONGLONG lastIdx=-1; LONGLONG aframes=0; int n=0; };
static std::mutex g_m; static Rec* g_rec=nullptr;
static com_ptr<ID3D11Device> g_dev; static com_ptr<ID3D11DeviceContext> g_ctx; static com_ptr<IMFDXGIDeviceManager> g_mgr;
static POINT g_off{0,0};
static Rec* Begin(const std::wstring& path){
	auto r=new Rec; com_ptr<IMFAttributes> at; check_hresult(MFCreateAttributes(at.put(),4));
	at->SetUINT32(MF_READWRITE_ENABLE_HARDWARE_TRANSFORMS,TRUE); at->SetUnknown(MF_SINK_WRITER_D3D_MANAGER,g_mgr.get()); at->SetUINT32(MF_SINK_WRITER_DISABLE_THROTTLING,TRUE);
	check_hresult(MFCreateSinkWriterFromURL(path.c_str(),nullptr,at.get(),r->w.put()));
	com_ptr<IMFMediaType> o,i; MFCreateMediaType(o.put()); o->SetGUID(MF_MT_MAJOR_TYPE,MFMediaType_Video); o->SetGUID(MF_MT_SUBTYPE,MFVideoFormat_H264); o->SetUINT32(MF_MT_AVG_BITRATE,60000000);
	o->SetUINT32(MF_MT_INTERLACE_MODE,MFVideoInterlace_Progressive); o->SetUINT32(MF_MT_MPEG2_PROFILE,eAVEncH264VProfile_High); MFSetAttributeSize(o.get(),MF_MT_FRAME_SIZE,W,H); MFSetAttributeRatio(o.get(),MF_MT_FRAME_RATE,FPS,1); MFSetAttributeRatio(o.get(),MF_MT_PIXEL_ASPECT_RATIO,1,1);
	check_hresult(r->w->AddStream(o.get(),&r->v));
	MFCreateMediaType(i.put()); i->SetGUID(MF_MT_MAJOR_TYPE,MFMediaType_Video); i->SetGUID(MF_MT_SUBTYPE,MFVideoFormat_ARGB32); i->SetUINT32(MF_MT_INTERLACE_MODE,MFVideoInterlace_Progressive);
	MFSetAttributeSize(i.get(),MF_MT_FRAME_SIZE,W,H); MFSetAttributeRatio(i.get(),MF_MT_FRAME_RATE,FPS,1); MFSetAttributeRatio(i.get(),MF_MT_PIXEL_ASPECT_RATIO,1,1);
	i->SetUINT32(MF_MT_DEFAULT_STRIDE,W*4);
	check_hresult(r->w->SetInputMediaType(r->v,i.get(),nullptr));
	com_ptr<IMFMediaType> ao,ai; MFCreateMediaType(ao.put()); ao->SetGUID(MF_MT_MAJOR_TYPE,MFMediaType_Audio); ao->SetGUID(MF_MT_SUBTYPE,MFAudioFormat_AAC); ao->SetUINT32(MF_MT_AUDIO_SAMPLES_PER_SECOND,48000); ao->SetUINT32(MF_MT_AUDIO_NUM_CHANNELS,2); ao->SetUINT32(MF_MT_AUDIO_BITS_PER_SAMPLE,16); ao->SetUINT32(MF_MT_AUDIO_AVG_BYTES_PER_SECOND,24000);
	check_hresult(r->w->AddStream(ao.get(),&r->a));
	MFCreateMediaType(ai.put()); ai->SetGUID(MF_MT_MAJOR_TYPE,MFMediaType_Audio); ai->SetGUID(MF_MT_SUBTYPE,MFAudioFormat_PCM); ai->SetUINT32(MF_MT_AUDIO_SAMPLES_PER_SECOND,48000); ai->SetUINT32(MF_MT_AUDIO_NUM_CHANNELS,2); ai->SetUINT32(MF_MT_AUDIO_BITS_PER_SAMPLE,16); ai->SetUINT32(MF_MT_AUDIO_BLOCK_ALIGNMENT,4); ai->SetUINT32(MF_MT_AUDIO_AVG_BYTES_PER_SECOND,192000);
	check_hresult(r->w->SetInputMediaType(r->a,ai.get(),nullptr));
	check_hresult(r->w->BeginWriting()); r->start=Now(); return r;
}
struct VideoRing { volatile LONG On, Written; UINT Slots, Size; struct { ULONGLONG Time; UINT W, H; } Head[16]; };
static void PutFrame(const BYTE* px, LONGLONG time){ std::lock_guard l(g_m); if(!g_rec) return; LONGLONG t=time-g_rec->start; if(t<0) return; LONGLONG idx=(t*FPS+5000000)/10000000; if(idx<=g_rec->lastIdx){ idx=g_rec->lastIdx+1; if(idx*10000000/FPS-t>400000) return; }
	com_ptr<IMFMediaBuffer> b; MFCreateMemoryBuffer(W*H*4,b.put()); BYTE* q; b->Lock(&q,0,0); for(UINT y=0;y<H;++y) memcpy(q+size_t(y)*W*4,px+size_t(y)*W*4,W*4); b->Unlock(); b->SetCurrentLength(W*H*4);
	com_ptr<IMFSample> sm; MFCreateSample(sm.put()); sm->AddBuffer(b.get()); sm->SetSampleTime(idx*10000000/FPS); sm->SetSampleDuration(10000000/FPS); HRESULT hr=g_rec->w->WriteSample(g_rec->v,sm.get()); if(FAILED(hr)&&g_rec->n<3) printf("write %lx\n",hr); g_rec->lastIdx=idx; ++g_rec->n; }
struct Handler : Microsoft::WRL::RuntimeClass<Microsoft::WRL::RuntimeClassFlags<Microsoft::WRL::ClassicCom>,Microsoft::WRL::FtmBase,IActivateAudioInterfaceCompletionHandler>{
	HANDLE e=CreateEvent(0,0,0,0); HRESULT hr=E_FAIL; com_ptr<IAudioClient> c;
	STDMETHOD(ActivateCompleted)(IActivateAudioInterfaceAsyncOperation* op){ com_ptr<::IUnknown> u; HRESULT h2; h2=op->GetActivateResult(&hr,u.put()); if(SUCCEEDED(h2)&&SUCCEEDED(hr)) u->QueryInterface(__uuidof(IAudioClient),c.put_void()); SetEvent(e); return S_OK; } };
static std::atomic<bool> g_quit{false};
static void Audio(){
	CoInitializeEx(0,COINIT_MULTITHREADED);
	AUDIOCLIENT_ACTIVATION_PARAMS p{}; p.ActivationType=AUDIOCLIENT_ACTIVATION_TYPE_PROCESS_LOOPBACK; p.ProcessLoopbackParams.TargetProcessId=g_pid; p.ProcessLoopbackParams.ProcessLoopbackMode=PROCESS_LOOPBACK_MODE_INCLUDE_TARGET_PROCESS_TREE;
	PROPVARIANT v{}; v.vt=VT_BLOB; v.blob.cbSize=sizeof p; v.blob.pBlobData=(BYTE*)&p;
	auto h=Microsoft::WRL::Make<Handler>(); com_ptr<IActivateAudioInterfaceAsyncOperation> op;
	if(FAILED(ActivateAudioInterfaceAsync(VIRTUAL_AUDIO_DEVICE_PROCESS_LOOPBACK,__uuidof(IAudioClient),&v,h.Get(),op.put()))){ puts("no audio 1"); return; }
	WaitForSingleObject(h->e,5000); if(!h->c){ printf("no audio %lx\n",h->hr); return; }
	WAVEFORMATEX f{WAVE_FORMAT_PCM,2,48000,192000,4,16,0};
	HRESULT hr=h->c->Initialize(AUDCLNT_SHAREMODE_SHARED,AUDCLNT_STREAMFLAGS_LOOPBACK|AUDCLNT_STREAMFLAGS_AUTOCONVERTPCM,2000000,0,&f,nullptr); if(FAILED(hr)){ printf("audio init %lx\n",hr); return; }
	com_ptr<IAudioCaptureClient> cc; h->c->GetService(__uuidof(IAudioCaptureClient),cc.put_void()); h->c->Start(); puts("audio on");
	while(!g_quit){ UINT32 n=0; Sleep(4); while(SUCCEEDED(cc->GetNextPacketSize(&n))&&n){ BYTE* d; UINT32 k; DWORD fl; UINT64 pos,qpc; if(FAILED(cc->GetBuffer(&d,&k,&fl,&pos,&qpc))) break;
			{ std::lock_guard l(g_m); if(g_rec){ LONGLONG t=LONGLONG(qpc)-g_rec->start; if(qpc==0) t=g_rec->aframes*10000000/48000;
				if(t>=0){ com_ptr<IMFMediaBuffer> b; MFCreateMemoryBuffer(k*4,b.put()); BYTE* q; b->Lock(&q,0,0); if(fl&AUDCLNT_BUFFERFLAGS_SILENT) memset(q,0,k*4); else memcpy(q,d,k*4); b->Unlock(); b->SetCurrentLength(k*4);
					// continuous: gaps of over 30 ms are kept, jitter is not
					LONGLONG c=g_rec->aframes*10000000/48000; if(t-c>300000){ LONGLONG gap=(t-c)*48000/10000000; com_ptr<IMFMediaBuffer> z; MFCreateMemoryBuffer(DWORD(gap*4),z.put()); BYTE* y; z->Lock(&y,0,0); memset(y,0,size_t(gap*4)); z->Unlock(); z->SetCurrentLength(DWORD(gap*4)); com_ptr<IMFSample> s; MFCreateSample(s.put()); s->AddBuffer(z.get()); s->SetSampleTime(c); s->SetSampleDuration(gap*10000000/48000); g_rec->w->WriteSample(g_rec->a,s.get()); g_rec->aframes+=gap; c=g_rec->aframes*10000000/48000; }
					com_ptr<IMFSample> s; MFCreateSample(s.put()); s->AddBuffer(b.get()); s->SetSampleTime(c); s->SetSampleDuration(LONGLONG(k)*10000000/48000); g_rec->w->WriteSample(g_rec->a,s.get()); g_rec->aframes+=k; } } }
			cc->ReleaseBuffer(k); } }
}
#include <tlhelp32.h>
static DWORD FindPid(){ HANDLE h=CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS,0); PROCESSENTRY32W e{sizeof e}; DWORD r=0; for(BOOL k=Process32FirstW(h,&e);k;k=Process32NextW(h,&e)) if(!_wcsicmp(e.szExeFile,L"xrEngine.exe")) r=e.th32ProcessID; CloseHandle(h); return r; }
int main(int argc,char** argv){
	setvbuf(stdout,0,_IONBF,0); SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2); bool ring=argc>3;
	winrt::init_apartment(); MFStartup(MF_VERSION); timeBeginPeriod(1); g_pid=atoi(argv[1]); std::string dir=argv[2];
	for(int i=0;i<600&&!g_wnd&&!ring;++i){ EnumWindows(Enum,0); Sleep(100);} if(!g_wnd&&!ring){ puts("no window"); return 1; }
	D3D_FEATURE_LEVEL fl; check_hresult(D3D11CreateDevice(0,D3D_DRIVER_TYPE_HARDWARE,0,D3D11_CREATE_DEVICE_BGRA_SUPPORT|D3D11_CREATE_DEVICE_VIDEO_SUPPORT,0,0,D3D11_SDK_VERSION,g_dev.put(),&fl,g_ctx.put()));
	g_dev.as<ID3D11Multithread>()->SetMultithreadProtected(TRUE); UINT tok; MFCreateDXGIDeviceManager(&tok,g_mgr.put()); check_hresult(g_mgr->ResetDevice(g_dev.get(),tok));
	VideoRing* R=nullptr; std::thread rt_; WC::GraphicsCaptureSession ses{nullptr}; WC::Direct3D11CaptureFramePool pool{nullptr};
	if(ring){ for(int i=0;i<1200&&!R;++i){ if(HANDLE m=OpenFileMappingA(FILE_MAP_ALL_ACCESS,0,"gw_video_ring")) R=(VideoRing*)MapViewOfFile(m,FILE_MAP_ALL_ACCESS,0,0,0); else Sleep(100);} if(!R){ puts("no ring"); return 1; } g_pid=FindPid();
		rt_=std::thread([R]{ LONG rd=R->Written; int lost=0; while(!g_quit){ LONG w=R->Written; if(rd==w){ Sleep(1); continue; } if(w-rd>LONG(R->Slots)-2){ lost+=w-rd-1; rd=w-1; printf("lost %d\n",lost);} UINT k=UINT(rd)%R->Slots; PutFrame((BYTE*)R+4096+size_t(k)*R->Size,R->Head[k].Time); ++rd; } }); }
	else {
	winrt::Windows::Graphics::DirectX::Direct3D11::IDirect3DDevice rt{nullptr}; check_hresult(CreateDirect3D11DeviceFromDXGIDevice(g_dev.as<IDXGIDevice>().get(),reinterpret_cast<::IInspectable**>(winrt::put_abi(rt))));
	auto io=winrt::get_activation_factory<WC::GraphicsCaptureItem,IGraphicsCaptureItemInterop>(); WC::GraphicsCaptureItem item{nullptr}; check_hresult(io->CreateForWindow(g_wnd,winrt::guid_of<WC::GraphicsCaptureItem>(),winrt::put_abi(item)));
	auto sz=item.Size(); RECT wr,cr; GetWindowRect(g_wnd,&wr); GetClientRect(g_wnd,&cr); POINT o{0,0}; ClientToScreen(g_wnd,&o); g_off={max(0L,(LONG(sz.Width)-cr.right)/2),0}; if(sz.Height>cr.bottom) g_off.y=min(LONG(sz.Height)-cr.bottom,o.y-wr.top);
	printf("window %ldx%ld item %dx%d off %ld %ld\n",cr.right,cr.bottom,sz.Width,sz.Height,g_off.x,g_off.y);
	pool=WC::Direct3D11CaptureFramePool::CreateFreeThreaded(rt,winrt::Windows::Graphics::DirectX::DirectXPixelFormat::B8G8R8A8UIntNormalized,3,sz);
	ses=pool.CreateCaptureSession(item); ses.IsCursorCaptureEnabled(false); try{ ses.IsBorderRequired(false);}catch(...){}
	try{ if(winrt::Windows::Foundation::Metadata::ApiInformation::IsPropertyPresent(L"Windows.Graphics.Capture.GraphicsCaptureSession",L"MinUpdateInterval")) ses.MinUpdateInterval(std::chrono::milliseconds(1)); }catch(...){}
	pool.FrameArrived([&](auto& s,auto&){ auto f=s.TryGetNextFrame(); if(!f) return; std::lock_guard l(g_m); if(!g_rec) return;
		LONGLONG t=std::chrono::duration_cast<std::chrono::duration<LONGLONG,std::ratio<1,10000000>>>(f.SystemRelativeTime()).count()-g_rec->start; if(t<0) return;
		LONGLONG idx=(t*FPS+5000000)/10000000; if(idx<=g_rec->lastIdx){ if(idx+1<g_rec->lastIdx+1) return; idx=g_rec->lastIdx+1; if(idx*10000000/FPS-t>250000) return; }
		auto acc=f.Surface().template as<::Windows::Graphics::DirectX::Direct3D11::IDirect3DDxgiInterfaceAccess>(); com_ptr<ID3D11Texture2D> src; acc->GetInterface(IID_PPV_ARGS(src.put()));
		D3D11_TEXTURE2D_DESC d; src->GetDesc(&d); D3D11_TEXTURE2D_DESC n{W,H,1,1,DXGI_FORMAT_B8G8R8A8_UNORM,{1,0},D3D11_USAGE_DEFAULT,D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE}; com_ptr<ID3D11Texture2D> x; if(FAILED(g_dev->CreateTexture2D(&n,0,x.put()))) return;
		D3D11_BOX b{UINT(g_off.x),UINT(g_off.y),0,min(UINT(g_off.x)+W,d.Width),min(UINT(g_off.y)+H,d.Height),1}; b.front=0; b.left=g_off.x; b.top=g_off.y; b.right=min(UINT(g_off.x)+W,d.Width); b.bottom=min(UINT(g_off.y)+H,d.Height); b.back=1; g_ctx->CopySubresourceRegion(x.get(),0,0,0,0,src.get(),0,&b);
		com_ptr<IMFMediaBuffer> mb; MFCreateDXGISurfaceBuffer(__uuidof(ID3D11Texture2D),x.get(),0,FALSE,mb.put()); mb->SetCurrentLength(W*H*4); com_ptr<IMFSample> sm; MFCreateSample(sm.put()); sm->AddBuffer(mb.get()); sm->SetSampleTime(idx*10000000/FPS); sm->SetSampleDuration(10000000/FPS);
		HRESULT hr=g_rec->w->WriteSample(g_rec->v,sm.get()); if(FAILED(hr)&&g_rec->n<3) printf("write %lx\n",hr); g_rec->lastIdx=idx; ++g_rec->n; });
	ses.StartCapture(); }
	std::thread au(Audio); std::string last; puts("ready");
	auto stop=[&]{ Rec* r; if(R&&g_rec){ R->On=0; Sleep(150); } { std::lock_guard l(g_m); r=g_rec; g_rec=nullptr; } if(r){ double s=double(Now()-r->start)/1e7; HRESULT hr=r->w->Finalize(); printf("end %d frames in %.2f s, %lld audio, %lx\n",r->n,s,r->aframes,hr); delete r; } };
	HANDLE pr=OpenProcess(SYNCHRONIZE,0,g_pid);
	for(;;){ if(WaitForSingleObject(pr,8)==WAIT_OBJECT_0) break; std::ifstream f(dir+"/cmd.txt"); std::string c; std::getline(f,c); if(c.empty()||c==last) continue; last=c; while(!c.empty()&&(c.back()=='\r'||c.back()==' ')) c.pop_back(); printf("> %s\n",c.c_str());
		if(c.rfind("quit",0)==0) break; stop(); if(c.rfind("rec ",0)==0){ std::string p=dir+"/"+c.substr(4)+".mp4"; try{ Rec* r=Begin(std::wstring(p.begin(),p.end())); { std::lock_guard l(g_m); g_rec=r; } if(R) R->On=1; }catch(winrt::hresult_error const& e){ printf("begin %lx\n",(long)e.code()); } } }
	stop(); g_quit=true; au.join(); if(ring) rt_.join(); else { ses.Close(); pool.Close(); } return 0; }
