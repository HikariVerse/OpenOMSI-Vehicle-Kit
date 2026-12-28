"""Fictional offline layers. No external recordings or speech. Output an authoring folder."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from production import sound as fx
from production.impact import Hit

def main(out):
    out.mkdir(parents=True,exist_ok=False)
    bank=fx.Bank(out/'Sound')
    t=fx.timeline(4)
    rotor=fx.orders(t,[(2.5,.35),(5,1.),(7.5,.42),(13,.11)],91,.067)
    rotor+=fx.randomcycle(t,120,640,93)*.16
    bank.add('traction',rotor,.54,'synthetic drivetrain',True,'orders:91 + randomcycle:93')
    t=fx.timeline(.8)
    seal=fx.hiss(t,.014,.103,79)+.4*fx.strike(t,.083,267,.077,31)
    bank.add('seal',fx.room(seal),.48,'short cylinder',recipe='hiss:79 strike:31')
    bank.add('beep',fx.piezo(fx.timeline(.38),1250,.17,seed=22),.19,'door alert',recipe='piezo:22')
    latch=Hit(.7,825).hits([(.02,1,'steel'),(.045,.71,'trim')]).scrub(.04,.18,.08,(160,870))
    bank.add('latch',latch.tail(),.53,'closure',recipe='impact:825')
    mix=fx.Mix(bank,running=['traction'])
    mix.put('traction',.5,(0,0,.5),rate=('kit_rotor',1000),
            curves=[('kit_effort',[(0,0),(.5,.67),(1,1)])])
    for key,event in [('seal','open'),('beep','beep'),('latch','latched')]:
        mix.put(key,.55,(.1,0,1.),event='kit_door_r_'+event)
    (out/'Sound'/'example.cfg').write_text(mix.code,encoding='ascii')
    (out/'sources.csv').write_text(bank.manifest(),encoding='utf-8-sig')

if __name__=='__main__':main(Path(sys.argv[1]))
