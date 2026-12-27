// [GW] Parkour on a key of its own: step over, vault, climb up a ledge.
// The climb (camera path, hands, their timing) follows "Ledge Climbing | Mantling" by demonized for Anomaly,
// Copyright (c) 2023 demonized, MIT licence (configs\gw_parkour_license.txt). The search of a ledge, low obstacles and vaults are ours.
#include "StdAfx.h"
#include "Actor.h"
#include "ActorCondition.h"
#include "Inventory.h"
#include "CustomOutfit.h"
#include "ActorHelmet.h"
#include "HudAnimatorManager.h"
#include "player_hud.h"
#include "CharacterPhysicsSupport.h"
#include "PHMovementControl.h"
#include "Level.h"
#include "../xrEngine/CameraBase.h"
#include "../xrEngine/gamemtllib.h"
#include "../xrEngine/xr_collide_form.h"
#include "GwParkourData.h"

extern bool m_AnimatorForceHideItems;

namespace
{
	constexpr float Reach = 1.3f;		// how far a ledge may be
	constexpr float LowMin = 0.45f;		// lower than that the player just walks up
	constexpr float HandsFrom = 1.4f;	// higher: with both hands
	constexpr float HighMax = 2.55f;
	constexpr float PathTime = 86.f / 60.f;

	struct SPick { collide::rq_result R; CObject* Skip; bool Alive; };

	bool PickCallback(collide::rq_result& Result, void* Param)
	{
		SPick* P = (SPick*)Param;
		if (Result.O)
		{
			if (Result.O == P->Skip)
				return true;
			P->Alive = Result.O->cast_entity_alive() != nullptr;
		}
		else
		{
			const CDB::TRI& T = Level().ObjectSpace.GetStaticTris()[Result.element];
			const SGameMtl* M = GMLib.GetMaterialByIdx(T.material);
			if (M && M->Flags.is(SGameMtl::flPassable))
				return true;
		}
		P->R = Result;
		return false;
	}

	// true: something solid within the range
	bool Pick(const Fvector& From, const Fvector& Dir, float Range, CObject* Skip, float* Dist = nullptr, bool* Alive = nullptr, float* NormalY = nullptr)
	{
		SPick P;
		P.R.set(nullptr, Range, -1);
		P.Skip = Skip;
		P.Alive = false;
		static collide::rq_results Results;
		collide::ray_defs Ray(From, Dir, Range, CDB::OPT_FULL_TEST, collide::rqtBoth);
		Level().ObjectSpace.RayQuery(Results, Ray, PickCallback, &P, nullptr, Skip);
		const bool Hit = P.R.element >= 0 || P.R.O;
		if (Dist) *Dist = P.R.range;
		if (Alive) *Alive = P.Alive;
		if (NormalY)
		{
			*NormalY = 1.f;
			if (Hit && !P.R.O)
			{
				const CDB::TRI& T = Level().ObjectSpace.GetStaticTris()[P.R.element];
				const auto& V = Level().ObjectSpace.GetStaticVerts();
				Fvector N;
				N.mknormal(V[T.verts[0]], V[T.verts[1]], V[T.verts[2]]);
				*NormalY = std::abs(N.y);
			}
		}
		return Hit;
	}

	float Smooth(float t) { clamp(t, 0.f, 1.f); return t < 0.5f ? 2.f * t * t : 1.f - 2.f * (1.f - t) * (1.f - t); }

	Fvector Bezier(const Fvector* P, float t)
	{
		const float q = 1.f - t;
		Fvector R;
		R.mul(P[0], q * q * q);
		R.mad(P[1], 3.f * q * q * t);
		R.mad(P[2], 3.f * q * t * t);
		R.mad(P[3], t * t * t);
		return R;
	}

	const Fvector Up = { 0.f, 1.f, 0.f }, Down = { 0.f, -1.f, 0.f };
}

