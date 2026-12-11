import os
import json
from datetime import datetime, timedelta, timezone
import pytz
import swisseph as swe
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder
from openai import OpenAI

load_dotenv()
app = FastAPI(title="Astrolyze AI")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
swe.set_sid_mode(swe.SIDM_LAHIRI)

ZODIAC_SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
PLANETS = {"Sun": ("Su", swe.SUN), "Moon": ("Mo", swe.MOON), "Mars": ("Ma", swe.MARS), "Mercury": ("Me", swe.MERCURY), "Jupiter": ("Ju", swe.JUPITER), "Venus": ("Ve", swe.VENUS), "Saturn": ("Sa", swe.SATURN), "Rahu": ("Ra", swe.MEAN_NODE)}
NAKSHATRAS = [("Ashwini", "Ketu", 7), ("Bharani", "Venus", 20), ("Krittika", "Sun", 6), ("Rohini", "Moon", 10), ("Mrigashira", "Mars", 7), ("Ardra", "Rahu", 18), ("Punarvasu", "Jupiter", 16), ("Pushya", "Saturn", 19), ("Ashlesha", "Mercury", 17), ("Magha", "Ketu", 7), ("Purva Phalguni", "Venus", 20), ("Uttara Phalguni", "Sun", 6), ("Hasta", "Moon", 10), ("Chitra", "Mars", 7), ("Swati", "Rahu", 18), ("Vishakha", "Jupiter", 16), ("Anuradha", "Saturn", 19), ("Jyeshtha", "Mercury", 17), ("Mula", "Ketu", 7), ("Purva Ashadha", "Venus", 20), ("Uttara Ashadha", "Sun", 6), ("Shravana", "Moon", 10), ("Dhanishta", "Mars", 7), ("Shatabhisha", "Rahu", 18), ("Purva Bhadrapada", "Jupiter", 16), ("Uttara Bhadrapada", "Saturn", 19), ("Revati", "Mercury", 17)]
DASHA_ORDER = [("Ketu", 7), ("Venus", 20), ("Sun", 6), ("Moon", 10), ("Mars", 7), ("Rahu", 18), ("Jupiter", 16), ("Saturn", 19), ("Mercury", 17)]
DIGNITY = {
    "Sun": {"ex": "Aries", "deb": "Libra", "own": ["Leo"]},
    "Moon": {"ex": "Taurus", "deb": "Scorpio", "own": ["Cancer"]},
    "Mars": {"ex": "Capricorn", "deb": "Cancer", "own": ["Aries", "Scorpio"]},
    "Mercury": {"ex": "Virgo", "deb": "Pisces", "own": ["Gemini", "Virgo"]},
    "Jupiter": {"ex": "Cancer", "deb": "Capricorn", "own": ["Sagittarius", "Pisces"]},
    "Venus": {"ex": "Pisces", "deb": "Virgo", "own": ["Taurus", "Libra"]},
    "Saturn": {"ex": "Libra", "deb": "Aries", "own": ["Capricorn", "Aquarius"]},
    "Rahu": {"ex": "Taurus", "deb": "Scorpio", "own": ["Aquarius"]},
    "Ketu": {"ex": "Scorpio", "deb": "Taurus", "own": ["Scorpio"]}
}
COMBUST_ORB = {"Moon": 12, "Mars": 17, "Mercury": 14, "Jupiter": 11, "Venus": 10, "Saturn": 15}

class ChartRequest(BaseModel):
    name: str = "Aditya"
    birth_date: str = "2002-08-22"
    birth_time: str = "11:30"
    city: str = "Pune, India"

class AnalyzeRequest(BaseModel):
    chart: dict
    question: str
    history: list = []

