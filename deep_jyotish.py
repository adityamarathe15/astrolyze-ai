ZODIAC_SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
SEVEN_PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]

# Classical Parashari Bhinnashtakavarga benefic houses (1-indexed from each contributor)
BAV_RULES = {
    "Sun": {"Sun":[1,2,4,7,8,9,10,11], "Moon":[3,6,10,11], "Mars":[1,2,4,7,8,9,10,11], "Mercury":[3,5,6,9,10,11,12], "Jupiter":[5,6,9,11], "Venus":[6,7,12], "Saturn":[1,2,4,7,8,9,10,11], "Asc":[3,4,6,10,11,12]},
    "Moon": {"Sun":[3,6,7,8,10,11], "Moon":[1,3,6,7,10,11], "Mars":[2,3,5,6,9,10,11], "Mercury":[1,3,4,5,7,8,10,11], "Jupiter":[1,4,7,8,10,11,12], "Venus":[3,4,5,7,9,10,11], "Saturn":[3,5,6,11], "Asc":[3,6,10,11]},
    "Mars": {"Sun":[3,5,6,10,11], "Moon":[3,6,11], "Mars":[1,2,4,7,8,10,11], "Mercury":[3,5,6,11], "Jupiter":[6,10,11,12], "Venus":[6,8,11,12], "Saturn":[1,4,7,8,9,10,11], "Asc":[1,3,6,10,11]},
    "Mercury": {"Sun":[5,6,9,11,12], "Moon":[2,4,6,8,10,11], "Mars":[1,2,4,7,8,9,10,11], "Mercury":[1,3,5,6,9,10,11,12], "Jupiter":[6,8,11,12], "Venus":[1,2,3,4,5,8,9,11], "Saturn":[1,2,4,7,8,9,10,11], "Asc":[1,2,4,6,8,10,11]},
    "Jupiter": {"Sun":[1,2,3,4,7,8,9,10,11], "Moon":[2,5,7,9,11], "Mars":[1,2,4,7,8,10,11], "Mercury":[1,2,4,5,6,9,10,11], "Jupiter":[1,2,3,4,7,8,10,11], "Venus":[2,5,6,9,10,11], "Saturn":[3,5,6,12], "Asc":[1,2,4,5,6,7,9,10,11]},
    "Venus": {"Sun":[8,11,12], "Moon":[1,2,3,4,5,8,9,11,12], "Mars":[3,5,6,9,11,12], "Mercury":[3,5,6,9,11], "Jupiter":[5,8,9,10,11], "Venus":[1,2,3,4,5,8,9,10,11], "Saturn":[3,4,5,8,9,10,11], "Asc":[1,2,3,4,5,8,9,11]},
    "Saturn": {"Sun":[1,2,4,7,8,10,11], "Moon":[3,6,11], "Mars":[3,5,6,10,11,12], "Mercury":[6,8,9,10,11,12], "Jupiter":[5,6,11,12], "Venus":[6,11,12], "Saturn":[3,5,6,11], "Asc":[1,3,4,6,10,11]}
}

def compute_ashtakavarga(asc_idx: int, planets: dict):
    contrib_signs = {"Asc": asc_idx}
    for p in SEVEN_PLANETS:
        contrib_signs[p] = ZODIAC_SIGNS.index(planets[p]["sign"])

    bav = {p: [0]*12 for p in SEVEN_PLANETS}
    for target in SEVEN_PLANETS:
        for src, offsets in BAV_RULES[target].items():
            base = contrib_signs[src]
            for off in offsets:
                bav[target][(base + off - 1) % 12] += 1

    sav_by_sign = [sum(bav[p][s] for p in SEVEN_PLANETS) for s in range(12)]
    sav_by_house = [{"house": h, "sign": ZODIAC_SIGNS[(asc_idx + h - 1) % 12], "bindus": sav_by_sign[(asc_idx + h - 1) % 12]} for h in range(1, 13)]
    bav_by_house = {p: [bav[p][(asc_idx + h - 1) % 12] for h in range(1, 13)] for p in SEVEN_PLANETS}
    return {"SAV_Total": sum(sav_by_sign), "SAV_Houses": sav_by_house, "BAV_Houses": bav_by_house}