bool CActor::GwParkourFind(SGwLedge& L, const Fvector& Feet, const Fvector& Fwd, float Eye)
{
	float Free = HighMax + 0.4f - Eye;
	const Fvector Head = { Feet.x, Feet.y + Eye, Feet.z };
	if (float D; Pick(Head, Up, Free, this, &D))
		Free = D - 0.05f;
	const float Top = Eye + Free;	// under a roof only what is below it

	// where to look down: every 5 cm, and right behind each face in front (a fence is thinner than a step)
	float Steps[64];
	u32 Count = 0;
	for (float S = 0.15f; S <= Reach; S += 0.05f)
		Steps[Count++] = S;
	for (float H = LowMin; H < HighMax; H += 0.15f)
	{
		const Fvector P = { Feet.x, Feet.y + H, Feet.z };
		if (float D; Pick(P, Fwd, Reach, this, &D))
		{
			Steps[Count++] = D + 0.012f;
			Steps[Count++] = D + 0.03f;
		}
	}
	std::sort(Steps, Steps + Count);

	float Last = -1000.f;
	for (u32 i = 0; i < Count; ++i)
	{
		const float S = Steps[i];
		Fvector P;
		P.mad(Feet, Fwd, S);
		P.y = Feet.y + Top;
		float D, Ny;
		bool Alive;
		if (!Pick(P, Down, Top - LowMin, this, &D, &Alive, &Ny))
			continue;
		if (Alive)
			return false;
		const float Y = P.y - D;
		if (Ny < 0.78f || Y - Feet.y > HighMax || std::abs(Y - Last) < 0.06f)
			continue;
		Last = Y;
		if (GwParkourTry(L, Feet, Fwd, Y, S, Feet.y + Top))
			return true;
	}
	return false;
}

u32 GwParkourWhy[8] = {}; // tests: tried, no way over the edge, low roof, a post, narrow

bool CActor::GwParkourTry(SGwLedge& L, const Fvector& Feet, const Fvector& Fwd, float Y, float Edge, float Top)
{
	++GwParkourWhy[0];
	// the way there: over the edge, at the height of the knees and of the waist
	for (float H : { 0.12f, 0.6f })
	{
		Fvector P = { Feet.x, Y + H, Feet.z };
		if (P.y > Top || Pick(P, Fwd, Edge + 0.35f, this))
			return ++GwParkourWhy[1], false;
	}
	// the face of the wall, exactly
	Fvector P = { Feet.x, Y - 0.1f, Feet.z };
	if (float D; Pick(P, Fwd, Edge + 0.1f, this, &D))
		Edge = std::min(Edge, D);

	L.Height = Y - Feet.y;
	L.Wall.mad(Feet, Fwd, Edge);
	L.Wall.y = Y;

	// wide enough for both hands: not a post
	Fvector Side;
	Side.crossproduct(Up, Fwd);
	for (float X : { -0.2f, 0.2f })
	{
		bool Any = false;
		for (float In : { 0.015f, 0.035f, 0.07f })
		{
			Fvector Q;
			Q.mad(L.Wall, Fwd, In);
			Q.mad(Side, X);
			Q.y += 0.3f;
			Any = Any || Pick(Q, Down, 0.6f, this);
		}
		if (!Any)
			return ++GwParkourWhy[3], false;
	}

	// how deep it is
	float Depth = 0.1f;
	for (; Depth < 0.75f; Depth += 0.05f)
	{
		Fvector Q;
		Q.mad(L.Wall, Fwd, Depth);
		Q.y += 0.1f;
		if (!Pick(Q, Down, 0.45f, this))
			break;
	}
	L.Vault = false;
	float In = 0.35f;
	if (Depth < 0.75f)
	{
		In = std::max(0.05f, Depth * 0.5f);
		// a fence or a low wall: over it at once, if there is ground behind and room to land
		Fvector Q;
		Q.mad(L.Wall, Fwd, Depth + 0.45f);
		Q.y += 0.6f;
		float D;
		Fvector W = { L.Wall.x, Y + 0.6f, L.Wall.z };
		if ((L.Height < HandsFrom || Depth < 0.35f) && !Pick(W, Fwd, Depth + 0.8f, this) && Pick(Q, Down, 3.6f, this, &D) && D > 0.9f)
		{
			L.Vault = true;
			In = Depth + 0.45f;
		}
	}
	L.To.mad(L.Wall, Fwd, In);
	L.To.y = Y;

	// room to stand there, or at least to crouch
	Fvector Q = { L.To.x, Y + 0.15f, L.To.z };
	float Room = 1.8f;
	if (Pick(Q, Up, 1.7f, this, &Room))
		Room += 0.15f;
	else
		Room = 1.85f;
	if (Room < 1.25f)
		return ++GwParkourWhy[2], false;
	L.Crouch = Room < 1.84f;
	float A = 0.4f, B = 0.4f;
	Q.y = Y + 0.6f;
	Pick(Q, Side, 0.4f, this, &A);
	Side.invert();
	Pick(Q, Side, 0.4f, this, &B);
	if (A + B <= 0.55f)
		return ++GwParkourWhy[4], false;
	return true;
}

