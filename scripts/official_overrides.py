"""Verified replacements for values that are wrong or missing in upstream feeds.

Every entry names the official publication it came from. Builders import this module,
so a scheduled refresh cannot bring the upstream errors back. Remove an entry only after
the upstream feed has been corrected and the change is logged in CORRECTIONS.md.
"""

# CBS Statistical Abstract of Israel 2024, Table 2.29 (published 9 Jan 2025).
# https://www.cbs.gov.il/he/publications/DocLib/2024/2.ShnatonPopulation/st02_29.pdf
# The CBS series API (path 2,2,1) repeats 2007 and 2008 births for 2004 and 2005, returns no
# marriage or divorce totals for 2004-2012, and gives 2003 totals that do not equal the sum of
# the religious groups. The printed table does add up.
BIRTHS_TOTAL = {'2004': 145207, '2005': 143913}
MARRIAGES = {  # year: (total, Jews, Muslims)
    '2003': (39154, 29649, 8006), '2004': (39855, 29969, 8395), '2005': (41029, 31284, 8280),
    '2006': (44685, 33880, 9273), '2007': (46448, 35504, 9235), '2008': (50038, 37446, 10742),
    '2009': (48997, 37165, 9999), '2010': (47855, 35887, 10220), '2011': (51271, 38936, 10464),
    '2012': (50474, 37751, 10766),
}
DIVORCES = {
    '2003': (10689, 9506, 1036), '2004': (11181, 9955, 1112), '2005': (11030, 9767, 1136),
    '2006': (13439, 11392, 1134), '2007': (13105, 10996, 1225), '2008': (13488, 11304, 1313),
    '2009': (13233, 10928, 1393), '2010': (13042, 10466, 1658), '2011': (13460, 10731, 1789),
    '2012': (13685, 11037, 1786),
}

# CBS Statistical Abstract, Table 2.35 (the file named in build_aliyah_waves.py), read on 25 December 2026.
# With 2023 and 2024 these totals add up to the CBS total for 2020-2024 (197,154).
# Used only if the current table cannot be parsed for these years.
ALIYAH_BY_CONTINENT = {
    2020: dict(total=19714, europe=13849, asia=856, africa=348, amer_oc=4203, not_known=458, pct_eu_am=93.7, pct_as_af=6.3),
    2021: dict(total=25496, europe=17058, asia=1372, africa=571, amer_oc=5955, not_known=540, pct_eu_am=92.2, pct_as_af=7.8),
    2022: dict(total=74807, europe=66502, asia=1431, africa=535, amer_oc=5494, not_known=845, pct_eu_am=97.3, pct_as_af=2.7),
}

# Vote counts misprinted on the IDI election pages, 1949-1996. With these replacements the list
# votes add up to the official number of valid votes in every election from 1951 to 2013.
# Sources: the same party on IDI's own party pages (Rafi), the Jewish Virtual Library election
# tables (Herut 1959, Tzomet 1992, Meretz 1996) and Wikipedia's tables, which cite Nohlen et al.
# (knesset, printed_votes, seats): correct_votes
ELECTION_VOTES = {
    (4, 138599, 17): 130515,   # Herut
    (4, 3561, 0): 4651,        # Progress and Work
    (6, 42654, 10): 95328,     # Rafi (42,654 is the National List's 1969 result)
    (6, 16034, 2): 16464,      # Shituf Ve-Ahva (Cooperation and Brotherhood)
    (11, 38102, 2): 38012,     # Progressive List for Peace
    (12, 70370, 3): 70730,     # Tehiya
    (12, 1574, 0): 1579,       # Silent Power
    (13, 165366, 8): 166366,   # Tzomet
    (14, 226775, 9): 226275,   # Meretz
    (14, 2388, 0): 2338,       # Men's Rights in the Family
}

# Official valid votes, Knesset 1-19 (CBS Table 27.2 / IDI election pages). The 1949 list votes
# add up to 434,677, seven fewer than the official total; the source of that gap is not known.
OFFICIAL_VALID_VOTES = {
    1: 434684, 2: 687492, 3: 853219, 4: 969337, 5: 1006964, 6: 1206728, 7: 1367743,
    8: 1566855, 9: 1747820, 10: 1937366, 11: 2073321, 12: 2283123, 13: 2616841, 14: 3052130,
    15: 3309416, 16: 3148364, 17: 3137064, 18: 3373490, 19: 3792742,
}

# Eligible voters and turnout where the scraped page disagrees with the official count.
ELECTION_META = {
    1: {'turnout_pct': 86.9}, 6: {'eligible': 1499709}, 7: {'turnout_pct': 81.7},
    18: {'turnout_pct': 64.7},
    22: {'eligible': 6394030, 'turnout_pct': 69.83},  # CEC final results, 25 Sep 2019
}


def check_valid_votes(knesset, list_votes):
    """Stop the build if the lists do not add up to the official number of valid votes."""
    official = OFFICIAL_VALID_VOTES.get(knesset)
    if official is not None and abs(official - list_votes) > 10:
        raise SystemExit(f'Knesset {knesset}: lists add up to {list_votes:,}, official total is {official:,}')


# Map points that the Wikipedia lookup got wrong (longitude, latitude; GeoNames / Wikipedia).
# Shomeron was placed in Jerusalem and El'ad south of Lod; two neighbouring towns shared one point.
COORDINATES = {
    'Shomeron': (35.1172, 32.1067),        # council offices, Barkan Industrial Park
    "El'ad": (34.9511, 32.0522),
    'Qiryat Motzkin': (35.0776, 32.8371),
    'Qiryat Bialik': (35.0858, 32.8275),
}


def apply_triplet(rows, table):
    """rows: [year, total, jews, muslims, ...]; replaces the first three values where listed."""
    for r in rows:
        if r[0] in table:
            r[1], r[2], r[3] = table[r[0]]
    return rows
