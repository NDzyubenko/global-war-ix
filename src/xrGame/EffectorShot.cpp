// EffectorShot.cpp: implementation of the CCameraShotEffector class.
//
//////////////////////////////////////////////////////////////////////

#include "StdAfx.h"
#include "EffectorShot.h"
#include "Weapon.h"

//-----------------------------------------------------------------------------
// Weapon shot effector
//-----------------------------------------------------------------------------

static constexpr float FIXED_STEP = 0.006f;
static constexpr float PATTERN_MAX_STEP_X = 0.5f;   // Максимальный финальный шаг
static constexpr float PATTERN_MAX_STEP_Y = 0.5f;   // Максимальный финальный шаг
static constexpr float MAX_PATTERN_VELOCITY_VERT = 7.5f;   // Максимальная вертикальная скорость
static constexpr float MAX_PATTERN_VELOCITY_HORZ = 7.5f;   // Максимальная горизонтальная скорость

CWeaponShotEffector::CWeaponShotEffector()
{
	Reset();
}

void CWeaponShotEffector::Initialize(const CameraRecoil& cam_recoil)
{
	current_recoil.Clone(cam_recoil);
	Reset();
}

void CWeaponShotEffector::Reset()
{
	m_angle_vert = 0.0f;
	m_angle_horz = 0.0f;

	m_target_angle_vert = 0.0f;
	m_target_angle_horz = 0.0f;
	m_velocity_vert = 0.0f;
	m_velocity_horz = 0.0f;
	m_return_target_vert = 0.0f;   
	m_return_target_horz = 0.0f;    

	current_recoil.Reset();

	m_prev_angle_vert = 0.0f;
	m_prev_angle_horz = 0.0f;

	m_delta_vert = 0.0f;
	m_delta_horz = 0.0f;

	m_LastSeed = 0;
	m_actived = false;
	m_using_pattern = false;
	m_gw = false;
	m_gw_track = false;
	m_gw_recovering = false;
	m_shot_end = true;

	// Сбрасываем накопленное время
	m_accumulated_time = 0.0f;
}


void CWeaponShotEffector::Shot(CWeapon* weapon)
{
	R_ASSERT(weapon);
	m_shot_numer = weapon->ShotsFired() - 1;
	if (m_shot_numer <= 0)
	{
		m_shot_numer = 0;
		Reset();
	}

	current_recoil = weapon->IsZoomed() ? weapon->zoom_cam_recoil : weapon->cam_recoil;

	if (weapon->GwRecoilActive())
	{
		GwShot(weapon);
		return;
	}
	m_gw = false;

	// Получаем паттерн отдачи от оружия
	float pattern_x = 0.0f;
	float pattern_y = 0.0f;

	if (weapon->GetCurrentRecoilPattern(pattern_x, pattern_y))
	{
		// Используем паттернную систему
		m_using_pattern = true;

		float addon_factor = weapon->GetAddonRecoil();
		clamp(addon_factor, 0.01f, addon_factor);

		float agility_factor = Actor()->GetAgility();
		clamp(agility_factor, 0.01f, agility_factor);

		float pattern_factor = current_recoil.Pattern.Factor;
		clamp(pattern_factor, 0.01f, pattern_factor);

		float final_factor = pattern_factor * addon_factor * agility_factor;
		clamp(final_factor, 0.001f, final_factor);

		float final_x = pattern_x * final_factor * weapon->m_gw_mods.Horz;
		float final_y = pattern_y * final_factor * weapon->m_gw_mods.Vert;

		// Ограничиваем максимальное смещение за один выстрел
		clamp(final_x, -PATTERN_MAX_STEP_X, PATTERN_MAX_STEP_X);
		clamp(final_y, -PATTERN_MAX_STEP_Y, PATTERN_MAX_STEP_Y);


//		Msg("Recoil: final_factor=%.3f [pattern=%.3f * addon=%.3f * agility=%.3f] → final_offset=(%.3f, %.3f)",
//			final_factor, pattern_factor, addon_factor, agility_factor, final_x, final_y);

		// Используем значения из паттерна
		ShotFromPattern(final_x, final_y);
	}
	else
	{
		// Используем СТАРУЮ ЛОГИКУ
		m_using_pattern = false;
		float angle = current_recoil.Dispersion * weapon->cur_silencer_koef.cam_dispersion;
		angle += current_recoil.DispersionInc * weapon->cur_silencer_koef.cam_disper_inc * (float)m_shot_numer;

		Shot2Legacy(angle * weapon->m_gw_mods.Vert);
	}
}

