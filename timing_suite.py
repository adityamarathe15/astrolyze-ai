from datetime import datetime, timedelta, timezone
import pytz
import swisseph as swe

ZODIAC_SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
NAK_LORDS = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"] * 3
NAK_NAMES = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha",
    "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
]
DASHA_YEARS = {"Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7, "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17}
DASHA_SEQ = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]

YOGINI_ORDER = [("Mangala", "Moon", 1), ("Pingala", "Sun", 2), ("Dhanya", "Jupiter", 3), ("Bhramari", "Mars", 4), ("Bhadrika", "Mercury", 5), ("Ulka", "Saturn", 6), ("Siddha", "Venus", 7), ("Sankata", "Rahu", 8)]

def compute_yogini_dasha(moon_deg: float, birth_dt_utc: datetime):
    nak_idx = int(moon_deg // (360.0 / 27.0))
    frac_rem = 1.0 - ((moon_deg % (360.0 / 27.0)) / (360.0 / 27.0))
    start_idx = (nak_idx + 3) % 8
    curr = birth_dt_utc
    timeline = []
    for cycle in range(2):
        for i in range(8):
            y_name, planet, yrs = YOGINI_ORDER[(start_idx + i) % 8]
            dur = yrs * frac_rem if (cycle == 0 and i == 0) else yrs
            end = curr + timedelta(days=dur * 365.2425)
            timeline.append({"yogini": y_name, "planet": planet, "start": curr.strftime("%Y-%m-%d"), "end": end.strftime("%Y-%m-%d")})
            curr = end
    return timeline

def get_kp_sublord(deg: float):
    nak_span = 360.0 / 27.0
    nak_idx = int(deg // nak_span)
    star_lord = NAK_LORDS[nak_idx]
    rem_in_nak = deg % nak_span
    start_i = DASHA_SEQ.index(star_lord)
    acc = 0.0
    sub_lord = star_lord
    for i in range(9):
        cand = DASHA_SEQ[(start_i + i) % 9]
        span = nak_span * (DASHA_YEARS[cand] / 120.0)
        if rem_in_nak <= acc + span + 1e-9:
            sub_lord = cand
            break
        acc += span
    sign_idx = int(deg // 30)
    return {"sign": ZODIAC_SIGNS[sign_idx], "sign_lord": SIGN_LORD[sign_idx], "nakshatra": NAK_NAMES[nak_idx], "star_lord": star_lord, "sub_lord": sub_lord}

def compute_kp_cusps(jd: float, lat: float, lon: float):
    cusps, _ = swe.houses_ex(jd, lat, lon, b'P', swe.FLG_SIDEREAL)
    return [{"house": h + 1, "degree": round(cusps[h] % 30, 2), **get_kp_sublord(cusps[h])} for h in range(12)]

def compute_lifetime_sade_sati(birth_year: int, moon_sign_idx: int):
    # Scan quarterly from birth_year to birth_year + 65
    events = []
    prev_phase = None
    for yr in range(birth_year, birth_year + 66):
        for q_month in (1, 4, 7, 10):
            jd = swe.julday(yr, q_month, 15, 0.0)
            sa_deg = swe.calc_ut(jd, swe.SATURN, swe.FLG_SIDEREAL)[0][0]
            sa_sign = int(sa_deg // 30)
            rel = ((sa_sign - moon_sign_idx) % 12) + 1
            phase = {12: "Sade Sati Rising (12th)", 1: "Sade Sati Peak (1st)", 2: "Sade Sati Setting (2nd)", 4: "Kantaka Dhaiya (4th)", 8: "Ashtama Dhaiya (8th)"}.get(rel, "Clear")
            if phase != prev_phase:
                events.append({"date": f"{yr}-{q_month:02d}", "phase": phase, "saturn_sign": ZODIAC_SIGNS[sa_sign]})
                prev_phase = phase
    return [e for e in events if e["phase"] != "Clear"]

def compute_daily_tarabala(natal_moon_deg: float, natal_moon_sign_idx: int):
    now_utc = datetime.now(timezone.utc)
    jd = swe.julday(now_utc.year, now_utc.month, now_utc.day, now_utc.hour + now_utc.minute / 60.0)
    tr_moon_deg = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL)[0][0]
    natal_nak = int(natal_moon_deg // (360.0 / 27.0))
    tr_nak = int(tr_moon_deg // (360.0 / 27.0))
    tr_sign = int(tr_moon_deg // 30)

    tara_num = (((tr_nak - natal_nak) % 27) + 1) % 9 or 9
    tara_map = {
        1: ("Janma (Birth Star)", 65, "Self-focus; avoid major risks"),
        2: ("Sampat (Wealth)", 92, "Highly auspicious for finance & career moves"),
        3: ("Vipat (Obstacle)", 35, "Double-check details; avoid impulsive decisions"),
        4: ("Kshema (Wellbeing)", 88, "Smooth execution, stability & support"),
        5: ("Pratyak (Friction)", 40, "Expect minor delays; stay patient"),
        6: ("Sadhaka (Achievement)", 95, "Peak productivity & breakthrough momentum"),
        7: ("Naidhana (Caution)", 25, "Rest, review & avoid high-stakes commitments"),
        8: ("Mitra (Friendly)", 85, "Great for networking, collaboration & interviews"),
        9: ("Parama Mitra (Supreme Ally)", 94, "Strong tailwinds & mentor/authority favor")
    }
    t_name, score, tip = tara_map[tara_num]
    chandra_house = ((tr_sign - natal_moon_sign_idx) % 12) + 1
    chandrabala_ok = chandra_house not in {6, 8, 12}
    return {
        "Today_Moon_Nakshatra": NAK_NAMES[tr_nak],
        "Today_Moon_Sign": ZODIAC_SIGNS[tr_sign],
        "Tarabala": t_name,
        "Day_Score": score if chandrabala_ok else max(20, score - 20),
        "Chandrabala": f"Favorable (H{chandra_house} from Moon)" if chandrabala_ok else f"Chandrashtama/Dusthana (H{chandra_house} from Moon)",
        "Action_Guidance": tip
    }

def verify_life_event(event_date: str, event_label: str, chart: dict):
    # Checks which Vimshottari MD/AD, Yogini Dasha & Gochar Jupiter/Saturn were active on event_date
    active_md, active_ad = "Unknown", "Unknown"
    for m in chart.get("Vimshottari_Mahadasha", []):
        if m["start"] <= event_date <= m["end"]:
            active_md = m["lord"]
            for a in m.get("antardashas", []):
                if a["start"] <= event_date <= a["end"]:
                    active_ad = a["lord"]
                    break
            break
    active_yogini = "Unknown"
    for y in chart.get("Yogini_Dasha", []):
        if y["start"] <= event_date <= y["end"]:
            active_yogini = f"{y['yogini']} ({y['planet']})"
            break
    dt = datetime.strptime(event_date, "%Y-%m-%d")
    jd = swe.julday(dt.year, dt.month, dt.day, 12.0)
    asc_idx = chart["Ascendant"]["sign_num"] - 1
    ju_h = ((int(swe.calc_ut(jd, swe.JUPITER, swe.FLG_SIDEREAL)[0][0] // 30) - asc_idx) % 12) + 1
    sa_h = ((int(swe.calc_ut(jd, swe.SATURN, swe.FLG_SIDEREAL)[0][0] // 30) - asc_idx) % 12) + 1
    return {"date": event_date, "event": event_label, "Vimshottari": f"{active_md} MD / {active_ad} AD", "Yogini": active_yogini, "Transit_Jupiter_House": ju_h, "Transit_Saturn_House": sa_h}
