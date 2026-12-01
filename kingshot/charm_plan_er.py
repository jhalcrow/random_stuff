#!/usr/bin/env python3
"""Charm plan on the 2026-12-01 Eternity's Reach panel (mail 223414098992846: heroes, pets and buffs
already in it, so hero_stats=False on both sides; opponent at 90% of it).

Charms then: infantry 17, archers 16, cavalry 15.  Materials 10,117 guides, 19,766 designs, plus 1,644
trade-in items worth 4 guides OR 4 designs each.  Sub-levels are 1/5 of a level (infantry 17->18 read
off the screen: 167 guides / 336 designs for +0.8%).

Smoothed per-type curves (12 shifted baselines) put infantry and archers level on combined value --
infantry ahead in garrison, archers ahead in rallies and ~10% cheaper per level -- and cavalry last.
Every infantry/archer split from ~30/45 to ~45/30 sub-levels scores within noise of the best, jointly
and in Monte Carlo (300 runs per opposing lineup: rally +3.1-4.1% +/-1.0, garrison +1.1-2.0% +/-0.5).
Recommended (simplest, no extrapolated level-19 costs): all six infantry to 18, all six archers to 17,
then three archers to 18.  12,195 guides + 24,120 designs: trade 520 items to guides, 1,089 to designs.

  python3 kingshot/charm_plan_er.py
"""
import copy, random, statistics, sys, json
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gear
from sim import Side, TYPES, battle, ratio_troops, score, ATTACK_JOINERS, DEFENSE_JOINERS
K = ('attack', 'defense', 'lethality', 'health')
ME = {t: dict(zip(K, v)) for t, v in {'inf': (2754.0, 2561.5, 2507.0, 2493.4), 'cav': (2714.0, 2520.9, 2424.6, 2422.3),
                                      'arch': (2728.3, 2534.4, 2470.6, 2458.5)}.items()}
ENEMY = {t: {k: (100 + v) * 0.9 - 100 for k, v in d.items()} for t, d in ME.items()}
R = gear.RALLY
SCEN = [(['Charles', 'Ava', 'Yang'], (45, 30, 25), ['Charles', 'Sophia', 'Wee & Woo'], (60, 15, 25)),
        (['Charles', 'Sophia', 'Yang'], (50, 20, 30), ['Charles', 'Sophia', 'Wee & Woo'], (60, 15, 25)),
        (['Charles', 'Sophia', 'Yang'], (40, 20, 40), ['Charles', 'Sophia', 'Wee & Woo'], (50, 20, 30))]
def S(name, stats, troops, heroes, role, joiners):
    return Side(name, stats, troops, heroes=heroes, role=role, joiners=joiners, hero_stats=False)
def att(my, ah, ar):
    return statistics.geometric_mean([score(battle(S('A', my, ratio_troops(R, *ar), ah, 'rally', ATTACK_JOINERS),
                                                   S('D', ENEMY, ratio_troops(R, 60, 15, 25), dl, 'garrison', DEFENSE_JOINERS)), 'A')
                                      for dl in gear.DEF_PANEL])
def dfn(my, dh, dr):
    out = []
    for al in gear.ATT_PANEL:
        arr = (55, 45, 0) if 'Sophia' in al else (50, 20, 30)
        out.append(score(battle(S('A', ENEMY, ratio_troops(R, *arr), al, 'rally', ATTACK_JOINERS),
                                S('D', my, ratio_troops(R, *dr), dh, 'garrison', DEFENSE_JOINERS)), 'D'))
    return statistics.geometric_mean(out)
rng = random.Random(1)
JIT = [{(t, k): rng.uniform(0, 12) for t in TYPES for k in K} for _ in range(12)]
def gains(alloc):
    """alloc: sub-levels per type (each +0.8 lethality and +0.8 health).  Returns (rally %, garrison %), jitter-averaged."""
    rr, gg = [], []
    for js in JIT:
        base = {t: {k: ME[t][k] + js[(t, k)] for k in K} for t in TYPES}
        s = copy.deepcopy(base)
        for t, n in alloc.items():
            s[t]['lethality'] += 0.8 * n; s[t]['health'] += 0.8 * n
        rr.append(statistics.mean(100 * (att(s, ah, ar) / att(base, ah, ar) - 1) for ah, ar, _, _ in SCEN))
        gg.append(statistics.mean(100 * (dfn(s, dh, dr) / dfn(base, dh, dr) - 1) for _, _, dh, dr in SCEN))
    return statistics.mean(rr), statistics.mean(gg)
if __name__ == '__main__':
    b = [statistics.mean(att(ME, ah, ar) for ah, ar, _, _ in SCEN), statistics.mean(dfn(ME, dh, dr) for _, _, dh, dr in SCEN)]
    print(f'baseline kill ratios on the new panel: rally {b[0]:.2f}  garrison {b[1]:.2f}')
    curves = {}
    for t in TYPES:
        curves[t] = {0: (0.0, 0.0)}
        for n in (10, 20, 30, 40):
            curves[t][n] = gains({t: n})
        print(t, '  '.join(f'+{n}: R {r:5.2f} G {g:5.2f}' for n, (r, g) in curves[t].items() if n))
    json.dump({t: {str(n): v for n, v in c.items()} for t, c in curves.items()},
              open('charm_curves.json', 'w'))
