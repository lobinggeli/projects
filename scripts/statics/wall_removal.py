#!/usr/bin/env python3
"""Pre-dimensioning calculator for removing or opening a load-bearing wall (Swiss SIA basis).

Commands
  python3 scripts/statics/wall_removal.py case.json [--json]
      Full analysis of a case file: load takedown -> combinations -> replacement beam ->
      bearings, piers, posts, footing, props. See examples/ for the file format.
  python3 scripts/statics/wall_removal.py snow --altitude 450 [--h0-offset -200] [--slope 30]
  python3 scripts/statics/wall_removal.py beam --span 3.4 --g 20 --q 6 [--use A1] [--s 1.5]
      [--point X,G,Q ...] [--material steel|GL24h|C24] [--family HEB|HEA|IPE|any] ...
  python3 scripts/statics/wall_removal.py bracing walls.json
      Bracing triage per storey and direction, before/after the work.
  python3 scripts/statics/wall_removal.py sections [IPE|HEA|HEB|SHS|SHS_HF|GL24h|C24]
  python3 scripts/statics/wall_removal.py selftest

Everything here is pre-dimensioning, to brief or cross-check a civil engineer. It is not a
structural verification and nothing should be built from it without an engineer's design.
Method, sources and limits: skills/architecture/structural-statics.md

Units: m, kN, kN/m, kN/m2 in inputs and reports; N/mm2 for stresses; section data in mm.
Python 3.9+, standard library only.
"""

import argparse
import json
import math
import sys

# =============================================================================================
# 1. Normative values
#    Checked on 2 Nov 2026 against the texts of SIA 260:2013, SIA 261:2020 and SIA 265:2021,
#    except where a comment says NOT VERIFIED.
# =============================================================================================

GAMMA_G = 1.35   # SIA 260:2013 tab. 1, limit state type 2, permanent action, unfavourable
GAMMA_Q = 1.50   # SIA 260:2013 tab. 1, variable actions
GAMMA_M1 = 1.05  # SIA 263 steel resistance factor. NOT VERIFIED (EN 1993-1-1 uses 1.00)
E_STEEL = 210000.0  # N/mm2
G_STEEL = 81000.0   # N/mm2
FY = {'S235': 235.0, 'S275': 275.0, 'S355': 355.0}  # N/mm2, thickness <= 40 mm

# SIA 260:2013 annex A tab. 2: (psi0, psi1, psi2) per group of variable actions.
# Snow is a function of the reference altitude h0, see psi_snow().
PSI = {
    'A': (0.7, 0.5, 0.3),  # habitable rooms A1, balconies A2, stairs A3
    'B': (0.7, 0.5, 0.3),
    'C': (0.7, 0.7, 0.6),
    'D': (0.7, 0.7, 0.6),
    'E': (1.0, 0.9, 0.8),
    'F': (0.7, 0.7, 0.6),
    'H': (0.0, 0.0, 0.0),  # roofs accessible for maintenance only
}

# SIA 261:2020 tab. 8: use category -> (psi group, qk kN/m2, Qk kN)
USE = {
    'A1': ('A', 2.0, 2.0), 'A2': ('A', 3.0, 2.0), 'A3': ('A', 4.0, 2.0),
    'B': ('B', 3.0, 2.0),
    'C1': ('C', 3.0, 4.0), 'C2': ('C', 4.0, 4.0), 'C3': ('C', 5.0, 4.0),
    'D': ('D', 5.0, 4.0),
    'F': ('F', 2.0, 20.0),
    'H': ('H', 0.4, 1.0),
}

# Roof maintenance load and snow are not combined (EN 1991-1-1 3.3.2 practice; with psi0(H) = 0
# SIA 260 gives the same result when snow leads).
EXCLUSIVE = [{'H', 'S'}]

# SIA 261:2020 annex A tab. 28: mean unit weights, kN/m3
UNIT_WEIGHT = {
    'aluminium': 27.0, 'steel': 78.5,
    'plain_concrete': 24.0, 'reinforced_concrete': 25.0,
    'softwood': 5.0, 'hardwood': 7.5, 'glulam': 5.0, 'particle_board': 8.0,
    'stone_rubble_limestone': 24.0, 'stone_granite': 27.0, 'stone_basalt': 30.0,
    'stone_molasse_sandstone': 24.0,
    'lime_mortar': 19.0, 'cement_mortar': 22.0, 'gypsum_plaster': 12.0,
    'exterior_render': 18.0, 'interior_render': 14.0,
    # masonry without render
    'clay_brick_solid': 18.0, 'clay_brick_perforated': 13.0, 'clay_brick_acoustic': 17.0,
    'clay_brick_facing_perforated': 15.0,
    'concrete_block_solid': 22.0, 'concrete_block_perforated': 18.0,
    'concrete_block_acoustic': 20.0,
    'calcium_silicate_solid': 20.0, 'calcium_silicate_perforated': 18.0,
    'aerated_concrete_normal': 6.0, 'aerated_concrete_high': 7.0,
    'glass_block_solid': 25.0, 'glass_block_hollow': 14.0,
    'expanded_clay_panel': 12.0, 'gypsum_panel': 12.0,
    # floor finishes
    'ceramic_tiles': 20.0, 'natural_stone_floor': 30.0, 'parquet_glued': 8.0,
    'linoleum': 15.0, 'mastic_asphalt': 24.0,
    # not in tab. 28 by this name: a cement screed is taken as cement mortar (assumption)
    'cement_screed': 22.0,
}

# SIA 265:2021 tab. 8 (C24) and tab. 9 (GL24h): design values for humidity class 1
# (eta_w = 1.0, eta_t = 1.0), N/mm2. fc90_end_d = compression perpendicular to the grain
# at an end support. Unit weight from SIA 261 tab. 28. Section sizes are common Swiss
# stock sizes (assumption, check availability).
TIMBER = {
    'C24': {'fm_d': 14.1, 'fv_d': 1.5, 'fc90_end_d': 1.8, 'E': 11000.0, 'gamma': 5.0,
            'widths': [60, 80, 100, 120, 140, 160, 180, 200],
            'depths': [100, 120, 140, 160, 180, 200, 220, 240, 260, 280]},
    'GL24h': {'fm_d': 16.0, 'fv_d': 1.8, 'fc90_end_d': 2.5, 'E': 11500.0, 'gamma': 5.0,
              'widths': [100, 120, 140, 160, 180, 200, 220, 240],
              'depths': list(range(160, 1001, 40))},
}
TIMBER_CREEP = 0.6  # SIA 265:2021 tab. 5, conditioned timber, humidity class 1: w_inf = (1+phi) w0

# SIA 260:2013 tab. 3: indicative deflection limits (span / value) and their load case.
# Brittle incorporated elements: rare combination (20), incl. long-term effects.
# Ductile incorporated elements: frequent combination (21), incl. long-term effects.
# Use/operation and comfort: frequent combination, variable actions only.
# Appearance: quasi-permanent combination (22), incl. long-term effects.
DEFLECTION_FUNCTIONAL = {'brittle': (500.0, 'rare'), 'ductile': (350.0, 'frequent')}
DEFLECTION_VARIABLE = 350.0
DEFLECTION_APPEARANCE = 300.0

# Default for existing masonry when nothing is known. ASSUMPTION, not a SIA value: SIA 266
# "standard masonry" MB/MK is fxk = 7.0, fxd = 3.5 N/mm2 per manufacturers' design guides;
# 1960s masonry of unknown quality is taken lower until probed or tested.
FXD_EXISTING_DEFAULT = 2.0

# =============================================================================================
# 2. Steel sections
# =============================================================================================