// [GW compat] The view climbs with every shot and mostly stays there: the player pulls it back down.
void CWeaponShotEffector::GwShot(CWeapon* weapon)
{
	const SGwRecoil& R = weapon->m_gw_recoil;
	const float k = weapon->GwRecoilFactor();
	float x, y;
	R.Step(m_shot_numer, m_Random, x, y);
	x *= k * weapon->m_gw_mods.Horz;
	y *= k * weapon->m_gw_mods.Vert;

	current_recoil.Pattern.Stiffness = R.Stiffness;
	current_recoil.Pattern.Damping = R.Damping;
	m_gw_recover = std::min(0.9f, R.Recover * weapon->m_gw_mods.Recover);
	m_gw_recover_speed = R.RecoverSpeed;

	m_target_angle_vert += y;
	m_target_angle_horz += x;
	m_velocity_vert += y * R.Impulse;
	m_velocity_horz += x * R.Impulse;

	// the shake swings past zero and dies out: a burst never settles into a steady picture
	m_gw_punch_k = R.PunchStiffness;
	m_gw_punch_d = R.PunchDamping;
	const float speed = std::sqrt(R.PunchStiffness) * 1.6f * GwRecoilStrength(R) * weapon->m_gw_mods.Shake;
	m_gw_punch_vel.x += R.Punch.x * m_Random.randF(0.7f, 1.3f) * speed;
	m_gw_punch_vel.y += R.Punch.y * m_Random.randF(-1.f, 1.f) * speed;
	m_gw_punch_vel.z += R.Punch.z * (m_Random.randI(2) ? 1.f : -1.f) * m_Random.randF(0.6f, 1.2f) * speed;
	m_gw_punch_vel.w += R.PunchFov * speed;

	m_gw = true;
	m_gw_recovering = false;
	m_using_pattern = false;
	m_actived = true;
	m_shot_end = false;

	weapon->GwKick(m_Random);
}

void CWeaponShotEffector::GwUpdate(float dt)
{
	if (m_gw_recovering)
	{
		const float k = std::min(1.f, m_gw_recover_speed * dt);
		m_target_angle_vert += (m_return_target_vert - m_target_angle_vert) * k;
		m_target_angle_horz += (m_return_target_horz - m_target_angle_horz) * k;
	}

	const float stiffness = current_recoil.Pattern.Stiffness, damping = current_recoil.Pattern.Damping;
	SpringPhysics(dt, stiffness, damping);
	float shake = 0.f;
	for (float Fvector4::* c : { &Fvector4::x, &Fvector4::y, &Fvector4::z, &Fvector4::w })
	{
		float& pos = m_gw_punch.*c;
		float& vel = m_gw_punch_vel.*c;
		vel += (-pos * m_gw_punch_k - vel * m_gw_punch_d) * dt;
		pos += vel * dt;
		shake += std::abs(pos) * 30.f + std::abs(vel);
	}

	if (m_gw_recovering &&
		std::abs(m_angle_vert - m_return_target_vert) + std::abs(m_angle_horz - m_return_target_horz) < 0.0002f &&
		std::abs(m_velocity_vert) + std::abs(m_velocity_horz) < 0.002f && shake < 0.01f)
	{
		m_gw_punch.set(0.f, 0.f, 0.f, 0.f);
		m_gw_punch_vel.set(0.f, 0.f, 0.f, 0.f);
		m_actived = false;
	}
}

void CWeaponShotEffector::ShotFromPattern(float pattern_x, float pattern_y)
{
	// Сохраняем текущую позицию как предпоследнюю (куда будем возвращаться)
	m_return_target_vert = m_target_angle_vert;
	m_return_target_horz = m_target_angle_horz;

	// Вычисляем новую позицию последнего выстрела
	float new_target_vert = m_target_angle_vert + pattern_y;
	float new_target_horz = m_target_angle_horz + pattern_x;

	// Добавляем мгновенную скорость для резкого начала отдачи
	// Скорость направляем к новой цели
	m_velocity_vert += (new_target_vert - m_target_angle_vert) * current_recoil.Pattern.Impulse;
	m_velocity_horz += (new_target_horz - m_target_angle_horz) * current_recoil.Pattern.Impulse;

	clamp(m_velocity_vert, -MAX_PATTERN_VELOCITY_VERT, MAX_PATTERN_VELOCITY_VERT);
	clamp(m_velocity_horz, -MAX_PATTERN_VELOCITY_HORZ, MAX_PATTERN_VELOCITY_HORZ);

	// Обновляем целевые углы (позиция последнего выстрела)
	m_target_angle_vert = new_target_vert;
	m_target_angle_horz = new_target_horz;

	//	Msg("Recoil impulse: vert=%.3f (vel=%.3f), horz=%.3f (vel=%.3f), new_target_vert=%.3f, new_target_horz=%.3f",
	//	pattern_y, pattern_y * current_recoil.Pattern.Impulse,
	//	pattern_x, pattern_x * current_recoil.Pattern.Impulse,
	//		new_target_vert, new_target_horz);
	//Msg("(m_velocity_vert) %.3f || %.3f (m_velocity_horz)", m_velocity_vert, m_velocity_horz);
	m_actived = true;
	m_shot_end = false;
}

