////////////////////////////////////////////////////////////////////////////
//	Module 		: CameraRecoil.h
//	Created 	: 26.05.2008
//	Author		: Evgeniy Sokolov
//	Description : Camera Recoil struct
////////////////////////////////////////////////////////////////////////////
#pragma once

//отдача при стрельбе
struct CameraRecoil
{
	// Структура паттернов отдачи
	struct PatternParams
	{
		float Factor;
		float FactorAgility;
		float FactorAgilityVel;
		float FactorAgilityAccel;
		float FactorAgilityCrouch;
		float FactorAgilityCrouchNoAcc;
		float Stiffness;
		float Damping;
		float Impulse;
		bool  Loop;
		float ReturnSpeed;
		bool  ReturnEnable;
		Fvector2 RandomOffsetX;
		Fvector2 RandomOffsetY;
		bool  RandomOffsetEnable;

		PatternParams() :
			Factor(0.0f),
			FactorAgility(0.0f),
			FactorAgilityVel(0.0f),
			FactorAgilityAccel(0.0f),
			FactorAgilityCrouch(0.0f),
			FactorAgilityCrouchNoAcc(0.0f),
			Stiffness(0.0f),
			Damping(0.0f),
			Impulse(0.0f),
			Loop(true),
			ReturnSpeed(0.0f),
			ReturnEnable(true),
			RandomOffsetX(0.0f, 0.0f),
			RandomOffsetY(0.0f, 0.0f),
			RandomOffsetEnable(false)
		{
		}

		IC void Reset()
		{
			Factor = 0.0f;
			FactorAgility = 0.0f;
			FactorAgilityVel = 0.0f;
			FactorAgilityAccel = 0.0f;
			FactorAgilityCrouch = 0.0f;
			FactorAgilityCrouchNoAcc = 0.0f;
			Stiffness = 0.0f;
			Damping = 0.0f;
			Impulse = 0.0f;
			Loop = true;
			ReturnSpeed = 0.0f;
			ReturnEnable = true;
			RandomOffsetX.set(0.0f, 0.0f);
			RandomOffsetY.set(0.0f, 0.0f);
			RandomOffsetEnable = false;
		}
	};

	float		RelaxSpeed;
	float		RelaxSpeed_AI;
	float		Dispersion;
	float		DispersionInc;
	float		DispersionFrac;
	float		MaxAngleVert;
	float		MaxAngleHorz;
	float		StepAngleHorz;
	bool		ReturnMode;
	bool		StopReturn;
	bool		LegacyRecoil = false;

	PatternParams	Pattern;

	CameraRecoil() :
		MaxAngleVert(EPS),
		RelaxSpeed(EPS_L),
		RelaxSpeed_AI(EPS_L),
		Dispersion(EPS),
		DispersionInc(0.0f),
		DispersionFrac(1.0f),
		MaxAngleHorz(EPS),
		StepAngleHorz(0.0f),
		ReturnMode(false),
		StopReturn(false)
	{
	}

	CameraRecoil(const CameraRecoil& clone) { Clone(clone); }

	IC void Clone(const CameraRecoil& clone)
	{
		// *this = clone;
		RelaxSpeed = clone.RelaxSpeed;
		RelaxSpeed_AI = clone.RelaxSpeed_AI;
		Dispersion = clone.Dispersion;
		DispersionInc = clone.DispersionInc;
		DispersionFrac = clone.DispersionFrac;
		MaxAngleVert = clone.MaxAngleVert;
		MaxAngleHorz = clone.MaxAngleHorz;
		StepAngleHorz = clone.StepAngleHorz;

		ReturnMode = clone.ReturnMode;
		StopReturn = clone.StopReturn;
		LegacyRecoil = clone.LegacyRecoil;

		Pattern = clone.Pattern;

		VERIFY(!fis_zero(RelaxSpeed));
		VERIFY(!fis_zero(RelaxSpeed_AI));
		VERIFY(!fis_zero(MaxAngleVert));
		VERIFY(!fis_zero(MaxAngleHorz));
	}


	IC void Reset()
	{
		RelaxSpeed = EPS_L;
		RelaxSpeed_AI = EPS_L;
		Dispersion = EPS;
		DispersionInc = 0.0f;
		DispersionFrac = 1.0f;
		MaxAngleVert = EPS;
		MaxAngleHorz = EPS;
		StepAngleHorz = 0.0f;
		ReturnMode = false;
		StopReturn = false;
		LegacyRecoil = false;

		// Сбрасываем параметры паттерна
		Pattern.Reset();

		// Проверки
		VERIFY(!fis_zero(RelaxSpeed));
		VERIFY(!fis_zero(RelaxSpeed_AI));
		VERIFY(!fis_zero(MaxAngleVert));
		VERIFY(!fis_zero(MaxAngleHorz));
	}
};

// [GW compat] Climb-and-control recoil for the player's weapons (configs\gw_recoil.ltx, console: gw_recoil 0 - STCoP, 1 - normal, 2 - soft, 3 - hard).
// Angles are radians, distances are metres in HUD space.
struct SGwRecoil
{
	bool	Valid = false;
	float	KickAdsMax = 1.f;		// how far the weapon may come to the eye while aiming, metres
	float	Style = 1.f;			// strength in the "by weapon" mode
	float	Vert = 0.f;				// muzzle climb per shot
	float	Horz = 0.f;				// amplitude of the sideways drift per shot
	float	Bias = 0.f;				// constant sideways pull, share of Horz
	float	Period = 14.f;			// shots in one left-right swing
	float	Phase = 0.f;
	float	FirstShot = 1.f;		// factor of the first shot
	float	RampFrom = 1.f;			// factor of the second shot, grows to 1 by RampShots
	float	RampShots = 6.f;
	float	Random = 0.1f;			// random share of each shot
	float	Recover = 0.f;			// share of the climb given back after the burst
	float	RecoverSpeed = 6.f;
	float	Stiffness = 1200.f;
	float	Damping = 55.f;
	float	Impulse = 18.f;
	float	Hip = 1.f, Crouch = 1.f, CrouchLow = 1.f, Move = 0.f;
	float	AdsSpread = 1.f;		// factor of the weapon's own bullet spread while aiming
	float	RandomHorz = 0.2f;
	Fvector	Punch = { 0.f, 0.f, 0.f };	// camera shake per shot: pitch, yaw, roll
	float	PunchFov = 0.f;				// share of the FOV
	float	PunchStiffness = 900.f, PunchDamping = 24.f;
	float	KickBack = 0.f, KickUp = 0.f, KickSide = 0.f, KickRoll = 0.f;	// weapon model
	float	KickAds = 1.f, KickAdsRot = 1.f;
	float	KickStiffness = 800.f, KickDamping = 48.f;

	void	Load(const char* section);
	void	Step(int shot, CRandom& rnd, float& x, float& y) const;
};

extern int g_gw_recoil;
extern int g_gw_reticle_dot, g_gw_reticle_holo;
extern int g_gw_log_hud;		// 1 - log where the model of the weapon is relative to the eye, once
extern int g_gw_scope_view;		// 1 - the sight itself is on screen while aiming with optics, 0 - a picture over the whole screen
extern float g_gw_scope_fov;
extern int g_gw_reticle_x3, g_gw_reticle_x4;
extern int g_gw_fast_aim;		// 1 - quick aiming without sway and lag, 0 - as in STCoP
float GwRecoilStrength(const SGwRecoil& recoil);
