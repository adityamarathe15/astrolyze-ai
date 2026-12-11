from datetime import datetime, timedelta, timezone
import swisseph as swe

ZODIAC_SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
NAK_NAMES = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha",
    "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

def scan_14day_muhurta(natal_moon_deg: float, natal_moon_sign_idx: int):
    natal_nak = int(natal_moon_deg // (360.0 / 27.0))
    now_utc = datetime.now(timezone.utc)
    days = []

    tara_scores = {1: 65, 2: 92, 3: 35, 4: 88, 5: 40, 6: 95, 7: 25, 8: 85, 9: 94}
    tara_labels = {1: "Janma", 2: "Sampat", 3: "Vipat", 4: "Kshema", 5: "Pratyak", 6: "Sadhaka", 7: "Naidhana", 8: "Mitra", 9: "Parama Mitra"}

    for offset in range(14):
        dt = now_utc + timedelta(days=offset)
        jd = swe.julday(dt.year, dt.month, dt.day, 6.0)  # Morning reference
        moon_deg = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL)[0][0]
        sun_deg = swe.calc_ut(jd, swe.SUN, swe.FLG_SIDEREAL)[0][0]

        tr_nak = int(moon_deg // (360.0 / 27.0))
        tr_sign = int(moon_deg // 30)
        tithi_num = int(((moon_deg - sun_deg) % 360.0) // 12.0) + 1
        wd = WEEKDAYS[dt.weekday()]

        tara_num = (((tr_nak - natal_nak) % 27) + 1) % 9 or 9
        base = tara_scores[tara_num]
        chandra_h = ((tr_sign - natal_moon_sign_idx) % 12) + 1
        if chandra_h in {6, 8, 12}:
            base -= 22
        if tithi_num in {4, 8, 9, 14, 30}:  # Rikta / Amavasya tithis
            base -= 10
        if wd in ("Wednesday", "Thursday", "Friday"):
            base += 5

        overall = max(18, min(98, base))
        career_score = min(99, overall + (6 if wd in ("Wednesday", "Thursday") else 0))
        finance_score = min(99, overall + (7 if wd in ("Thursday", "Friday") and tara_num in (2, 6, 9) else 0))

        days.append({
            "date": dt.strftime("%Y-%m-%d"),
            "weekday": wd[:3],
            "moon_sign": ZODIAC_SIGNS[tr_sign],
            "nakshatra": NAK_NAMES[tr_nak],
            "tara": tara_labels[tara_num],
            "tithi": tithi_num,
            "overall": overall,
            "career": career_score,
            "finance": finance_score
        })
    return days
