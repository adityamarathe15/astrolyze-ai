from datetime import datetime, timedelta, timezone
import pytz
import swisseph as swe
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder

ZODIAC_SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
PLANETS = {"Sun": ("Su", swe.SUN), "Moon": ("Mo", swe.MOON), "Mars": ("Ma", swe.MARS), "Mercury": ("Me", swe.MERCURY), "Jupiter": ("Ju", swe.JUPITER), "Venus": ("Ve", swe.VENUS), "Saturn": ("Sa", swe.SATURN), "Rahu": ("Ra", swe.MEAN_NODE)}

def compute_varshaphala(birth_date: str, birth_time: str, birth_city: str, target_year: int, natal_asc_idx: int, natal_sun_full_deg: float):
    geo = Nominatim(user_agent="astrolyze_varsha_v1", timeout=10)
    loc = geo.geocode(birth_city)
    if not loc:
        raise ValueError(f"City not found: {birth_city}")
    lat, lon = loc.latitude, loc.longitude
    tz = pytz.timezone(TimezoneFinder().timezone_at(lng=lon, lat=lat))

    b_dt = datetime.strptime(f"{birth_date} {birth_time}", "%Y-%m-%d %H:%M")
    age = target_year - b_dt.year
    approx_local = b_dt.replace(year=target_year)
    approx_utc = tz.localize(approx_local).astimezone(pytz.utc)
    jd = swe.julday(approx_utc.year, approx_utc.month, approx_utc.day, approx_utc.hour + approx_utc.minute / 60.0)

    # Newton-Raphson refinement (5 iterations) to find exact solar return instant
    for _ in range(5):
        sun_now = swe.calc_ut(jd, swe.SUN, swe.FLG_SIDEREAL)[0][0]
        diff = (natal_sun_full_deg - sun_now + 180.0) % 360.0 - 180.0
        jd += diff / 0.98564736

    y, m, d, hr_float = swe.revjul(jd)
    sr_utc = datetime(y, m, d, int(hr_float), int((hr_float % 1) * 60), tzinfo=timezone.utc)
    sr_local = sr_utc.astimezone(tz)

    _, ascmc = swe.houses_ex(jd, lat, lon, b'P', swe.FLG_SIDEREAL)
    v_asc_deg = ascmc[0]
    v_asc_idx = int(v_asc_deg // 30)

    # Muntha progresses 1 sign per completed year of life from natal Ascendant
    muntha_idx = (natal_asc_idx + age) % 12
    muntha_house = ((muntha_idx - v_asc_idx) % 12) + 1

    v_planets = {}
    for p_name, (abbr, p_id) in PLANETS.items():
        pos, _ = swe.calc_ut(jd, p_id, swe.FLG_SIDEREAL)
        deg = pos[0]
        s_idx = int(deg // 30)
        v_planets[p_name] = {
            "sign": ZODIAC_SIGNS[s_idx], "degree": round(deg % 30, 2),
            "house": ((s_idx - v_asc_idx) % 12) + 1, "retrograde": pos[3] < 0 if p_name != "Rahu" else True
        }

    # Punya Saham (Fortune) & Karma Saham (Career)
    is_day = 1 <= v_planets["Sun"]["house"] <= 6
    sun_abs = ZODIAC_SIGNS.index(v_planets["Sun"]["sign"]) * 30.0 + v_planets["Sun"]["degree"]
    moon_abs = ZODIAC_SIGNS.index(v_planets["Moon"]["sign"]) * 30.0 + v_planets["Moon"]["degree"]
    sat_abs = ZODIAC_SIGNS.index(v_planets["Saturn"]["sign"]) * 30.0 + v_planets["Saturn"]["degree"]
    punya_deg = ((moon_abs - sun_abs + v_asc_deg) if is_day else (sun_abs - moon_abs + v_asc_deg)) % 360.0
    karma_deg = ((sat_abs - sun_abs + v_asc_deg) if is_day else (sun_abs - sat_abs + v_asc_deg)) % 360.0

    return {
        "target_year": target_year,
        "completed_age": age,
        "solar_return_local": sr_local.strftime("%Y-%m-%d %I:%M %p %Z"),
        "Varsha_Lagna": ZODIAC_SIGNS[v_asc_idx],
        "Varsha_Lagna_Lord": SIGN_LORD[v_asc_idx],
        "Muntha_Sign": ZODIAC_SIGNS[muntha_idx],
        "Muntha_House": muntha_house,
        "Punya_Saham": f"{ZODIAC_SIGNS[int(punya_deg // 30)]} ({round(punya_deg % 30, 1)}°)",
        "Karma_Saham": f"{ZODIAC_SIGNS[int(karma_deg // 30)]} ({round(karma_deg % 30, 1)}°)",
        "Planets": v_planets
    }
