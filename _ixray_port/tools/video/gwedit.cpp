// gwedit sheet in.mp4 out.ppm count cols [from to] | gwedit cut edl.txt out.mp4 [height] [mbit] [fps] | gwedit still edl.txt out.ppm t1 t2 ...
#include <windows.h>
#include <propidl.h>
#include <intrin.h>
#include <mfapi.h>
#include <mfidl.h>
#include <mfreadwrite.h>
#include <mferror.h>
#include <codecapi.h>
#include <winrt/base.h>
#include <string>
#include <vector>
#include <map>
#include <memory>
#include <thread>
#include <functional>
#include <fstream>
#include <sstream>
#include <algorithm>
#include <cmath>
#include <cstdio>
#pragma comment(lib,"mfplat")
#pragma comment(lib,"mfreadwrite")
#pragma comment(lib,"mfuuid")
#pragma comment(lib,"windowsapp")
using winrt::com_ptr; using winrt::check_hresult; typedef unsigned char u8; typedef std::vector<u8> Img;
constexpr int W=1920,H=1080,FPS=60; const double PI=3.14159265358979;
static std::wstring Wd(const std::string& s){ return std::wstring(s.begin(),s.end()); }
static void Par(int n,const std::function<void(int,int)>& f){ static const int K=12; std::vector<std::thread> t; for(int i=0;i<K;++i) t.emplace_back(f,n*i/K,n*(i+1)/K); for(auto& x:t) x.join(); }
struct Reader { com_ptr<IMFSourceReader> r; double t=-1,next=-1; Img cur,nxt; bool eof=false; LONG stride=W*4; std::string name;
	Reader(const std::string& p):name(p){ com_ptr<IMFAttributes> a; MFCreateAttributes(a.put(),1); a->SetUINT32(MF_SOURCE_READER_ENABLE_VIDEO_PROCESSING,TRUE); HRESULT hr=MFCreateSourceReaderFromURL(Wd(p).c_str(),a.get(),r.put()); if(FAILED(hr)){ printf("cannot open %s %lx\n",p.c_str(),hr); exit(1);} 
		r->SetStreamSelection(MF_SOURCE_READER_ALL_STREAMS,FALSE); r->SetStreamSelection(MF_SOURCE_READER_FIRST_VIDEO_STREAM,TRUE); com_ptr<IMFMediaType> t; MFCreateMediaType(t.put()); t->SetGUID(MF_MT_MAJOR_TYPE,MFMediaType_Video); t->SetGUID(MF_MT_SUBTYPE,MFVideoFormat_RGB32); check_hresult(r->SetCurrentMediaType(MF_SOURCE_READER_FIRST_VIDEO_STREAM,nullptr,t.get())); com_ptr<IMFMediaType> c; r->GetCurrentMediaType(MF_SOURCE_READER_FIRST_VIDEO_STREAM,c.put()); UINT32 st=0; if(SUCCEEDED(c->GetUINT32(MF_MT_DEFAULT_STRIDE,&st))) stride=LONG(st); }
	bool Read(Img& o,double& ts){ for(;;){ DWORD fl; LONGLONG tm; com_ptr<IMFSample> s; if(FAILED(r->ReadSample(MF_SOURCE_READER_FIRST_VIDEO_STREAM,0,nullptr,&fl,&tm,s.put()))||fl&MF_SOURCE_READERF_ENDOFSTREAM) return false; if(!s) continue; com_ptr<IMFMediaBuffer> b; s->ConvertToContiguousBuffer(b.put()); BYTE* q; DWORD n; b->Lock(&q,0,&n); o.resize(W*H*4); if(n<DWORD(W*H*4)){ b->Unlock(); continue; } if(stride>0) memcpy(o.data(),q,W*H*4); else for(int y=0;y<H;++y) memcpy(&o[size_t(y)*W*4],q+size_t(H-1-y)*W*4,W*4); b->Unlock(); ts=double(tm)/1e7; return true; } }
	void Seek(double s){ PROPVARIANT v; InitPropVariantFromInt64_(LONGLONG(s*1e7),v); r->SetCurrentPosition(GUID_NULL,v); eof=false; t=next=-1; }
	static void InitPropVariantFromInt64_(LONGLONG x,PROPVARIANT& v){ PropVariantInit(&v); v.vt=VT_I8; v.hVal.QuadPart=x; }
	const Img& Get(double s){ if(s<0) s=0; if(t<0||s<t-0.02||s>t+3){ Seek(max(0.0,s)); eof=!Read(cur,t); if(eof){ if(cur.empty()) cur.assign(W*H*4,0); return cur; } eof=!Read(nxt,next); }
		while(!eof&&next<=s+0.004){ std::swap(cur,nxt); t=next; eof=!Read(nxt,next); } return cur; } };
