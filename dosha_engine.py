ZODIAC_SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
EXALT_SIGN = {"Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3, "Venus": 11, "Saturn": 6}
SEVEN_PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]

def analyze_doshas_and_cancellations(asc_idx: int, planets: dict):
    findings = []
    kendras = {1, 4, 7, 10}

    # 1. Neecha Bhanga Raj Yoga (Cancellation of Debilitation)
    for p_name in SEVEN_PLANETS:
        p = planets[p_name]
        if p["dignity"] == "Debilitated":
            s_idx = ZODIAC_SIGNS.index(p["sign"])
            disp = SIGN_LORD[s_idx]
            exalt_lord = SIGN_LORD[EXALT_SIGN[p_name]]
            reasons = []
            if planets[disp]["house"] in kendras:
                reasons.append(f"Dispositor {disp} is in Kendra (H{planets[disp]['house']})")
            if planets[exalt_lord]["house"] in kendras:
                reasons.append(f"Exaltation lord {exalt_lord} is in Kendra (H{planets[exalt_lord]['house']})")
            if p["house"] in kendras:
                reasons.append(f"{p_name} itself occupies Kendra (H{p['house']})")
            if p.get("d9_dignity") == "Exalted":
                reasons.append(f"{p_name} is Exalted in D9 Navamsa")

            if reasons:
                findings.append({"title": f"Neecha Bhanga Raj Yoga ({p_name})", "status": "Cancelled → Raj Yoga", "detail": f"{p_name} debilitated in {p['sign']} gains cancellation via: {', '.join(reasons)}."})
            else:
                findings.append({"title": f"Debilitated {p_name}", "status": "Active Weakness", "detail": f"{p_name} in {p['sign']} (H{p['house']}) lacks direct Kendra cancellation; rely on D9/remedies."})

    # 2. Kaal Sarp Audit (All 7 planets hemmed between Rahu & Ketu)
    ra_h = planets["Rahu"]["house"]
    ke_h = planets["Ketu"]["house"]
    arc1 = {((ra_h - 1 + i) % 12) + 1 for i in range(((ke_h - ra_h) % 12) + 1)}
    arc2 = {((ke_h - 1 + i) % 12) + 1 for i in range(((ra_h - ke_h) % 12) + 1)}
    p_houses = {planets[p]["house"] for p in SEVEN_PLANETS}
    if p_houses.issubset(arc1) or p_houses.issubset(arc2):
        conj_node = any(planets[p]["house"] in (ra_h, ke_h) for p in SEVEN_PLANETS)
        findings.append({"title": "Kaal Sarp Axis Alignment", "status": "Partial / Broken" if conj_node else "Active Axis", "detail": f"All 7 planets lie on one side of Rahu (H{ra_h}) – Ketu (H{ke_h})" + (" — broken by nodal conjunction." if conj_node else " — intensifies karmic focus.")})
    else:
        findings.append({"title": "Kaal Sarp Dosha", "status": "Clear (Absent)", "detail": "Planets are balanced across both sides of the Rahu–Ketu nodal axis."})

    # 3. Manglik (Kuja) Dosha & Exceptions
    ma = planets["Mars"]
    ma_h = ma["house"]
    if ma_h in {1, 2, 4, 7, 8, 12}:
        exceptions = []
        if ma["dignity"] in ("Exalted", "Own Sign"):
            exceptions.append(f"Mars is {ma['dignity']} in {ma['sign']}")
        if ma_h == 2 and ma["sign"] in ("Gemini", "Virgo"):
            exceptions.append("2nd house Mars in Mercury sign")
        if ma_h == 8 and ma["sign"] in ("Sagittarius", "Pisces"):
            exceptions.append("8th house Mars in Jupiter sign")
        if planets["Jupiter"]["house"] == ma_h:
            exceptions.append("Conjunct benefic Jupiter")
        findings.append({"title": f"Manglik Check (Mars in H{ma_h})", "status": "Cancelled / Mild" if exceptions else "Active Manglik", "detail": f"Exceptions: {', '.join(exceptions)}" if exceptions else f"Mars in H{ma_h} ({ma['sign']}) activates Kuja Dosha; match with compatible D9/Mars placement."})
    else:
        findings.append({"title": "Manglik Dosha", "status": "Clear (Absent)", "detail": f"Mars in H{ma_h} ({ma['sign']}) does not trigger Manglik Dosha."})

    return findings
