#include "StdAfx.h"
#include "pch_script.h"
#include "xrServer_Objects_ALife_All.h"
#include "Level.h"
#include "game_cl_base.h"
#include "NET_Queue.h"
#include "ai_space.h"
#include "game_level_cross_table.h"
#include "level_graph.h"
#include "client_spawn_manager.h"
#include "../xrEngine/xr_object.h"
#include "../xrEngine/IGame_Persistent.h"
#include "patrol_path_params.h"
#include "entity_alive.h"

void CLevel::cl_Process_Spawn(NET_Packet& P)
{
	// Begin analysis
	shared_str			s_name;
	P.r_stringZ			(s_name);
	PROF_EVENT("cl_Process_Spawn")
	// Create DC (xrSE)
	CSE_Abstract*	E	= F_entity_Create	(*s_name);
	R_ASSERT2(E, *s_name);


	E->Spawn_Read		(P);
	if (E->s_flags.is(M_SPAWN_UPDATE))
		E->UPDATE_Read	(P);

	if (!E->match_configuration())
	{
		F_entity_Destroy(E);
		return;
	}
//-------------------------------------------------
//.	Msg ("M_SPAWN - %s[%d][%x] - %d %d", *s_name,  E->ID, E,E->ID_Parent, Device.dwFrame);
//-------------------------------------------------
	//force object to be local for server client
	if (OnServer())		{
		E->s_flags.set(M_SPAWN_OBJECT_LOCAL, true);
	};

	/*
	game_spawn_queue.push_back(E);
	if (g_bDebugEvents)		ProcessGameSpawns();
	/*/
	if (GwSpawnPostpone(E))
		return;

	g_sv_Spawn					(E);

	F_entity_Destroy			(E);
	//*/
};

int g_gw_spread_spawn = 1;

bool CLevel::GwSpawnWaits(u16 id) const
{
	for (const SGwSpawn& S : m_gw_spawns)
		if (S.Id == id || (S.P && S.Item == id))
			return true;
	return false;
}

bool CLevel::GwSpawnPostpone(CSE_Abstract* E)
{
	if (m_gw_removing)
		return false;
	if (m_gw_spawns.empty() || (!GwSpawnWaits(E->ID) && (E->ID_Parent == 0xffff || !GwSpawnWaits(E->ID_Parent))))
	{
		// only people and mutants start a queue, and only during play
		if (!g_gw_spread_spawn || !IsGameTypeSingle() || Device.dwPrecacheFrame || !CurrentEntity() || !g_loading_events.empty() || load_screen_renderer.IsActive())
			return false;
		if (E->s_flags.is(M_SPAWN_OBJECT_ASPLAYER))
			return false;
		if (E->ID_Parent == 0xffff)
		{
			// traders with their whole stock (they are not creatures here). Things too: an artefact or a gun on the ground reads its model just as long. What has no model costs nothing
			CSE_Visual* V = E->visual();
			if (!E->cast_creature_abstract() && !E->cast_trader_abstract() && !(E->cast_inventory_item() && V && V->get_visual() && V->get_visual()[0]))
				return false;
		}
		else
		{
			// the server hands out the items right after the creature itself is created
			const auto It = m_gw_fresh.find(E->ID_Parent);
			const bool Fresh = It != m_gw_fresh.end() && Device.dwTimeContinual - It->second <= 10000;
			// later it may be the loot of the dead; a trader's goods must be there at once
			if (!Fresh)
			{
				CObject* Parent = Objects.net_Find(E->ID_Parent);
				CEntityAlive* Owner = Parent ? smart_cast<CEntityAlive*>(Parent) : nullptr;
				if (!Owner || Owner->g_Alive())
					return false;
			}
		}
	}

	SGwSpawn& S = m_gw_spawns.emplace_back(SGwSpawn{ E, nullptr, E->ID, 0, Device.dwTimeContinual, {} });
	if (CSE_Visual* V = E->visual(); V && V->get_visual() && V->get_visual()[0])
	{
		S.Visuals.push_back(V->get_visual());
	}
	// a scoped weapon loads its bare model too, and the first-person one for the lengths of its animations
	auto Add = [&S](const char* Section, const char* Line)
	{
		if (pSettings->line_exist(Section, Line))
			if (xr_string Name = pSettings->r_string(Section, Line); !Name.empty() && std::find(S.Visuals.begin(), S.Visuals.end(), Name) == S.Visuals.end())
				S.Visuals.push_back(Name);
	};
	const char* Section = *E->s_name;
	Add(Section, "visual");
	if (E->cast_item_weapon())
	{
		if (pSettings->line_exist(Section, "parent_section") && pSettings->section_exist(pSettings->r_string(Section, "parent_section")))
			Add(pSettings->r_string(Section, "parent_section"), "visual");
		if (pSettings->line_exist(Section, "hud") && pSettings->section_exist(pSettings->r_string(Section, "hud")))
			Add(pSettings->r_string(Section, "hud"), "item_visual");
	}
	for (const xr_string& Name : S.Visuals)
		GW_PrefetchVisual(Name.c_str(), true);
	return true;
}

