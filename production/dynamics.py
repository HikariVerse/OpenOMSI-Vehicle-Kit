"""Script fragments, not a full drivetrain. See the host variable contract."""
from .config import fmt
from .motion import constants
import math

def crosslink(i,k,rate,AIR_GAIN,SAG):
    """Passive anti-roll torque as equal and opposite spring forces.
    Input is differential spring travel in mm, with the same air progression
    as the engine. A heave input or a hanging wheel adds no auxiliary force.
    Both sides share the smaller force limit, including on single-wheel bumps.
    """
    if not rate:return ''
    code=""
    for side in ('l','r'):
        v=f'(L.L.kit_mm_{k}{side})'
        code+=f'{v} 0 max {v} 0 max {fmt(.01*AIR_GAIN)} * 1 + * (S.L.kit_elastic_{k}{side})\n'
    code+=f"""(L.L.kit_elastic_{k}l) (L.L.kit_elastic_{k}r) min 0.39 * (S.L.kit_limit_bar_{k})
(L.L.kit_mm_{k}l) (L.L.kit_mm_{k}r) - {fmt(rate)} *
(L.L.kit_limit_bar_{k}) min 0 (L.L.kit_limit_bar_{k}) - max (S.L.kit_cross_{k})
"""
    # Progressive auxiliary rubber. Same units as the elastic term (mm);
    # each side engages independently after a 30 mm compression. Saturate
    # the extra force even on large steps during initial placement.
    for side,op in (('l','+'),('r','-')):
        q=k+side
        code+=f"""(L.L.kit_mm_{q}) {fmt(SAG*1000+30)} - 0 max 61 min (S.L.kit_bump_{q})
(L.L.kit_bump_{q}) * 0.026 * (L.L.kit_cross_{k}) {op}
(L.L.kit_elastic_{q}) 1 max / 1 + (S.L.Axle_Springfactor_{i}_{side.upper()})
"""
    return code

def suspension(BAR_RATES,AIR_GAIN,SAG):
    code="""{macro:kit_suspension}
(L.L.kit_ready_chassis) (L.L.kit_dt) + 1 min (S.L.kit_ready_chassis)
(L.L.kit_speed) 2.4 > (L.L.kit_ready_chassis) 0.96 > && (S.L.kit_rolling)
"""
    for axle,k in enumerate('fr'):
        for side in 'LR':
            q=k+side.lower()
            code+=f"""(L.L.Axle_Suspension_{axle}_{side}) -1000 * (S.L.kit_mm_{q})
(L.L.kit_old_{q}) - (S.L.kit_motion_mm_{q}) (L.L.kit_dt) 0.001 max / 0.001 * (S.L.kit_rate_{q})
(L.L.kit_mm_{q}) (S.L.kit_old_{q})
"""
        code+=f"""(L.L.kit_rate_{k}l) abs (L.L.kit_rate_{k}r) abs max 1.77 min
(L.L.kit_rolling) * (S.L.kit_rate_{k})
(L.L.kit_motion_mm_{k}l) abs (L.L.kit_motion_mm_{k}r) abs max (L.L.kit_rolling) * (S.L.kit_step_mm_{k})
(L.L.kit_rate_{k}l) abs (L.L.kit_rate_{k}r) abs - (S.L.kit_side_{k})
"""
        code+=crosslink(axle,k,BAR_RATES[axle],AIR_GAIN,SAG)
    return code+'{end}\n'

def factors(travel_mm,bar_rate,air_gain,sag):
    """Independent numerical side of axlecheck. Columns L,R in mm."""
    import numpy as np
    q=np.asarray(travel_mm,dtype=float)
    if q.ndim!=2 or q.shape[1]!=2:raise ValueError('need paired L,R')
    elastic=np.maximum(q,0)*(1+np.maximum(q,0)*.01*air_gain)
    limit=.39*elastic.min(axis=1)
    expected=np.clip(bar_rate*(q[:,0]-q[:,1]),-limit,limit)
    bump=np.clip(q-sag*1000-30,0,61)
    return 1+(bump**2*.026+expected[:,None]*[1,-1])/np.maximum(elastic,1)

