ZODIAC_SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
FRIENDS = {
    "Sun": {"Moon", "Mars", "Jupiter"}, "Moon": {"Sun", "Mercury"}, "Mars": {"Sun", "Moon", "Jupiter"},
    "Mercury": {"Sun", "Venus"}, "Jupiter": {"Sun", "Moon", "Mars"}, "Venus": {"Mercury", "Saturn"}, "Saturn": {"Mercury", "Venus"}
}
ENEMIES = {
    "Sun": {"Venus", "Saturn"}, "Moon": set(), "Mars": {"Mercury"}, "Mercury": {"Moon"},
    "Jupiter": {"Mercury", "Venus"}, "Venus": {"Sun", "Moon"}, "Saturn": {"Sun", "Moon", "Mars"}
}
# Index 0..26 for Ashwini..Revati: (Gana: 0=Deva,1=Manushya,2=Rakshasa | Nadi: 0=Adi,1=Madhya,2=Antya | Yoni: 0..13)
NAK_META = [
    (0,0,0), (1,1,1), (2,2,2), (1,2,3), (0,1,3), (1,0,4), (0,0,5), (0,1,2), (2,2,5),
    (2,2,6), (1,1,6), (1,0,7), (0,0,8), (2,1,9), (0,2,8), (2,2,9), (0,1,10), (2,0,10),
    (2,0,4), (1,1,11), (1,2,12), (0,2,11), (2,1,13), (2,0,0), (1,0,13), (1,1,7), (0,2,1)
]
VARNA_BY_SIGN = [2, 1, 0, 3, 2, 1, 0, 3, 2, 1, 0, 3] # 3=Brahmin, 2=Kshatriya, 1=Vaishya, 0=Shudra
VASHYA_BY_SIGN = [0, 0, 1, 3, 4, 1, 1, 2, 0, 3, 1, 3] # 0=Chatushpada, 1=Manava, 2=Keeta, 3=Jalachara, 4=Vanachara

def compute_ashtakoota(chart_a: dict, chart_b: dict):
    moon_a, moon_b = chart_a["Planets"]["Moon"], chart_b["Planets"]["Moon"]
    s_a, s_b = ZODIAC_SIGNS.index(moon_a["sign"]), ZODIAC_SIGNS.index(moon_b["sign"])
    deg_a, deg_b = (s_a * 30.0) + moon_a["degree"], (s_b * 30.0) + moon_b["degree"]
    n_a, n_b = int(deg_a // (360.0 / 27.0)), int(deg_b // (360.0 / 27.0))

    # 1. Varna (1)
    varna = 1.0 if VARNA_BY_SIGN[s_a] >= VARNA_BY_SIGN[s_b] else 0.0

    # 2. Vashya (2)
    va, vb = VASHYA_BY_SIGN[s_a], VASHYA_BY_SIGN[s_b]
    if va == vb: vashya = 2.0
    elif {va, vb} in [{1, 0}, {1, 3}]: vashya = 1.0
    elif 2 in {va, vb} or 4 in {va, vb}: vashya = 0.0
    else: vashya = 0.5

    # 3. Tara (3)
    t1 = (((n_b - n_a) % 27) + 1) % 9 or 9
    t2 = (((n_a - n_b) % 27) + 1) % 9 or 9
    bad_tara = {3, 5, 7}
    tara = 3.0 if (t1 not in bad_tara and t2 not in bad_tara) else (1.5 if (t1 not in bad_tara or t2 not in bad_tara) else 0.0)

    # 4. Yoni (4)
    ya, yb = NAK_META[n_a][2], NAK_META[n_b][2]
    enmity_pairs = [{0,8}, {1,13}, {2,11}, {3,12}, {4,10}, {5,6}, {7,9}]
    if ya == yb: yoni = 4.0
    elif {ya, yb} in enmity_pairs: yoni = 0.0
    else: yoni = 2.0

    # 5. Graha Maitri (5)
    la, lb = SIGN_LORD[s_a], SIGN_LORD[s_b]
    if la == lb: maitri = 5.0
    else:
        r1 = 1 if lb in FRIENDS[la] else (-1 if lb in ENEMIES[la] else 0)
        r2 = 1 if la in FRIENDS[lb] else (-1 if la in ENEMIES[lb] else 0)
        maitri = {(1,1): 5.0, (1,0): 4.0, (0,1): 4.0, (0,0): 3.0, (1,-1): 1.0, (-1,1): 1.0, (0,-1): 0.5, (-1,0): 0.5, (-1,-1): 0.0}[(r1, r2)]

    # 6. Gana (6)
    ga, gb = NAK_META[n_a][0], NAK_META[n_b][0]
    if ga == gb: gana = 6.0
    elif {ga, gb} == {0, 1}: gana = 5.0
    elif (ga == 2 and gb == 0) or (ga == 0 and gb == 2): gana = 1.0
    else: gana = 0.0

    # 7. Bhakoot (7)
    dist = ((s_b - s_a) % 12) + 1
    bhakoot_dosha = dist in {2, 12, 5, 9, 6, 8}
    bhakoot = 0.0 if bhakoot_dosha else 7.0
    bhakoot_cancel = bhakoot_dosha and (la == lb or maitri >= 4.0)

    # 8. Nadi (8)
    na, nb = NAK_META[n_a][1], NAK_META[n_b][1]
    nadi_dosha = (na == nb) and (n_a != n_b)
    nadi = 0.0 if na == nb else 8.0

    total = round(varna + vashya + tara + yoni + maitri + gana + bhakoot + nadi, 1)
    manglik_houses = {1, 4, 7, 8, 12}
    m_a = chart_a["Planets"]["Mars"]["house"] in manglik_houses
    m_b = chart_b["Planets"]["Mars"]["house"] in manglik_houses

    return {
        "total_score": total,
        "max_score": 36,
        "verdict": "Exceptional Match" if total >= 32 else ("Good Match" if total >= 24 else ("Acceptable (Review Doshas)" if total >= 18 else "Below Threshold (Needs Deep Chart Check)")),
        "kootas": [
            {"name": "Varna", "area": "Values & Temperament", "score": varna, "max": 1},
            {"name": "Vashya", "area": "Mutual Attraction", "score": vashya, "max": 2},
            {"name": "Tara", "area": "Fortune & Wellbeing", "score": tara, "max": 3},
            {"name": "Yoni", "area": "Physical & Instinctive", "score": yoni, "max": 4},
            {"name": "Graha Maitri", "area": "Mental Rapport", "score": maitri, "max": 5},
            {"name": "Gana", "area": "Behavioral Nature", "score": gana, "max": 6},
            {"name": "Bhakoot", "area": "Emotional & Family Harmony", "score": bhakoot, "max": 7},
            {"name": "Nadi", "area": "Health & Constitutional", "score": nadi, "max": 8}
        ],
        "doshas": {
            "Nadi_Dosha": nadi_dosha,
            "Bhakoot_Dosha": bhakoot_dosha,
            "Bhakoot_Cancelled_By_Lord_Friendship": bhakoot_cancel,
            "Partner_A_Manglik": m_a,
            "Partner_B_Manglik": m_b
        }
    }