void CActor::GwParkourPress()
{
	m_gw_parkour_try = Device.dwTimeGlobal + 350;	// a little early in a run is fine
	GwParkourStart();
}

bool CActor::GwParkourStart()
{
	if (m_gw_climb.Active || !g_Alive() || m_holder || (mstate_real & (mcClimb | mcProne)) || cam_active != eacFirstEye || !IsGameTypeSingle() || !CanMove() || inventory_disabled())
		return false;
	if (conditions().GetPower() < 0.08f)
		return false;

	CCameraBase* Cam = cam_FirstEye();
	Fvector Fwd = Cam->vDirection;
	Fwd.y = 0.f;
	if (Fwd.magnitude() < 0.05f)
		return false;
	Fwd.normalize();
	const float Eye = CurrentHeight > 0.f ? CurrentHeight : CameraHeight();

	SGwLedge L;
	bool Found = false;
	const float Look = Fwd.getH();
	for (float Turn : { 0.f, 0.22f, -0.22f })	// not exactly at it is fine
	{
		Fwd.setHP(Look + Turn, 0.f);
		if (Found = GwParkourFind(L, Position(), Fwd, Eye); Found)
			break;
	}
	if (!Found)
		return false;
	const bool Hands = L.Height > HandsFrom;
	if (Hands && HudAnimator() && HudAnimator()->IsAnyAnimatorActive())
		return false;	// busy with a medkit and the like

	SGwClimb& C = m_gw_climb;
	C = SGwClimb();
	C.Active = true;
	C.Hands = Hands;
	C.L = L;
	C.Fwd = Fwd;
	C.Eye = Eye;
	C.H = Look;
	C.P = Cam->vDirection.getP();

	// heavier and more tired = slower, up to a third
	const float MaxWeight = std::max(60.f, MaxCarryWeight());
	const float Load = clampr((inventory().TotalWeight() / MaxWeight - 0.5f) * 2.f, 0.f, 1.f);
	const float Speed = (1.f - 0.33f * Load) * (0.87f + 0.13f * std::min(1.f, conditions().GetPower() / 0.66f));
	C.Speed = 1.1f * Speed;
	C.Time = Hands ? PathTime / C.Speed : (0.34f + 0.16f * L.Height + (L.Vault ? 0.08f : 0.f)) / Speed;
	C.Power = (Hands ? 0.1f + 0.3f * Load : 0.04f + 0.1f * Load) / C.Time;

	if (mstate_wishful & mcCrouch && !L.Crouch)
		mstate_wishful &= ~mcCrouch;

	character_physics_support()->movement()->SetNonInteractive(true);
	C.From = Position();

	const Fvector A = C.From, T = L.To;
	C.Way[0] = A;
	if (Hands)
	{
		C.Way[1].set(L.Wall.x, A.y, L.Wall.z);
		C.Way[2].set(A.x + (T.x - A.x) * 0.25f, L.Wall.y + 0.15f, A.z + (T.z - A.z) * 0.25f);
	}
	else
	{
		C.Way[1].set(A.x + (T.x - A.x) * 0.15f, A.y + L.Height * 0.95f, A.z + (T.z - A.z) * 0.15f);
		C.Way[2].set(A.x + (T.x - A.x) * 0.6f, T.y + 0.2f, A.z + (T.z - A.z) * 0.6f);
	}
	C.Way[3].set(T.x, T.y + 0.05f, T.z);

	if (Hands && HudAnimator() && pSettings->section_exist("gw_parkour_climb"))
	{
		C.HideWas = m_AnimatorForceHideItems;
		m_AnimatorForceHideItems = true;
		C.Animator = true;
		HudAnimator()->ItemAnimator()->SetSpeed(C.Speed * 0.78f);
		HudAnimator()->ItemAnimator()->StartAnimator("gw_parkour_climb");
	}

	if (!m_gw_parkour_sounds_loaded && pSettings->section_exist("gw_parkour_climb"))
	{
		m_gw_parkour_sounds_loaded = true;
		for (const char* S : { "snd_naked", "snd_light", "snd_medium", "snd_heavy", "snd_exo", "snd_grunt", "snd_grunt_mask" })
			m_gw_parkour_sounds.LoadSound("gw_parkour_climb", S, S, true);
	}
	const char* Cloth = "snd_naked";
	bool Mask = inventory().ItemFromSlot(HELMET_SLOT) != nullptr;
	if (CCustomOutfit* Outfit = GetOutfit())
	{
		const float W = Outfit->Weight();
		Cloth = W < 5.f ? "snd_light" : W < 11.f ? "snd_medium" : W < 20.f ? "snd_heavy" : "snd_exo";
		Mask |= !Outfit->bIsHelmetAvaliable;
	}
	if (m_gw_parkour_sounds_loaded)
		m_gw_parkour_sounds.PlaySound(Cloth, Position(), this, true);
	if (Hands && ::Random.randF() < 0.5f)
		C.Grunt = Mask ? "snd_grunt_mask" : "snd_grunt";
	m_gw_parkour_try = 0;
	return true;
}