void CWeaponShotEffector::Shot2Legacy(float angle)
{
	float VerticalImpulse = angle * (current_recoil.DispersionFrac + m_Random.randF(-1.0f, 1.0f) * (1.0f - current_recoil.DispersionFrac));
	if (current_recoil.LegacyRecoil)
	{
		VerticalImpulse *= 2.0f;
	}
	m_angle_vert += VerticalImpulse;

	clamp(m_angle_vert, -current_recoil.MaxAngleVert, current_recoil.MaxAngleVert);
	if (fis_zero(m_angle_vert - current_recoil.MaxAngleVert))
	{
		m_angle_vert *= m_Random.randF(0.96f, 1.04f);
	}

	float rdm = m_Random.randF(-1.0f, 1.0f);
	m_angle_horz += (m_angle_vert / current_recoil.MaxAngleVert) * rdm * current_recoil.StepAngleHorz;

	clamp(m_angle_horz, -current_recoil.MaxAngleHorz, current_recoil.MaxAngleHorz);

	m_actived = true;
	m_shot_end = false;
}

void CWeaponShotEffector::SpringPhysics(float dt, float spring_stiffness, float damping)
{
	// Физика пружины для вертикальной оси
	float acceleration_vert = (m_target_angle_vert - m_angle_vert) * spring_stiffness;
	acceleration_vert -= m_velocity_vert * damping;
	m_velocity_vert += acceleration_vert * dt;
	m_angle_vert += m_velocity_vert * dt;

	// Физика пружины для горизонтальной оси
	float acceleration_horz = (m_target_angle_horz - m_angle_horz) * spring_stiffness;
	acceleration_horz -= m_velocity_horz * damping;
	m_velocity_horz += acceleration_horz * dt;
	m_angle_horz += m_velocity_horz * dt;
}

void CWeaponShotEffector::UpdateSpringRecoil(float dt)
{
	if (!m_using_pattern) return;

	if (m_shot_end && current_recoil.Pattern.ReturnEnable)
	{
		float return_speed = current_recoil.Pattern.ReturnSpeed * dt;
		clamp(return_speed, 0.0f, 1.0f);

		// Возвращаем m_target_angle к позиции предпоследнего выстрела
		m_target_angle_vert = m_target_angle_vert * (1.0f - return_speed) + m_return_target_vert * return_speed;
		m_target_angle_horz = m_target_angle_horz * (1.0f - return_speed) + m_return_target_horz * return_speed;
	}

	// Всегда применяем физику пружины
	SpringPhysics(dt, current_recoil.Pattern.Stiffness, current_recoil.Pattern.Damping);

	// Проверяем, достаточно ли мы близки к цели И скорость достаточно мала
	bool is_near_target = std::abs(m_angle_vert - m_target_angle_vert) < 0.005f &&
		std::abs(m_angle_horz - m_target_angle_horz) < 0.005f;

	bool is_slow = std::abs(m_velocity_vert) < 0.01f &&
		std::abs(m_velocity_horz) < 0.01f;

	if (is_near_target && is_slow)
	{
		// Плавно "приклеиваем" к цели через интерполяцию
		float blend = std::min(1.0f, dt ); 
		m_angle_vert = m_angle_vert * (1.0f - blend) + m_target_angle_vert * blend;
		m_angle_horz = m_angle_horz * (1.0f - blend) + m_target_angle_horz * blend;
		m_velocity_vert = 0.0f;
		m_velocity_horz = 0.0f;

		// Если вернулись к предпоследней позиции И выстрелы кончились
		if (m_shot_end &&
			std::abs(m_angle_vert - m_return_target_vert) < 0.001f &&
			std::abs(m_angle_horz - m_return_target_horz) < 0.001f)
		{
			m_actived = false;
		}
	}
}

