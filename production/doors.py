"""EVF door state machine extracted for paired leaves. Supply independent timing measurements."""
from .motion import profile,constants
from .config import fmt

def script(rig,entry='bus_doorfront0',exit_event='bus_doorfront1',*,ramp=False,pace_s=(1.3,2.6),tone_counts=(0,0)):
    chunks=[]
    for j,(k,event,out,idx) in enumerate([('f',entry,'PAX_Entry0',0),('r',exit_event,'PAX_Exit0',2)]):
        t='kit_'+k;busy=out+'_Busy'
        open_,close=t+'_open',t+'_close'
        pace=pace_s[j];panel='1'
        count_gate=f'(L.L.{t}_tones) {tone_counts[j]} < &&' if tone_counts[j] else ''
        rack=f' {fmt(rig.release)} - 0 max {fmt(1-rig.release)} / 1 min' if j else ''
        free='(L.L.kit_ramp_busy) !' if j and ramp else '1'
        clear='(L.L.kit_ramp_moving) !' if j and ramp else '1'
        chunks.append(f"""{{trigger:{event}}}
(L.L.kit_still) (L.L.kit_air2) 4.6 > && (L.L.{t}_guard) 0 <= && (L.L.{t}_valve) ! &&
{free} && (L.L.elec_busbar_main) &&
{{if}}
 (L.L.{t}_want) ! (L.L.{t}_hold) 0 <= ||
 {{if}}
  (L.L.{t}_want) ! (S.L.{t}_want)
  0.21 (S.L.{t}_guard)
  (L.L.kit_air2) 0.096 - (S.L.kit_air2)
 {{else}}
  (L.L.{t}_obstruct)
  {{if}}
   (L.L.{t}_guard_hits) 1 + (S.L.{t}_guard_hits)
  {{else}}
   (L.L.{t}_guard_gaps) 1 + (S.L.{t}_guard_gaps)
  {{endif}}
  0.35 (S.L.kit_door_denied)
 {{endif}}
{{endif}}
{{end}}

{{trigger:kit_out_{k}}}
(L.L.kit_still) {free} &&
{{if}}
 1 (S.L.bremse_feststell)
 (L.L.{t}_valve) !
 {{if}}
  1 (S.L.{t}_valve)
  (T.L.kit_door_{k}_dump)
  (L.L.kit_air2) 0.18 - 0 max (S.L.kit_air2)
 {{else}}
  (L.L.{t}_moving) ! (L.L.{t}_delay) 0 <= &&
  {{if}}
   0 (S.L.{t}_valve)
   (T.L.kit_door_{k}_reset)
  {{endif}}
 {{endif}}
{{endif}}
{{end}}
{{trigger:kit_hand_{k}}}
(L.L.kit_still) (L.L.{t}_valve) && {free} && (L.L.{t}_hold) 0 <= && (L.L.{t}_guard) 0 <= &&
{{if}}
 (L.L.{t}_want) ! (S.L.{t}_want)
 0.24 (S.L.{t}_guard)
{{endif}}
{{end}}

{{macro:{t}_step}}
(L.L.{t}_guard) (L.L.kit_dt) - 0 max (S.L.{t}_guard)
(L.L.{out}_Req) (S.L.{t}_request)
(L.L.{busy}) (S.L.{t}_obstruct)
{{if}}
 0.65 (S.L.{t}_hold)
 (L.L.{t}_q) 0.035 >
 {{if}}
  1 (S.L.{t}_want)
 {{endif}}
{{else}}
 (L.L.{t}_hold) (L.L.kit_dt) - 0 max (S.L.{t}_hold)
{{endif}}
(L.L.{t}_want) (S.L.doorTarget_{idx}) (S.L.doorTarget_{idx+1}) (L.L.{t}_last) = !
{{if}}
 (L.L.{t}_want) (S.L.{t}_last)
 {{if}}
  (L.L.{t}_q) (F.L.{open_}_inverse) (S.L.{t}_async)
 {{else}}
  (L.L.{t}_q) (F.L.{close}_inverse) (S.L.{t}_async)
 {{endif}}
 (L.L.{t}_moving)
 {{if}}
  0.049 (S.L.{t}_delay)
 {{else}}
  0.117 (S.L.{t}_delay)
 {{endif}}
 0 (S.L.{t}_beat) (S.L.{t}_tones)
 (L.L.{t}_tone_delay) 0 max (S.L.{t}_tone_delay)
 1 (S.L.{t}_commands)
{{endif}}
(L.L.{t}_delay) 0 >
{{if}}
 (L.L.{t}_delay) (L.L.kit_dt) - 0 max (S.L.{t}_delay)
{{else}}
 (L.L.kit_dt) 1 (L.L.{t}_valve) 0.37 * - * (S.L.{t}_stride)
 (L.L.{t}_want)
 {{if}}
  (L.L.{t}_async) (L.L.{t}_stride) (C.L.{open_}) / + 1 min (S.L.{t}_async)
  (F.L.{open_}_travel) (S.L.{t}_q)
 {{else}}
  (L.L.{t}_async) (L.L.{t}_stride) (C.L.{close}) / - 0 max (S.L.{t}_async)
  (F.L.{close}_travel) (S.L.{t}_q)
 {{endif}}
{{endif}}
' The cylinder is only heard when the panel actually starts to travel.
(L.L.{t}_q) (L.L.{t}_prev) - (S.L.{t}_delta) abs (L.L.kit_dt) 0.001 max /
{pace} * 1 min (S.L.{t}_motion)
0.753 (L.L.{t}_motion) 0.356 * + (S.L.{t}_ratio)
(L.L.{t}_delta) 0 > (L.L.{t}_dir) 1 = ! &&
{{if}}
 (L.L.{t}_valve) !
 {{if}}
  (T.L.kit_door_{k}_open)
 {{endif}}
 1 (S.L.{t}_dir)
{{endif}}
(L.L.{t}_delta) 0 < (L.L.{t}_dir) -1 = ! &&
{{if}}
 (L.L.{t}_valve) !
 {{if}}
  (T.L.kit_door_{k}_close)
 {{endif}}
 -1 (S.L.{t}_dir)
{{endif}}
(L.L.{t}_prev) 1 < (L.L.{t}_q) 1 >= &&
{{if}}
 (T.L.kit_door_{k}_stop)
 0 (S.L.{t}_dir)
{{endif}}
(L.L.{t}_prev) 0 > (L.L.{t}_q) 0 <= &&
{{if}}
 (T.L.kit_door_{k}_latched)
 0 (S.L.{t}_dir)
{{endif}}
(L.L.{t}_q) (S.L.{t}_prev)
(L.L.{t}_q){rack} (S.L.door_{idx}) (S.L.door_{idx+1})
(L.L.{t}_q) 0 > (L.L.{t}_q) 1 < && (S.L.{t}_moving)
(L.L.door_{idx}) 0.93 > (L.L.{t}_want) && {clear} && (S.L.{out}_Open)

(L.L.{t}_moving) (L.L.{t}_delay) 0 > || (L.L.{t}_commands) ||
{{if}}
 0.225 (S.L.{t}_tail)
 0 (S.L.{t}_commands)
{{else}}
 (L.L.{t}_tail) (L.L.kit_dt) - 0 max (S.L.{t}_tail)
{{endif}}
(L.L.{t}_tail) 0 > (L.L.elec_busbar_main) && (L.L.{t}_valve) ! && (S.L.{t}_whistle)
(L.L.{t}_beat) (C.L.kit_blink_on) < && {panel} && (S.L.kit_warn_{k})
' Audible warning uses a different clock from the header lights.
(L.L.{t}_whistle)
{{if}}
 (C.L.kit_{k}_chime_tail) (S.L.{t}_tone_tail)
{{else}}
 (L.L.{t}_tone_tail) (L.L.kit_dt) - 0 max (S.L.{t}_tone_tail)
{{endif}}
(L.L.{t}_tone_tail) 0 > (L.L.{t}_valve) ! && (L.L.elec_busbar_main) &&
{{if}}
 (L.L.{t}_tone_delay) 0.00001 <= {count_gate}
 {{if}}
  (C.L.kit_{k}_cadence) (L.L.{t}_tone_delay) + (S.L.{t}_tone_delay)
  (L.L.{t}_tones) 1 + (S.L.{t}_tones)
  (T.L.kit_door_{k}_beep)
 {{endif}}
 (L.L.{t}_tone_delay) (L.L.kit_dt) - -0.12 max (S.L.{t}_tone_delay)
{{else}}
 0 (S.L.{t}_tone_delay) (S.L.{t}_tone_tail)
{{endif}}
(L.L.{t}_tone_delay) (C.L.kit_{k}_cadence) 0.382 - > (S.L.{t}_buzzer)
(L.L.{t}_beat) (L.L.kit_dt) + (S.L.{t}_beat) (C.L.kit_warn_period) >=
{{if}}
 (L.L.{t}_beat) (C.L.kit_warn_period) - (S.L.{t}_beat)
{{endif}}
{{end}}
""")
    return ''.join(chunks)+"""
{macro:kit_doors}
(L.L.kit_door_denied) (L.L.kit_dt) - 0 max (S.L.kit_door_denied)
(M.L.kit_f_step)
(M.L.kit_r_step)
"""+rig.osc()+"""
(L.L.kit_f_valve) (L.L.kit_r_valve) || (S.L.kit_isolate)
(L.L.kit_f_want) (L.L.kit_r_want) || (L.L.kit_f_q) 0 > || (L.L.kit_r_q) 0 > ||
(L.L.kit_isolate) || (L.L.kit_ramp_busy) || (S.L.kit_doorlock)
{end}
""".replace('(L.L.kit_ramp_busy)', '(L.L.kit_ramp_busy)' if ramp else '0')

def calibration(rig,front,rear,*,screen=None,blink=.3,period=.6,cadence=(.5,.5),tail=(.12,.12)):
    """Each pair is (opening observations, closing observations)."""
    curves=dict(rig.tables)
    values=dict(kit_blink_on=blink,kit_warn_period=period)
    for i,(k,obs) in enumerate((('f',front),('r',rear))):
        if len(obs)!=2 or cadence[i]<=0:raise ValueError(k)
        stem='kit_'+k
        values[stem+'_cadence']=cadence[i];values[stem+'_chime_tail']=tail[i]
        for j,d in enumerate(('open','close')):
            key=stem+'_'+d
            values[key],curves[key+'_travel'],curves[key+'_inverse']=profile(obs[j],bool(j),screen if not i else None)
    return constants(values,curves)