def traction(*,ratio,radius,torque_nm,power_kw,service_n,park_n,regen_n,regen_kw,front_share,
             pedal,brake,limit,efficiency=.95):
    """Two-axle single gear example. gear sign -1,0,+1. Host anti-slip cuts in [0,1]."""
    if not(0<front_share<1 and 0<efficiency<=1 and min(ratio,radius,torque_nm,power_kw,service_n,park_n)>0 and min(regen_n,regen_kw)>=0):
        raise ValueError('invalid physical coefficients')
    header=constants({'kit_ratio':ratio},{'kit_pedal':pedal,'kit_brake':brake,'kit_limit':limit})
    code="""{macro:kit_propulsion}
(L.L.antrieb_getr_aktugang) 0 = (S.L.kit_selN)
(L.L.antrieb_getr_aktugang) 0 > (S.L.kit_selD)
(L.L.antrieb_getr_aktugang) 0 < (S.L.kit_selR)
(L.L.kit_selR) (L.L.elec_busbar_main) && (S.L.lights_rueckfahr)
(L.L.Velocity) abs (C.L.kit_ratio) * @circ / (S.L.kit_rotor)
(L.L.kit_rotor) (L.L.engine_on) * (S.L.engine_n)
(L.L.kit_selN) (L.L.elec_busbar_main) ! || (L.L.engine_on) ! || (L.L.kit_soc) 0.006 < ||
(L.L.kit_doorlock) || (L.L.bremse_feststell) || (L.L.kit_air1) (L.L.kit_air2) min 4.6 < || (L.L.kit_emergency) || (L.L.kit_hold) || (S.L.kit_lock)

(L.L.Throttle) 0 max 1 min (F.L.kit_pedal) (S.L.kit_request)
(L.L.kit_speed) (F.L.kit_limit) (L.L.kit_request) * (S.L.kit_request)
(L.L.kit_selR)
{if}
 (L.L.kit_request) 0.52 * 16 (L.L.kit_speed) - 0.34 * 0 max 1 min * (S.L.kit_request)
{endif}
(L.L.kit_soc) 0.006 - 14 * 1 min 0 max (L.L.kit_request) * (S.L.kit_request)
(L.L.kit_lock) (L.L.Brake) 0.025 > || (L.L.kit_service) 0.07 > (L.L.kit_launch) 0 <= && || (L.L.kit_cut_force) 0 > ||
{if}
 0 (S.L.kit_effort) (S.L.kit_request)
{else}
 (L.L.kit_effort) (L.L.kit_dt) 1.36 * + (L.L.kit_request) min
 (L.L.kit_effort) (L.L.kit_dt) 3.1 * - max (S.L.kit_effort)
{endif}
(L.L.kit_effort) (S.L.engine_throttle_injection) (S.L.engine_internal_throttle)
(L.L.kit_effort) @torque @power (L.L.kit_rotor) 1 max / min * (S.L.engine_M)
' Service demand is blended at the contact patch. The friction brake supplies the difference.
(L.L.Brake) 0 max 1 min (F.L.kit_brake) (S.L.kit_demand)
(L.L.kit_hold)
{if}
 (L.L.kit_demand) 0.32 max (S.L.kit_demand)
{endif}
(L.L.kit_doorlock)
{if}
 (L.L.kit_demand) 0.265 max (S.L.kit_demand)
{endif}
(L.L.kit_demand) (L.L.kit_service) >
{if}
 (L.L.kit_service) (L.L.kit_dt) 3.2 * + (L.L.kit_demand) min (S.L.kit_service)
{else}
 (L.L.kit_service) (L.L.kit_dt) 5.5 * - (L.L.kit_demand) max (S.L.kit_service)
{endif}
(L.L.kit_service) @service * (L.L.kit_cut_force) max (S.L.kit_brake_goal)
' Feed kit_cut_f, kit_cut_r and kit_drive_kmh from the host before this macro.
0 (S.L.kit_regenN)
(L.L.kit_selD) (L.L.kit_lock) ! && (L.L.kit_soc) 0.974 < && (L.L.Velocity_Ground) 2 > &&
{if}
 (L.L.kit_brake_goal) 0.68 * (L.L.kit_cut_force) max @recovery min @regenpower (L.L.kit_speed) 1 max / min
 (L.L.kit_speed) 2 - 0.167 * 1 min * (S.L.kit_regenN)
{endif}
' Requested service split. Wheel slip unloads both kinds of rear brake.
(L.L.kit_brake_goal) (L.L.kit_regenN) - 0 max (S.L.kit_brake_base)
(L.L.kit_brake_base) @front * 1 (L.L.kit_cut_f) - * (S.L.kit_shoe_f)
(L.L.kit_brake_base) @rear * 1 (L.L.kit_cut_r) - * (S.L.kit_shoe_r)
(L.L.kit_regenN) 1 (L.L.kit_cut_r) - * (L.L.kit_drive_kmh) 0.25 - 0 max 1 min * (S.L.kit_regenN)
(L.L.kit_shoe_f) (L.L.kit_shoe_r) + (S.L.kit_friction)
(L.L.kit_regenN) + (S.L.kit_totalN)
(L.L.engine_M) (L.L.antrieb_getr_aktugang) * (C.L.kit_ratio) * @eta *
(L.L.kit_regenN) @radius * - (S.L.M_Wheel) (S.L.kit_wheel)
(L.L.kit_regenN) @radius * (C.L.kit_ratio) / (S.L.engine_M_additional_load)
(L.L.kit_shoe_f) 0.5 * (S.L.Axle_Brakeforce_0_L) (S.L.Axle_Brakeforce_0_R)
(L.L.kit_shoe_r) 0.5 * (L.L.bremse_feststell) @park * + (S.L.Axle_Brakeforce_1_L) (S.L.Axle_Brakeforce_1_R)
(L.L.bremse_feststell) (S.L.bremse_feststellbremse)
(L.L.kit_service) 0.02 > (L.L.kit_friction) 1760 > || (L.L.elec_busbar_main) && (S.L.lights_brems)
{end}
"""
    for k,v in dict(circ=2*math.pi*radius*.06,torque=torque_nm,power=power_kw*9549.296,
                    service=service_n,recovery=regen_n,regenpower=regen_kw*3600,
                    radius=radius,eta=efficiency,park=park_n,front=front_share,rear=1-front_share).items():
        code=code.replace('@'+k,fmt(float(v)))
    return header,code

