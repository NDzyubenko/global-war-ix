"""GW weapon / addon section -> STCoP section. Rules are matched in order against the GW
section name with any known scope suffix removed (the first matching regex wins)."""
import re

# GW base weapon (regex on the name without scope suffix) -> STCoP base weapon
WEAPON_RULES = [
    # --- 5.45 Kalashnikovs
    (r'^wpn_abakan', 'wpn_abakan'),
    (r'^wpn_aek97[23]?$|^wpn_aek$', 'wpn_aek971'),
    (r'^wpn_aek973', 'wpn_ak103'),
    (r'^wpn_a545', 'wpn_ak12'),
    (r'^wpn_ak105|^wpn_am17', 'wpn_ak105'),
    (r'^wpn_ak104', 'wpn_ak104'),
    (r'^wpn_ak12', 'wpn_ak12'),
    (r'^wpn_ak74u', 'wpn_ak74u'),
    (r'^wpn_ak74m', 'wpn_ak74m'),
    (r'^wpn_ak74', 'wpn_ak74'),
    (r'^wpn_rpk74|^wpn_rpk16', 'wpn_rpk74'),
    (r'^wpn_ak5c', 'wpn_ak101'),
    # --- 7.62x39
    (r'^wpn_akms?_|^wpn_akm$|^wpn_krnk', 'wpn_akm'),
    (r'^wpn_mb47|^wpn_sg553', 'wpn_ak103'),
    (r'^wpn_galil31', 'wpn_galil'),
    (r'^wpn_rpd', 'wpn_rpd'),
    (r'^wpn_sks', 'wpn_sks'),
    (r'^wpn_type63', 'wpn_type63'),
    # --- 5.56 / 6.8
    (r'^wpn_fn2000', 'wpn_fn2000'),
    (r'^wpn_g36_nimble', 'wpn_g36_nimble'),
    (r'^wpn_g36|^wpn_xm8', 'wpn_g36'),
    (r'^wpn_galil', 'wpn_galil'),
    (r'^wpn_sig550', 'wpn_sig550'),
    (r'^wpn_sig552', 'wpn_sig552'),
    (r'^wpn_m4_tac', 'wpn_m4_tac'),
    (r'^wpn_m4_|^wpn_adar2_15|^wpn_ar15|^wpn_brn180|^wpn_bcm|^wpn_ks1_|^wpn_urgi|^wpn_n4_|^wpn_rattler|^wpn_mcx', 'wpn_m4'),
    (r'^wpn_hk416|^wpn_l119|^wpn_hk_g56|^wpn_g95k', 'wpn_hk416'),
    (r'^wpn_aug', 'wpn_aug_a3'),
    (r'^wpn_howa20|^wpn_scar_l', 'wpn_scar'),
    (r'^wpn_l85', 'wpn_l85'),
    (r'^wpn_famas', 'wpn_famas'),
    (r'^wpn_fnc|^wpn_m16', 'wpn_m16'),
    (r'^wpn_lr300|^wpn_lr680', 'wpn_lr300'),
    (r'^wpn_ar57', 'wpn_p90'),
    (r'^wpn_m249', 'wpn_rpk203'),
    (r'^wpn_xm250|^wpn_m240', 'wpn_hk21'),
    # --- 7.62x51
    (r'^wpn_mdr|^wpn_scar', 'wpn_scar'),
    (r'^wpn_mk14', 'wpn_mk14'),
    (r'^wpn_g28|^wpn_sr25|^wpn_m110', 'wpn_sr25'),
    (r'^wpn_sa58|^wpn_fal', 'wpn_fal'),
    (r'^wpn_g3', 'wpn_g3'),
    (r'^wpn_m60', 'wpn_m60'),
    # --- 9x39 / 12.7x55
    (r'^wpn_groza|^wpn_ash_', 'wpn_groza'),
    (r'^wpn_val|^wpn_amb17', 'wpn_val'),
    (r'^wpn_vintorez', 'wpn_vintorez'),
    (r'^wpn_eft_9a91|^wpn_vsk94', 'wpn_vsk94'),
    (r'^wpn_vihr', 'wpn_vihr'),
    (r'^wpn_vssk|^wpn_wa2000', 'wpn_vssk'),
    # --- SMG
    (r'^wpn_bizon', 'wpn_bizon'),
    (r'^wpn_mp5|^wpn_mpx', 'wpn_mp5'),
    (r'^wpn_mp9|^wpn_pp2000', 'wpn_pp2000'),
    (r'^wpn_mac10', 'wpn_uzi_mini'),
    (r'^wpn_agram', 'wpn_uzi_mini'),  # wpn_uzi is STCoP's abstract parent, it has no model
    (r'^wpn_p90', 'wpn_p90'),
    (r'^wpn_vector', 'wpn_kriss_vector'),
    (r'^wpn_vityaz|^wpn_sr2_', 'wpn_vityaz'),
    (r'^wpn_kiparis', 'wpn_kiparis'),
    (r'^wpn_ppsh', 'wpn_ppsh41'),
    (r'^wpn_vz61', 'wpn_kedr'),
    (r'^wpn_ump45|^wpn_thompson|^wpn_storm', 'wpn_ump45'),
    # --- pistols
    (r'^wpn_beretta|^wpn_eft_m9a3', 'wpn_beretta'),
    (r'^wpn_desert_eagle|^wpn_taurus|^wpn_eft_rsh12', 'wpn_desert_eagle'),
    (r'^wpn_hpsa', 'wpn_hpsa'),
    (r'^wpn_fort', 'wpn_fort'),
    (r'^wpn_aps', 'wpn_aps'),
    (r'^wpn_colt1911|^wpn_korth', 'wpn_colt1911'),
    (r'^wpn_fn57', 'wpn_fn57'),
    (r'^wpn_fnx45', 'wpn_fnx45'),
    (r'^wpn_glock', 'wpn_glock'),
    (r'^wpn_pb', 'wpn_pb'),
    (r'^wpn_pl15|^wpn_gsh18|^wpn_sr1m', 'wpn_gsh18'),
    (r'^wpn_pm_bas_actor', 'wpn_pm_actor'),
    (r'^wpn_pmm|^wpn_pm', 'wpn_pm'),
    (r'^wpn_sig22', 'wpn_sig220'),
    (r'^wpn_usp', 'wpn_usp'),
    (r'^wpn_walther', 'wpn_walther'),
    # --- shotguns
    (r'^wpn_bm16_full', 'wpn_bm16_full'),
    (r'^wpn_bm16', 'wpn_bm16'),
    (r'^wpn_izh18', 'wpn_toz34_obrez'),
    (r'^wpn_toz34', 'wpn_toz34'),
    (r'^wpn_protecta', 'wpn_protecta'),
    (r'^wpn_aa12|^wpn_usas12|^wpn_saiga|^wpn_vr80|^wpn_gen12|^wpn_eft_saiga', 'wpn_saiga'),
    (r'^wpn_spas12_nimble', 'wpn_spas12'),
    (r'^wpn_spas12|^wpn_ks23', 'wpn_spas12'),
    (r'^wpn_wincheaster1300', 'wpn_wincheaster1300'),
    (r'^wpn_mp133|^wpn_toz106', 'wpn_fort500'),
    (r'^wpn_mp153', 'wpn_mr153'),
    (r'^wpn_eft_mts_255', 'wpn_m3super90'),
    (r'^wpn_vepr', 'wpn_vepr'),
    # --- rifles
    (r'^wpn_svu_nimble', 'wpn_svu'),
    (r'^wpn_svu', 'wpn_svu'),
    (r'^wpn_svd|^wpn_svch|^wpn_vpo101', 'wpn_svd'),
    (r'^wpn_sv98', 'wpn_sv98'),
    (r'^wpn_dvl10', 'wpn_dvl10'),
    (r'^wpn_awm|^wpn_cr7|^wpn_l96|^wpn_eft_trg', 'wpn_l96'),
    (r'^wpn_rem700|^wpn_remington700|^wpn_m24', 'wpn_m24'),
    (r'^wpn_m98b|^wpn_mjolnir|^wpn_eft_ak50|^wpn_ksvk', 'wpn_m98b'),
    (r'^wpn_k98|^wpn_kar98|^wpn_karabiner98k|^wpn_win1873', 'wpn_mosin'),
    (r'^wpn_gauss|^pri_a17_gauss', 'wpn_gauss'),
    # --- machine guns
    (r'^wpn_pkp', 'wpn_pkp'),
    (r'^wpn_pk_|^wpn_pkm|^wpn_dp27', 'wpn_pkm'),
    # --- launchers
    (r'^wpn_rpg7', 'wpn_rpg7'),
    (r'^wpn_rg-6|^wpn_m320|^wpn_m79|^wpn_eft_m32', 'wpn_rg-6'),
]