void CActor::GwParkourUpdate(float dt)
{
	SGwClimb& C = m_gw_climb;
	if (!C.Active)
	{
		if (m_gw_parkour_try > Device.dwTimeGlobal)
			GwParkourStart();
		if (!C.Active)
			return;
	}
	if (!g_Alive() || m_holder)
	{
		GwParkourStop();
		return;
	}

	C.t += std::min(dt, 0.05f);	// a long frame must not swallow the climb
	const float k = std::min(1.f, C.t / C.Time);
	Fvector Feet = Bezier(C.Way, C.Hands ? Smooth(k) : k * (2.f - k) * 0.6f + k * 0.4f);
	C.Cam.set(Feet.x, Feet.y + C.Eye, Feet.z);
	C.CamH = C.H;
	C.CamP = C.P;
	C.CamB = 0.f;

	if (C.Hands)
	{
		const float t = std::min(C.t * C.Speed, PathTime);
		const float f = t * 60.f;
		const u32 i = std::min(85u, u32(f));
		float V[6];
		for (u32 n = 0; n < 6; ++n)
			V[n] = GwClimbPath[i][n] + (GwClimbPath[i + 1][n] - GwClimbPath[i][n]) * std::min(1.f, f - float(i));

		// where the hands hold the edge
		Fvector Body, Hang, Right;
		Body.mad(C.L.Wall, C.Fwd, -0.037f);
		Body.y += -0.024f - C.Eye;
		Hang.mad(Body, C.Fwd, -0.4f);
		Hang.y += C.Eye - 0.5f + V[1];
		Right.crossproduct(Up, C.Fwd);
		Hang.mad(Right, V[0]);
		Hang.mad(C.Fwd, V[2]);

		const float In = Smooth(t / (26.f / 60.f)), Out = Smooth((t - 50.f / 60.f) / (PathTime - 50.f / 60.f)), Turn = Smooth((t - 26.f / 60.f) / (24.f / 60.f));
		const Fvector Proc = C.Cam;
		Fvector Cam;
		Cam.lerp(Proc, Hang, In);
		Fvector Pos = { Cam.x, Cam.y - C.Eye - 0.1f, Cam.z };
		Pos.lerp(Fvector(Pos), Body, In);
		Pos.lerp(Fvector(Pos), Feet, Out);
		Cam.lerp(Fvector(Cam), Proc, Out);
		C.Cam = Cam;
		Feet = Pos;

		auto PitchTo = [&](float x, float y, float z)
		{
			Fvector D = { x - Cam.x, y - Cam.y, z - Cam.z };
			const float Len = D.magnitude();
			return Len > 0.05f ? D.div(Len).getP() : 0.f;
		};
		float P = C.P + (PitchTo(C.L.Wall.x, C.L.Wall.y, C.L.Wall.z) - C.P) * In;
		P += (PitchTo(C.L.To.x, C.L.To.y, C.L.To.z) / 4.f - P) * Turn;
		C.CamH = C.H + V[3] * 0.5f * (1.f - Out);
		C.CamP = (P + V[4] * 0.5f) * (1.f - Out);
		C.CamB = V[5] * 0.5f * (1.f - Out);
		if (C.Grunt && t > 26.f / 60.f)
		{
			m_gw_parkour_sounds.PlaySound(C.Grunt, Position(), this, true);
			C.Grunt = nullptr;
		}
	}
	else
	{
		// a dip and a slight roll, as if over a hand
		const float s = std::sin(k * PI);
		C.Cam.y -= s * (C.L.Vault ? 0.22f : 0.14f);
		C.CamB = s * (C.L.Vault ? 0.07f : 0.035f);
		C.CamP = C.P * (1.f - 0.4f * Smooth(k)) - s * 0.06f;
	}

	conditions().SetPower(conditions().GetPower() - C.Power * dt);

	Position().set(Feet);
	CPHMovementControl* Move = character_physics_support()->movement();
	Move->SetPosition(Feet);
	Move->SetVelocity(Fvector().set(0.f, 0.f, 0.f));

	if (k >= 1.f)
		GwParkourStop();
}