bool CLevel::GwEventPostpone(u16 dest, u16 type, NET_Packet& P)
{
	if (m_gw_spawns.empty())
		return false;
	bool Wait = GwSpawnWaits(dest);
	u16 Item = 0xffff;
	if ((type == GE_OWNERSHIP_TAKE || type == GE_OWNERSHIP_REJECT || type == GE_TRADE_BUY || type == GE_TRADE_SELL || type == GE_DESTROY_REJECT || type == GE_LAUNCH_ROCKET))
	{
		const u32 Pos = P.r_tell();
		Item = P.r_u16();
		Wait = Wait || GwSpawnWaits(Item);
		P.r_seek(Pos);
	}
	if (!Wait)
		return false;
	m_gw_spawns.push_back(SGwSpawn{ nullptr, new NET_Packet(P), dest, type, Device.dwTimeContinual, {}, Item });
	return true;
}

void CLevel::GwSpawnStep(bool all)
{
	if (m_gw_spawns.empty())
		return;
	if (!all)
	{
		// as much time for the game as the last one took, so that several in a row don't look like a stall
		if (m_gw_spawn_timer.GetElapsed_ms_f() < m_gw_spawn_rest)
			return;
	}

	CTimer Timer;
	Timer.Start();
	while (!m_gw_spawns.empty())
	{
		SGwSpawn& First = m_gw_spawns.front();
		if (!all)
		{
			if (Timer.GetElapsed_ms_f() > 2.f)
				break;
			if (Device.dwTimeContinual - First.Time < 5000 && std::any_of(First.Visuals.begin(), First.Visuals.end(), [](const xr_string& V) { return !GW_PrefetchReady(V.c_str()); }))
				break;
		}
		SGwSpawn S = std::move(First);
		m_gw_spawns.pop_front();
		if (S.E)
		{
			if (S.E->ID_Parent == 0xffff)
			{
				std::erase_if(m_gw_fresh, [](const auto& It) { return Device.dwTimeContinual - It.second > 10000; });
				m_gw_fresh[S.E->ID] = Device.dwTimeContinual;
			}
			g_sv_Spawn(S.E);
			F_entity_Destroy(S.E);
		}
		else
		{
			cl_Process_Event(S.Id, S.Type, *S.P);
			xr_delete(S.P);
		}
	}
	m_gw_spawn_rest = std::min(Timer.GetElapsed_ms_f(), 60.f);
	m_gw_spawn_timer.Start();
}

void CLevel::GwSpawnClear()
{
	for (SGwSpawn& S : m_gw_spawns)
	{
		if (S.E) F_entity_Destroy(S.E);
		xr_delete(S.P);
	}
	m_gw_spawns.clear();
	m_gw_fresh.clear();
	m_gw_spawn_rest = 0.f;
}

void CLevel::g_cl_Spawn		(const char* name, u8 rp, u16 flags, Fvector pos)
{
	// Create
	CSE_Abstract*		E	= F_entity_Create(name);
	VERIFY				(E);

	// Fill
	E->s_name			= name;
	E->set_name_replace	("");
//.	E->s_gameid			=	u8(GameID());
	E->s_RP				=	rp;
	E->ID				=	0xffff;
	E->ID_Parent		=	0xffff;
	E->ID_Phantom		=	0xffff;
	E->s_flags.assign	(flags);
	E->RespawnTime		=	0;
	E->o_Position		= pos;

	// Send
	NET_Packet			P;
	E->Spawn_Write		(P,true);
	Send				(P,net_flags(true));

	// Destroy
	F_entity_Destroy	(E);
}

#ifdef DEBUG
	extern Flags64				psAI_Flags;
	extern float				debug_on_frame_gather_stats_frequency;
#	include "ai_debug.h"
#endif // DEBUG

