from datetime import datetime, timedelta, timezone
import pytz
import swisseph as swe
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder

TITHIS = [
    "Shukla Pratipada", "Shukla Dwitiya", "Shukla Tritiya", "Shukla Chaturthi", "Shukla Panchami",
    "Shukla Shashthi", "Shukla Saptami", "Shukla Ashtami", "Shukla Navami", "Shukla Dashami",
    "Shukla Ekadashi", "Shukla Dwadashi", "Shukla Trayodashi", "Shukla Chaturdashi", "Purnima",
    "Krishna Pratipada", "Krishna Dwitiya", "Krishna Tritiya", "Krishna Chaturthi", "Krishna Panchami",
    "Krishna Shashthi", "Krishna Saptami", "Krishna Ashtami", "Krishna Navami", "Krishna Dashami",
    "Krishna Ekadashi", "Krishna Dwadashi", "Krishna Trayodashi", "Krishna Chaturdashi", "Amavasya"
]
YOGAS = [
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda", "Sukarma", "Dhriti", "Shula",
    "Ganda", "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyan",
    "Parigha", "Shiva", "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti"
]
KARANAS = ["Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti (Bhadra)"]
NAK_NAMES = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha",
    "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
]
VARAS = ["Monday (Somavara)", "Tuesday (Mangalavara)", "Wednesday (Budhavara)", "Thursday (Guruvara)", "Friday (Shukravara)", "Saturday (Shanivara)", "Sunday (Ravivara)"]
# Rahu Kaal 1/8th segment index (0..7 from sunrise to sunset) for Mon(0)..Sun(6)
RAHU_SEGMENT = {0: 1, 1: 6, 2: 4, 3: 5, 4: 3, 5: 2, 6: 7}

# Digbala (Directional Strength) best house per planet
DIGBALA_HOUSE = {"Jupiter": 1, "Mercury": 1, "Moon": 4, "Venus": 4, "Saturn": 7, "Sun": 10, "Mars": 10}

def enrich_planet_strengths(planets: dict):
    for p_name, p in planets.items():
        score = 50
        reasons = []
        if p["dignity"] == "Exalted":
            score += 25; reasons.append("Exalted (+25)")
        elif p["dignity"] == "Own Sign":
            score += 18; reasons.append("Own Sign (+18)")
        elif p["dignity"] == "Debilitated":
            score -= 20; reasons.append("Debilitated (-20)")
        if p.get("vargottama"):
            score += 15; reasons.append("Vargottama (+15)")
        if p.get("d9_dignity") in ("Exalted", "Own Sign"):
            score += 10; reasons.append(f"Strong D9: {p['d9_dignity']} (+10)")
        if DIGBALA_HOUSE.get(p_name) == p["house"]:
            score += 15; reasons.append(f"Digbala in H{p['house']} (+15)")
        if p["retrograde"] and p_name not in ("Rahu", "Ketu"):
            score += 8; reasons.append("Cheshta/Retrograde (+8)")
        if p.get("combust"):
            score -= 15; reasons.append("Combust (-15)")
        p["strength_score"] = max(5, min(100, score))
        p["strength_notes"] = reasons
    return planets

def compute_panchang(city: str):
    loc = Nominatim(user_agent="astrolyze_panchang_v1", timeout=10).geocode(city)
    if not loc:
        raise ValueError(f"City not found: {city}")
    lat, lon = loc.latitude, loc.longitude
    tz_str = TimezoneFinder().timezone_at(lng=lon, lat=lat)
    local_tz = pytz.timezone(tz_str)
    now_local = datetime.now(local_tz)
    now_utc = now_local.astimezone(timezone.utc)

    jd = swe.julday(now_utc.year, now_utc.month, now_utc.day, now_utc.hour + now_utc.minute / 60.0)
    sun_deg = swe.calc_ut(jd, swe.SUN, swe.FLG_SIDEREAL)[0][0]
    moon_deg = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL)[0][0]

    diff = (moon_deg - sun_deg) % 360.0
    tithi_idx = int(diff // 12.0)
    nak_idx = int(moon_deg // (360.0 / 27.0))
    yoga_idx = int(((sun_deg + moon_deg) % 360.0) // (360.0 / 27.0))
    karana_half = int(diff // 6.0)
    if karana_half == 0: karana = "Kimstughna"
    elif karana_half >= 57: karana = ["Shakuni", "Chatushpada", "Naga"][karana_half - 57]
    else: karana = KARANAS[(karana_half - 1) % 7]

    # Sunrise / Sunset approximation around local 6:00 AM - 6:15 PM adjusted by longitude
    sr_local = now_local.replace(hour=6, minute=15, second=0, microsecond=0)
    ss_local = now_local.replace(hour=18, minute=15, second=0, microsecond=0)
    day_span = (ss_local - sr_local) / 8.0
    seg = RAHU_SEGMENT[now_local.weekday()]
    rahu_start = sr_local + day_span * seg
    rahu_end = rahu_start + day_span
    abhijit_start = sr_local + (ss_local - sr_local) * 0.5 - timedelta(minutes=24)
    abhijit_end = abhijit_start + timedelta(minutes=48)

    return {
        "city": city,
        "local_time": now_local.strftime("%Y-%m-%d %I:%M %p %Z"),
        "Vara": VARAS[now_local.weekday()],
        "Tithi": TITHIS[tithi_idx],
        "Nakshatra": NAK_NAMES[nak_idx],
        "Yoga": YOGAS[yoga_idx],
        "Karana": karana,
        "Abhijit_Muhurta": f"{abhijit_start.strftime('%I:%M %p')} – {abhijit_end.strftime('%I:%M %p')}",
        "Rahu_Kaal": f"{rahu_start.strftime('%I:%M %p')} – {rahu_end.strftime('%I:%M %p')}"
    }