static Img LoadPpmA(const std::string& p,int& w,int& h){ std::ifstream f(p,std::ios::binary); f.read((char*)&w,4); f.read((char*)&h,4); if(!f){ printf("no %s\n",p.c_str()); exit(1);} Img d(size_t(w)*h*4); f.read((char*)d.data(),d.size()); return d; }
static void Ppm(const std::string& p,const Img& d,int w,int h){ std::ofstream f(p,std::ios::binary); f<<"P6\n"<<w<<" "<<h<<"\n255\n"; Img o(size_t(w)*h*3); for(size_t i=0;i<size_t(w)*h;++i){ o[i*3]=d[i*4+2]; o[i*3+1]=d[i*4+1]; o[i*3+2]=d[i*4]; } f.write((char*)o.data(),o.size()); }
#ifdef GWEDIT_OGG // needs libvorbis
#include <vorbis/vorbisfile.h>
#pragma comment(lib,"libvorbisfile")
static std::vector<float> Ogg(const std::string& p){ std::vector<float> o; OggVorbis_File f; if(ov_fopen(p.c_str(),&f)){ printf("no ogg %s\n",p.c_str()); return o; } auto* i=ov_info(&f,-1); std::vector<float> s; int ch=i->channels; double sr=i->rate; for(;;){ float** pc; int b; long n=ov_read_float(&f,&pc,4096,&b); if(n<=0) break; for(long k=0;k<n;++k){ s.push_back(pc[0][k]); s.push_back(pc[ch>1][k]); } } ov_clear(&f); size_t n=s.size()/2,m=size_t(n*48000/sr); for(size_t k=0;k+2<m;++k){ double x=k*sr/48000; size_t a=size_t(x); if(a+1>=n) break; float t=float(x-a); for(int h=0;h<2;++h) o.push_back(s[a*2+h]*(1-t)+s[a*2+2+h]*t); } return o; }
#else
static std::vector<float> Ogg(const std::string& p){ printf("built without ogg: %s\n",p.c_str()); return {}; }
#endif
struct Audio { std::vector<float> s; };	// 48000 stereo
static std::vector<float> AudioOf(const std::string& p){ if(p.size()>4&&p.substr(p.size()-4)==".ogg") return Ogg(p); if(p.size()>4&&p.substr(p.size()-4)==".f32"){ std::ifstream f(p,std::ios::binary|std::ios::ate); std::vector<float> o(size_t(f.tellg())/4); f.seekg(0); f.read((char*)o.data(),o.size()*4); return o; } std::vector<float> o; com_ptr<IMFSourceReader> r; if(FAILED(MFCreateSourceReaderFromURL(Wd(p).c_str(),nullptr,r.put()))){ printf("no audio %s\n",p.c_str()); return o; } r->SetStreamSelection(MF_SOURCE_READER_ALL_STREAMS,FALSE); r->SetStreamSelection(MF_SOURCE_READER_FIRST_AUDIO_STREAM,TRUE);
	com_ptr<IMFMediaType> t; MFCreateMediaType(t.put()); t->SetGUID(MF_MT_MAJOR_TYPE,MFMediaType_Audio); t->SetGUID(MF_MT_SUBTYPE,MFAudioFormat_Float); t->SetUINT32(MF_MT_AUDIO_SAMPLES_PER_SECOND,48000); t->SetUINT32(MF_MT_AUDIO_NUM_CHANNELS,2); t->SetUINT32(MF_MT_AUDIO_BITS_PER_SAMPLE,32); t->SetUINT32(MF_MT_AUDIO_BLOCK_ALIGNMENT,8); t->SetUINT32(MF_MT_AUDIO_AVG_BYTES_PER_SECOND,384000);
	if(FAILED(r->SetCurrentMediaType(MF_SOURCE_READER_FIRST_AUDIO_STREAM,nullptr,t.get()))){ printf("audio type %s\n",p.c_str()); return o; }
	for(;;){ DWORD fl; LONGLONG tm; com_ptr<IMFSample> s; if(FAILED(r->ReadSample(MF_SOURCE_READER_FIRST_AUDIO_STREAM,0,nullptr,&fl,&tm,s.put()))||fl&MF_SOURCE_READERF_ENDOFSTREAM) break; if(!s) continue; com_ptr<IMFMediaBuffer> b; s->ConvertToContiguousBuffer(b.put()); BYTE* q; DWORD n; b->Lock(&q,0,&n); o.insert(o.end(),(float*)q,(float*)(q+n)); b->Unlock(); } return o; }