def get_d9_sign(full_deg: float) -> int:
    return int((full_deg * 9) // 30) % 12

def get_d10_sign(full_deg: float) -> int:
    sign = int(full_deg // 30)
    part = int((full_deg % 30) // 3.0)
    start = sign if (sign % 2 == 0) else (sign + 8) % 12
    return (start + part) % 12

def get_dignity(planet: str, sign: str) -> str:
    d = DIGNITY.get(planet, {})
    if sign == d.get("ex"): return "Exalted"
    if sign == d.get("deb"): return "Debilitated"
    if sign in d.get("own", []): return "Own Sign"
    return "Neutral"

def calculate_vimshottari(moon_deg: float, birth_dt_utc: datetime):
    nak_span = 360.0 / 27.0
    nak_idx = int(moon_deg // nak_span)
    nak_name, start_lord, lord_years = NAKSHATRAS[nak_idx]
    balance_years = lord_years * (1.0 - ((moon_deg % nak_span) / nak_span))
    start_idx = [i for i, d in enumerate(DASHA_ORDER) if d[0] == start_lord][0]
    timeline, curr_date = [], birth_dt_utc
    for i in range(9):
        m_lord, m_years = DASHA_ORDER[(start_idx + i) % 9]
        actual_m_years = balance_years if i == 0 else m_years
        m_end = curr_date + timedelta(days=actual_m_years * 365.2425)
        sub_periods, sub_curr = [], curr_date
        for j in range(9):
            a_lord, a_years = DASHA_ORDER[(start_idx + i + j) % 9]
            bhukti_days = (m_years * a_years / 120.0) * 365.2425
            sub_end = sub_curr + timedelta(days=bhukti_days)
            if sub_end > curr_date:
                s_start, s_end = max(sub_curr, curr_date), min(sub_end, m_end)
                if s_end > s_start:
                    sub_periods.append({"lord": a_lord, "start": s_start.strftime("%Y-%m-%d"), "end": s_end.strftime("%Y-%m-%d")})
            sub_curr = sub_end
        timeline.append({"lord": m_lord, "start": curr_date.strftime("%Y-%m-%d"), "end": m_end.strftime("%Y-%m-%d"), "antardashas": sub_periods})
        curr_date = m_end
    return nak_name, timeline

def calculate_live_transits(asc_d1: int, moon_d1: int):
    now_utc = datetime.now(timezone.utc)
    jd_now = swe.julday(now_utc.year, now_utc.month, now_utc.day, now_utc.hour + now_utc.minute / 60.0)
    transits = {}
    for p_name, (abbr, p_id) in PLANETS.items():
        pos, _ = swe.calc_ut(jd_now, p_id, swe.FLG_SIDEREAL)
        deg = pos[0]
        s_idx = int(deg // 30)
        transits[p_name] = {
            "abbr": abbr, "sign": ZODIAC_SIGNS[s_idx], "degree": round(deg % 30, 2),
            "natal_house": ((s_idx - asc_d1) % 12) + 1,
            "from_moon_house": ((s_idx - moon_d1) % 12) + 1,
            "retrograde": pos[3] < 0 if p_name != "Rahu" else True
        }
    rahu = transits["Rahu"]
    k_idx = (ZODIAC_SIGNS.index(rahu["sign"]) + 6) % 12
    transits["Ketu"] = {"abbr": "Ke", "sign": ZODIAC_SIGNS[k_idx], "degree": rahu["degree"], "natal_house": ((k_idx - asc_d1) % 12) + 1, "from_moon_house": ((k_idx - moon_d1) % 12) + 1, "retrograde": True}
    sat_from_moon = transits["Saturn"]["from_moon_house"]
    sade_sati = {12: "Rising Phase (1st Dhaiya)", 1: "Peak Phase (2nd Dhaiya)", 2: "Setting Phase (3rd Dhaiya)", 4: "Kantaka Shani (4th from Moon)", 8: "Ashtama Shani (8th from Moon)"}.get(sat_from_moon, "Clear (No Sade Sati)")
    ju_h, sa_h = transits["Jupiter"]["natal_house"], transits["Saturn"]["natal_house"]
    ju_active = {((ju_h - 1 + off) % 12) + 1 for off in (0, 4, 6, 8)}
    sa_active = {((sa_h - 1 + off) % 12) + 1 for off in (0, 2, 6, 9)}
    double_transit_houses = sorted(list(ju_active.intersection(sa_active)))
    return {"timestamp_utc": now_utc.strftime("%Y-%m-%d %H:%M UTC"), "Sade_Sati_Status": sade_sati, "Double_Transit_Houses": double_transit_houses, "Planets": transits}

@app.get("/")
def serve_frontend():
    return FileResponse("index.html")

@app.post("/chart")
def build_chart(data: ChartRequest):
    try:
        loc = Nominatim(user_agent="astrolyze_ai_v4", timeout=10).geocode(data.city)
        if not loc: raise ValueError(f"City not found: {data.city}")
        lat, lon = loc.latitude, loc.longitude
        local_tz = pytz.timezone(TimezoneFinder().timezone_at(lng=lon, lat=lat))
        dt_utc = local_tz.localize(datetime.strptime(f"{data.birth_date} {data.birth_time}", "%Y-%m-%d %H:%M")).astimezone(pytz.utc)
        jd = swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, dt_utc.hour + dt_utc.minute / 60.0)
        _, ascmc = swe.houses_ex(jd, lat, lon, b'P', swe.FLG_SIDEREAL)
        asc_deg = ascmc[0]
        asc_d1, asc_d9, asc_d10 = int(asc_deg // 30), get_d9_sign(asc_deg), get_d10_sign(asc_deg)
        chart = {
            "Name": data.name,
            "Ascendant": {"sign": ZODIAC_SIGNS[asc_d1], "sign_num": asc_d1 + 1, "degree": round(asc_deg % 30, 2)},
            "D9_Ascendant": {"sign": ZODIAC_SIGNS[asc_d9], "sign_num": asc_d9 + 1},
            "D10_Ascendant": {"sign": ZODIAC_SIGNS[asc_d10], "sign_num": asc_d10 + 1},
            "Planets": {}
        }
        sun_deg = swe.calc_ut(jd, swe.SUN, swe.FLG_SIDEREAL)[0][0]
        for p_name, (abbr, p_id) in PLANETS.items():
            pos, _ = swe.calc_ut(jd, p_id, swe.FLG_SIDEREAL)
            deg = pos[0]
            s_d1, s_d9, s_d10 = int(deg // 30), get_d9_sign(deg), get_d10_sign(deg)
            diff = abs((deg - sun_deg + 180) % 360 - 180)
            combust = (p_name in COMBUST_ORB) and (diff <= COMBUST_ORB[p_name])
            chart["Planets"][p_name] = {
                "abbr": abbr, "sign": ZODIAC_SIGNS[s_d1], "degree": round(deg % 30, 2),
                "house": ((s_d1 - asc_d1) % 12) + 1,
                "nakshatra": NAKSHATRAS[int(deg // (360.0 / 27.0))][0],
                "d9_sign": ZODIAC_SIGNS[s_d9], "d9_house": ((s_d9 - asc_d9) % 12) + 1,
                "d10_sign": ZODIAC_SIGNS[s_d10], "d10_house": ((s_d10 - asc_d10) % 12) + 1,
                "dignity": get_dignity(p_name, ZODIAC_SIGNS[s_d1]),
                "d9_dignity": get_dignity(p_name, ZODIAC_SIGNS[s_d9]),
                "vargottama": s_d1 == s_d9,
                "combust": combust,
                "retrograde": pos[3] < 0 if p_name != "Rahu" else True
            }
        rahu = chart["Planets"]["Rahu"]
        k_d1 = (ZODIAC_SIGNS.index(rahu["sign"]) + 6) % 12
        k_d9 = (ZODIAC_SIGNS.index(rahu["d9_sign"]) + 6) % 12
        k_d10 = (ZODIAC_SIGNS.index(rahu["d10_sign"]) + 6) % 12
        chart["Planets"]["Ketu"] = {
            "abbr": "Ke", "sign": ZODIAC_SIGNS[k_d1], "degree": rahu["degree"],
            "house": ((k_d1 - asc_d1) % 12) + 1,
            "nakshatra": NAKSHATRAS[int(((k_d1 * 30) + rahu["degree"]) // (360.0 / 27.0))][0],
            "d9_sign": ZODIAC_SIGNS[k_d9], "d9_house": ((k_d9 - asc_d9) % 12) + 1,
            "d10_sign": ZODIAC_SIGNS[k_d10], "d10_house": ((k_d10 - asc_d10) % 12) + 1,
            "dignity": get_dignity("Ketu", ZODIAC_SIGNS[k_d1]),
            "d9_dignity": get_dignity("Ketu", ZODIAC_SIGNS[k_d9]),
            "vargottama": k_d1 == k_d9, "combust": False, "retrograde": True
        }
        moon_d1_idx = ZODIAC_SIGNS.index(chart["Planets"]["Moon"]["sign"])
        moon_full = (moon_d1_idx * 30) + chart["Planets"]["Moon"]["degree"]
        chart["Moon_Nakshatra"], chart["Vimshottari_Mahadasha"] = calculate_vimshottari(moon_full, dt_utc)
        chart["Planets"] = enrich_planet_strengths(chart["Planets"])
        chart["Live_Transits"] = calculate_live_transits(asc_d1, moon_d1_idx)
        chart["Avakahada"] = compute_avakahada(moon_full, chart["Planets"]["Moon"]["house"], AV_SIGNS.index(chart["Planets"]["Sun"]["sign"]))
        chart["Yogas"], chart["Remedies"] = detect_yogas_and_remedies(asc_d1 + 1, chart["Planets"])
        chart["Dosha_Audit"] = analyze_doshas_and_cancellations(asc_d1, chart["Planets"])
        chart["Ashtakavarga"] = compute_ashtakavarga(asc_d1, chart["Planets"])
        chart["Jaimini"] = compute_jaimini(asc_d1, chart["Planets"])
        chart["Shodashvarga"] = compute_shodashvarga(asc_deg, chart["Planets"])
        chart["Drishti_War"] = compute_drishti_and_war(chart["Planets"])
        chart["Yogini_Dasha"] = compute_yogini_dasha(moon_full, dt_utc)
        chart["KP_Cusps"] = compute_kp_cusps(jd, lat, lon)
        chart["Lifetime_Sade_Sati"] = compute_lifetime_sade_sati(int(data.birth_date[:4]), moon_d1_idx)
        chart["Daily_Tarabala"] = compute_daily_tarabala(moon_full, moon_d1_idx)
        chart["Muhurta_14D"] = scan_14day_muhurta(moon_full, moon_d1_idx)
        return chart
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/analyze")
def analyze_stream(data: AnalyzeRequest):
    api_key = os.environ.get("NVIDIA_API_KEY")
    if not api_key: raise HTTPException(status_code=500, detail="NVIDIA_API_KEY missing in .env")
    client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=api_key)
    today_str = datetime.now().strftime("%Y-%m-%d")
    slim_chart = {k: v for k, v in data.chart.items() if k not in ("Shodashvarga", "Lifetime_Sade_Sati")}
    sys_msg = f"You are Astrolyze AI, a master Parashari, Jaimini & KP Vedic Astrologer. Analyze ONLY the verified Lahiri JSON below (D1/D9/D10, Ashtakavarga SAV/BAV bindus, Jaimini Karakas/AK/AL/UL, KP Sub-lords, Drishti/Graha Yuddha, Vimshottari & Yogini Dashas, Daily Tarabala, and Live Gochar Transits). Cite exact houses, signs, Nakshatras, bindus, and dates. Today is {today_str}.\nKUNDLI: {json.dumps(slim_chart)}"
    messages = [{"role": "system", "content": sys_msg}] + data.history + [{"role": "user", "content": data.question}]
    def event_stream():
        try:
            comp = client.chat.completions.create(model="nvidia/nemotron-3-ultra-550b-a55b", messages=messages, temperature=0.5, top_p=0.95, max_tokens=4096, extra_body={"chat_template_kwargs": {"enable_thinking": True}}, stream=True)
            for chunk in comp:
                if not chunk.choices: continue
                d = chunk.choices[0].delta
                r = getattr(d, "reasoning_content", None)
                if r: yield json.dumps({"type": "thinking", "text": r}) + "\n"
                if d.content: yield json.dumps({"type": "content", "text": d.content}) + "\n"
        except Exception as e:
            yield json.dumps({"type": "error", "text": str(e)}) + "\n"
    return StreamingResponse(event_stream(), media_type="application/x-ndjson")

from matcher import compute_ashtakoota
from panchang import enrich_planet_strengths, compute_panchang
from yogas import detect_yogas_and_remedies
from avakahada import compute_avakahada, ZODIAC_EN as AV_SIGNS
from dosha_engine import analyze_doshas_and_cancellations

class MatchRequest(BaseModel):
    partner_a: ChartRequest
    partner_b: ChartRequest

class MatchAnalyzeRequest(BaseModel):
    chart_a: dict
    chart_b: dict
    guna_report: dict

@app.post("/match")
def match_kundlis(data: MatchRequest):
    ca = build_chart(data.partner_a)
    cb = build_chart(data.partner_b)
    report = compute_ashtakoota(ca, cb)
    return {"chart_a": ca, "chart_b": cb, "guna_report": report}

@app.post("/match/analyze")
def analyze_match_stream(data: MatchAnalyzeRequest):
    api_key = os.environ.get("NVIDIA_API_KEY")
    if not api_key: raise HTTPException(status_code=500, detail="NVIDIA_API_KEY missing in .env")
    client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=api_key)
    sys_msg = f"You are Astrolyze AI, a master Parashari Vedic Astrologer. Analyze this 36-point Ashtakoota Guna Milan report alongside both partners' D1, D9 Navamsa, 7th house, Venus/Jupiter, and Manglik status. Explain any Dosha cancellations clearly.\nREPORT: {json.dumps(data.guna_report)}\nPARTNER A: {json.dumps(data.chart_a)}\nPARTNER B: {json.dumps(data.chart_b)}"
    def event_stream():
        try:
            comp = client.chat.completions.create(model="nvidia/nemotron-3-ultra-550b-a55b", messages=[{"role": "system", "content": sys_msg}, {"role": "user", "content": "Provide a structured, balanced compatibility and marriage synastry reading."}], temperature=0.5, top_p=0.95, max_tokens=4096, extra_body={"chat_template_kwargs": {"enable_thinking": True}}, stream=True)
            for chunk in comp:
                if not chunk.choices: continue
                d = chunk.choices[0].delta
                if d.content: yield json.dumps({"type": "content", "text": d.content}) + "\n"
        except Exception as e:
            yield json.dumps({"type": "error", "text": str(e)}) + "\n"
    return StreamingResponse(event_stream(), media_type="application/x-ndjson")

class PanchangRequest(BaseModel):
    city: str = "Pune, India"

@app.post("/panchang")
def get_panchang(data: PanchangRequest):
    try:
        return compute_panchang(data.city)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

from advanced_engines import compute_10yr_trajectory, compute_relocation, compute_prashna
from deep_jyotish import compute_ashtakavarga, compute_jaimini, compute_shodashvarga, compute_drishti_and_war
from timing_suite import compute_yogini_dasha, compute_kp_cusps, compute_lifetime_sade_sati, compute_daily_tarabala, verify_life_event
from muhurta_engine import scan_14day_muhurta
from varshaphala import compute_varshaphala, ZODIAC_SIGNS as V_SIGNS

class RelocateRequest(BaseModel):
    birth_date: str
    birth_time: str
    birth_city: str
    target_city: str
    natal_planets: dict

class PrashnaRequest(BaseModel):
    city: str = "Pune, India"
    question: str

@app.post("/trajectory")
def get_trajectory(chart: dict):
    return {"timeline": compute_10yr_trajectory(chart)}

@app.post("/relocate")
def get_relocation(data: RelocateRequest):
    try:
        return compute_relocation(data.birth_date, data.birth_time, data.birth_city, data.target_city, data.natal_planets)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/council")
def council_debate_stream(data: AnalyzeRequest):
    api_key = os.environ.get("NVIDIA_API_KEY")
    if not api_key: raise HTTPException(status_code=500, detail="NVIDIA_API_KEY missing")
    client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=api_key)
    sys_msg = f"""You are orchestrating the **Astrolyze 3-Agent Jyotish Council** on the verified Lahiri JSON below.
    Format your response into 4 clear Markdown sections:
    ### 1. Parashari Classical Purist (House Lords, Raj Yogas & Vimshottari Dasha)
    ### 2. Bhrigu Nandi Nadi Specialist (Planetary Trines, Karakas & Directional Linkages)
    ### 3. Modern Career & Strategy Advisor (Actionable Real-World Execution & Timing)
    ### 4. Grand Council Consensus Verdict
    Cite exact placements from the JSON. Today is December 2026.\nKUNDLI: {json.dumps(data.chart)}"""
    def event_stream():
        try:
            comp = client.chat.completions.create(model="nvidia/nemotron-3-ultra-550b-a55b", messages=[{"role": "system", "content": sys_msg}, {"role": "user", "content": data.question}], temperature=0.55, top_p=0.95, max_tokens=4096, extra_body={"chat_template_kwargs": {"enable_thinking": True}}, stream=True)
            for chunk in comp:
                if not chunk.choices: continue
                d = chunk.choices[0].delta
                if d.content: yield json.dumps({"type": "content", "text": d.content}) + "\n"
        except Exception as e:
            yield json.dumps({"type": "error", "text": str(e)}) + "\n"
    return StreamingResponse(event_stream(), media_type="application/x-ndjson")

@app.post("/prashna")
def ask_prashna_stream(data: PrashnaRequest):
    api_key = os.environ.get("NVIDIA_API_KEY")
    if not api_key: raise HTTPException(status_code=500, detail="NVIDIA_API_KEY missing")
    try:
        p_chart = compute_prashna(data.city, data.question)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=api_key)
    sys_msg = f"You are a master Tajika & Parashari Prashna (Horary) Astrologer. Analyze this exact moment-of-question Prashna chart (Lagna Lord, Moon applying aspects, 7th/10th/11th house lords) and give a clear, grounded answer with timing.\nPRASHNA CHART: {json.dumps(p_chart)}"
    def event_stream():
        yield json.dumps({"type": "meta", "chart": p_chart}) + "\n"
        try:
            comp = client.chat.completions.create(model="nvidia/nemotron-3-ultra-550b-a55b", messages=[{"role": "system", "content": sys_msg}, {"role": "user", "content": data.question}], temperature=0.45, top_p=0.95, max_tokens=3000, extra_body={"chat_template_kwargs": {"enable_thinking": True}}, stream=True)
            for chunk in comp:
                if not chunk.choices: continue
                d = chunk.choices[0].delta
                if d.content: yield json.dumps({"type": "content", "text": d.content}) + "\n"
        except Exception as e:
            yield json.dumps({"type": "error", "text": str(e)}) + "\n"
    return StreamingResponse(event_stream(), media_type="application/x-ndjson")

class EventVerifyRequest(BaseModel):
    chart: dict
    events: list

class TeamSynastryRequest(BaseModel):
    members: list

@app.post("/verify-events")
def api_verify_events(data: EventVerifyRequest):
    return {"results": [verify_life_event(e["date"], e["label"], data.chart) for e in data.events if e.get("date")]}

@app.post("/team-synastry")
def api_team_synastry(data: TeamSynastryRequest):
    charts = [build_chart(ChartRequest(**m)) for m in data.members]
    summary = []
    for c in charts:
        ak = c["Jaimini"]["Karakas"][0]["planet"]
        amk = c["Jaimini"]["Karakas"][1]["planet"]
        summary.append({
            "Name": c["Name"], "D1_Lagna": c["Ascendant"]["sign"], "Moon_Sign": c["Planets"]["Moon"]["sign"],
            "Nakshatra": c["Moon_Nakshatra"], "Atmakaraka": ak, "Amatyakaraka": amk,
            "10th_House_Sign": c["Shodashvarga"]["Ascendant"]["D10"], "SAV_10th": c["Ashtakavarga"]["SAV_Houses"][9]["bindus"]
        })
    return {"members": summary}

class VarshaRequest(BaseModel):
    birth_date: str
    birth_time: str
    birth_city: str
    target_year: int = 2027
    chart: dict

@app.post("/varshaphala")
def api_varshaphala(data: VarshaRequest):
    try:
        asc_idx = data.chart["Ascendant"]["sign_num"] - 1
        sun = data.chart["Planets"]["Sun"]
        sun_full = V_SIGNS.index(sun["sign"]) * 30.0 + sun["degree"]
        return compute_varshaphala(data.birth_date, data.birth_time, data.birth_city, data.target_year, asc_idx, sun_full)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

import io, re
import edge_tts

class SpeakRequest(BaseModel):
    text: str
    voice: str = "en-IN-NeerjaNeural"

@app.post("/speak")
async def speak_text(data: SpeakRequest):
    clean = re.sub(r"\|.*?\|", " ", data.text)
    clean = re.sub(r"[#*`>•—–_\[\]()]", " ", clean)
    clean = re.sub(r"\s+", " ", clean).strip()[:2800]
    communicate = edge_tts.Communicate(clean, data.voice, rate="-6%")
    mp3_bytes = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            mp3_bytes.write(chunk["data"])
    mp3_bytes.seek(0)
    return StreamingResponse(mp3_bytes, media_type="audio/mpeg")