# Rolled I-sections: name, h, b, tw, tf, r [mm], nominal dimensions (EN 10365).
I_SECTIONS = {
    'IPE': [
        ('IPE 80', 80, 46, 3.8, 5.2, 5), ('IPE 100', 100, 55, 4.1, 5.7, 7),
        ('IPE 120', 120, 64, 4.4, 6.3, 7), ('IPE 140', 140, 73, 4.7, 6.9, 7),
        ('IPE 160', 160, 82, 5.0, 7.4, 9), ('IPE 180', 180, 91, 5.3, 8.0, 9),
        ('IPE 200', 200, 100, 5.6, 8.5, 12), ('IPE 220', 220, 110, 5.9, 9.2, 12),
        ('IPE 240', 240, 120, 6.2, 9.8, 15), ('IPE 270', 270, 135, 6.6, 10.2, 15),
        ('IPE 300', 300, 150, 7.1, 10.7, 15), ('IPE 330', 330, 160, 7.5, 11.5, 18),
        ('IPE 360', 360, 170, 8.0, 12.7, 18), ('IPE 400', 400, 180, 8.6, 13.5, 21),
        ('IPE 450', 450, 190, 9.4, 14.6, 21), ('IPE 500', 500, 200, 10.2, 16.0, 21),
    ],
    'HEA': [
        ('HEA 100', 96, 100, 5.0, 8.0, 12), ('HEA 120', 114, 120, 5.0, 8.0, 12),
        ('HEA 140', 133, 140, 5.5, 8.5, 12), ('HEA 160', 152, 160, 6.0, 9.0, 15),
        ('HEA 180', 171, 180, 6.0, 9.5, 15), ('HEA 200', 190, 200, 6.5, 10.0, 18),
        ('HEA 220', 210, 220, 7.0, 11.0, 18), ('HEA 240', 230, 240, 7.5, 12.0, 21),
        ('HEA 260', 250, 260, 7.5, 12.5, 24), ('HEA 280', 270, 280, 8.0, 13.0, 24),
        ('HEA 300', 290, 300, 8.5, 14.0, 27), ('HEA 320', 310, 300, 9.0, 15.5, 27),
        ('HEA 340', 330, 300, 9.5, 16.5, 27), ('HEA 360', 350, 300, 10.0, 17.5, 27),
        ('HEA 400', 390, 300, 11.0, 19.0, 27),
    ],
    'HEB': [
        ('HEB 100', 100, 100, 6.0, 10.0, 12), ('HEB 120', 120, 120, 6.5, 11.0, 12),
        ('HEB 140', 140, 140, 7.0, 12.0, 12), ('HEB 160', 160, 160, 8.0, 13.0, 15),
        ('HEB 180', 180, 180, 8.5, 14.0, 15), ('HEB 200', 200, 200, 9.0, 15.0, 18),
        ('HEB 220', 220, 220, 9.5, 16.0, 18), ('HEB 240', 240, 240, 10.0, 17.0, 21),
        ('HEB 260', 260, 260, 10.0, 17.5, 24), ('HEB 280', 280, 280, 10.5, 18.0, 24),
        ('HEB 300', 300, 300, 11.0, 19.0, 27), ('HEB 320', 320, 300, 11.5, 20.5, 27),
        ('HEB 340', 340, 300, 12.0, 21.5, 27), ('HEB 360', 360, 300, 12.5, 22.5, 27),
        ('HEB 400', 400, 300, 13.5, 24.0, 27),
    ],
}

# Square hollow sections (outer width b, wall t) [mm]. Cold-formed (EN 10219) and
# hot-finished (EN 10210) share the list; corner radii differ (see shs_props).
SHS_SIZES = [(80, 4), (80, 5), (100, 4), (100, 5), (100, 6), (120, 5), (120, 6), (120, 8),
             (140, 6), (140, 8), (160, 6), (160, 8), (180, 8), (200, 8), (200, 10)]


def i_section_props(name, h, b, tw, tf, r):
    """Section properties of a rolled I-section from its nominal dimensions (mm units).

    Formulas with root fillets as used in steel producers' catalogues; selftest compares them
    with tabulated values.
    """
    hw = h - 2.0 * tf
    A = 2.0 * b * tf + hw * tw + (4.0 - math.pi) * r ** 2
    Iy = ((b * h ** 3 - (b - tw) * hw ** 3) / 12.0 + 0.03 * r ** 4
          + 0.2146 * r ** 2 * (hw - 0.4468 * r) ** 2)
    Iz = ((2.0 * tf * b ** 3 + hw * tw ** 3) / 12.0 + 0.03 * r ** 4
          + 0.2146 * r ** 2 * (tw + 0.4468 * r) ** 2)
    Wpl = (tw * h ** 2 / 4.0 + (b - tw) * (h - tf) * tf
           + (4.0 - math.pi) / 2.0 * r ** 2 * (h - 2.0 * tf) + (3.0 * math.pi - 10.0) / 3.0 * r ** 3)
    d = ((r + tw / 2.0) ** 2 + (r + tf) ** 2 - r ** 2) / (2.0 * r + tf)
    It = (2.0 / 3.0 * (b - 0.63 * tf) * tf ** 3 + hw * tw ** 3 / 3.0
          + 2.0 * (tw / tf) * (0.145 + 0.1 * r / tf) * d ** 4)
    Iw = Iz * (h - tf) ** 2 / 4.0
    Av = max(A - 2.0 * b * tf + (tw + 2.0 * r) * tf, hw * tw)  # EN 1993-1-1 6.2.6(3)a, eta = 1
    return {'name': name, 'kind': 'I', 'h': h, 'b': b, 'tw': tw, 'tf': tf, 'r': r,
            'A': A, 'Iy': Iy, 'Iz': Iz, 'Wel': 2.0 * Iy / h, 'Wpl': Wpl, 'It': It, 'Iw': Iw,
            'Av': Av, 'iz': math.sqrt(Iz / A), 'iy': math.sqrt(Iy / A),
            'mass': A * 1e-6 * 7850.0}


def _rounded_square(b, r):
    """Area and second moment (centroidal) of a b x b square with corner radius r."""
    k = 1.0 - math.pi / 4.0           # corner spandrel area / r^2
    s1 = 5.0 / 6.0 - math.pi / 4.0    # spandrel first moment / r^3, about the outer edge
    s2 = 1.0 - 5.0 * math.pi / 16.0   # spandrel second moment / r^4, about the outer edge
    corner = (b * b / 4.0) * k * r * r - b * s1 * r ** 3 + s2 * r ** 4
    return b * b - 4.0 * k * r * r, b ** 4 / 12.0 - 4.0 * corner


def shs_props(b, t, cold_formed=True):
    """Square hollow section. Corner radii: EN 10219 (cold-formed) or EN 10210 (hot-finished)."""
    if cold_formed:
        ro, ri = (2.0 * t, t) if t <= 6 else ((2.5 * t, 1.5 * t) if t <= 10 else (3.0 * t, 2.0 * t))
    else:
        ro, ri = 1.5 * t, t
    Ao, Io = _rounded_square(b, ro)
    Ai, Ii = _rounded_square(b - 2.0 * t, ri)
    A, I = Ao - Ai, Io - Ii
    tag = 'SHS' if cold_formed else 'SHS_HF'
    return {'name': '%s %dx%dx%g' % (tag, b, b, t), 'kind': 'SHS', 'cold_formed': cold_formed,
            'b': b, 't': t, 'h': b, 'A': A, 'I': I, 'i': math.sqrt(I / A), 'mass': A * 1e-6 * 7850.0}


def steel_sections(family):
    if family == 'any':
        out = []
        for fam in ('IPE', 'HEA', 'HEB'):
            out += steel_sections(fam)
        return sorted(out, key=lambda s: s['mass'])
    return [i_section_props(*row) for row in I_SECTIONS[family]]


def classify_bending(sec, fy):
    """Cross-section class in bending about y (EN 1993-1-1 tab. 5.2)."""
    eps = math.sqrt(235.0 / fy)
    cf = (sec['b'] - sec['tw'] - 2.0 * sec['r']) / 2.0 / sec['tf']
    cw = (sec['h'] - 2.0 * sec['tf'] - 2.0 * sec['r']) / sec['tw']
    fl = 1 if cf <= 9 * eps else 2 if cf <= 10 * eps else 3 if cf <= 14 * eps else 4
    wb = 1 if cw <= 72 * eps else 2 if cw <= 83 * eps else 3 if cw <= 124 * eps else 4
    return max(fl, wb)


def chi_curve(lam, alpha):
    """Reduction factor for flexural or lateral-torsional buckling (EN 1993-1-1 6.3.1.2 / 6.3.2.2)."""
    if lam <= 0.2:
        return 1.0
    phi = 0.5 * (1.0 + alpha * (lam - 0.2) + lam ** 2)
    return min(1.0, 1.0 / (phi + math.sqrt(phi ** 2 - lam ** 2)))


def mcr_i(sec, L_mm, C1=1.0):
    """Elastic critical moment of a doubly symmetric I-beam, load at the shear centre [N mm]."""
    E, G, Iz, It, Iw = E_STEEL, G_STEEL, sec['Iz'], sec['It'], sec['Iw']
    return (C1 * math.pi ** 2 * E * Iz / L_mm ** 2
            * math.sqrt(Iw / Iz + L_mm ** 2 * G * It / (math.pi ** 2 * E * Iz)))


# =============================================================================================
# 3. Snow and combinations
# =============================================================================================

def snow_sk(h0):
    """SIA 261:2020 eq. (10): snow load on flat ground [kN/m2], h0 = reference altitude [m]."""
    return max(0.9, (1.0 + (h0 / 350.0) ** 2) * 0.4)


def snow_mu1(slope_deg, snow_guards=False):
    """SIA 261:2020 fig. 2 and 5.3.4: roof shape coefficient mu1."""
    if snow_guards or slope_deg <= 30.0:
        return 0.8
    if slope_deg >= 60.0:
        return 0.0
    return 0.8 * (60.0 - slope_deg) / 30.0


def psi_snow(h0):
    """SIA 260:2013 tab. 2: psi = 1 - 60/h0, 1 - 250/h0, 1 - 1000/h0 (clamped at 0)."""
    if h0 <= 0:
        return (0.0, 0.0, 0.0)
    return tuple(max(0.0, 1.0 - k / h0) for k in (60.0, 250.0, 1000.0))


