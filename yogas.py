ZODIAC_SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]

MANTRA_DB = {
    "Sun": {"mantra": "Om Hram Hreem Hroum Sah Suryaya Namah", "day": "Sunday", "gem": "Ruby (Manik)", "charity": "Wheat or jaggery"},
    "Moon": {"mantra": "Om Shram Shreem Shroum Sah Chandraya Namah", "day": "Monday", "gem": "Natural Pearl (Moti)", "charity": "Rice or milk"},
    "Mars": {"mantra": "Om Kram Kreem Kroum Sah Bhaumaya Namah", "day": "Tuesday", "gem": "Red Coral (Moonga)", "charity": "Red lentils (Masoor dal)"},
    "Mercury": {"mantra": "Om Bram Breem Broum Sah Budhaya Namah", "day": "Wednesday", "gem": "Emerald (Panna)", "charity": "Green moong dal"},
    "Jupiter": {"mantra": "Om Gram Greem Groum Sah Gurave Namah", "day": "Thursday", "gem": "Yellow Sapphire (Pukhraj)", "charity": "Turmeric or chana dal"},
    "Venus": {"mantra": "Om Dram Dreem Droum Sah Shukraya Namah", "day": "Friday", "gem": "Diamond / White Sapphire", "charity": "White clothes or curd"},
    "Saturn": {"mantra": "Om Pram Preem Proum Sah Shanaischaraya Namah", "day": "Saturday", "gem": "Blue Sapphire (Neelam - trial required)", "charity": "Black sesame or mustard oil"},
    "Rahu": {"mantra": "Om Bhram Bhreem Bhroum Sah Rahave Namah", "day": "Saturday", "gem": "Hessonite (Gomed)", "charity": "Blankets or coconut"},
    "Ketu": {"mantra": "Om Sram Sreem Sroum Sah Ketave Namah", "day": "Tuesday", "gem": "Cat's Eye (Lehsunia)", "charity": "Multi-colored blanket"}
}

def detect_yogas_and_remedies(asc_sign_num: int, planets: dict):
    yogas = []
    kendras = {1, 4, 7, 10}
    dusthanas = {6, 8, 12}

    # House -> Lord mapping
    house_lord = {}
    for h in range(1, 13):
        s_idx = (asc_sign_num - 1 + (h - 1)) % 12
        house_lord[h] = SIGN_LORD[s_idx]

    # 1. Pancha Mahapurusha Yogas
    pm_map = {
        "Mars": ("Ruchaka Mahapurusha Yoga", "Courage, engineering/technical mastery, decisive leadership"),
        "Mercury": ("Bhadra Mahapurusha Yoga", "Sharp intellect, analytical fluency, business & communication skill"),
        "Jupiter": ("Hamsa Mahapurusha Yoga", "Wisdom, ethics, mentorship, elevated career status"),
        "Venus": ("Malavya Mahapurusha Yoga", "Refinement, design sensibility, comfort, diplomacy"),
        "Saturn": ("Shasha Mahapurusha Yoga", "Discipline, long-term authority, systems & organizational command")
    }
    for p_name, (y_name, desc) in pm_map.items():
        p = planets[p_name]
        if p["house"] in kendras and p["dignity"] in ("Exalted", "Own Sign"):
            yogas.append({"name": y_name, "type": "Mahapurusha", "planets": [p_name], "effect": f"{desc} ({p_name} {p['dignity']} in H{p['house']})."})

    # 2. Gajakesari Yoga (Jupiter in 1, 4, 7, 10 from Moon)
    mo_h, ju_h = planets["Moon"]["house"], planets["Jupiter"]["house"]
    if (((ju_h - mo_h) % 12) + 1) in kendras:
        yogas.append({"name": "Gajakesari Yoga", "type": "Raj / Wisdom", "planets": ["Jupiter", "Moon"], "effect": f"Jupiter in H{ju_h} forms a Kendra from Moon in H{mo_h}, conferring lasting reputation and strategic judgment."})

    # 3. Budhaditya Yoga (Sun + Mercury same house)
    if planets["Sun"]["house"] == planets["Mercury"]["house"]:
        yogas.append({"name": "Budhaditya Yoga", "type": "Intellect", "planets": ["Sun", "Mercury"], "effect": f"Sun and Mercury conjunct in H{planets['Sun']['house']}, sharpening analytical and executive communication."})

    # 4. Chandra-Mangala Yoga (Moon + Mars same house or 1/7 axis)
    if planets["Moon"]["house"] == planets["Mars"]["house"]:
        yogas.append({"name": "Chandra-Mangala Yoga", "type": "Dhana / Drive", "planets": ["Moon", "Mars"], "effect": f"Moon and Mars united in H{planets['Moon']['house']}, fueling financial drive and self-made execution."})

    # 5. Kendra-Trikona Raj Yoga (Lords of 1,4,7,10 conjunct with Lords of 1,5,9)
    kendra_lords = {house_lord[h] for h in (1, 4, 7, 10)}
    trikona_lords = {house_lord[h] for h in (1, 5, 9)}
    for kl in kendra_lords:
        for tl in trikona_lords:
            if kl != tl and planets[kl]["house"] == planets[tl]["house"]:
                yogas.append({"name": "Kendra-Trikona Raj Yoga", "type": "Raj Yoga", "planets": [kl, tl], "effect": f"{kl} and {tl} combine in H{planets[kl]['house']}, linking merit with status and rise."})

    # 6. Vipareeta Raj Yoga (6th, 8th, or 12th lord placed in 6th, 8th, or 12th)
    for dh in dusthanas:
        dl = house_lord[dh]
        if planets[dl]["house"] in dusthanas:
            yogas.append({"name": "Vipareeta Raj Yoga", "type": "Resilience", "planets": [dl], "effect": f"H{dh} lord {dl} placed in H{planets[dl]['house']}, turning setbacks or competition into sudden breakthroughs."})

    # Remedies based on Lagna/5th/9th/10th lords & afflicted planets
    trikona_10_lords = {house_lord[1], house_lord[5], house_lord[9], house_lord[10]}
    remedies = []
    for p_name, p in planets.items():
        info = MANTRA_DB[p_name]
        is_benefic_lord = p_name in trikona_10_lords
        is_weak = (p["dignity"] == "Debilitated") or p.get("combust") or (p["house"] in dusthanas)
        if is_benefic_lord or is_weak:
            gem_advice = f"Suitable: {info['gem']}" if (is_benefic_lord and not is_weak) else f"Avoid gemstone (use Mantra/Daan instead)"
            remedies.append({
                "planet": p_name,
                "reason": ("Key Functional Benefic" if is_benefic_lord else "Pacify Affliction") + f" (H{p['house']} {p['sign']})",
                "mantra": info["mantra"],
                "day": info["day"],
                "charity": info["charity"],
                "gemstone": gem_advice
            })

    return yogas, remedies