def energy(capacity_kwh,initial):
    if not(capacity_kwh>0 and 0<=initial<=1):raise ValueError('pack')
    return """{macro:kit_energy}
' Sub-Wh accumulation before changing a large SOC at high refresh rates.
(L.L.kit_acc_wh) (L.L.kit_net_kw) (L.L.kit_dt) * 3.6 / + (S.L.kit_acc_wh)
(L.L.kit_acc_wh) abs 1 >=
{if}
 (L.L.kit_used_wh) (L.L.kit_acc_wh) + (S.L.kit_used_wh)
 @initial (L.L.kit_used_wh) @wh / - 0 max 1 min (S.L.kit_soc)
 0 (S.L.kit_acc_wh)
{endif}
{end}
""".replace('@initial',fmt(initial)).replace('@wh',fmt(capacity_kwh*1000))

STRAPS="""' A damped pendulum over vehicle coordinates. The simulator provides m/s^2.
' 0.222 m effective length, omega^2 near 44.2. Clip the integration step on stalls.
{macro:kit_straps}
(L.L.kit_dt) 0.073 min (S.L.kit_strap_step)
(L.L.A_Trans_Y) -4.5 max 4.5 min -4.503 *
(L.L.kit_sway_f) 44.2 * - (L.L.kit_sway_fd) 4.04 * -
(L.L.kit_strap_step) * (L.L.kit_sway_fd) + -3.10 max 3.10 min (S.L.kit_sway_fd)
(L.L.kit_strap_step) * (L.L.kit_sway_f) + -0.47 max 0.47 min (S.L.kit_sway_f)
(L.L.A_Trans_X) -3.8 max 3.8 min 4.503 *
(L.L.kit_sway_s) 44.2 * - (L.L.kit_sway_sd) 4.21 * -
(L.L.kit_strap_step) * (L.L.kit_sway_sd) + -2.86 max 2.86 min (S.L.kit_sway_sd)
(L.L.kit_strap_step) * (L.L.kit_sway_s) + -0.4 max 0.4 min (S.L.kit_sway_s)
{end}
"""