def make_psi(h0):
    def psi(group):
        if group == 'S':
            return psi_snow(h0)
        return PSI[group]
    return psi


def combos(var_groups, psi, which):
    """Factor sets for the variable groups (SIA 260:2013).

    which: 'uls' (type 2: 1.5 Q1 + 1.5 psi0 Qi), 'rare' (Q1 + psi0 Qi, eq. 20) or
    'frequent' (psi1 Q1 + psi2 Qi, eq. 21). Returns [(leading group, {group: factor})];
    permanent actions are handled by the caller.
    """
    if not var_groups:
        return [('-', {})]
    out = []
    for lead in var_groups:
        if which == 'uls':
            f = {lead: GAMMA_Q}
        elif which == 'rare':
            f = {lead: 1.0}
        else:
            f = {lead: psi(lead)[1]}
        for other in var_groups:
            if other == lead or {other, lead} in EXCLUSIVE:
                continue
            if which == 'uls':
                f[other] = GAMMA_Q * psi(other)[0]
            elif which == 'rare':
                f[other] = psi(other)[0]
            else:
                f[other] = psi(other)[2]
        out.append((lead, f))
    return out


# =============================================================================================
# 4. Beam analysis (simply supported, any combination of point, uniform and triangular loads)
# =============================================================================================

class Beam:
    """Simply supported beam of span L [m]. loads: dicts with type 'udl' | 'tri' | 'point'.

    Stores, per load group, shear V [kN], moment M [kN m], EI x deflection [kN m3] on a grid,
    and the support reactions. Distributed loads are integrated numerically (n intervals).
    """

    def __init__(self, L, loads, n=2000):
        self.L, self.n = float(L), n
        h = self.L / n
        self.x = [i * h for i in range(n + 1)]
        self.groups = {}
        for grp in sorted({ld['group'] for ld in loads}, key=group_order):
            V = [0.0] * (n + 1)
            M = [0.0] * (n + 1)
            RA = RB = 0.0
            w = [0.0] * (n + 1)
            has_dist = False
            for ld in loads:
                if ld['group'] != grp:
                    continue
                if ld['type'] == 'point':
                    P, xp = ld['P'], ld['x']
                    rb = P * xp / self.L
                    ra = P - rb
                    RA += ra
                    RB += rb
                    for i, xi in enumerate(self.x):
                        if xi <= xp:
                            V[i] += ra
                            M[i] += ra * xi
                        else:
                            V[i] += ra - P
                            M[i] += ra * xi - P * (xi - xp)
                    continue
                has_dist = True
                a, b = ld['a'], ld['b']
                for i, xi in enumerate(self.x):
                    if xi < a - 1e-9 or xi > b + 1e-9:
                        continue
                    if ld['type'] == 'udl':
                        w[i] += ld['w']
                    else:  # symmetric triangle, peak at mid-extent
                        half = (b - a) / 2.0
                        w[i] += ld['w'] * max(0.0, 1.0 - abs(xi - (a + half)) / half)
            if has_dist:
                tot = mom = 0.0
                for i in range(n):
                    tot += 0.5 * (w[i] + w[i + 1]) * h
                    mom += 0.5 * (w[i] * self.x[i] + w[i + 1] * self.x[i + 1]) * h
                rb = mom / self.L
                ra = tot - rb
                RA += ra
                RB += rb
                vd, cw, m = ra, 0.0, 0.0
                V[0] += ra
                for i in range(1, n + 1):
                    cw += 0.5 * (w[i - 1] + w[i]) * h
                    v_new = ra - cw
                    m += 0.5 * (vd + v_new) * h
                    vd = v_new
                    V[i] += v_new
                    M[i] += m
            self.groups[grp] = {'V': V, 'M': M, 'EId': self._ei_delta(M), 'RA': RA, 'RB': RB}
        # unit self-weight (1 kN/m over the full span), closed form
        L = self.L
        self.M1 = [xi * (L - xi) / 2.0 for xi in self.x]
        self.V1 = [L / 2.0 - xi for xi in self.x]
        self.EId1 = [xi * (L ** 3 - 2.0 * L * xi ** 2 + xi ** 3) / 24.0 for xi in self.x]

    def _ei_delta(self, M):
        """EI x deflection (downwards positive) from EI w'' = -M with w(0) = w(L) = 0."""
        n, h = self.n, self.L / self.n
        s1 = [0.0] * (n + 1)
        s2 = [0.0] * (n + 1)
        for i in range(1, n + 1):
            s1[i] = s1[i - 1] + 0.5 * (M[i - 1] + M[i]) * h
            s2[i] = s2[i - 1] + 0.5 * (s1[i - 1] + s1[i]) * h
        return [self.x[i] / self.L * s2[n] - s2[i] for i in range(n + 1)]

    def field(self, key, factors, gamma_g, sw):
        """Combined field: gamma_g x (G + self-weight) + sum(factor x group)."""
        unit = {'M': self.M1, 'V': self.V1, 'EId': self.EId1}[key]
        out = [gamma_g * sw * u for u in unit]
        if 'G' in self.groups and gamma_g:
            out = [o + gamma_g * g for o, g in zip(out, self.groups['G'][key])]
        for grp, f in factors.items():
            if grp in self.groups and f:
                out = [o + f * g for o, g in zip(out, self.groups[grp][key])]
        return out

    def reactions(self, factors, gamma_g, sw):
        ra = gamma_g * sw * self.L / 2.0
        rb = ra
        if 'G' in self.groups:
            ra += gamma_g * self.groups['G']['RA']
            rb += gamma_g * self.groups['G']['RB']
        for grp, f in factors.items():
            if grp in self.groups:
                ra += f * self.groups[grp]['RA']
                rb += f * self.groups[grp]['RB']
        return ra, rb


def group_order(g):
    order = ['G', 'A', 'B', 'C', 'D', 'E', 'F', 'H', 'S']
    return order.index(g) if g in order else len(order)


# =============================================================================================
# 5. Beam design
# =============================================================================================

def beam_candidates(spec):
    mat = spec.get('material', 'steel')
    n_mem = int(spec.get('members', 1))
    max_depth = spec.get('max_depth_mm')
    max_width = spec.get('max_width_mm')   # total width of all members (e.g. wall thickness)
    out = []
    if mat == 'steel':
        fy = FY[spec.get('grade', 'S235')]
        for s in steel_sections(spec.get('family', 'HEB')):
            if max_depth and s['h'] > max_depth:
                continue
            if max_width and n_mem * s['b'] > max_width:
                continue
            s = dict(s)
            s.update({'material': 'steel', 'fy': fy, 'grade': spec.get('grade', 'S235'),
                      'members': n_mem, 'cls': classify_bending(s, fy)})
            out.append(s)
    elif mat in TIMBER:
        tm = TIMBER[mat]
        widths = [int(spec['width_mm'])] if spec.get('width_mm') else tm['widths']
        for b in widths:
            if max_width and n_mem * b > max_width:
                continue
            for h in tm['depths']:
                if max_depth and h > max_depth:
                    continue
                out.append({'name': '%s %dx%d' % (mat, b, h), 'material': mat, 'b': b, 'h': h,
                            'A': b * h, 'I': b * h ** 3 / 12.0, 'W': b * h ** 2 / 6.0,
                            'members': n_mem, 'mass': b * h * 1e-6 * tm['gamma'] * 100.0})
        out.sort(key=lambda s: (s['A'], s['h']))
    else:
        raise ValueError('beam material must be steel, GL24h or C24')
    return out


def deflection_limit(spec):
    """(span divisor, load case, text) of the functional deflection check."""
    d = spec.get('deflection', 'brittle')
    if isinstance(d, (int, float)):
        return float(d), 'rare', 'span/%g under the rare combination (given)' % d
    lim, case = DEFLECTION_FUNCTIONAL[d]
    return lim, case, 'span/%g under the %s combination (SIA 260 tab. 3, %s elements)' % (
        lim, case, d)