# GW-only weapons with no STCoP counterpart: kept as they are
KEEP = re.compile(r'^(wpn_flamer|wpn_crossbow|wpn_m134|wpn_ssrs|mp_|wpn_fake_missile|helicopter_missile|anm_base|animation_hit_wpn_knife|wpn_rpg7_missile)')

# GW scope -> STCoP scope family. STCoP western guns take ac10632/acog/aimpoint/eot/pn23,
# Soviet ones 1p78/1pn93-1/ekp/okp/kobra (+pso1m21 on 9x39). Each entry lists preferences.
COLLIMATOR_WEST = ['eot', 'aimpoint', 'ac10632']
MAGNIFIED_WEST = ['acog', 'ac10632', 'pn23']
COLLIMATOR_RU = ['kobra', 'okp', 'ekp']
MAGNIFIED_RU = ['1p78', 'pso1m21', 'pso1m2', '1pn93-1', '1pn93-4', 'pso']
NIGHT = ['pn23', '1pn93-1', '1pn93-4']
SCOPES = {
    'kobra': ['kobra'] + COLLIMATOR_RU + COLLIMATOR_WEST, 'okp': ['okp'] + COLLIMATOR_RU + COLLIMATOR_WEST,
    '0kp2': ['okp'] + COLLIMATOR_RU + COLLIMATOR_WEST, 'ekp8_02': ['ekp'] + COLLIMATOR_RU + COLLIMATOR_WEST,
    'ekp8_18': ['ekp'] + COLLIMATOR_RU + COLLIMATOR_WEST, 'ekp': ['ekp'] + COLLIMATOR_RU + COLLIMATOR_WEST,
    'rakurs': COLLIMATOR_RU + COLLIMATOR_WEST, 'rakurs_sk1': COLLIMATOR_RU + COLLIMATOR_WEST,
    'pka': COLLIMATOR_RU + COLLIMATOR_WEST, 'aim_low': COLLIMATOR_RU + COLLIMATOR_WEST,
    '1p78gs': ['1p78'] + MAGNIFIED_RU + MAGNIFIED_WEST, '1p78': ['1p78'] + MAGNIFIED_RU + MAGNIFIED_WEST,
    '1p76': MAGNIFIED_RU + MAGNIFIED_WEST, '1p29': MAGNIFIED_RU + MAGNIFIED_WEST, '1p59': MAGNIFIED_RU + MAGNIFIED_WEST,
    'pso1m21': ['pso1m21', 'pso1m2', 'pso'] + MAGNIFIED_RU + MAGNIFIED_WEST, 'pso2': ['pso1m21', 'pso1m2', 'pso'] + MAGNIFIED_RU + MAGNIFIED_WEST,
    'ps01': MAGNIFIED_RU + MAGNIFIED_WEST, 'po4x34': MAGNIFIED_RU + MAGNIFIED_WEST, 'usp1': MAGNIFIED_RU + MAGNIFIED_WEST,
    '1pn93': NIGHT, '1pn93gs': NIGHT, 'pn23': ['pn23'] + NIGHT, 'pn23fore': NIGHT,
    'acog': ['acog'] + MAGNIFIED_WEST + MAGNIFIED_RU, 'ac10632': ['ac10632'] + MAGNIFIED_WEST + MAGNIFIED_RU,
    'specter': MAGNIFIED_WEST + MAGNIFIED_RU, 'hamr': MAGNIFIED_WEST + MAGNIFIED_RU, 'bravo4': MAGNIFIED_WEST + MAGNIFIED_RU,
    'leupold': MAGNIFIED_WEST + MAGNIFIED_RU, 'marchf': MAGNIFIED_WEST + MAGNIFIED_RU, 'razorhd': MAGNIFIED_WEST + MAGNIFIED_RU,
    'razor_amg': MAGNIFIED_WEST + MAGNIFIED_RU, 'he510': MAGNIFIED_WEST + MAGNIFIED_RU, 'lco': MAGNIFIED_WEST + MAGNIFIED_RU,
    'susat': ['wpn_addon_scope_susat'] + MAGNIFIED_WEST, 'susatov': ['wpn_addon_scope_susat'] + MAGNIFIED_WEST,
    'eot': ['eot'] + COLLIMATOR_WEST + COLLIMATOR_RU, 'e0t2': COLLIMATOR_WEST + COLLIMATOR_RU, 'exps3': COLLIMATOR_WEST + COLLIMATOR_RU,
    'aimpoint': ['aimpoint'] + COLLIMATOR_WEST + COLLIMATOR_RU, 'point_aimpro': ['aimpoint'] + COLLIMATOR_WEST + COLLIMATOR_RU,
    'compm4s': ['aimpoint'] + COLLIMATOR_WEST + COLLIMATOR_RU, 'c-more': COLLIMATOR_WEST + COLLIMATOR_RU,
    'microt1': ['aimpoint'] + COLLIMATOR_WEST + COLLIMATOR_RU, 'micro-t1': ['aimpoint'] + COLLIMATOR_WEST + COLLIMATOR_RU,
    'mepro': COLLIMATOR_WEST + COLLIMATOR_RU, 'kemper': COLLIMATOR_WEST + COLLIMATOR_RU,
    'deltapoint': COLLIMATOR_WEST + COLLIMATOR_RU, 'rmr': COLLIMATOR_WEST + COLLIMATOR_RU, 'd0cter': COLLIMATOR_WEST + COLLIMATOR_RU,
    'nimble': ['nimble'], 'pu': ['pu'], 'pgo7gs': [], 'custom': [],
}
SCOPE_SUFFIXES = sorted(SCOPES, key=len, reverse=True)