static double Ease(double t){ t=std::clamp(t,0.0,1.0); return 1-pow(1-t,3); }
struct Clip { std::string a,b; double in=0,inb=0,len=1,speed=1,z0=1,z1=1,cx=.5,cy=.5,vol=1,t0=0,punch=0; std::string tr="cut"; double td=.25; };
struct Over { std::string png,anim; double t0,t1; int x,y,w,h; Img px; };
struct Mus { std::string f; double t,in,len,vol,fin,fout; };
static std::vector<Clip> clips; static std::vector<Over> overs; static std::vector<Mus> mus; static double total=0; static std::string root;
static std::map<std::string,std::string> KV(std::istringstream& s){ std::map<std::string,std::string> m; std::string x; while(s>>x){ auto e=x.find('='); if(e!=std::string::npos) m[x.substr(0,e)]=x.substr(e+1); } return m; }
static std::string Path(const std::string& s){ return s.size()>1&&s[1]==':'?s:root+s; }
static void Load(const std::string& p){ root=p.substr(0,p.find_last_of("/\\")+1); std::ifstream f(p); std::string l; auto num=[](auto& m,const char* k,double d){ return m.count(k)?atof(m[k].c_str()):d; };
	while(std::getline(f,l)){ std::istringstream s(l); std::string c; s>>c; if(c.empty()||c[0]=='#') continue; auto m=KV(s);
		if(c=="clip"){ Clip k; k.a=Path(m["src"]); if(m.count("split")) k.b=root+m["split"]; k.in=num(m,"in",0); k.inb=num(m,"inb",0); k.len=num(m,"len",1); k.speed=num(m,"speed",1); k.z0=num(m,"z0",1); k.z1=num(m,"z1",k.z0); k.cx=num(m,"cx",.5); k.cy=num(m,"cy",.5); k.vol=num(m,"vol",1); k.td=num(m,"td",.25); k.punch=num(m,"punch",0); if(m.count("tr")) k.tr=m["tr"]; k.t0=total; total+=k.len; clips.push_back(k); }
		else if(c=="over"){ Over o; o.png=Path(m["src"]); o.anim=m.count("anim")?m["anim"]:"slide"; o.t0=num(m,"t0",0); o.t1=num(m,"t1",1); o.x=(int)num(m,"x",0); o.y=(int)num(m,"y",0); o.px=LoadPpmA(o.png,o.w,o.h); overs.push_back(std::move(o)); }
		else if(c=="music"){ mus.push_back({Path(m["src"]),num(m,"t",0),num(m,"in",0),num(m,"len",1e9),num(m,"vol",1),num(m,"fin",0),num(m,"fout",0)}); } } }
static std::map<std::string,std::unique_ptr<Reader>> readers;
static void Draw(const Img& s,Img& d,double z,double cx,double cy,double sx,double blur,double bright){	// zoom about the point, shift in x (part of the width), blur along x
	const double iw=W/z,ih=H/z,x0=std::clamp(cx*W-iw/2,0.0,W-iw),y0=std::clamp(cy*H-ih/2,0.0,H-ih); const int nb=blur>1?28:1;
	Par(H,[&](int a,int b){ for(int y=a;y<b;++y){ double fy=y0+(y+.5)/z-.5; fy=std::clamp(fy,0.0,H-1.001); int iy=int(fy); int wy=int((fy-iy)*256); for(int x=0;x<W;++x){ int r[3]={0,0,0}; for(int k=0;k<nb;++k){ double fx=x0+(x+.5+sx*W+(nb>1?(k-13.5)/28*blur:0))/z-.5; fx=fmod(fx+4.0*W,2.0*W); if(fx>=W) fx=2*W-1-fx; fx=std::clamp(fx,0.0,W-1.001); int ix=int(fx),wx=int((fx-ix)*256); const u8* p=&s[(size_t(iy)*W+ix)*4]; const u8* q=p+W*4; for(int c=0;c<3;++c) r[c]+=((p[c]*(256-wx)+p[c+4]*wx)*(256-wy)+(q[c]*(256-wx)+q[c+4]*wx)*wy)>>16; } u8* o=&d[(size_t(y)*W+x)*4]; for(int c=0;c<3;++c){ int v=nb>1?r[c]/nb:r[c]; if(bright>0) v+=int((255-v)*bright); else if(bright<0) v=int(v*(1+bright)); o[c]=u8(std::clamp(v,0,255)); } o[3]=255; } } }); }