def check_beam(beam, sec, spec, psi, var_groups):
    """All checks for one candidate section. Returns a result dict with utilisations."""
    L = beam.L
    n_mem = sec['members']
    steel = sec['material'] == 'steel'
    if steel:
        sw = sec['A'] * 1e-6 * UNIT_WEIGHT['steel'] * n_mem
        EI = E_STEEL * sec['Iy'] * 1e-9 * n_mem         # kN m2
        creep = 0.0
    else:
        tm = TIMBER[sec['material']]
        sw = sec['A'] * 1e-6 * tm['gamma'] * n_mem
        EI = tm['E'] * sec['I'] * 1e-9 * n_mem
        creep = TIMBER_CREEP
    uls = combos(var_groups, psi, 'uls')
    lim_fun, case_fun, lim_txt = deflection_limit(spec)
    functional = combos(var_groups, psi, case_fun)
    frequent = combos(var_groups, psi, 'frequent')
    # ULS envelope
    MEd = VEd = RA = RB = 0.0
    gov = '-'
    for lead, f in uls:
        M = beam.field('M', f, GAMMA_G, sw)
        V = beam.field('V', f, GAMMA_G, sw)
        m = max(M)
        if m > MEd:
            MEd, gov = m, lead
        VEd = max(VEd, max(abs(v) for v in V))
        ra, rb = beam.reactions(f, GAMMA_G, sw)
        RA, RB = max(RA, ra), max(RB, rb)
    # SLS deflections [mm]; long-term (creep) effects act on the quasi-permanent part
    qp = {g: psi(g)[2] for g in var_groups}
    lt = beam.field('EId', qp, 1.0, sw)
    w_fun = w_var = 0.0
    for lead, f in functional:
        tot = beam.field('EId', f, 1.0, sw)
        w_fun = max(w_fun, max(t + creep * q for t, q in zip(tot, lt)) / EI * 1000.0)
    for lead, f in frequent:
        w_var = max(w_var, max(beam.field('EId', f, 0.0, 0.0)) / EI * 1000.0)
    w_app = max((1.0 + creep) * q for q in lt) / EI * 1000.0
    res = {'section': sec['name'], 'members': n_mem, 'h_mm': sec['h'], 'self_weight_kNm': sw,
           'MEd': MEd, 'VEd': VEd, 'RA_Ed': RA, 'RB_Ed': RB, 'lead': gov,
           'w_fun_mm': w_fun, 'w_var_mm': w_var, 'w_app_mm': w_app,
           'w_fun_lim_mm': L * 1000.0 / lim_fun, 'w_var_lim_mm': L * 1000.0 / DEFLECTION_VARIABLE,
           'w_app_lim_mm': L * 1000.0 / DEFLECTION_APPEARANCE, 'lim_txt': lim_txt,
           'fun_case': case_fun, 'notes': []}
    if steel:
        fy = sec['fy']
        if sec['cls'] == 4:
            res['ok'] = False
            res['notes'].append('class 4 section, not handled')
            return res
        W = sec['Wpl'] if sec['cls'] <= 2 else sec['Wel']
        MRd = W * fy / GAMMA_M1 * 1e-6 * n_mem
        chi = 1.0
        if not spec.get('restrained', True):
            mcr = mcr_i(sec, L * 1000.0, float(spec.get('C1', 1.0)))
            lam = math.sqrt(W * fy / mcr)
            alpha = 0.21 if sec['h'] / sec['b'] <= 2.0 else 0.34
            chi = chi_curve(lam, alpha)
            res['notes'].append('LTB: lambda_LT=%.2f chi_LT=%.2f (C1=%g)'
                                % (lam, chi, float(spec.get('C1', 1.0))))
        MRd *= chi
        VRd = sec['Av'] * fy / math.sqrt(3.0) / GAMMA_M1 * 1e-3 * n_mem
        res.update({'MRd': MRd, 'VRd': VRd, 'class': sec['cls'], 'flange_mm': sec['b']})
        if VEd > 0.5 * VRd:
            res['notes'].append('V_Ed > 0.5 V_Rd: check M-V interaction')
    else:
        tm = TIMBER[sec['material']]
        MRd = sec['W'] * tm['fm_d'] * 1e-6 * n_mem
        VRd = sec['A'] * tm['fv_d'] / 1.5 * 1e-3 * n_mem
        res.update({'MRd': MRd, 'VRd': VRd, 'flange_mm': sec['b']})
        if sec['h'] / sec['b'] > 4.0 and not spec.get('restrained', True):
            res['notes'].append('slender timber beam (h/b > 4) without restraint: check tipping')
    res['u_M'] = MEd / MRd
    res['u_V'] = VEd / VRd
    res['u_w'] = max(w_fun / res['w_fun_lim_mm'], w_var / res['w_var_lim_mm'],
                     w_app / res['w_app_lim_mm'])
    res['ok'] = res['u_M'] <= 1.0 and res['u_V'] <= 1.0 and res['u_w'] <= 1.0
    return res


def design_beam(beam, spec, psi, var_groups):
    cands = beam_candidates(spec)
    if not cands:
        raise ValueError('no candidate section (check max_depth_mm / family / width)')
    results = [check_beam(beam, s, spec, psi, var_groups) for s in cands]
    idx = next((i for i, r in enumerate(results) if r['ok']), None)
    if idx is None:
        return None, results[-3:]
    shown = results[max(0, idx - 1):idx + 2]
    return results[idx], shown


# =============================================================================================
# 6. Supports: bearing on masonry, piers, posts, footing
# =============================================================================================

def post_candidates(family, grade):
    fy = FY[grade]
    if family in ('SHS', 'SHS_HF'):
        secs = [shs_props(b, t, family == 'SHS') for b, t in SHS_SIZES]
    else:
        secs = steel_sections(family)
    out = []
    for s in sorted(secs, key=lambda s: s['mass']):
        s = dict(s)
        s['fy'] = fy
        out.append(s)
    return out


def check_post(sec, N_Ed, height_m):
    fy = sec['fy']
    eps = math.sqrt(235.0 / fy)
    Lcr = height_m * 1000.0
    if sec['kind'] == 'SHS':
        c_t = (sec['b'] - 3.0 * sec['t']) / sec['t']
        if c_t > 42.0 * eps:
            return None  # class 4
        I, A = sec['I'], sec['A']
        alpha = 0.49 if sec['cold_formed'] else 0.21   # EN 1993-1-1 tab. 6.2: curves c / a
        axis = 'any'
    else:
        I, A = sec['Iz'], sec['A']
        alpha = 0.49                                   # rolled H, buckling about z-z: curve c
        axis = 'z-z'
    ncr = math.pi ** 2 * E_STEEL * I / Lcr ** 2
    lam = math.sqrt(A * fy / ncr)
    chi = chi_curve(lam, alpha)
    NRd = chi * A * fy / GAMMA_M1 * 1e-3
    return {'section': sec['name'], 'N_Ed': N_Ed, 'N_Rd': NRd, 'u': N_Ed / NRd, 'chi': chi,
            'lambda': lam, 'axis': axis, 'mass': sec['mass']}


def design_post(N_Ed, height_m, family='SHS', grade='S235'):
    for sec in post_candidates(family, grade):
        r = check_post(sec, N_Ed, height_m)
        if r and r['u'] <= 1.0:
            return r
    return None


def support_report(side, R_Ed, R_k, beam_res, sup, line_uls_kNm, warnings):
    """Checks for one support. sup: dict from the case file."""
    out = {'side': side, 'R_Ed': R_Ed, 'R_k': R_k, 'rows': []}
    kind = sup.get('type', 'masonry')
    n_mem = beam_res['members']
    flange = beam_res.get('flange_mm', 0)
    if kind in ('masonry', 'pier'):
        t = float(sup.get('wall_thickness_m', 0.15)) * 1000.0
        if 'fxd_Nmm2' in sup:
            fxd = float(sup['fxd_Nmm2'])
        else:
            fxd = FXD_EXISTING_DEFAULT
            warnings.append('%s support: masonry fxd = %.1f N/mm2 assumed (existing masonry, '
                            'unknown); probe or test it' % (side, fxd))
        a = float(sup.get('bearing_m', 0.2)) * 1000.0
        contact = min(n_mem * flange, t) if flange else t
        sig = R_Ed * 1e3 / (contact * a)
        out['rows'].append(('Direct bearing under the beam (%.0f x %.0f mm)' % (contact, a),
                            '%.2f N/mm2 vs fxd %.2f' % (sig, fxd), sig / fxd))
        a_req = R_Ed * 1e3 / (contact * fxd)
        out['rows'].append(('Bearing length needed directly on masonry', '%.0f mm' % a_req,
                            a_req / a))
        a_pad = R_Ed * 1e3 / (t * fxd)
        out['rows'].append(('Concrete pad (sommier) as wide as the %.0f mm wall: length of '
                            'masonry it must cover' % t, '%.0f mm' % a_pad, None))
        if beam_res.get('timber'):
            fc90 = beam_res['fc90_end_d']
            s90 = R_Ed * 1e3 / (beam_res['b_mm'] * n_mem * a)
            out['rows'].append(('Timber compression perpendicular to grain at the bearing',
                                '%.2f N/mm2 vs %.2f' % (s90, fc90), s90 / fc90))
        if kind == 'pier' or sup.get('pier_length_m'):
            if not sup.get('pier_length_m'):
                raise ValueError('%s support: type "pier" needs pier_length_m' % side)
            lp = float(sup['pier_length_m']) * 1000.0
            N = R_Ed + line_uls_kNm * float(sup['pier_length_m'])
            sp = N * 1e3 / (lp * t)
            out['rows'].append(('Pier %.0f x %.0f mm: beam reaction + own share of the wall load'
                                % (lp, t), 'N_Ed %.0f kN, %.2f N/mm2 vs fxd %.2f' % (N, sp, fxd),
                                sp / fxd))
            warnings.append('%s pier: stress compared to fxd without slenderness or eccentricity '
                            'reduction (SIA 266 kN factor): the engineer must check it' % side)
            out['N_found_Ed'] = N
        else:
            out['N_found_Ed'] = R_Ed
    elif kind == 'post':
        hpost = float(sup.get('height_m', 2.5))
        fam = sup.get('family', 'SHS')
        grade = sup.get('grade', 'S235')
        N = R_Ed + float(sup.get('extra_N_Ed_kN', 0.0))
        p = design_post(N, hpost, fam, grade)
        if p:
            out['rows'].append(('Steel post %s, buckling length %.2f m (%s)'
                                % (p['section'], hpost, fam), 'N_Ed %.0f kN / N_Rd %.0f kN'
                                % (N, p['N_Rd']), p['u']))
        else:
            out['rows'].append(('Steel post', 'no %s section in the list passes' % fam, None))
        out['post'] = p
        out['N_found_Ed'] = N
        warnings.append('%s post: pinned ends assumed, buckling length = post height; '
                        'connections and base plate not checked' % side)
    q_rd = sup.get('soil_qRd_kNm2')
    if q_rd:
        A_req = out['N_found_Ed'] / float(q_rd)
        out['rows'].append(('Footing under the support (soil q_Rd %.0f kN/m2, given)' % float(q_rd),
                            '%.2f m2, i.e. %.2f x %.2f m' % (A_req, math.sqrt(A_req),
                                                             math.sqrt(A_req)), None))
        warnings.append('%s footing: area from the support load only (footing self-weight, soil '
                        'on top and the existing foundation not included); soil q_Rd comes from '
                        'the engineer or a geotechnical report' % side)
    return out