void CActor::GwParkourStop()
{
	SGwClimb& C = m_gw_climb;
	if (!C.Active)
		return;
	C.Active = false;
	if (C.Animator)
	{
		m_AnimatorForceHideItems = C.HideWas;
		if (HudAnimator() && HudAnimator()->ItemAnimator()->GetSection() == shared_str("gw_parkour_climb"))
			HudAnimator()->ItemAnimator()->Finish();
	}
	CPHMovementControl* Move = character_physics_support()->movement();
	Move->SetNonInteractive(false);
	if (!g_Alive())
		return;
	if (C.L.Crouch)
	{
		mstate_wishful |= mcCrouch;
		mstate_real |= mcCrouch;
		Move->ActivateBox(1, true);
	}
	Move->SetPosition(Position());
	Move->EnableCharacter();	// it was put to sleep, and would hang in the air until the first step
	Fvector V;
	V.mul(C.Fwd, C.L.Vault ? 2.5f : 0.6f);
	Move->SetVelocity(V);
	CCameraBase* Cam = cam_FirstEye();
	Cam->yaw = -C.CamH;
	Cam->pitch = -C.CamP;
}

// returns false when the camera is an ordinary one
bool CActor::GwParkourCamera(Fvector& Point, Fvector& Angle)
{
	const SGwClimb& C = m_gw_climb;
	if (!C.Active || cam_active != eacFirstEye)
		return false;
	Point = C.Cam;
	Angle.set(0.f, 0.f, C.CamB);
	CCameraBase* Cam = cam_FirstEye();
	Cam->yaw = -C.CamH;
	Cam->pitch = -C.CamP;
	return true;
}