static void One(const Clip& c,double t,Img& d,double sx,double blur,double bright,double zx){	// t from the start of the clip
	auto get=[&](const std::string& n)->Reader&{ auto& r=readers[n]; if(!r) r=std::make_unique<Reader>(n); return *r; };
	double z=(c.z0+(c.z1-c.z0)*std::clamp(t/c.len,0.0,1.0))*zx; if(c.punch>0) z*=1+c.punch*exp(-t*9); Draw(get(c.a).Get(c.in+t*c.speed),d,z,c.cx,c.cy,sx,blur,bright);
	if(!c.b.empty()){ static Img e(W*H*4); Draw(get(c.b).Get(c.inb+t*c.speed),e,z,c.cx,c.cy,sx,blur,bright); double u=t/c.len; double k=u<.12?1-.5*Ease(u/.12):u<.42?.5+.10*sin((u-.12)*18):u<.62?.5+.10*sin(.3*18)*(1-Ease((u-.42)/.05))-.5*Ease((u-.42)/.2)*0+0:.5; if(u>=.62) k=.5-.5*Ease((u-.62)/.2); int m=int(k*W); // left of the line: a, right: b
		Par(H,[&](int a,int b){ for(int y=a;y<b;++y) for(int x=max(0,m);x<W;++x) memcpy(&d[(size_t(y)*W+x)*4],&e[(size_t(y)*W+x)*4],4); for(int y=a;y<b;++y) for(int x=max(0,m-2);x<min(W,m+3)&&m>3&&m<W-3;++x){ u8* o=&d[(size_t(y)*W+x)*4]; o[0]=60; o[1]=185; o[2]=235; } }); } }
static void Frame(double t,Img& d){ size_t i=0; while(i+1<clips.size()&&t>=clips[i+1].t0) ++i; Clip& c=clips[i]; double u=t-c.t0; double sx=0,bl=0,br=0,zx=1;
	if(c.tr=="whip"&&i&&u<c.td){ double k=1-Ease(u/c.td); sx=-k*.9; bl=k*260; } if(c.tr=="flash"&&u<c.td) br=.85*(1-u/c.td)*(1-u/c.td); if(c.tr=="zoom"&&i&&u<c.td){ double k=1-Ease(u/c.td); zx=1+k*.55; bl=k*60; br=k*.25; } if(c.tr=="black"&&u<c.td) br=-(1-u/c.td);
	if(i+1<clips.size()){ Clip& n=clips[i+1]; double v=n.t0-t; if(n.tr=="whip"&&v<n.td*.6){ double k=1-v/(n.td*.6); sx=k*k*.6; bl=k*200; } if(n.tr=="zoom"&&v<n.td*.6){ double k=1-v/(n.td*.6); zx=1+k*k*.35; bl=k*50; } if(n.tr=="black"&&v<n.td) br=-(1-v/n.td); }
	One(c,u,d,sx,bl,br,zx);
	for(auto& o:overs){ if(t<o.t0||t>=o.t1) continue; double a=Ease((t-o.t0)/.35),b=Ease((o.t1-t)/.25); double al=min(a,b),dx=0,dy=0,wipe=1; if(o.anim=="cut") al=1; else if(o.anim=="slide"){ dx=-(1-a)*220-(1-b)*120; } else if(o.anim=="up") dy=(1-a)*60; else if(o.anim=="wipe"){ wipe=a; } int X=o.x+int(dx),Y=o.y+int(dy);
		Par(o.h,[&](int p,int q){ for(int y=p;y<q;++y){ int yy=y+Y; if(yy<0||yy>=H) continue; int wmax=int(o.w*wipe); for(int x=0;x<wmax;++x){ int xx=x+X; if(xx<0||xx>=W) continue; const u8* s=&o.px[(size_t(y)*o.w+x)*4]; int k=int(s[3]*al); if(!k) continue; u8* e=&d[(size_t(yy)*W+xx)*4]; e[0]=u8((e[0]*(255-k)+s[2]*k)/255); e[1]=u8((e[1]*(255-k)+s[1]*k)/255); e[2]=u8((e[2]*(255-k)+s[0]*k)/255); } } }); }
	double e=min(t/.5,(total-t)/1.0); if(e<1){ e=max(0.0,e); for(size_t k=0;k<d.size();++k) if((k&3)!=3) d[k]=u8(d[k]*e); } }