# =============================================================================================
# 7. Load takedown from a case file
# =============================================================================================

def surface_g(item):
    """Permanent surface load [kN/m2] from layers + extras."""
    g = 0.0
    for layer in item.get('layers', []):
        if 'kNm2' in layer:
            g += float(layer['kNm2'])
        else:
            g += UNIT_WEIGHT[layer['material']] * float(layer['thickness_m'])
    return g + float(item.get('g_kNm2', 0.0)) + float(item.get('partitions_kNm2', 0.0))


def tributary(item):
    """Width [m] that turns a surface load on the slab into a line load on the wall/beam."""
    dist = item.get('distribution', 'simple')
    spans = [float(s) for s in item.get('spans_m', [])]
    factor = float(item.get('factor', 1.0))
    if dist == 'width':
        w, how = float(item['width_m']), 'given width'
    elif dist in ('simple', 'twoway'):
        if not spans:
            raise ValueError('%s: spans_m is needed' % item.get('name', '?'))
        w = sum(spans) / 2.0
        how = ('half of each span' if dist == 'simple'
               else 'two-way slab: half of each short span (peak of the 45° trapezoid)')
    elif dist == 'continuous':
        if len(spans) != 2:
            raise ValueError('%s: continuous needs two spans_m [left, right]' % item.get('name'))
        L1, L2 = spans
        ms = (L1 ** 3 + L2 ** 3) / (8.0 * (L1 + L2))   # support moment per unit load
        w = (L1 + L2) / 2.0 + ms / L1 + ms / L2
        how = 'middle support of a two-span continuous slab (x%.2f vs simple)' % (
            w / ((L1 + L2) / 2.0))
    else:
        raise ValueError('unknown distribution %r' % dist)
    if factor != 1.0:
        how += ', x %g' % factor
    return w * factor, how


def variable_part(item, area_factor, roof, slope, sk_info):
    """Variable loads of an item: list of (group, value) with value = surface load x area_factor."""
    out = []
    use = item.get('use')
    if use:
        grp, qk, _ = USE[use]
        q = float(item.get('q_kNm2', qk))
        out.append((grp, q * area_factor, 'cat. %s q=%.2f' % (use, q)))
    if roof and item.get('snow', True):
        h0, sk, Ce, Ct = sk_info
        s = snow_mu1(slope, item.get('snow_guards', False)) * Ce * Ct * sk
        out.append(('S', s * area_factor, 'snow s=%.2f' % s))
    return out


def takedown(case):
    """Build beam loads from the case. Returns (L, a0, loads, rows, warnings, sk_info, line_uls)."""
    warnings = []
    site = case.get('site', {})
    h0 = float(site.get('altitude_m', 500.0)) + float(site.get('h0_offset_m', 0.0))
    sk = snow_sk(h0)
    sk_info = (h0, sk, float(site.get('Ce', 1.0)), float(site.get('Ct', 1.0)))
    op = case['opening']
    clear = float(op['clear_span_m'])
    bearing = float(op.get('bearing_m', 0.2))
    L = clear + bearing          # centre to centre of bearings
    a0 = bearing / 2.0           # left jamb in beam coordinates
    loads, rows = [], []
    for item in case['above']:
        kind = item['kind']
        name = item.get('name', kind)
        a = float(item['x_from_m']) + a0 if 'x_from_m' in item else 0.0
        b = float(item['x_to_m']) + a0 if 'x_to_m' in item else L
        if kind in ('slab', 'roof'):
            roof = kind == 'roof'
            slope = float(item.get('slope_deg', 0.0))
            trib, how = tributary(item)
            g = surface_g(item)
            if roof and slope:
                g = g / math.cos(math.radians(slope))   # roof surface -> plan
            loads.append({'type': 'udl', 'group': 'G', 'w': g * trib, 'a': a, 'b': b})
            var = variable_part(item, trib, roof, slope, sk_info)
            for grp, v, _ in var:
                loads.append({'type': 'udl', 'group': grp, 'w': v, 'a': a, 'b': b})
            rows.append((name, '%s; width %.2f m' % (how, trib), 'g=%.2f kN/m2' % g,
                         g * trib, var))
        elif kind == 'wall':
            if 'g_kNm2' in item:
                gw = float(item['g_kNm2'])
                txt = 'wall %.2f kN/m2' % gw
            else:
                t = float(item['thickness_m'])
                gw = UNIT_WEIGHT[item['material']] * t
                pl = float(item.get('plaster_m', 0.03))
                gw += UNIT_WEIGHT['interior_render'] * pl
                txt = '%s %.0f mm + %.0f mm render' % (item['material'], t * 1000, pl * 1000)
            hgt = float(item['height_m'])
            loads.append({'type': 'udl', 'group': 'G', 'w': gw * hgt, 'a': a, 'b': b})
            rows.append((name, '%s, height %.2f m' % (txt, hgt), '%.2f kN/m2' % gw, gw * hgt, []))
        elif kind == 'masonry_over_opening':
            t = float(item['thickness_m'])
            gw = UNIT_WEIGHT[item['material']] * t + UNIT_WEIGHT['interior_render'] * float(
                item.get('plaster_m', 0.03))
            hgt = float(item['height_m'])
            arch = str(item.get('arching', 'none'))
            if arch in ('45', '60'):
                ang = math.radians(float(arch))
                apex = (L / 2.0) * math.tan(ang)
                if hgt >= apex and item.get('arching_ok', False):
                    loads.append({'type': 'tri', 'group': 'G', 'w': gw * apex, 'a': 0.0, 'b': L})
                    rows.append((name, 'arching, %s° triangle, apex %.2f m' % (arch, apex),
                                 '%.2f kN/m2' % gw, gw * apex / 2.0, []))
                    warnings.append('%s: arching assumed. Loads above the apex are still put on '
                                    'the beam (conservative); arching needs enough wall on both '
                                    'sides of the opening to take the thrust' % name)
                    continue
                warnings.append('%s: arching (%s°) rejected: %s; full masonry height used'
                                % (name, arch, 'masonry height %.2f m < apex %.2f m' % (hgt, apex)
                                   if hgt < apex else 'arching_ok not confirmed'))
            loads.append({'type': 'udl', 'group': 'G', 'w': gw * hgt, 'a': 0.0, 'b': L})
            rows.append((name, 'full height %.2f m' % hgt, '%.2f kN/m2' % gw, gw * hgt, []))
        elif kind == 'line':
            loads.append({'type': 'udl', 'group': 'G', 'w': float(item.get('g_kNm', 0.0)),
                          'a': a, 'b': b})
            var = []
            if item.get('q_kNm'):
                grp = USE[item.get('use', 'A1')][0]
                var.append((grp, float(item['q_kNm']), 'given'))
            if item.get('s_kNm'):
                var.append(('S', float(item['s_kNm']), 'given'))
            for grp, v, _ in var:
                loads.append({'type': 'udl', 'group': grp, 'w': v, 'a': a, 'b': b})
            rows.append((name, 'given line load', '', float(item.get('g_kNm', 0.0)), var))
        elif kind in ('point', 'area_point'):
            x = float(item['x_m']) + a0
            if kind == 'point':
                g = float(item.get('g_kN', 0.0))
                var = []
                if item.get('q_kN'):
                    var.append((USE[item.get('use', 'A1')][0], float(item['q_kN']), 'given'))
                if item.get('s_kN'):
                    var.append(('S', float(item['s_kN']), 'given'))
                how = 'given point load'
            else:
                area = float(item['area_m2'])
                roof = bool(item.get('roof', False))
                slope = float(item.get('slope_deg', 0.0))
                gs = surface_g(item)
                if roof and slope:
                    gs = gs / math.cos(math.radians(slope))
                g = gs * area
                var = variable_part(item, area, roof, slope, sk_info)
                how = 'tributary area %.2f m2' % area
            loads.append({'type': 'point', 'group': 'G', 'P': g, 'x': x})
            for grp, v, _ in var:
                loads.append({'type': 'point', 'group': grp, 'P': v, 'x': x})
            rows.append((name, '%s at x = %.2f m from the left jamb' % (how, x - a0), '', g, var,
                         'point'))
        else:
            raise ValueError('unknown item kind %r' % kind)
    return L, a0, loads, rows, warnings, sk_info