void CWeaponShotEffector::Relax(float dt)
{
	float time_to_relax = std::abs(m_angle_vert) / current_recoil.RelaxSpeed;
	float relax_speed_horz = (fis_zero(time_to_relax)) ? 0.0f : std::abs(m_angle_horz) / time_to_relax;

	if (m_angle_horz >= 0.0f)
	{
		m_angle_horz -= relax_speed_horz * dt;
	}
	else
	{
		m_angle_horz += relax_speed_horz * dt;
	}

	if (m_angle_vert >= 0.0f)
	{
		m_angle_vert -= current_recoil.RelaxSpeed * dt;
		if (m_angle_vert < 0.0f)
		{
			m_angle_vert = 0.0f;
			m_actived = false;
		}
	}
	else
	{
		m_angle_vert += current_recoil.RelaxSpeed * dt;
		if (m_angle_vert > 0.0f)
		{
			m_angle_vert = 0.0f;
			m_actived = false;
		}
	}
}

void CWeaponShotEffector::Update()
{
	// Общая логика получения дельты времени для фиксированного шага
	float dt = Device.fTimeDelta;

	m_accumulated_time += dt;
	if (m_accumulated_time > 0.1f)
		m_accumulated_time = 0.1f;

	while (m_accumulated_time >= FIXED_STEP)
	{
		if (m_gw)
		{
			GwUpdate(FIXED_STEP);
		}
		else if (m_using_pattern)
		{
			// Паттернная система
			UpdateSpringRecoil(FIXED_STEP);
		}
		else
		{
			if (m_actived && current_recoil.ReturnMode)
			{
				if (m_shot_end)
					Relax(FIXED_STEP);
			}

			if (!current_recoil.ReturnMode && m_shot_end)
			{
				m_actived = false;
			}
		}
		m_accumulated_time -= FIXED_STEP;
	}

		// Общие вычисления дельт
	m_delta_vert = m_angle_vert - m_prev_angle_vert;
	m_delta_horz = m_angle_horz - m_prev_angle_horz;
	m_prev_angle_vert = m_angle_vert;
	m_prev_angle_horz = m_angle_horz;
}

void CWeaponShotEffector::GetDeltaAngle(Fvector& angle)
{
	angle.x = -m_angle_vert;
	angle.y = -m_angle_horz;
	angle.z = 0.0f;
}

void CWeaponShotEffector::GetLastDelta(Fvector& delta_angle)
{
	delta_angle.x = -m_delta_vert;
	delta_angle.y = -m_delta_horz;
	delta_angle.z = 0.0f;
}

void CWeaponShotEffector::SetRndSeed(s32 Seed)
{
	if (m_LastSeed == 0)
	{
		m_LastSeed = Seed;
		m_Random.seed(Device.dwFrame);
	}
}

void CWeaponShotEffector::ChangeHP(float* pitch, float* yaw)
{
	// [GW compat] Give back only what the player has not already pulled down, never past the first aim point
	if (m_gw)
	{
		if (!m_gw_track)
		{
			m_gw_track = true;
			m_gw_base_pitch = *pitch;
			m_gw_base_yaw = *yaw;
		}
		if (m_shot_end && !m_gw_recovering)
		{
			auto give_back = [&](float base, float now, float target, float angle)
			{
				const float off = angle_normalize_signed(base - now) + target - angle;
				return off * target <= 0.f ? 0.f : (off > 0.f ? 1.f : -1.f) * std::min(std::abs(off), std::abs(target) * m_gw_recover);
			};
			m_return_target_vert = m_target_angle_vert - give_back(m_gw_base_pitch, *pitch, m_target_angle_vert, m_angle_vert);
			m_return_target_horz = m_target_angle_horz - give_back(m_gw_base_yaw, *yaw, m_target_angle_horz, m_angle_horz);
			m_gw_recovering = true;
		}
	}

	*pitch -= m_delta_vert; // y = pitch = p = vert
	*yaw -= m_delta_horz; // x = yaw   = h = horz
}

//-----------------------------------------------------------------------------
// Camera shot effector
//-----------------------------------------------------------------------------

CCameraShotEffector::CCameraShotEffector()
	: CEffectorCam(eCEShot, 100000.0f)
{
	m_pActor = nullptr;
	m_WeaponID = 0;
}

CCameraShotEffector::~CCameraShotEffector()
{
}

bool CCameraShotEffector::ProcessCam(SCamEffectorInfo& info)
{
	Update();
	if (m_gw)
	{
		auto turn = [&](const Fvector& around, float angle)
		{
			Fmatrix m;
			m.rotation(Fvector(around), angle);
			m.transform_dir(info.d);
			m.transform_dir(info.n);
			m.transform_dir(info.r);
		};
		turn(info.r, -m_gw_punch.x);
		turn(info.n, m_gw_punch.y);
		turn(info.d, m_gw_punch.z);
		info.fFov *= 1.f + m_gw_punch.w;
	}
	return true;
}