static std::vector<float> Mix(){ std::vector<float> m(size_t(total*48000+1)*2,0.f); std::map<std::string,std::vector<float>> au;
	for(auto& c:clips){ const std::string& n=c.b.empty()?c.a:c.b; if(c.vol<=0) continue; if(!au.count(n)) au[n]=AudioOf(n); auto& s=au[n]; double in=c.b.empty()?c.in:c.inb; size_t N=size_t(c.len*48000); for(size_t i=0;i<N;++i){ double p=(in*48000)+double(i)*c.speed; size_t k=size_t(p); if((k+1)*2+1>=s.size()) break; float f=float(p-k); double g=c.vol*min(1.0,min(i/960.0,(N-i)/1440.0)); size_t o=(size_t(c.t0*48000)+i)*2; if(o+1>=m.size()) break; for(int h=0;h<2;++h) m[o+h]+=float(g*(s[k*2+h]*(1-f)+s[k*2+2+h]*f)); }
		if(c.tr=="whip"||c.tr=="zoom"){ double lp=0,l2=0; int L=int(.42*48000); size_t st=size_t(max(0.0,c.t0-.2)*48000); unsigned r=12345; for(int i=0;i<L;++i){ r=r*1664525u+1013904223u; double n=double(r)/2147483648.0-1,x=double(i)/L,cf=.02+.22*sin(PI*x); lp+=cf*(n-lp); l2+=cf*(lp-l2); double g=.55*pow(sin(PI*x),2); size_t o=(st+i)*2; if(o+1<m.size()){ m[o]+=float(l2*g*(1.2-x)); m[o+1]+=float(l2*g*(.2+x)); } } } }
	for(auto& u:mus){ auto s=AudioOf(u.f); size_t N=size_t(min(u.len,total-u.t)*48000); for(size_t i=0;i<N;++i){ size_t k=size_t(u.in*48000)+i; if(k*2+1>=s.size()) break; double x=i/48000.0,g=u.vol; if(u.fin>0) g*=min(1.0,x/u.fin); if(u.fout>0) g*=min(1.0,(N/48000.0-x)/u.fout); size_t o=(size_t(u.t*48000)+i)*2; if(o+1>=m.size()) break; m[o]+=float(g*s[k*2]); m[o+1]+=float(g*s[k*2+1]); } }
	size_t n=m.size()/2; double pk=0,sq=0; for(size_t i=0;i<n;++i){ double e=min(1.0,min(i/24000.0,(n-i)/48000.0)); for(int h=0;h<2;++h){ double v=m[i*2+h]*e; v=v>.7?.7+.3*tanh((v-.7)/.3):v<-.7?-.7+.3*tanh((v+.7)/.3):v; m[i*2+h]=float(v); pk=max(pk,std::abs(v)); sq+=v*v; } } printf("audio peak %.2f rms %.3f\n",pk,sqrt(sq/(n*2))); return m; }