# =============================================================================================
# 8. Reports
# =============================================================================================

def md_table(head, rows):
    out = ['| ' + ' | '.join(head) + ' |', '|' + '|'.join(['---'] * len(head)) + '|']
    for r in rows:
        out.append('| ' + ' | '.join(str(c) for c in r) + ' |')
    return '\n'.join(out)


def u_txt(u):
    if u is None:
        return ''
    flag = 'OK' if u <= 1.0 else 'NOT OK'
    return '%.2f %s' % (u, flag)


def beam_table(results):
    rows = []
    for r in results:
        name = r['section'] + (' x%d' % r['members'] if r['members'] > 1 else '')
        rows.append((name, '%.0f' % r['h_mm'], '%.1f/%.1f' % (r['MEd'], r['MRd']),
                     '%.1f/%.1f' % (r['VEd'], r['VRd']),
                     '%.1f/%.1f' % (r['w_fun_mm'], r['w_fun_lim_mm']),
                     '%.1f/%.1f' % (r['w_var_mm'], r['w_var_lim_mm']),
                     '%.1f/%.1f' % (r['w_app_mm'], r['w_app_lim_mm']),
                     'OK' if r['ok'] else 'no'))
    case = results[0]['fun_case'] if results else 'rare'
    return md_table(['Section', 'h mm', 'M_Ed/M_Rd kNm', 'V_Ed/V_Rd kN',
                     'w functional (%s) mm' % case, 'w variable (frequent) mm',
                     'w appearance (quasi-perm.) mm', 'Passes'], rows)


def run_case(case):
    L, a0, loads, rows, warnings, sk_info = takedown(case)
    h0, sk, Ce, Ct = sk_info
    psi = make_psi(h0)
    var_groups = sorted({ld['group'] for ld in loads if ld['group'] != 'G'}, key=group_order)
    beam = Beam(L, loads)
    spec = case.get('beam', {})
    chosen, shown = design_beam(beam, spec, psi, var_groups)
    # line loads per metre over the whole span (partial loads and point loads excluded): used
    # for the report line, the pier's own share of the wall load and the props
    full = [ld for ld in loads if ld['type'] == 'udl' and ld['a'] <= 1e-6 and ld['b'] >= L - 1e-6]
    partial = any(ld['type'] != 'udl' or ld not in full for ld in loads)
    g_line = sum(ld['w'] for ld in full if ld['group'] == 'G')
    q_lines = {}
    for ld in full:
        if ld['group'] != 'G':
            q_lines[ld['group']] = q_lines.get(ld['group'], 0.0) + ld['w']
    line_uls = 0.0
    for lead, f in combos(var_groups, psi, 'uls'):
        line_uls = max(line_uls, GAMMA_G * g_line + sum(f.get(gp, 0.0) * v for gp, v in q_lines.items()))
    report = {'title': case.get('title', ''), 'span_m': L, 'clear_span_m': L - 2 * a0,
              'h0_m': h0, 'sk_kNm2': sk, 'groups': var_groups, 'rows': rows,
              'line_g_kNm': g_line, 'line_q_kNm': q_lines, 'line_uls_kNm': line_uls,
              'has_partial': partial,
              'beam': chosen, 'candidates': shown, 'warnings': warnings}
    if chosen is None:
        report['supports'] = []
        return report
    # characteristic reactions per group (with self-weight)
    sw = chosen['self_weight_kNm']
    Rk = {}
    for side, key in (('left', 'RA'), ('right', 'RB')):
        d = {'G': sw * L / 2.0 + (beam.groups['G'][key] if 'G' in beam.groups else 0.0)}
        for grp in var_groups:
            d[grp] = beam.groups[grp][key]
        Rk[side] = d
    sup_spec = case.get('supports', {})
    if chosen and spec.get('material', 'steel') in TIMBER:
        chosen['timber'] = True
        chosen['fc90_end_d'] = TIMBER[spec['material']]['fc90_end_d']
        chosen['b_mm'] = int(chosen['section'].split()[1].split('x')[0])
    report['supports'] = []
    for side, R_Ed in (('left', chosen['RA_Ed']), ('right', chosen['RB_Ed'])):
        sup = sup_spec.get(side, sup_spec) if isinstance(sup_spec, dict) else {}
        if 'left' in sup_spec or 'right' in sup_spec:
            sup = sup_spec.get(side, {})
        report['supports'].append(support_report(side, R_Ed, Rk[side], chosen, sup, line_uls,
                                                 warnings))
    # props during the works (characteristic, per metre of wall)
    props = case.get('props', {})
    spacing = float(props.get('spacing_m', 1.0))
    rows_per_side = int(props.get('rows', 2))
    q_tot = sum(q_lines.values())
    report['props'] = {'g_kNm': g_line, 'q_kNm': q_tot, 'spacing_m': spacing, 'rows': rows_per_side,
                       'per_prop_G_kN': g_line * spacing / rows_per_side,
                       'per_prop_GQ_kN': (g_line + q_tot) * spacing / rows_per_side}
    if GAMMA_M1 and spec.get('material', 'steel') == 'steel':
        warnings.append('steel resistance factor gamma_M1 = %.2f taken for SIA 263 (not checked '
                        'against the SIA 263 text)' % GAMMA_M1)
    if spec.get('restrained', True):
        warnings.append('beam assumed laterally restrained along its compression flange (slab or '
                        'masonry bearing on the top flange, packed tight). If not, set '
                        '"restrained": false')
    return report


def render_case(rep):
    out = []
    out.append('# %s' % (rep['title'] or 'Wall opening'))
    out.append('')
    out.append('Span (centre to centre of bearings) %.2f m, clear opening %.2f m. Snow: h0 = %.0f m, '
               's_k = %.2f kN/m2. Variable action groups: %s.'
               % (rep['span_m'], rep['clear_span_m'], rep['h0_m'], rep['sk_kNm2'],
                  ', '.join(rep['groups']) or 'none'))
    out.append('')
    out.append('## Load takedown (characteristic)')
    out.append('')
    trs = []
    for r in rep['rows']:
        unit = 'kN' if len(r) > 5 else 'kN/m'
        var = '; '.join('%s %.2f %s (%s)' % (g, v, unit, t) for g, v, t in r[4]) or '-'
        trs.append((r[0], r[1], r[2], '%.2f %s' % (r[3], unit), var))
    out.append(md_table(['Item', 'How it reaches the beam', 'Surface load', 'G', 'Q'], trs))
    out.append('')
    ql = ', '.join('%s %.2f' % (g, v) for g, v in rep['line_q_kNm'].items()) or '0'
    out.append('Line load over the whole span: g_k = %.2f kN/m, q_k = %s kN/m; ULS %.2f kN/m '
               '(without beam self-weight%s).'
               % (rep['line_g_kNm'], ql, rep['line_uls_kNm'],
                  '; point and partial loads come on top, see the table' if rep.get('has_partial')
                  else ''))
    out.append('')
    out.append('## Beam')
    out.append('')
    if rep['beam'] is None:
        out.append('**No section in the list passes.** Largest candidates:')
        out.append('')
        out.append(beam_table(rep['candidates']))
    else:
        b = rep['beam']
        out.append('**Lightest passing section: %s%s** (governing ULS combination: %s leading). '
                   'Utilisation: bending %.2f, shear %.2f, deflection %.2f. Deflection limit: %s.'
                   % (b['section'], ' x%d side by side' % b['members'] if b['members'] > 1 else '',
                      b['lead'], b['u_M'], b['u_V'], b['u_w'], b['lim_txt']))
        out.append('')
        out.append(beam_table(rep['candidates']))
        for note in b['notes']:
            out.append('')
            out.append('- ' + note)
        out.append('')
        out.append('## Supports')
        for s in rep['supports']:
            out.append('')
            rk = ', '.join('%s %.1f' % (g, v) for g, v in s['R_k'].items())
            out.append('**%s**: R_Ed = %.1f kN (characteristic: %s kN)'
                       % (s['side'].capitalize(), s['R_Ed'], rk))
            out.append('')
            out.append(md_table(['Check', 'Value', 'Utilisation'],
                                [(r[0], r[1], u_txt(r[2])) for r in s['rows']]))
        p = rep['props']
        out.append('')
        out.append('## Props during the works')
        out.append('')
        out.append('Line load to carry while the wall is cut: g_k = %.1f kN/m (+ q_k = %.1f kN/m if '
                   'the floors stay in use). With %d row(s) of props at %.2f m: %.1f kN per prop '
                   '(G only), %.1f kN (G + Q). Compare with the prop maker\'s table at the '
                   'extension used, and prop the floor below down to a stiff level.'
                   % (p['g_kNm'], p['q_kNm'], p['rows'], p['spacing_m'], p['per_prop_G_kN'],
                      p['per_prop_GQ_kN']))
    out.append('')
    out.append('## Assumptions and open points')
    out.append('')
    for w in rep['warnings']:
        out.append('- ' + w)
    out.append('- Pre-dimensioning only: the engineer verifies the existing slab after the change '
               'of supports, the foundations and soil, connections, fire and earthquake (SIA 269/8).')
    return '\n'.join(out)


