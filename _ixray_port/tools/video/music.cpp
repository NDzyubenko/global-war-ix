// music.exe out.f32 seconds : own track, 120 beats a minute, 48000 stereo. Bars of 2 s
#include <cmath>
#include <vector>
#include <fstream>
#include <cstdlib>
#include <algorithm>
using namespace std; const double SR=48000,PI=3.14159265358979; typedef vector<double> B;
static unsigned rs=1; static double rnd(){ rs=rs*1664525u+1013904223u; return double(rs)/2147483648.0-1; }
struct Svf { double l=0,b=0; double lp(double x,double f,double q){ double k=2*sin(PI*min(f,11000.)/SR); for(int i=0;i<2;++i){ l+=k*.5*b; double h=x-l-q*b; b+=k*.5*h; } return l; } double bp(double x,double f,double q){ lp(x,f,q); return b; } double hp(double x,double f,double q){ lp(x,f,q); return x-l-q*b; } };
int main(int c,char**v){ double T=atof(v[2]); size_t N=size_t(T*SR); B L(N),R(N),duck(N,1); auto add=[&](size_t i,double l,double r){ if(i<N){ L[i]+=l; R[i]+=r; } };
	int bars=int(ceil(T/2)); auto hz=[](double n){ return 55*pow(2,n/12); };
	const int prog[8]={0,0,3,-2,0,0,5,-4}; // A A C G A A D F
	// levels by section, in bars: intro 0-1, build, main, break, main, end
	auto lvl=[&](int b)->int{ if(b<2) return 0; if(b<4) return 1; if(b==bars/2||b==bars/2+1) return 1; if(b>=bars-2) return 3; return 2; };
	for(int b=0;b<bars;++b) for(int s=0;s<16;++s){ double t=b*2+s*.125; size_t i0=size_t(t*SR); int lv=lvl(b); bool kick=lv==2?(s==0||s==4||s==8||s==12||(b%2&&s==14)||(b%4==3&&s==11)):lv==1?(s==0||s==8):lv==3?(b==bars-2&&s==0):(b==0&&s==0)||(b==1&&s%8==0);
		if(kick) for(int i=0;i<int(.42*SR);++i){ double x=i/SR,ph=2*PI*(46*x+ (150/28.)*(1-exp(-28*x))),a=exp(-x*8)*(1-exp(-x*900)); double y=tanh(2.4*sin(ph)*a)*.72+rnd()*exp(-x*350)*.25; add(i0+i,y,y); if(i0+i<N) duck[i0+i]=min(duck[i0+i],min(1.,.22+x*3.2)); }
		bool sn=lv==2&&(s==4||s==12)||(lv==1&&b%2&&s==12)||(lv==1&&b%2&&s>=13); if(sn){ Svf f; double g=lv==2?.5:.3; for(int i=0;i<int(.3*SR);++i){ double x=i/SR,n=f.bp(rnd(),1900,.7)*exp(-x*17)*1.6+sin(2*PI*(185*x+4*(1-exp(-40*x))))*exp(-x*26)*.7; double y=tanh(n*1.7)*g; add(i0+i,y*.95,y*1.05); } }
		if(lv>=1&&lv<3){ Svf f; double g=(s%4==2?.17:s%2?.055:.09)*(lv==1?.6:1),d=s%4==2?16:55,p=s%2?.25:-.2; for(int i=0;i<int(.16*SR);++i){ double x=i/SR,y=f.hp(rnd(),7500,.8)*exp(-x*d)*g; add(i0+i,y*(1-p),y*(1+p)); } }
		if(lv==2&&(s==3||s==6||s==10||s==15)){ Svf f; for(int i=0;i<int(.18*SR);++i){ double x=i/SR,y=f.bp(sin(2*PI*410*x*(1+.3*sin(2*PI*611*x))),1100,.4)*exp(-x*30)*.13; add(i0+i,y*(s&1?1.5:.5),y*(s&1?.5:1.5)); } } }
	// bass: growling saws, 16th pattern
	{ Svf a,z; double p1=0,p2=0,p3=0,cut=200,en=0; const int pat[16]={1,0,1,1,0,1,0,1,1,0,1,0,1,1,0,2}; for(size_t i=0;i<N;++i){ double t=i/SR; int b=int(t/2),s=int(fmod(t,2)/.125); double x=fmod(t,.125); int lv=lvl(b); double n=prog[b%8]+(pat[s]==2?12:0),f=hz(n); if(lv==3) en*=.9999; else { double tg=lv==0?0:pat[s]?exp(-x*7):0; en+=(tg-en)*.01; }
		p1=fmod(p1+f/SR,1); p2=fmod(p2+f*1.007/SR,1); p3=fmod(p3+f*.5/SR,1); double o=(p1*2-1)*.5+(p2*2-1)*.5; double open=lv==1?.35+.65*fmod(t,4)/4:1; cut=180+2400*open*exp(-x*13)*(.55+.45*sin(2*PI*t/8)); double y=a.lp(o,cut,.35); y=tanh(y*3.2)*.36*en+sin(2*PI*p3)*.3*en; add(i,y*duck[i],y*duck[i]); } }
	// pads and a plucked line with echo
	{ B d(N); double ph[6]={0}; Svf l,r; double gl=0; for(size_t i=0;i<N;++i){ double t=i/SR; int b=int(t/2),lv=lvl(b); double root=prog[b%8]+24; bool mj=(b%8==2||b%8==3||b%8==7); double nt[3]={root,root+(mj?4:3),root+7}; double yl=0,yr=0; for(int k=0;k<6;++k){ double f=hz(nt[k/2])*(k&1?1.004:.996); ph[k]=fmod(ph[k]+f/SR,1); (k&1?yl:yr)+=ph[k]*2-1; } double tg=lv==0?.115:lv==1?.11:lv==3?.12:.06; gl+=(tg-gl)*.00004; double c=lv==0?300+900*min(1.,t/4):lv==1?500+1800*fmod(t,4)/4:900; double q=(lv==2?duck[i]:1)*gl; add(i,l.lp(yl,c,.8)*q,r.lp(yr,c,.8)*q); }
	  const int arp[8]={0,7,12,3,7,15,12,10}; for(int b=2;b<bars-2;++b) for(int s=0;s<16;s+=(lvl(b)==2?1:2)){ if((s*5+b*3)%7==0) continue; double f=hz(prog[b%8]+36+arp[(s+b)%8]-(prog[b%8]==3||prog[b%8]==-2||prog[b%8]==-4?(arp[(s+b)%8]==3||arp[(s+b)%8]==15?-1:0):0)); size_t i0=size_t((b*2+s*.125)*SR); for(int i=0;i<int(.3*SR);++i){ double x=i/SR,y=(sin(2*PI*f*x)+.45*sin(4*PI*f*x)*exp(-x*20)+.2*sin(6*PI*f*x)*exp(-x*30))*exp(-x*13)*(1-exp(-x*1200))*.07; if(i0+i<N) d[i0+i]+=y; } }
	  B e(N); size_t D=size_t(.375*SR); for(size_t i=0;i<N;++i){ double w=i>D?e[i-D]*.45+d[i-D]*.5:0; e[i]=w; bool side=(i/D)&1; add(i,d[i]*.9+w*(side?1.1:.4),d[i]*.9+w*(side?.4:1.1)); } }
	// risers before the drops, impacts on them
	auto hit=[&](double t,double g){ size_t i0=size_t(t*SR); Svf f; for(int i=0;i<int(2.6*SR);++i){ double x=i/SR,y=(sin(2*PI*(34*x+3*(1-exp(-9*x))))*exp(-x*1.7)*.75+f.lp(rnd(),2600*exp(-x*2.2)+120,.8)*exp(-x*2.4)*.8)*g; add(i0+i,y,y); } };
	auto rise=[&](double t,double len){ size_t i0=size_t((t-len)*SR); Svf f; for(int i=0;i<int(len*SR);++i){ double x=i/(len*SR),y=f.bp(rnd(),300+6000*x*x,.35)*x*x*.35; add(i0+i,y*(1-.4*sin(9*x)),y*(1+.4*sin(9*x))); } };
	hit(0,.8); rise(4,3); hit(4,.6); rise(8,3.6); hit(8,1); double m=(bars/2+2)*2; hit(m-4,.7); rise(m,3.6); hit(m,1); hit((bars-2)*2,1.1);
	double pk=0; for(size_t i=0;i<N;++i){ double e=min(1.,(N-i)/(1.2*SR)); L[i]=tanh(L[i]*1.15)*e; R[i]=tanh(R[i]*1.15)*e; pk=max(pk,max(fabs(L[i]),fabs(R[i]))); } vector<float> o(N*2); for(size_t i=0;i<N;++i){ o[i*2]=float(L[i]/pk*.9); o[i*2+1]=float(R[i]/pk*.9); } ofstream f(v[1],ios::binary); f.write((char*)o.data(),o.size()*4); printf("bars %d peak %.2f\n",bars,pk); }