void CLevel::g_sv_Spawn		(CSE_Abstract* E)
{
	//-----------------------------------------------------------------
//	CTimer		T(false);

#ifdef DEBUG
//	Msg					("* CLIENT: Spawn: %s, ID=%d", *E->s_name, E->ID);
#endif

	// Optimization for single-player only	- minimize traffic between client and server
	if	(GameID()	== eGameIDSingle)		psNET_Flags.set	(NETFLAG_MINIMIZEUPDATES,true);
	else								psNET_Flags.set	(NETFLAG_MINIMIZEUPDATES,false);

	// Client spawn
//	T.Start		();
	CObject*	O		= Objects.Create	(*E->s_name);

	if (0==O || (!O->net_Spawn	(E))) 
	{
		O->net_Destroy			( );
		if(!g_dedicated_server)
			client_spawn_manager().clear(O->ID());
		Objects.Destroy			(O);
		Msg						("! Failed to spawn entity '%s'",*E->s_name);
	} else {
		if(!g_dedicated_server)
			client_spawn_manager().callback(O);
		//Msg			("--spawn--SPAWN: %f ms",1000.f*T.GetAsync());
		
		if ((E->s_flags.is(M_SPAWN_OBJECT_LOCAL)) && 
			(E->s_flags.is(M_SPAWN_OBJECT_ASPLAYER)) )	
		{
			if (IsDemoPlayStarted())
			{
				if (E->s_flags.is(M_SPAWN_OBJECT_PHANTOM))
				{
					SetControlEntity	(O);
					SetEntity			(O);	//do not switch !!!
					SetDemoSpectator	(O);
				}
			} else
			{
				if (CurrentEntity() != nullptr) 
				{
					CGameObject* pGO = CurrentEntity()->cast_game_object();
					if (pGO)
					{
						pGO->On_B_NotCurrentEntity();
					}
				}
				SetControlEntity	(O);
				SetEntity			(O);	//do not switch !!!
			}
		}

		if (0xffff != E->ID_Parent)	
		{
			/*
			// Generate ownership-event
			NET_Packet			GEN;
			GEN.w_begin			(M_EVENT);
			GEN.w_u32			(E->m_dwSpawnTime);//-NET_Latency);
			GEN.w_u16			(GE_OWNERSHIP_TAKE);
			GEN.w_u16			(E->ID_Parent);
			GEN.w_u16			(u16(O->ID()));
			game_events->insert	(GEN);
			/*/
			NET_Packet	GEN;
			GEN.write_start();
			GEN.read_start();
			GEN.w_u16			(u16(O->ID()));
			cl_Process_Event(E->ID_Parent, GE_OWNERSHIP_TAKE, GEN);
			//*/
		}
	}

	/*if (E->s_flags.is(M_SPAWN_UPDATE)) {
		NET_Packet				temp;
		temp.B.count			= 0;
		E->UPDATE_Write			(temp);
		if (temp.B.count > 0)
		{
			temp.r_seek				(0);
			O->net_Import			(temp);
		}
		}*/ //:(

	//---------------------------------------------------------
	Game().OnSpawn(O);
}

CSE_Abstract *CLevel::spawn_item		(const char* section, const Fvector &position, u32 level_vertex_id, u16 parent_id, bool return_item)
{
	CSE_Abstract			*abstract = F_entity_Create(section);
	R_ASSERT3				(abstract,"Cannot find item with section",section);
	CSE_ALifeDynamicObject	*dynamic_object = smart_cast<CSE_ALifeDynamicObject*>(abstract);
	if (dynamic_object && ai().get_level_graph()) {
		dynamic_object->m_tNodeID	= level_vertex_id;
		if (ai().level_graph().valid_vertex_id(level_vertex_id) && ai().get_game_graph() && ai().get_cross_table())
			dynamic_object->m_tGraphID	= ai().cross_table().vertex(level_vertex_id).game_vertex_id();
	}

	//оружие спавним с полным магазинои
	CSE_ALifeItemWeapon* weapon = abstract->cast_item_weapon();
	if(weapon)
		weapon->a_elapsed.MagazineElapsed	= weapon->get_ammo_magsize();
	
	// Fill
	abstract->s_name._set(section);
	abstract->set_name_replace	(section);
//.	abstract->s_gameid		= u8(GameID());
	abstract->o_Position	= position;
	abstract->s_RP			= 0xff;
	abstract->ID			= 0xffff;
	abstract->ID_Parent		= parent_id;
	abstract->ID_Phantom	= 0xffff;
	abstract->s_flags.assign(M_SPAWN_OBJECT_LOCAL);
	abstract->RespawnTime	= 0;

	if (!return_item) {
		NET_Packet				P;
		abstract->Spawn_Write	(P,true);
		Send					(P,net_flags(true));
		F_entity_Destroy		(abstract);
		return					(0);
	}
	else
		return				(abstract);
}

void CLevel::SpawnItem(const char* section, const Fvector& position, u32 level_vertex_id, u16 parent_id) {
	spawn_item(section, position, level_vertex_id, parent_id, false);
}

IGame_Patrol* CLevel::CreatePatrol(const char* patrol) {
	return new CPatrolPathParams(patrol);
}

void	CLevel::ProcessGameSpawns	()
{
	while (!game_spawn_queue.empty())
	{
		CSE_Abstract*	E			= game_spawn_queue.front();

		g_sv_Spawn					(E);

		F_entity_Destroy			(E);

		game_spawn_queue.pop_front	();
	}
}
