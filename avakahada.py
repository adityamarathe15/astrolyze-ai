ZODIAC_EN = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
ZODIAC_VEDIC = ["Mesha (Aries)", "Vrishabha (Taurus)", "Mithuna (Gemini)", "Karka (Cancer)", "Simha (Leo)", "Kanya (Virgo)", "Tula (Libra)", "Vrishchika (Scorpio)", "Dhanu (Sagittarius)", "Makara (Capricorn)", "Kumbha (Aquarius)", "Meena (Pisces)"]
SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
TATTVA = ["Fire (Agni)", "Earth (Prithvi)", "Air (Vayu)", "Water (Jala)"] * 3
VARNA = ["Kshatriya", "Vaishya", "Shudra", "Brahmin"] * 3

NAK_NAMES = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha",
    "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
]
NAK_LORDS = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"] * 3

# 108 Pada Naming Syllables (4 per Nakshatra)
PADA_SYLLABLES = [
    ["Chu","Che","Cho","La"], ["Li","Lu","Le","Lo"], ["A","I","U","E"], ["O","Va","Vi","Vu"],
    ["Ve","Vo","Ka","Ki"], ["Ku","Gha","Ng","Chha"], ["Ke","Ko","Ha","Hi"], ["Hu","He","Ho","Da"],
    ["Di","Du","De","Do"], ["Ma","Mi","Mu","Me"], ["Mo","Ta","Ti","Tu"], ["Te","To","Pa","Pi"],
    ["Pu","Sha","Na","Tha"], ["Pe","Po","Ra","Ri"], ["Ru","Re","Ro","Ta"], ["Ti","Tu","Te","To"],
    ["Na","Ni","Nu","Ne"], ["No","Ya","Yi","Yu"], ["Ye","Yo","Bha","Bhi"], ["Bhu","Dha","Pha","Dha"],
    ["Bhe","Bho","Ja","Ji"], ["Khi","Khu","Khe","Kho"], ["Ga","Gi","Gu","Ge"], ["Go","Sa","Si","Su"],
    ["Se","So","Da","Di"], ["Du","Tha","Jha","Da"], ["De","Do","Cha","Chi"]
]

GANA = [
    "Deva", "Manushya", "Rakshasa", "Manushya", "Deva", "Manushya", "Deva", "Deva", "Rakshasa",
    "Rakshasa", "Manushya", "Manushya", "Deva", "Rakshasa", "Deva", "Rakshasa", "Deva", "Rakshasa",
    "Rakshasa", "Manushya", "Manushya", "Deva", "Rakshasa", "Rakshasa", "Manushya", "Manushya", "Deva"
]
NADI = [
    "Adi (Vata)", "Madhya (Pitta)", "Antya (Kapha)", "Antya (Kapha)", "Madhya (Pitta)", "Adi (Vata)",
    "Adi (Vata)", "Madhya (Pitta)", "Antya (Kapha)", "Antya (Kapha)", "Madhya (Pitta)", "Adi (Vata)",
    "Adi (Vata)", "Madhya (Pitta)", "Antya (Kapha)", "Antya (Kapha)", "Madhya (Pitta)", "Adi (Vata)",
    "Adi (Vata)", "Madhya (Pitta)", "Antya (Kapha)", "Antya (Kapha)", "Madhya (Pitta)", "Adi (Vata)",
    "Adi (Vata)", "Madhya (Pitta)", "Antya (Kapha)"
]
YONI = [
    "Ashwa (Horse)", "Gaja (Elephant)", "Mesha (Sheep)", "Sarpa (Serpent)", "Sarpa (Serpent)", "Shwan (Dog)",
    "Marjara (Cat)", "Mesha (Sheep)", "Marjara (Cat)", "Mushaka (Rat)", "Mushaka (Rat)", "Go (Cow)",
    "Mahisha (Buffalo)", "Vyaghra (Tiger)", "Mahisha (Buffalo)", "Vyaghra (Tiger)", "Mriga (Deer)", "Mriga (Deer)",
    "Shwan (Dog)", "Vanara (Monkey)", "Nakula (Mongoose)", "Vanara (Monkey)", "Simha (Lion)", "Ashwa (Horse)",
    "Simha (Lion)", "Go (Cow)", "Gaja (Elephant)"
]

def compute_avakahada(moon_full_deg: float, moon_house_from_lagna: int, sun_sign_idx: int):
    rashi_idx = int(moon_full_deg // 30)
    nak_span = 360.0 / 27.0
    nak_idx = int(moon_full_deg // nak_span)
    pada = int((moon_full_deg % nak_span) // (nak_span / 4.0)) + 1
    deg_in_sign = moon_full_deg % 30.0

    # Vashya classification (with Sagittarius/Capricorn 15-degree split)
    if rashi_idx in (0, 1): vashya = "Chatushpada (Quadruped)"
    elif rashi_idx in (2, 5, 6, 10): vashya = "Manava / Nara (Human)"
    elif rashi_idx in (3, 11): vashya = "Jalachara (Water)"
    elif rashi_idx == 4: vashya = "Vanachara (Wild)"
    elif rashi_idx == 7: vashya = "Keeta (Insect)"
    elif rashi_idx == 8: vashya = "Manava (1st Half)" if deg_in_sign < 15.0 else "Chatushpada (2nd Half)"
    else: vashya = "Chatushpada (1st Half)" if deg_in_sign < 15.0 else "Jalachara (2nd Half)"

    # Paya (Birth Metal based on Moon house from Lagna)
    if moon_house_from_lagna in (1, 6, 11): paya = "Swarna (Gold)"
    elif moon_house_from_lagna in (2, 5, 9): paya = "Rajata (Silver)"
    elif moon_house_from_lagna in (3, 7, 10): paya = "Tamra (Copper)"
    else: paya = "Loha (Iron)"

    return {
        "Janma_Rashi": ZODIAC_VEDIC[rashi_idx],
        "Rashi_Lord": SIGN_LORD[rashi_idx],
        "Surya_Rashi_Vedic": ZODIAC_VEDIC[sun_sign_idx],
        "Nakshatra": NAK_NAMES[nak_idx],
        "Nakshatra_Pada": pada,
        "Nakshatra_Lord": NAK_LORDS[nak_idx],
        "Naam_Akshar": PADA_SYLLABLES[nak_idx][pada - 1],
        "All_4_Syllables": ", ".join(PADA_SYLLABLES[nak_idx]),
        "Gana": GANA[nak_idx],
        "Yoni": YONI[nak_idx],
        "Nadi": NADI[nak_idx],
        "Varna": VARNA[rashi_idx],
        "Vashya": vashya,
        "Tattva": TATTVA[rashi_idx],
        "Paya": paya
    }
