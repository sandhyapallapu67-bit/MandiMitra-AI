# 🌾 MandiMitra AI — Multilingual, Location-Aware Smart Agricultural Platform

**Sell Smart, Not Fast.**  •  *తెలివిగా అమ్మండి, తొందరపడకండి.*  
*Theme: AI for Agriculture and Sustainability*

MandiMitra AI helps farmers compare agricultural markets by **estimated net profit** rather than headline selling price alone—now upgraded with **English & Telugu multilingual onboarding**, **SQLite farmer accounts**, **location-based market discovery**, a **unified Text + Voice AI Assistant**, and **Farmer Community & Shared Transport** with multi-vehicle capacity optimization and consent-based privacy.

> **Important Data & Auth Disclaimers:**
> - Prices, distances, transport/handling/storage costs, and vehicle capacities in demo mode are **simulated demonstration values — NOT live mandi prices, real truck availability, or verified quotes**.
> - No SMS OTP provider is configured by default; local authentication operates in clearly labelled **DEMO MODE** (PBKDF2-hashed PIN in SQLite) and **never pretends an OTP was sent**.

---

## ✨ Key Modules (10-Page Clean Navigation)

1. **🏠 Home** — Harvest inputs, #1 spotlight market recommendation, KPI cards, net profit chart, quick AI advisory, and comparison table.
2. **📍 Nearby Markets** — Location permission & HTML5 browser GPS helper, manual Village/District/State fallback, optional exact coordinates, interactive **PyDeck** map, visible price source & reference date, Google Maps directions links, and sorting by estimated net profit or distance.
3. **📊 Market Analysis** — Ranked table, CSV export, Net Profit chart, Revenue vs Expenses/Spoilage chart, Headline Price vs Net Realization/kg chart, and raw dataset viewer.
4. **🧮 Profit Calculator** — Step-by-step display of all 6 exact profit formulas, expense/spoilage donut chart, and What-If spoilage sensitivity slider.
5. **🔮 Decision Simulator** — Sliders for selling price, transport expense & spoilage % with instant Python recalculation, Original vs Simulated Plotly comparison, and **Explain My Scenario** via Gemini.
6. **🛟 Harvest Rescue** — Unsold produce urgency (based on user freshness assumption), general (non-verified) buyer/processing/donation categories, and Gemini personalized action plan.
7. **🤝 Community & Shared Transport** — Multi-vehicle sharing platform backed by SQLite:
   - Configurable vehicles: *Small Goods Auto*, *Tata Ace / Mini Goods Vehicle*, *Mini Pickup*, *Pickup Truck*, *Medium Goods Vehicle*, *Large Truck*, plus custom user-added vehicles.
   - **Python Vehicle Recommendation Engine**: never exceeds payload capacity; recommends the smallest fitting vehicle or an optimal **multi-vehicle combination**.
   - **Fair Cost-Sharing Engine**: proportional produce weight (default) or equal split, with Plotly comparison charts.
   - **Privacy & Consent**: hides phone numbers and exact pickup addresses until BOTH sides accept with explicit consent; demo rows flagged `[DEMO]`.
8. **🤖 MandiMitra AI Assistant** *(Unified Text + Voice)* — Combines text chat, microphone input (`st.audio_input`), server-side Speech-to-Text (Gemini multimodal audio + optional `SpeechRecognition` fallback), optional `gTTS` MP3 playback, English & Telugu support, and cross-module awareness (nearby markets, profits, simulator, rescue, shared transport, sustainability, app usage).
9. **🌱 Sustainability** — Spoilage % and kg lost, saleable vs spoiled chart, crop-specific waste-reduction tips (no invented CO₂ or water figures).
10. **👤 My Profile** — Edit farmer name, village/district/state, location permission, and preferred language.

*Removed from visible navigation per requirements:* **Negotiation Coach** and **About Project** (shared utility code preserved without breaking dependencies).

---

## 📂 Modular Project Folder Structure

```text
mandi/
├── app.py                  # Main 10-page Streamlit app (onboarding, auth gate & modules)
├── translations.py         # Centralized i18n dictionary (English & Telugu; extensible)
├── database.py             # SQLite schema, PBKDF2 hashing, seeding & session tokens
├── auth.py                 # Farmer registration, login, profile updates & phone masking
├── location_service.py     # Haversine distance, reference centroids, nearby discovery & map links
├── community_transport.py  # Multi-vehicle recommender, cost sharing & consent-gated CRUD
├── profit.py               # Core dataset loader, linear cost scaling, 6 formulas & INR formatting
├── advanced_engine.py      # Decision Simulator & Harvest Rescue pure-Python engines
├── gemini_helper.py        # Google Gemini Interactions API (text + inline audio) & fallbacks
├── voice_helper.py         # Server-side STT & optional gTTS playback (English & Telugu)
├── ui_components.py        # Theme CSS, KPI cards, forms, PyDeck map, geolocation & Plotly charts
├── market_data.csv         # Editable simulated demonstration dataset (7 crops × 4 markets)
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template (placeholders only)
├── .gitignore              # Protects .env and local mandimitra.db
└── README.md               # Documentation
```

---

## 🚀 Setup & Execution

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Configure optional environment variables (`.env`):**
   ```bash
   Copy-Item .env.example .env
   ```
   - `GEMINI_API_KEY`: enables live Google Gemini AI & multimodal audio transcription (fallback mode works without it).
   - `GEMINI_MODEL`: defaults to `gemini-3.6-flash`.
   - `DATA_GOV_API_KEY` *(optional)*: reserved for live market API integration; when unset, simulated demo data is clearly shown.
   - `OTP_PROVIDER_API_KEY` / `TWILIO_*` *(optional)*: reserved for production SMS OTP; when unset, local demo auth is clearly labelled.
3. **Database initialization:**
   `mandimitra.db` is created and seeded automatically on first launch by `database.init_db()` (6 configurable vehicle types + 3 clearly marked `[DEMO]` farmer accounts & sample requests).
4. **Run the application:**
   ```bash
   streamlit run app.py
   ```
   Open `http://localhost:8501` in Chrome, Edge, or Firefox (required for browser microphone & GPS permissions).

**Instant Demo Account:** Mobile `9000000001` • PIN `1234` *(or register a brand-new account)*.

---

## 🔒 Security & Privacy

- API keys live strictly in `.env` and are never exposed to browser-side JavaScript.
- PINs are hashed with `PBKDF2-HMAC-SHA256` and random salt in SQLite (`mandimitra.db`, gitignored).
- Exact pickup addresses and phone numbers are hidden from other farmers until **both** owner acceptance and contact-sharing consent are recorded.
- All numerical calculations run strictly in Python—never delegated to Gemini.