int main(int argc,char** argv){ setvbuf(stdout,0,_IONBF,0); winrt::init_apartment(); MFStartup(MF_VERSION); std::string m=argv[1];
	if(m=="wav"){ auto a=AudioOf(argv[2]); std::ofstream f(argv[3],std::ios::binary); f.write((char*)a.data(),a.size()*4); printf("%.3f s\n",a.size()/96000.0); return 0; }
	if(m=="sheet"){ Reader r(argv[2]); PROPVARIANT v; r.r->GetPresentationAttribute(MF_SOURCE_READER_MEDIASOURCE,MF_PD_DURATION,&v); double L=double(v.uhVal.QuadPart)/1e7; int n=atoi(argv[4]),c=atoi(argv[5]); double a=argc>6?atof(argv[6]):0,b=argc>7?atof(argv[7]):L-.05; int w=480,h=270,rows=(n+c-1)/c; Img o(size_t(w)*c*h*rows*4); for(int i=0;i<n;++i){ const Img& s=r.Get(a+(b-a)*(n>1?double(i)/(n-1):0)); for(int y=0;y<h;++y) for(int x=0;x<w;++x) for(int k=0;k<3;++k){ int q=0; for(int j=0;j<16;++j) q+=s[(size_t(y*4+j/4)*W+x*4+j%4)*4+k]; o[(size_t(i/c*h+y)*w*c+i%c*w+x)*4+k]=u8(q/16); } } Ppm(argv[3],o,w*c,h*rows); printf("length %.2f s stride %ld\n",L,r.stride); return 0; }
	Load(argv[2]); printf("total %.2f s, %zu clips\n",total,clips.size()); Img d(W*H*4);
	if(m=="still"){ int n=argc-4,w=960,h=540,c=2,rows=(n+1)/2; Img o(size_t(w)*c*h*rows*4); for(int i=0;i<n;++i){ Frame(atof(argv[4+i]),d); for(int y=0;y<h;++y) for(int x=0;x<w;++x) for(int k=0;k<3;++k) o[(size_t(i/c*h+y)*w*c+i%c*w+x)*4+k]=u8((d[(size_t(y*2)*W+x*2)*4+k]+d[(size_t(y*2)*W+x*2+1)*4+k]+d[(size_t(y*2+1)*W+x*2)*4+k]+d[(size_t(y*2+1)*W+x*2+1)*4+k])/4); } Ppm(argv[3],o,w*c,h*rows); return 0; }
	int oh=argc>4?atoi(argv[4]):1080,ow=oh*16/9; double mb=argc>5?atof(argv[5]):18; int of=argc>6?atoi(argv[6]):60; ow&=~1;
	com_ptr<IMFAttributes> at; MFCreateAttributes(at.put(),2); at->SetUINT32(MF_READWRITE_ENABLE_HARDWARE_TRANSFORMS,oh==1080); com_ptr<IMFSinkWriter> w; check_hresult(MFCreateSinkWriterFromURL(Wd(argv[3]).c_str(),nullptr,at.get(),w.put())); DWORD vs,as;
	auto vt=[&](const GUID& g){ com_ptr<IMFMediaType> t; MFCreateMediaType(t.put()); t->SetGUID(MF_MT_MAJOR_TYPE,MFMediaType_Video); t->SetGUID(MF_MT_SUBTYPE,g); t->SetUINT32(MF_MT_INTERLACE_MODE,MFVideoInterlace_Progressive); MFSetAttributeSize(t.get(),MF_MT_FRAME_SIZE,ow,oh); MFSetAttributeRatio(t.get(),MF_MT_FRAME_RATE,of,1); MFSetAttributeRatio(t.get(),MF_MT_PIXEL_ASPECT_RATIO,1,1); return t; };
	auto o=vt(MFVideoFormat_H264); o->SetUINT32(MF_MT_AVG_BITRATE,UINT32(mb*1e6)); o->SetUINT32(MF_MT_MPEG2_PROFILE,eAVEncH264VProfile_High); o->SetUINT32(MF_MT_VIDEO_NOMINAL_RANGE,MFNominalRange_16_235); o->SetUINT32(MF_MT_YUV_MATRIX,MFVideoTransferMatrix_BT709); check_hresult(w->AddStream(o.get(),&vs)); auto in=vt(MFVideoFormat_NV12); in->SetUINT32(MF_MT_VIDEO_NOMINAL_RANGE,MFNominalRange_16_235); in->SetUINT32(MF_MT_YUV_MATRIX,MFVideoTransferMatrix_BT709); com_ptr<IMFAttributes> en; MFCreateAttributes(en.put(),2); en->SetUINT32(CODECAPI_AVEncMPVGOPSize,of*2); check_hresult(w->SetInputMediaType(vs,in.get(),en.get()));
	com_ptr<IMFMediaType> ao,ai; MFCreateMediaType(ao.put()); ao->SetGUID(MF_MT_MAJOR_TYPE,MFMediaType_Audio); ao->SetGUID(MF_MT_SUBTYPE,MFAudioFormat_AAC); ao->SetUINT32(MF_MT_AUDIO_SAMPLES_PER_SECOND,48000); ao->SetUINT32(MF_MT_AUDIO_NUM_CHANNELS,2); ao->SetUINT32(MF_MT_AUDIO_BITS_PER_SAMPLE,16); ao->SetUINT32(MF_MT_AUDIO_AVG_BYTES_PER_SECOND,oh==1080?24000:12000); check_hresult(w->AddStream(ao.get(),&as));
	MFCreateMediaType(ai.put()); ai->SetGUID(MF_MT_MAJOR_TYPE,MFMediaType_Audio); ai->SetGUID(MF_MT_SUBTYPE,MFAudioFormat_PCM); ai->SetUINT32(MF_MT_AUDIO_SAMPLES_PER_SECOND,48000); ai->SetUINT32(MF_MT_AUDIO_NUM_CHANNELS,2); ai->SetUINT32(MF_MT_AUDIO_BITS_PER_SAMPLE,16); ai->SetUINT32(MF_MT_AUDIO_BLOCK_ALIGNMENT,4); ai->SetUINT32(MF_MT_AUDIO_AVG_BYTES_PER_SECOND,192000); check_hresult(w->SetInputMediaType(as,ai.get(),nullptr)); check_hresult(w->BeginWriting());
	auto mix=Mix(); int N=int(total*of); size_t ap=0; for(int f=0;f<N;++f){ double t=double(f)/of; Frame(t,d); com_ptr<IMFMediaBuffer> b; MFCreateMemoryBuffer(ow*oh*3/2,b.put()); BYTE* q; b->Lock(&q,0,0); const double sc=double(H)/oh;
		Img smol; const u8* px=d.data(); if(oh!=H){ smol.resize(size_t(ow)*oh*4); Par(oh,[&](int a,int e){ for(int y=a;y<e;++y){ int y0=int(y*sc),y1=max(y0+1,int((y+1)*sc)); for(int x=0;x<ow;++x){ int x0=int(x*sc),x1=max(x0+1,int((x+1)*sc)); for(int k=0;k<3;++k){ int s=0,n=0; for(int j=y0;j<y1;++j) for(int i=x0;i<x1;++i){ s+=d[(size_t(j)*W+i)*4+k]; ++n; } smol[(size_t(y)*ow+x)*4+k]=u8(s/n); } } } }); px=smol.data(); }
		Par(oh/2,[&](int a,int e){ for(int y=a*2;y<e*2;++y) for(int x=0;x<ow;++x){ const u8* p=px+(size_t(y)*ow+x)*4; q[size_t(y)*ow+x]=u8(16.5+.1826*p[2]+.6142*p[1]+.0620*p[0]); if(!(y&1)&&!(x&1)){ const u8* p2=p+4,*p3=p+ow*4,*p4=p3+4; double B=(p[0]+p2[0]+p3[0]+p4[0])/4.,G=(p[1]+p2[1]+p3[1]+p4[1])/4.,R=(p[2]+p2[2]+p3[2]+p4[2])/4.; u8* uv=q+size_t(ow)*oh+size_t(y/2)*ow+x; uv[0]=u8(std::clamp(128.5-.1006*R-.3386*G+.4392*B,0.,255.)); uv[1]=u8(std::clamp(128.5+.4392*R-.3989*G-.0403*B,0.,255.)); } } });
		b->Unlock(); b->SetCurrentLength(ow*oh*3/2); com_ptr<IMFSample> s; MFCreateSample(s.put()); s->AddBuffer(b.get()); s->SetSampleTime(LONGLONG(f)*10000000/of); s->SetSampleDuration(10000000/of); check_hresult(w->WriteSample(vs,s.get()));
		size_t ae=min(mix.size()/2,size_t((t+1.0/of)*48000)); if(ae>ap){ com_ptr<IMFMediaBuffer> z; MFCreateMemoryBuffer(DWORD((ae-ap)*4),z.put()); BYTE* y; z->Lock(&y,0,0); for(size_t i=0;i<(ae-ap)*2;++i) ((short*)y)[i]=short(std::clamp(mix[ap*2+i],-1.f,1.f)*32767); z->Unlock(); z->SetCurrentLength(DWORD((ae-ap)*4)); com_ptr<IMFSample> x; MFCreateSample(x.put()); x->AddBuffer(z.get()); x->SetSampleTime(LONGLONG(ap)*10000000/48000); x->SetSampleDuration(LONGLONG(ae-ap)*10000000/48000); w->WriteSample(as,x.get()); ap=ae; }
		if(f%600==0) printf("%d/%d\n",f,N); }
	HRESULT hr=w->Finalize(); printf("done %lx\n",hr); return 0; }