# =============================================================================================
# 9. Bracing triage
# =============================================================================================

def pier_stiffness(l, t, h):
    """Relative lateral stiffness of a wall pier fixed at both ends (bending + shear, G = 0.4 E)."""
    I = t * l ** 3 / 12.0
    A = t * l
    return 1.0 / (h ** 3 / (12.0 * I) + 1.2 * h / (0.4 * A))


def run_bracing(data):
    h = float(data.get('storey_height_m', 2.5))
    plan = data.get('plan_m')
    cm = data.get('mass_centre_m') or ([plan[0] / 2.0, plan[1] / 2.0] if plan else None)
    res = {'title': data.get('title', ''), 'dirs': {}, 'flags': []}
    for d in ('x', 'y'):
        tot = {}
        for state in ('before', 'after'):
            area = k = kpos = 0.0
            slender = []
            for w in data['walls']:
                if w['dir'] != d:
                    continue
                t = float(w['t_m'])
                for l in w.get('%s_m' % state, []):
                    l = float(l)
                    hh = float(w.get('h_m', h))
                    area += l * t
                    ki = pier_stiffness(l, t, hh)
                    k += ki
                    kpos += ki * float(w['pos_m'])
                    if hh / l > 2.0:
                        slender.append('%s (%.2f m)' % (w['id'], l))
            tot[state] = {'area': area, 'k': k, 'centre': kpos / k if k else None,
                          'slender': slender}
        res['dirs'][d] = tot
        b, a = tot['before'], tot['after']
        if b['area'] == 0:
            continue
        da = (a['area'] - b['area']) / b['area']
        dk = (a['k'] - b['k']) / b['k'] if b['k'] else 0.0
        res['dirs'][d]['change_area'] = da
        res['dirs'][d]['change_k'] = dk
        if da < -0.10 or dk < -0.10:
            res['flags'].append('direction %s: wall area %+.0f %%, stiffness %+.0f %% -> needs an '
                                'engineer\'s seismic check of the change (SIA 269/8)'
                                % (d, da * 100, dk * 100))
        if cm and plan:
            # walls along x resist forces in x; their position is a y coordinate
            c = cm[1] if d == 'x' else cm[0]
            B = plan[1] if d == 'x' else plan[0]
            for state in ('before', 'after'):
                cen = tot[state]['centre']
                if cen is not None:
                    e = abs(cen - c)
                    tot[state]['ecc'] = e
                    tot[state]['ecc_ratio'] = e / B
            ea = tot['after'].get('ecc_ratio')
            if ea is not None and ea > 0.10:
                res['flags'].append('direction %s: stiffness centre %.0f %% of the building width '
                                    'away from the mass centre after the work -> torsion'
                                    % (d, ea * 100))
        if a['slender']:
            res['flags'].append('direction %s: slender piers (h/l > 2) brace little: %s'
                                % (d, ', '.join(a['slender'])))
    return res


def render_bracing(res):
    out = ['# Bracing triage: %s' % res['title'], '']
    rows = []
    for d, t in res['dirs'].items():
        b, a = t['before'], t['after']
        if not b['area']:
            continue
        ecc = lambda s: ('%.2f m (%.0f %%)' % (s['ecc'], s['ecc_ratio'] * 100)) if 'ecc' in s else '-'
        rows.append((d, '%.2f -> %.2f m2 (%+.0f %%)' % (b['area'], a['area'], t['change_area'] * 100),
                     '%+.0f %%' % (t['change_k'] * 100), ecc(b), ecc(a)))
    out.append(md_table(['Direction', 'Wall section area', 'Stiffness', 'Eccentricity before',
                         'Eccentricity after'], rows))
    out.append('')
    out.append('Stiffness: sum of the piers fixed at both ends (bending + shear), relative only. '
               'Thresholds (10 % change, 10 % eccentricity, h/l > 2) are triage values chosen for '
               'this tool, not SIA limits.')
    out.append('')
    for f in res['flags'] or ['No flag raised. This is not a seismic verification.']:
        out.append('- ' + f)
    return '\n'.join(out)


# =============================================================================================
# 10. Self-test
# =============================================================================================

# Catalogue values (cm2, cm4, cm3, cm4, cm4) to cross-check the geometry formulas and dimensions.
REF_I = {
    'IPE 100': (10.3, 171, 39.4, 15.9, 1.20), 'IPE 200': (28.5, 1943, 221, 142, 6.98),
    'IPE 300': (53.8, 8356, 628, 604, 20.1), 'IPE 400': (84.5, 23130, 1307, 1318, 51.1),
    'HEA 100': (21.2, 349, 83.0, 134, 5.24), 'HEA 200': (53.8, 3692, 429, 1336, 21.0),
    'HEA 300': (112.5, 18260, 1383, 6310, 85.2), 'HEB 100': (26.0, 450, 104, 167, 9.25),
    'HEB 200': (78.1, 5696, 642, 2003, 59.3), 'HEB 300': (149.1, 25170, 1869, 8563, 185),
}


def selftest():
    fails = []

    def check(label, got, ref, tol):
        ok = abs(got - ref) <= tol * abs(ref)
        if not ok:
            fails.append('%s: got %.4g, expected %.4g' % (label, got, ref))
        return ok

    allsec = {s['name']: s for fam in I_SECTIONS for s in steel_sections(fam)}
    for name, (A, Iy, Wpl, Iz, It) in REF_I.items():
        s = allsec[name]
        check(name + ' A', s['A'] / 100.0, A, 0.015)
        check(name + ' Iy', s['Iy'] / 1e4, Iy, 0.015)
        check(name + ' Wpl', s['Wpl'] / 1e3, Wpl, 0.015)
        check(name + ' Iz', s['Iz'] / 1e4, Iz, 0.015)
        check(name + ' It', s['It'] / 1e4, It, 0.05)
    s = shs_props(100, 5, True)
    check('SHS 100x5 cold-formed A', s['A'] / 100.0, 18.4, 0.015)
    check('SHS 100x5 cold-formed I', s['I'] / 1e4, 271.0, 0.015)
    # beam solver against closed forms (L = 5 m, EI = 1)
    L = 5.0
    b = Beam(L, [{'type': 'udl', 'group': 'G', 'w': 10.0, 'a': 0.0, 'b': L}])
    check('UDL M', max(b.groups['G']['M']), 10 * L ** 2 / 8, 0.001)
    check('UDL deflection', max(b.groups['G']['EId']), 5 * 10 * L ** 4 / 384, 0.001)
    check('UDL reaction', b.groups['G']['RA'], 25.0, 0.001)
    b = Beam(L, [{'type': 'point', 'group': 'G', 'P': 20.0, 'x': L / 2}])
    check('Point M', max(b.groups['G']['M']), 20 * L / 4, 0.001)
    check('Point deflection', max(b.groups['G']['EId']), 20 * L ** 3 / 48, 0.001)
    b = Beam(L, [{'type': 'point', 'group': 'G', 'P': 20.0, 'x': 1.5}])
    check('Point off-centre M', max(b.groups['G']['M']), 20 * 1.5 * 3.5 / L, 0.001)
    b = Beam(L, [{'type': 'tri', 'group': 'G', 'w': 12.0, 'a': 0.0, 'b': L}])
    check('Triangle M', max(b.groups['G']['M']), 12 * L ** 2 / 12, 0.002)
    check('Triangle deflection', max(b.groups['G']['EId']), 12 * L ** 4 / 120, 0.002)
    b = Beam(L, [{'type': 'udl', 'group': 'G', 'w': 8.0, 'a': 1.0, 'b': 3.0}])
    check('Partial UDL RA', b.groups['G']['RA'], 8 * 2 * (L - 2.0) / L, 0.003)
    # two-span continuous slab, equal spans: middle reaction 1.25 q L
    w, _ = tributary({'distribution': 'continuous', 'spans_m': [4.0, 4.0]})
    check('Two-span middle support', w, 1.25 * 4.0, 1e-9)
    # snow
    check('sk at h0 = 450 m', snow_sk(450.0), (1 + (450 / 350.0) ** 2) * 0.4, 1e-9)
    check('sk minimum', snow_sk(200.0), 0.9, 1e-9)
    check('mu1 at 45 deg', snow_mu1(45.0), 0.4, 1e-9)
    # combinations (SIA 260 eq. 20/21): psi for category A and snow at h0 = 450 m
    fr = dict(combos(['A', 'S'], make_psi(450.0), 'frequent'))
    check('frequent, A leads: psi1', fr['A']['A'], 0.5, 1e-9)
    check('frequent, snow leads: psi1', fr['S']['S'], 1.0 - 250.0 / 450.0, 1e-9)
    check('frequent, A accompanies: psi2', fr['S']['A'], 0.3, 1e-9)
    ul = dict(combos(['A', 'H', 'S'], make_psi(450.0), 'uls'))
    check('ULS, A leads: snow psi0 x 1.5', ul['A']['S'], 1.5 * (1.0 - 60.0 / 450.0), 1e-9)
    if 'S' in ul['H']:
        fails.append('roof maintenance load H combined with snow')
    # lateral-torsional buckling: IPE 300, L = 6 m, C1 = 1, hand calculation 90.5 kNm
    check('Mcr IPE 300 6 m', mcr_i(allsec['IPE 300'], 6000.0) / 1e6, 90.5, 0.01)
    # flexural buckling: HEB 160 S235, 3 m, z-z, curve c -> chi = 0.669 (hand calculation)
    p = dict(allsec['HEB 160'])
    p['fy'] = 235.0
    r = check_post(p, 100.0, 3.0)
    check('chi HEB 160 3 m', r['chi'], 0.669, 0.01)
    if fails:
        print('SELFTEST FAILED (%d):' % len(fails))
        for f in fails:
            print('  - ' + f)
        return 1
    print('selftest OK')
    return 0


