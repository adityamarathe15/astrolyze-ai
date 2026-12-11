from datetime import datetime, timezone
import pytz
import swisseph as swe
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder

ZODIAC_SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
PLANETS = {"Sun": ("Su", swe.SUN), "Moon": ("Mo", swe.MOON), "Mars": ("Ma", swe.MARS), "Mercury": ("Me", swe.MERCURY), "Jupiter": ("Ju", swe.JUPITER), "Venus": ("Ve", swe.VENUS), "Saturn": ("Sa", swe.SATURN), "Rahu": ("Ra", swe.MEAN_NODE)}

def compute_10yr_trajectory(chart: dict):
    asc_idx = chart["Ascendant"]["sign_num"] - 1
    house_lord = {h: SIGN_LORD[(asc_idx + h - 1) % 12] for h in range(1, 13)}
    planets = chart["Planets"]
    dashas = chart["Vimshottari_Mahadasha"]

    years_data = []
    for yr in range(2026, 2037):
        mid_date = f"{yr}-07-01"
        jd_yr = swe.julday(yr, 7, 1, 12.0)
        ju_deg = swe.calc_ut(jd_yr, swe.JUPITER, swe.FLG_SIDEREAL)[0][0]
        sa_deg = swe.calc_ut(jd_yr, swe.SATURN, swe.FLG_SIDEREAL)[0][0]
        ju_h = ((int(ju_deg // 30) - asc_idx) % 12) + 1
        sa_h = ((int(sa_deg // 30) - asc_idx) % 12) + 1

        # Find active MD & AD at mid-year
        active_md, active_ad = "Jupiter", "Jupiter"
        for m in dashas:
            if m["start"] <= mid_date <= m["end"]:
                active_md = m["lord"]
                for a in m.get("antardashas", []):
                    if a["start"] <= mid_date <= a["end"]:
                        active_ad = a["lord"]
                        break
                break

        md_str = planets.get(active_md, {}).get("strength_score", 55)
        ad_str = planets.get(active_ad, {}).get("strength_score", 55)
        base_dasha = (md_str * 0.6 + ad_str * 0.4)

        # Career (10th, 1st, 6th, 11th + Jupiter/Saturn transit)
        career = base_dasha * 0.65 + (18 if ju_h in {1, 2, 6, 10, 11} else 6) + (15 if sa_h in {3, 6, 10, 11} else 5)
        if house_lord[10] in (active_md, active_ad) or house_lord[1] in (active_md, active_ad):
            career += 12

        # Wealth (2nd, 5th, 9th, 11th)
        wealth = base_dasha * 0.65 + (20 if ju_h in {2, 5, 9, 11} else 6) + (12 if sa_h in {2, 11} else 5)
        if house_lord[2] in (active_md, active_ad) or house_lord[11] in (active_md, active_ad):
            wealth += 12

        # Relationships (7th, 5th, 11th, Venus/Jupiter)
        rel = base_dasha * 0.65 + (20 if ju_h in {1, 5, 7, 11} else 6) + (10 if sa_h in {7, 11} else 5)
        if house_lord[7] in (active_md, active_ad) or active_ad == "Venus":
            rel += 12

        # Vitality & Peace (1st, 4th, Moon)
        vitality = base_dasha * 0.65 + (18 if ju_h in {1, 4, 5, 9} else 7) + (4 if sa_h in {1, 4, 8, 12} else 14)

        years_data.append({
            "year": yr,
            "md": active_md,
            "ad": active_ad,
            "ju_house": ju_h,
            "sa_house": sa_h,
            "career": round(min(98, max(25, career))),
            "wealth": round(min(98, max(25, wealth))),
            "relationships": round(min(98, max(25, rel))),
            "vitality": round(min(98, max(25, vitality)))
        })
    return years_data

def compute_relocation(birth_date: str, birth_time: str, birth_city: str, target_city: str, natal_planets: dict):
    geo = Nominatim(user_agent="astrolyze_reloc_v1", timeout=10)
    b_loc = geo.geocode(birth_city)
    t_loc = geo.geocode(target_city)
    if not b_loc or not t_loc:
        raise ValueError("Could not geocode birth or target city.")

    tf = TimezoneFinder()
    b_tz = pytz.timezone(tf.timezone_at(lng=b_loc.longitude, lat=b_loc.latitude))
    dt_utc = b_tz.localize(datetime.strptime(f"{birth_date} {birth_time}", "%Y-%m-%d %H:%M")).astimezone(pytz.utc)
    jd = swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, dt_utc.hour + dt_utc.minute / 60.0)

    # Relocated Ascendant at target city's lat/lon at exact birth UTC
    _, ascmc = swe.houses_ex(jd, t_loc.latitude, t_loc.longitude, b'P', swe.FLG_SIDEREAL)
    rel_asc_deg = ascmc[0]
    rel_asc_idx = int(rel_asc_deg // 30)

    shifted = {}
    career_pts, wealth_pts, peace_pts = 55, 55, 55
    for p_name, p in natal_planets.items():
        s_idx = ZODIAC_SIGNS.index(p["sign"])
        new_h = ((s_idx - rel_asc_idx) % 12) + 1
        shifted[p_name] = {"sign": p["sign"], "old_house": p["house"], "new_house": new_h, "dignity": p["dignity"]}
        if new_h in {1, 10, 11} and p_name in {"Sun", "Jupiter", "Saturn", "Mars", "Mercury"}:
            career_pts += 9
        if new_h in {2, 5, 9, 11} and p_name in {"Jupiter", "Venus", "Mercury", "Moon"}:
            wealth_pts += 9
        if new_h in {1, 4, 9} and p_name in {"Jupiter", "Venus", "Moon"}:
            peace_pts += 10
        if new_h in {6, 8, 12} and p_name in {"Moon", "Saturn", "Rahu"}:
            peace_pts -= 7

    return {
        "target_city": t_loc.address,
        "relocated_ascendant": ZODIAC_SIGNS[rel_asc_idx],
        "relocated_degree": round(rel_asc_deg % 30, 2),
        "scores": {
            "career": max(20, min(99, career_pts)),
            "wealth": max(20, min(99, wealth_pts)),
            "peace": max(20, min(99, peace_pts))
        },
        "shifted_planets": shifted
    }

def compute_prashna(city: str, question: str):
    geo = Nominatim(user_agent="astrolyze_prashna_v1", timeout=10)
    loc = geo.geocode(city)
    if not loc:
        raise ValueError(f"City not found: {city}")
    now_utc = datetime.now(timezone.utc)
    jd = swe.julday(now_utc.year, now_utc.month, now_utc.day, now_utc.hour + now_utc.minute / 60.0 + now_utc.second / 3600.0)
    _, ascmc = swe.houses_ex(jd, loc.latitude, loc.longitude, b'P', swe.FLG_SIDEREAL)
    asc_deg = ascmc[0]
    asc_idx = int(asc_deg // 30)

    prashna_planets = {}
    for p_name, (abbr, p_id) in PLANETS.items():
        pos, _ = swe.calc_ut(jd, p_id, swe.FLG_SIDEREAL)
        deg = pos[0]
        s_idx = int(deg // 30)
        prashna_planets[p_name] = {
            "abbr": abbr, "sign": ZODIAC_SIGNS[s_idx], "degree": round(deg % 30, 2),
            "house": ((s_idx - asc_idx) % 12) + 1, "retrograde": pos[3] < 0 if p_name != "Rahu" else True
        }
    rahu = prashna_planets["Rahu"]
    k_idx = (ZODIAC_SIGNS.index(rahu["sign"]) + 6) % 12
    prashna_planets["Ketu"] = {"abbr": "Ke", "sign": ZODIAC_SIGNS[k_idx], "degree": rahu["degree"], "house": ((k_idx - asc_idx) % 12) + 1, "retrograde": True}

    return {
        "question": question,
        "city": city,
        "timestamp_utc": now_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "Prashna_Lagna": ZODIAC_SIGNS[asc_idx],
        "Lagna_Lord": SIGN_LORD[asc_idx],
        "Seventh_Lord": SIGN_LORD[(asc_idx + 6) % 12],
        "Tenth_Lord": SIGN_LORD[(asc_idx + 9) % 12],
        "Eleventh_Lord": SIGN_LORD[(asc_idx + 10) % 12],
        "Planets": prashna_planets
    }