def compute_jaimini(asc_idx: int, planets: dict):
    # 7-Karaka scheme sorted by degree within sign descending
    ranked = sorted(SEVEN_PLANETS, key=lambda p: planets[p]["degree"], reverse=True)
    karaka_names = ["Atmakaraka (AK)", "Amatyakaraka (AmK)", "Bhratrukaraka (BK)", "Matrukaraka (MK)", "Putrakaraka (PK)", "Gnatikaraka (GK)", "Darakaraka (DK)"]
    karakas = [{"role": karaka_names[i], "planet": p, "degree": planets[p]["degree"], "sign": planets[p]["sign"], "d9_sign": planets[p]["d9_sign"]} for i, p in enumerate(ranked)]

    ak_planet = ranked[0]
    karakamsha_sign = planets[ak_planet]["d9_sign"]

    # Arudha Lagna (AL) & Upapada Lagna (UL)
    def calc_arudha(house_num):
        h_sign = (asc_idx + house_num - 1) % 12
        lord = SIGN_LORD[h_sign]
        l_sign = ZODIAC_SIGNS.index(planets[lord]["sign"])
        dist = (l_sign - h_sign) % 12
        arudha = (l_sign + dist) % 12
        if arudha == h_sign or arudha == (h_sign + 6) % 12:
            arudha = (arudha + 9) % 12
        return ZODIAC_SIGNS[arudha]

    # Jaimini Chara Dasha (12 signs)
    ninth_sign = (asc_idx + 8) % 12
    direct = ninth_sign in {0, 1, 2, 6, 7, 8}
    chara_dashas = []
    for i in range(12):
        s_idx = (asc_idx + i) % 12 if direct else (asc_idx - i) % 12
        lord = SIGN_LORD[s_idx]
        l_sign = ZODIAC_SIGNS.index(planets[lord]["sign"])
        yrs = ((l_sign - s_idx) % 12) if direct else ((s_idx - l_sign) % 12)
        if yrs == 0: yrs = 12
        chara_dashas.append({"sign": ZODIAC_SIGNS[s_idx], "lord": lord, "years": yrs})

    return {"Karakas": karakas, "Karakamsha_Lagna": karakamsha_sign, "Arudha_Lagna_AL": calc_arudha(1), "Upapada_Lagna_UL": calc_arudha(12), "Chara_Dasha": chara_dashas}

def compute_shodashvarga(asc_deg: float, planets: dict):
    def div_sign(full_deg, d):
        s = int(full_deg // 30)
        rem = full_deg % 30
        part = int(rem // (30.0 / d))
        if d == 1: return s
        if d == 2: return 4 if ((s % 2 == 0 and rem < 15) or (s % 2 == 1 and rem >= 15)) else 3
        if d == 3: return (s + part * 4) % 12
        if d == 4: return (s + part * 3) % 12
        if d == 7: return ((s if s % 2 == 0 else (s + 6)) + part) % 12
        if d == 9: return int((full_deg * 9) // 30) % 12
        if d == 10: return ((s if s % 2 == 0 else (s + 8)) + part) % 12
        if d == 12: return (s + part) % 12
        if d == 16: return ([0, 4, 8][s % 3] + part) % 12
        if d == 24: return ((4 if s % 2 == 0 else 3) + part) % 12
        if d == 60: return (s + part) % 12
        return s

    vargas = [1, 2, 3, 4, 7, 9, 10, 12, 16, 24, 60]
    table = {"Ascendant": {f"D{v}": ZODIAC_SIGNS[div_sign(asc_deg, v)] for v in vargas}}
    for p_name, p in planets.items():
        full_deg = ZODIAC_SIGNS.index(p["sign"]) * 30.0 + p["degree"]
        table[p_name] = {f"D{v}": ZODIAC_SIGNS[div_sign(full_deg, v)] for v in vargas}
    return table

def compute_drishti_and_war(planets: dict):
    special = {"Mars": [4, 7, 8], "Jupiter": [5, 7, 9], "Saturn": [3, 7, 10], "Rahu": [5, 7, 9], "Ketu": [5, 7, 9]}
    aspects = []
    p_names = list(planets.keys())
    for p1 in p_names:
        h1 = planets[p1]["house"]
        drishtis = special.get(p1, [7])
        for off in drishtis:
            target_h = ((h1 - 1 + off - 1) % 12) + 1
            for p2 in p_names:
                if p1 != p2 and planets[p2]["house"] == target_h:
                    aspects.append(f"{p1} (H{h1}) aspects {p2} (H{target_h}) via {off}th Drishti")

    # Planetary War (Graha Yuddha): true planets within 1 degree in same sign
    wars = []
    war_candidates = ["Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    for i in range(len(war_candidates)):
        for j in range(i + 1, len(war_candidates)):
            a, b = war_candidates[i], war_candidates[j]
            if planets[a]["sign"] == planets[b]["sign"]:
                diff = abs(planets[a]["degree"] - planets[b]["degree"])
                if diff <= 1.0:
                    winner = a if planets[a]["degree"] < planets[b]["degree"] else b
                    loser = b if winner == a else a
                    wars.append(f"Graha Yuddha ({diff:.2f}° apart): {winner} defeats {loser} in {planets[a]['sign']}")
    return {"Aspects": aspects, "Planetary_Wars": wars}
