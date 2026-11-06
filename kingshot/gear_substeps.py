#!/usr/bin/env python3
"""Governor gear plan in 1/5-star sub-steps (game change, Nov 2026), smoothed per-point values.

Each sub-step gives 1/5 of a star's stat (+0.6 attack and defense toward T5) and +10 deployment
capacity (negligible).  Sub-step cost: the T4*3 -> T5*0 one is read off the screen (93k satin, 930
threads, 188 AV); the others are assumed to be 1/5 of the star's table cost.  Set bonuses count only
once every piece in the set has completed its star; higher tiers count toward lower-tier sets.

Result (2026-11-06, satin 1.46M / threads 19.4k / AV 3,042): both infantry pieces to T5*0, then one
toward T5*1, ~0.79%.  Two cavalry sub-steps can replace the last infantry one at equal value.
Cavalry-only ~0.65%.  Next goal after this: a third piece at T5 (the ring is cheapest) for the
3-piece T5 defense set, ~1.0% for ~1.29M satin.

ROLE SPLIT (smoothed, % per attack+defense point, rally / garrison):
    infantry 0.049 / 0.036    cavalry 0.051 / 0.010    archers 0.037 / 0.020
    T5 3-piece set 0.38 / 0.18    T4 6-piece set 0.22 / 0.05
Archer gear is beaten by infantry in BOTH roles for this budget (archers-max: +0.36% / +0.19% against
infantry-only +0.44% / +0.33%).  Balanced plan: both infantry to T5*0, then ~8 cavalry sub-steps:
+0.52% / +0.26%.  Archers pay through the T5 3-piece set, with the ring as the third T5 piece.

  python3 kingshot/gear_substeps.py
"""
import itertools, sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear import TABLE, ORDER, TIER_RANK
BUD = dict(satin=1_464_883, threads=19_428, av=3_042)
VAL = {'inf': 0.0875, 'cav': 0.059, 'arch': 0.0556}           # smoothed % per attack+defense point
SET_DEF_T5 = 0.561; SET_ATK_T4 = 0.270
PIECES = [('chest', 'inf', ('Red T4', 3)), ('pants', 'inf', ('Red T4', 3)), ('crown', 'cav', ('Red T3', 1)),
          ('necklace', 'cav', ('Red T3', 1)), ('ring', 'arch', ('Red T4', 1)), ('mace', 'arch', ('Red T4', 0))]
OBS = {('Red T5', 0): (93_000, 930, 188)}                     # sub-step cost read off the screen
def steps(cur, nsub):
    """cost, stat points and final level after nsub sub-steps from cur."""
    i = ORDER.index(cur); s = t = a = 0; pts = 0.0; lvl = cur
    for k in range(nsub):
        star = ORDER[i + 1 + k // 5]
        sub = OBS.get(star, tuple(x / 5 for x in TABLE[star][:3]))
        s += sub[0]; t += sub[1]; a += sub[2]
        pts += (TABLE[star][3] - TABLE[ORDER[i + k // 5]][3]) / 5
        if k % 5 == 4: lvl = star
    return (s, t, a), pts, lvl
MAXS = {'chest': 10, 'pants': 10, 'crown': 15, 'necklace': 15, 'ring': 15, 'mace': 15}
pre = {n: [steps(cur, k) for k in range(MAXS[n] + 1)] for n, _, cur in PIECES}
def setbonus(levels):
    r = [TIER_RANK[l[0]] for l in levels]
    v = 0.0
    if sum(x >= 5 for x in r) >= 3: v += SET_DEF_T5
    if all(x >= 4 for x in r): v += SET_ATK_T4
    return v
base_set = setbonus([cur for _, _, cur in PIECES])
best = []
for ks in itertools.product(*[range(MAXS[n] + 1) for n, _, _ in PIECES]):
    s = t = a = 0; v = 0.0; lv = []
    ok = True
    for (n, typ, cur), k in zip(PIECES, ks):
        (cs, ct, ca), pts, l = pre[n][k]
        s += cs; t += ct; a += ca
        if s > BUD['satin'] or a > BUD['av']: ok = False; break
        v += VAL[typ] * pts; lv.append(l)
    if not ok or t > BUD['threads']: continue
    v += setbonus(lv) - base_set
    best.append((v, ks, s, t, a))
best.sort(reverse=True)
print('best plans (sub-steps per piece: chest pants crown necklace ring mace)')
for v, ks, s, t, a in best[:8]:
    print(f'  {v:.3f}%   {ks}   satin {s/1e6:.3f}M  threads {t:,.0f}  AV {a:,.0f}')
for label, ks in (('infantry only: both to T5*0, one to T5*1', (10, 5, 0, 0, 0, 0)),
                  ('cavalry only: both +2 stars (T3*3)', (0, 0, 10, 10, 0, 0)),
                  ('both infantry to T5*0, rest cavalry', None)):
    if ks is None:
        cands = [b for b in best if b[1][:2] == (5, 5) and b[1][4:] == (0, 0)]
        v, ks, s, t, a = cands[0]
    else:
        v, ks, s, t, a = next(b for b in best if b[1] == ks)
    print(f'  {label:45s} {v:.3f}%   {ks}   satin {s/1e6:.3f}M  AV {a:,.0f}')