# STCoP addon items that GW addon items become (scopes keep their family)
SCOPE_ITEM = {'acog': 'acog', 'ac10632': 'ac10632', 'eot': 'eot', 'aimpoint': 'aimpoint', 'pn23': 'pn23',
              'kobra': 'kobra', 'okp': 'okp', 'ekp': 'ekp', '1p78': '1p78', 'pso1m21': 'pso1m21', 'pso1m2': 'pso1m2',
              '1pn93-1': '1pn93-1', '1pn93-4': '1pn93-4', 'pu': 'pu', 'wpn_addon_scope_susat': 'wpn_addon_scope_susat'}


def base_target(name):
    for rx, tgt in WEAPON_RULES:
        if re.search(rx, name):
            return tgt
    return None


def split_scope(name):
    for sfx in SCOPE_SUFFIXES:
        if name.endswith('_' + sfx):
            return name[:-len(sfx) - 1], sfx
    return name, None


def scoped(base, scope, st_sections):
    """STCoP variant of `base` with the GW `scope`, or `base` when none fits."""
    if not scope:
        return base
    for fam in SCOPES.get(scope, []):
        cand = base + '_' + fam
        if cand in st_sections:
            return cand
    return base


def scope_item(scope):
    """STCoP scope item for a GW scope name."""
    for fam in SCOPES.get(scope, []):
        if fam in SCOPE_ITEM:
            return SCOPE_ITEM[fam]
    return None
