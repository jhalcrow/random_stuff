#!/usr/bin/env python3
"""Whole-budget charm plans compared with the Monte Carlo engine.  python3 kingshot/charm_budget_mc.py 500"""
import copy, math, random, statistics, sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import gear
from sim import Side, USER_STATS, battle_mc, ratio_troops, score, ATTACK_JOINERS, DEFENSE_JOINERS
R, ENEMY = gear.RALLY, gear.enemy
SCEN = [(['Charles', 'Ava', 'Yang'], (45, 30, 25), ['Charles', 'Sophia', 'Wee & Woo'], (60, 15, 25)),
        (['Charles', 'Sophia', 'Yang'], (50, 20, 30), ['Charles', 'Sophia', 'Wee & Woo'], (60, 15, 25)),
        (['Charles', 'Sophia', 'Yang'], (40, 20, 40), ['Charles', 'Sophia', 'Wee & Woo'], (50, 20, 30))]
N = int(sys.argv[1])
def logs(s, ah, ar, dh, dr, seed):
    rng = random.Random(seed); a = []; d = []
    for dl in gear.DEF_PANEL:
        for _ in range(N):
            r = battle_mc(Side('A', s, ratio_troops(R, *ar), heroes=ah, role='rally', joiners=ATTACK_JOINERS),
                          Side('D', ENEMY, ratio_troops(R, 60, 15, 25), heroes=dl, role='garrison', joiners=DEFENSE_JOINERS), rng)
            a.append(math.log(score(r, 'A')))
    for al in gear.ATT_PANEL:
        arr = (55, 45, 0) if 'Sophia' in al else (50, 20, 30)
        for _ in range(N):
            r = battle_mc(Side('A', ENEMY, ratio_troops(R, *arr), heroes=al, role='rally', joiners=ATTACK_JOINERS),
                          Side('D', s, ratio_troops(R, *dr), heroes=dh, role='garrison', joiners=DEFENSE_JOINERS), rng)
            d.append(math.log(score(r, 'D')))
    return a, d
PLANS = [('base', (0, 0, 0)), ('all infantry  (+51 sub)', (51, 0, 0)), ('all archers   (+57 sub)', (0, 0, 57)),
         ('inf +30 then archers +27', (30, 0, 27)), ('inf +30 then cav +27', (30, 27, 0)), ('archers +30, cav +27', (0, 27, 30))]
out = {}
for pname, alloc in PLANS:
    s = copy.deepcopy(USER_STATS)
    for t, n in zip(('inf', 'cav', 'arch'), alloc):
        s[t]['lethality'] += 0.8 * n; s[t]['health'] += 0.8 * n
    out[pname] = [logs(s, *sc, seed=100 + i) for i, sc in enumerate(SCEN)]
base = out['base']
print(f'{N} runs per opposing lineup; gain = rally % + garrison % in geometric-mean kill ratio, ± one standard error')
for pname, _ in PLANS[1:]:
    row = []; tot = 0; var = 0
    for (a, d), (a0, d0) in zip(out[pname], base):
        ga = 100 * (math.exp(statistics.mean(a) - statistics.mean(a0)) - 1)
        gd = 100 * (math.exp(statistics.mean(d) - statistics.mean(d0)) - 1)
        se = 100 * math.sqrt(statistics.pvariance(a) / len(a) + statistics.pvariance(a0) / len(a0) + statistics.pvariance(d) / len(d) + statistics.pvariance(d0) / len(d0))
        row.append(f'{ga+gd:5.2f}±{se:.1f}'); tot += ga + gd; var += se ** 2
    print(f'  {pname:26s} mean {tot/3:5.2f}% ±{math.sqrt(var)/3:.2f}   [' + ' / '.join(row) + ']')
