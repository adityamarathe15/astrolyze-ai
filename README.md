# ॐ Astrolyze AI — Neuro-Symbolic Vedic Astrology Workstation

**Astrolyze AI** is a deterministic-first, neuro-symbolic AI system for Vedic astrology (Parashari, Jaimini, KP, and Tajika Varshaphala). Instead of letting an LLM guess planetary positions or Vimshottari Dasha dates, Astrolyze AI computes exact sidereal ephemeris data via **Swiss Ephemeris (`pyswisseph`)** and grounds a multi-agent **NVIDIA Nemotron-3-Ultra-550B** synthesis engine on those deterministic invariants.

## Key Engineering Features
- **Deterministic Astronomical Kernel:** High-precision Lahiri sidereal longitudes, D1/D9/D10 divisional charts, Vimshottari Dashas, Sarvashtakavarga (337-bindu matrix), Shadbala strength radar, Avakahada Chakra, and Tajika Solar Returns.
- **3-Agent Jyotish Council:** Multi-perspective synthesis debating structural strength, timing triggers, and transit overlays.
- **Stateless Client-Side Privacy:** No server-side user database; birth profiles persist locally via browser `localStorage`.
- **Widescreen Interactive Dashboard:** Synchronized D1/D9/D10 North Indian, South Indian, and 360° Sky-Wheel charts, live Gochar transit overlays, neural TTS voice briefings, PNG Share Card generator, and clean Print/PDF export.

## Tech Stack
- **Backend:** Python, FastAPI, Uvicorn, `pyswisseph`, `geopy`, `timezonefinder`
- **AI Inference:** NVIDIA NIM (`nemotron-3-ultra-550b`) with Server-Sent Events (SSE) streaming
- **Frontend:** Vanilla JS, Tailwind CSS, Chart.js, Marked.js