# =============================================================================================
# 11. CLI
# =============================================================================================

def cmd_snow(args):
    h0 = args.altitude + args.h0_offset
    sk = snow_sk(h0)
    mu = snow_mu1(args.slope, args.snow_guards)
    s = mu * args.ce * args.ct * sk
    p0, p1, p2 = psi_snow(h0)
    print('h0 = %.0f m, s_k = %.3f kN/m2, mu1 = %.2f, roof snow s = %.3f kN/m2 (plan), '
          'psi0/1/2 = %.2f/%.2f/%.2f' % (h0, sk, mu, s, p0, p1, p2))


def cmd_beam(args):
    loads = []
    L = args.span
    if args.g:
        loads.append({'type': 'udl', 'group': 'G', 'w': args.g, 'a': 0.0, 'b': L})
    grp = USE[args.use][0]
    if args.q:
        loads.append({'type': 'udl', 'group': grp, 'w': args.q, 'a': 0.0, 'b': L})
    if args.s:
        loads.append({'type': 'udl', 'group': 'S', 'w': args.s, 'a': 0.0, 'b': L})
    for p in args.point or []:
        parts = [float(v) for v in p.split(',')]
        x, g, q = (parts + [0.0, 0.0])[:3]
        if g:
            loads.append({'type': 'point', 'group': 'G', 'P': g, 'x': x})
        if q:
            loads.append({'type': 'point', 'group': grp, 'P': q, 'x': x})
    if not loads:
        sys.exit('no load given')
    var_groups = sorted({ld['group'] for ld in loads if ld['group'] != 'G'}, key=group_order)
    spec = {'material': args.material, 'family': args.family, 'grade': args.grade,
            'members': args.members, 'max_depth_mm': args.max_depth, 'width_mm': args.width,
            'restrained': not args.unrestrained, 'C1': args.c1,
            'deflection': args.deflection if args.deflection in DEFLECTION_FUNCTIONAL
            else float(args.deflection), 'max_width_mm': args.max_width}
    beam = Beam(L, loads)
    chosen, shown = design_beam(beam, spec, make_psi(args.h0), var_groups)
    print(beam_table(shown))
    if chosen:
        print('\nLightest passing: %s (R_Ed left %.1f kN, right %.1f kN)'
              % (chosen['section'], chosen['RA_Ed'], chosen['RB_Ed']))
        for n in chosen['notes']:
            print('- ' + n)
    else:
        print('\nNo section passes.')


def cmd_sections(args):
    fam = args.family
    if fam in TIMBER:
        t = TIMBER[fam]
        print('%s: fm,d %.1f, fv,d %.1f, fc90,d (end) %.1f N/mm2, E %.0f N/mm2; widths %s; depths %s'
              % (fam, t['fm_d'], t['fv_d'], t['fc90_end_d'], t['E'], t['widths'], t['depths']))
        return
    if fam in ('SHS', 'SHS_HF'):
        rows = [(s['name'], '%.1f' % (s['A'] / 100), '%.0f' % (s['I'] / 1e4), '%.1f' % (s['i'] / 10),
                 '%.1f' % s['mass']) for s in (shs_props(b, t, fam == 'SHS') for b, t in SHS_SIZES)]
        print(md_table(['Section', 'A cm2', 'I cm4', 'i cm', 'kg/m'], rows))
        return
    rows = []
    for s in steel_sections(fam):
        rows.append((s['name'], '%.1f' % (s['A'] / 100), '%.0f' % (s['Iy'] / 1e4),
                     '%.0f' % (s['Wpl'] / 1e3), '%.0f' % (s['Iz'] / 1e4), '%.2f' % (s['It'] / 1e4),
                     '%.1f' % s['mass'], classify_bending(s, 235.0), classify_bending(s, 355.0)))
    print(md_table(['Section', 'A cm2', 'Iy cm4', 'Wpl,y cm3', 'Iz cm4', 'It cm4', 'kg/m',
                    'class S235', 'class S355'], rows))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0].endswith('.json'):
        path = argv[0]
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        if data.get('kind') == 'bracing':
            res = run_bracing(data)
            print(json.dumps(res, indent=1, default=str) if '--json' in argv else render_bracing(res))
        else:
            rep = run_case(data)
            print(json.dumps(rep, indent=1, default=str) if '--json' in argv else render_case(rep))
        return 0
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd')
    s = sub.add_parser('snow')
    s.add_argument('--altitude', type=float, required=True)
    s.add_argument('--h0-offset', type=float, default=0.0, help='SIA 261 annex D: -200..+500')
    s.add_argument('--slope', type=float, default=0.0)
    s.add_argument('--ce', type=float, default=1.0)
    s.add_argument('--ct', type=float, default=1.0)
    s.add_argument('--snow-guards', action='store_true')
    b = sub.add_parser('beam')
    b.add_argument('--span', type=float, required=True, help='centre to centre of bearings [m]')
    b.add_argument('--g', type=float, default=0.0, help='permanent line load [kN/m]')
    b.add_argument('--q', type=float, default=0.0, help='live line load [kN/m]')
    b.add_argument('--use', default='A1')
    b.add_argument('--s', type=float, default=0.0, help='snow line load [kN/m]')
    b.add_argument('--h0', type=float, default=500.0, help='snow reference altitude for psi')
    b.add_argument('--point', action='append', help='x,G,Q in m, kN, kN (x from left bearing)')
    b.add_argument('--material', default='steel', choices=['steel', 'GL24h', 'C24'])
    b.add_argument('--family', default='HEB', choices=['HEB', 'HEA', 'IPE', 'any'])
    b.add_argument('--grade', default='S235', choices=sorted(FY))
    b.add_argument('--members', type=int, default=1)
    b.add_argument('--max-depth', type=float)
    b.add_argument('--max-width', type=float, help='total width of all members, e.g. the wall')
    b.add_argument('--width', type=float, help='timber: fixed width')
    b.add_argument('--unrestrained', action='store_true')
    b.add_argument('--c1', type=float, default=1.0)
    b.add_argument('--deflection', default='brittle', help='brittle | ductile | number (span/x)')
    se = sub.add_parser('sections')
    se.add_argument('family', nargs='?', default='HEB',
                    choices=['IPE', 'HEA', 'HEB', 'SHS', 'SHS_HF', 'GL24h', 'C24'])
    sub.add_parser('selftest')
    args = ap.parse_args(argv)
    if args.cmd == 'snow':
        cmd_snow(args)
    elif args.cmd == 'beam':
        cmd_beam(args)
    elif args.cmd == 'sections':
        cmd_sections(args)
    elif args.cmd == 'selftest':
        return selftest()
    else:
        ap.print_help()
    return 0


if __name__ == '__main__':
    sys.exit(main())
