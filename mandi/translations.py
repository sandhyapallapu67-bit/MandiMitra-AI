"""
MandiMitra AI - Centralized Multilingual Translation System (i18n)
----------------------------------------------------------------
Extensible dictionary-based translation engine supporting:
  - English
  - Telugu (తెలుగు)

To add another Indian language later (e.g., Hindi, Tamil, Kannada), simply
register its code in `SUPPORTED_LANGUAGES` and add a matching dictionary to
`TRANSLATIONS`. Missing keys safely fall back to English.
"""

from __future__ import annotations

from typing import Dict

SUPPORTED_LANGUAGES: Dict[str, str] = {
    "English": "English",
    "Telugu": "తెలుగు (Telugu)",
}

CROP_TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "Tomato": {"English": "Tomato", "Telugu": "టమోటా (Tomato)"},
    "Rice": {"English": "Rice", "Telugu": "వరి / బియ్యం (Rice)"},
    "Onion": {"English": "Onion", "Telugu": "ఉల్లిపాయ (Onion)"},
    "Potato": {"English": "Potato", "Telugu": "బంగాళాదుంప (Potato)"},
    "Wheat": {"English": "Wheat", "Telugu": "గోధుమ (Wheat)"},
    "Chilli": {"English": "Chilli", "Telugu": "మిర్చి (Chilli)"},
    "Cotton": {"English": "Cotton", "Telugu": "పత్తి (Cotton)"},
}

STATUS_TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "open": {"English": "Open", "Telugu": "తెరిచి ఉంది"},
    "matched": {"English": "Matched", "Telugu": "జత చేయబడింది"},
    "closed": {"English": "Closed", "Telugu": "మూసివేయబడింది"},
    "interested": {"English": "Interested", "Telugu": "ఆసక్తి చూపారు"},
    "accepted": {"English": "Accepted", "Telugu": "ఆమోదించబడింది"},
    "declined": {"English": "Declined", "Telugu": "తిరస్కరించబడింది"},
    "withdrawn": {"English": "Withdrawn", "Telugu": "ఉపసంహరించబడింది"},
}

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "English": {
        # Brand & Global
        "app_name": "MandiMitra AI",
        "tagline": "Sell Smart, Not Fast.",
        "hero_tag": "🌾 MULTILINGUAL • LOCATION-AWARE AGRICULTURAL PLATFORM",
        "hero_sub_home": "Sell Smart, Not Fast.  •  Compare net profit, find nearby markets & share transport with local farmers.",
        "language_label": "Language / భాష",
        "demo_banner": "<strong>⚠️ Simulated Demonstration Data:</strong> Prices, distances, transport/handling/storage costs, and spoilage percentages shown in demo mode are <strong>simulated estimates — NOT live mandi prices or verified quotes</strong>. Always verify locally before selling or booking transport.",
        "dataset_label": "Dataset",
        "data_type_label": "Data Type",
        "simulated_demo": "Simulated Demo",
        "ai_status_label": "AI Status",
        "ai_connected": "🟢 Gemini AI Connected",
        "ai_fallback": "🟡 Fallback Mode",
        "active_label": "Active",
        "crops_word": "crops",
        "rows_word": "rows",
        "location_label": "Location",
        "not_set": "Not set",
        "logged_in_as": "Signed in",
        "demo_account_badge": "DEMO ACCOUNT",
        "logout_btn": "Sign Out",
        "change_lang_help": "Switch language anytime without losing your data.",

        # Onboarding Screen
        "onboard_title": "Welcome to MandiMitra AI",
        "onboard_subtitle": "Choose your preferred language to continue  •  కొనసాగడానికి మీ భాషను ఎంచుకోండి",
        "onboard_english_desc": "View menus, calculations, nearby markets, community transport, and AI advice in English.",
        "onboard_telugu_desc": "మెనూలు, లాభం లెక్కలు, సమీప మార్కెట్లు, ఉమ్మడి రవాణా మరియు AI సలహాలను తెలుగులో చూడండి.",
        "onboard_btn_en": "Continue in English",
        "onboard_btn_te": "తెలుగులో కొనసాగండి",
        "onboard_note": "You can switch languages at any time from the top bar or sidebar without losing your form data.",

        # Auth (Registration & Login)
        "auth_title": "Farmer Sign In & Registration",
        "auth_subtitle": "Create your farmer profile to save language preferences, location, and transport-sharing requests.",
        "auth_demo_warning": "<strong>🔒 Authentication Notice (DEMO MODE):</strong> No SMS OTP service is configured in this environment. Login uses your mobile number plus a locally hashed PIN (PBKDF2) stored in SQLite. <strong>No OTP is sent.</strong> Phone numbers alone are not treated as verified.",
        "auth_otp_ready": "SMS OTP provider configuration detected. Production OTP flow can be enabled via backend integration.",
        "tab_login": "🔑 Returning Farmer Login",
        "tab_register": "📝 New Farmer Registration",
        "phone_label": "Mobile Phone Number (10 digits)",
        "phone_placeholder": "e.g., 9876543210",
        "pin_label": "4+ Digit PIN (Demo Auth Password)",
        "pin_placeholder": "Enter at least 4 characters",
        "full_name_label": "Full Name *",
        "full_name_placeholder": "e.g., Ramesh Kumar",
        "village_label": "Village / Town *",
        "village_placeholder": "e.g., Tenali",
        "district_label": "District *",
        "district_placeholder": "e.g., Guntur",
        "state_label": "State *",
        "loc_perm_label": "Allow MandiMitra AI to use my location to discover nearby markets and transport sharing",
        "login_btn": "Sign In",
        "register_btn": "Create Farmer Account",
        "demo_login_heading": "Try Instant Demo Farmer Account",
        "demo_login_btn": "Enter as Demo Farmer (Ramesh — Tenali, Guntur)",
        "demo_login_note": "Uses clearly labelled seeded demo data stored locally in SQLite.",
        "err_invalid_name": "Please enter your full name (at least 2 characters).",
        "err_invalid_phone": "Please enter a valid 10-digit Indian mobile number (starting with 6–9).",
        "err_invalid_pin": "Please enter a PIN of at least 4 characters.",
        "err_missing_location": "Please fill in your village/town, district, and state.",
        "err_phone_exists": "This mobile number is already registered. Please sign in instead.",
        "err_login_required": "Please enter both your mobile number and PIN.",
        "err_login_failed": "Invalid mobile number or PIN. Please check and try again.",
        "reg_success": "Account created! Welcome to MandiMitra AI.",
        "profile_updated": "Profile and location updated successfully.",

        # Navigation (Negotiation Coach & About Project removed; AI + Voice unified)
        "nav_home": "🏠 Home",
        "nav_nearby": "📍 Nearby Markets",
        "nav_analysis": "📊 Market Analysis",
        "nav_calculator": "🧮 Profit Calculator",
        "nav_simulator": "🔮 Decision Simulator",
        "nav_rescue": "🛟 Harvest Rescue",
        "nav_community": "🤝 Community & Shared Transport",
        "nav_assistant": "🤖 MandiMitra AI Assistant",
        "nav_sustainability": "🌱 Sustainability",
        "nav_profile": "👤 My Profile",

        # Common Inputs & Buttons
        "crop_label": "Select Crop *",
        "quantity_label": "Available Crop Quantity (kg) *",
        "selling_req_label": "Current Selling Requirement",
        "transport_pref_label": "Transportation Preference / Cost",
        "custom_t_pkg": "Custom Transport Cost (₹ per kg)",
        "custom_t_flat": "Custom Total Transport Cost (₹)",
        "farmer_name_opt": "Farmer Name",
        "district_opt": "Village / District",
        "generate_advisory": "✨ Generate Advisory Summary",
        "download_csv": "⬇️ Download Calculated Results (CSV)",
        "clear_chat": "🗑️ Clear Conversation",
        "save_profile": "💾 Save Profile & Location",
        "source_gemini": "Source: Gemini AI",
        "source_fallback": "Generated by local deterministic Python fallback (no invented data).",
        "data_source_label": "Data Source",
        "price_date_label": "Price Reference Date",
        "verified_status_unverified": "Simulated / Demo (Not Live)",

        # Home Page
        "home_inputs_title": "👨‍🌾 Farmer & Harvest Details",
        "home_rec_ready": "Market Recommendation Ready",
        "home_welcome": "Welcome, {name}!",
        "home_rank1_badge": "RECOMMENDED MARKET • RANK #1",
        "home_highest_net": "Highest Estimated Net Profit",
        "home_net_per_kg": "net realization",
        "home_trap_insight": "<strong>💡 Smart Insight:</strong> <em>{high_market}</em> quotes the highest selling price (<strong>{high_price}/kg</strong>), yet <strong>{best_market}</strong> earns <strong>{diff} MORE net profit</strong> after expenses and spoilage.",
        "home_runner_up": "Ahead of runner-up <strong>{market}</strong> by <strong>{diff}</strong>.",
        "home_single_market": "Only one market record is available for this crop.",
        "kpi_total_qty": "Total Crop Quantity",
        "kpi_best_market": "Best Recommended Market",
        "kpi_highest_profit": "Highest Est. Net Profit",
        "kpi_total_expenses": "Total Est. Expenses",
        "kpi_spoilage_loss": "Est. Spoilage Loss",
        "home_quick_ai": "🤖 Quick Market Advisory",
        "home_table_title": "📋 Market Comparison Summary",
        "home_modules_title": "🚀 Explore Smart Modules",

        # Nearby Markets Page
        "nearby_hero": "Location-Based Market Discovery  •  Find nearby markets ranked by estimated net profit & distance.",
        "nearby_loc_card": "📍 Your Location Settings",
        "nearby_perm_note": "Choose browser GPS (where supported) or enter your village, district, and state manually.",
        "nearby_gps_btn_title": "Use Browser Location (GPS)",
        "nearby_manual_title": "Manual Location Fallback",
        "nearby_apply_loc": "📌 Update Search Location",
        "nearby_map_title": "🗺️ Interactive Nearby Markets Map",
        "nearby_table_title": "🏪 Nearby Markets Ranked by Net Profit & Relevance",
        "nearby_sort_label": "Sort Markets By",
        "nearby_sort_profit": "Highest Estimated Net Profit (Recommended)",
        "nearby_sort_distance": "Nearest Distance First",
        "nearby_directions": "Open Directions",
        "nearby_live_status_off": "Live government market API is not configured (`DATA_GOV_API_KEY`). Displaying clearly labelled simulated demonstration market data with approximate reference coordinates.",
        "nearby_no_coords": "Approximate district reference coordinates are being used because exact GPS coordinates were not provided.",

        # Market Analysis & Profit Calculator
        "analysis_hero": "Market Analysis  •  Side-by-side comparison using Python-calculated net profit.",
        "analysis_trap_title": "💡 Highest Selling Price ≠ Highest Net Profit!",
        "analysis_raw_data": "View Raw Simulated Dataset (market_data.csv)",
        "calc_hero": "Profit Calculator  •  Transparent step-by-step math & spoilage sensitivity.",
        "calc_adjust_exp": "✏️ Adjust Crop, Quantity, or Transport Preference",
        "calc_select_market": "Inspect Step-by-Step Breakdown for Market",
        "calc_sensitivity_title": "🎛️ What-If Spoilage Sensitivity Explorer",
        "calc_sensitivity_slider": "Adjust Spoilage Percentage (percentage points)",

        # Decision Simulator
        "sim_hero": "Future Market Decision Simulator  •  Test how price, transport & spoilage changes affect net profit.",
        "sim_baseline_title": "📌 Original Baseline Values (Scaled to Quantity)",
        "sim_sliders_title": "🎛️ Adjust Future Scenario Sliders",
        "sim_impact_title": "📈 Original vs Simulated Profit Impact",
        "sim_explain_btn": "✨ Explain My Scenario (Gemini AI)",
        "sim_price_slider": "Simulated Selling Price (₹/kg)",
        "sim_trans_slider": "Simulated Transport Expense (₹)",
        "sim_spoil_slider": "Simulated Spoilage Percentage (%)",

        # Harvest Rescue
        "rescue_hero": "Smart Harvest Rescue  •  Evaluate unsold produce urgency & explore safe rescue pathways.",
        "rescue_notice": "<strong>Honesty & Verification Notice:</strong> Urgency is calculated from <strong>your own freshness assumption</strong>. Buyer types, processing options, and food donation channels are <strong>general categories — NOT verified live buyers or guaranteed availability</strong>.",
        "rescue_unsold_qty": "Unsold Quantity (kg)",
        "rescue_harvest_date": "Harvest Date",
        "rescue_freshness": "Estimated Freshness Period (days)",
        "rescue_min_price": "Minimum Acceptable Selling Price (₹/kg)",
        "rescue_buyers_title": "👥 Potential Buyer Types",
        "rescue_processing_title": "🏭 Processing Options",
        "rescue_donation_title": "❤️ Food Donation Channels",
        "rescue_plan_btn": "✨ Generate Personalized Action Plan (Gemini AI)",

        # Community & Shared Transport
        "comm_hero": "Farmer Community & Shared Transport  •  Pool produce across suitable vehicles & cut transport costs.",
        "comm_privacy_notice": "<strong>🔒 Privacy & Demo Notice:</strong> Other farmers only see <strong>approximate pickup areas</strong> until a sharing arrangement is mutually accepted with explicit consent. Personal phone numbers and exact home addresses are hidden. No farmer, driver, or vehicle is claimed as verified, and no real-world booking is executed in demo mode.",
        "comm_tab_discover": "🔍 Nearby Requests & Matching",
        "comm_tab_create": "➕ Create Transport Request",
        "comm_tab_my_trips": "📋 My Requests & Joined Trips",
        "comm_tab_vehicles": "🚐 Vehicle Recommendation & Cost Simulator",
        "comm_btn_interest": "Express Interest & Join Pool",
        "comm_btn_accept": "Accept",
        "comm_btn_decline": "Decline",
        "comm_btn_withdraw": "Withdraw",
        "comm_btn_post": "Publish Transport Request",
        "comm_consent_label": "I consent to share my contact number with the other farmer ONLY if both sides accept this trip",
        "comm_combined_qty": "Combined Produce Quantity",
        "comm_rec_vehicle": "Recommended Vehicle Plan",
        "comm_total_savings": "Total Potential Savings",
        "comm_alloc_method": "Cost Allocation Method",
        "comm_alloc_weight": "Proportional to Produce Weight (Default)",
        "comm_alloc_equal": "Equal Split per Farmer",

        # Unified MandiMitra AI Assistant (Text + Voice)
        "assist_hero": "MandiMitra AI Assistant  •  Unified Text & Voice advisor in English and Telugu.",
        "assist_tts_toggle": "🔊 Read AI replies aloud (optional TTS)",
        "assist_mic_help": "🎤 Microphone Permissions & Browser Compatibility",
        "assist_record_title": "1. Speak Your Question (Microphone — Optional)",
        "assist_input_title": "2. Chat or Edit Recognized Speech",
        "assist_placeholder": "Ask about nearby markets, crop prices, net profit, transport sharing, harvest rescue, or sustainability...",
        "assist_send_btn": "🤖 Send to MandiMitra AI",
        "assist_quick_title": "Quick Questions",

        # Sustainability
        "sust_hero": "Sustainability & Waste Reduction  •  Save produce before it becomes loss.",
        "sust_best_spoil": "Best Market Spoilage",
        "sust_low_spoil": "Lowest Spoilage Option",
        "sust_high_spoil": "Highest Spoilage Option",
        "sust_loss_avoided": "Produce Loss Avoided",
        "sust_no_fake_co2": "Note: MandiMitra AI reports only quantities and rupee values directly calculated from the dataset (simulated). It does not invent CO₂, water, or environmental offset numbers.",
        "sust_tips_title": "♻️ Practical Waste-Reduction Tips",
        "sust_why_title": "🚚 Why Efficient Transport & Storage Matter",

        # My Profile
        "profile_hero": "My Farmer Profile  •  Manage your account, language preference & location permissions.",
        "profile_privacy_note": "Your phone number and exact location are private and never shown publicly to other farmers without mutual consent.",
    },
    "Telugu": {
        # Brand & Global
        "app_name": "మండిమిత్ర AI (MandiMitra AI)",
        "tagline": "తెలివిగా అమ్మండి, తొందరపడకండి.",
        "hero_tag": "🌾 బహుభాషా • స్థాన ఆధారిత స్మార్ట్ వ్యవసాయ వేదిక",
        "hero_sub_home": "తెలివిగా అమ్మండి, తొందరపడకండి.  •  నికర లాభాన్ని పోల్చండి, సమీప మార్కెట్లను తెలుసుకోండి & రవాణాను పంచుకోండి.",
        "language_label": "భాష / Language",
        "demo_banner": "<strong>⚠️ నమూనా (Simulated Demonstration) డేటా:</strong> డెమో మోడ్‌లో చూపబడిన ధరలు, దూరాలు, రవాణా/హ్యాండ్లింగ్/స్టోరేజ్ ఖర్చులు మరియు వృధా శాతాలు <strong>కేవలం అంచనా నమూనా విలువలు — లైవ్ మండి ధరలు కావు</strong>. పంట అమ్మడానికి లేదా రవాణా బుక్ చేయడానికి ముందు స్థానికంగా ధృవీకరించుకోండి.",
        "dataset_label": "డేటాసెట్",
        "data_type_label": "డేటా రకం",
        "simulated_demo": "సిమ్యులేటెడ్ డెమో",
        "ai_status_label": "AI స్థితి",
        "ai_connected": "🟢 Gemini AI కనెక్ట్ అయింది",
        "ai_fallback": "🟡 ఫాల్‌బ్యాక్ మోడ్",
        "active_label": "ప్రస్తుత పంట",
        "crops_word": "పంటలు",
        "rows_word": "వరుసలు",
        "location_label": "స్థానం",
        "not_set": "సెట్ కాలేదు",
        "logged_in_as": "లాగిన్ అయినవారు",
        "demo_account_badge": "డెమో ఖాతా",
        "logout_btn": "లాగ్ అవుట్",
        "change_lang_help": "మీ డేటా కోల్పోకుండా ఎప్పుడైనా భాషను మార్చుకోవచ్చు.",

        # Onboarding Screen
        "onboard_title": "మండిమిత్ర AI కి స్వాగతం",
        "onboard_subtitle": "కొనసాగడానికి మీకు ఇష్టమైన భాషను ఎంచుకోండి  •  Choose your preferred language",
        "onboard_english_desc": "మెనూలు, లెక్కలు, సమీప మార్కెట్లు, ఉమ్మడి రవాణా మరియు AI సలహాలను ఇంగ్లీషులో చూడండి.",
        "onboard_telugu_desc": "మెనూలు, లాభం లెక్కలు, సమీప మార్కెట్లు, ఉమ్మడి రవాణా మరియు AI సలహాలను తెలుగులో చూడండి.",
        "onboard_btn_en": "Continue in English",
        "onboard_btn_te": "తెలుగులో కొనసాగండి",
        "onboard_note": "మీరు ఎప్పుడైనా టాప్ బార్ లేదా సైడ్‌బార్ నుండి భాషను మార్చుకోవచ్చు; మీ ఫారమ్ డేటా సురక్షితంగా ఉంటుంది.",

        # Auth
        "auth_title": "రైతు లాగిన్ & నమోదు",
        "auth_subtitle": "మీ భాష, స్థానం మరియు ఉమ్మడి రవాణా అభ్యర్థనలను సేవ్ చేయడానికి రైతు ప్రొఫైల్ సృష్టించండి.",
        "auth_demo_warning": "<strong>🔒 భద్రతా గమనిక (డెమో మోడ్):</strong> ఈ ఎన్విరాన్‌మెంట్‌లో SMS OTP సేవ కాన్ఫిగర్ చేయబడలేదు. లాగిన్ మీ మొబైల్ నంబర్ + సురక్షితంగా హ్యాష్ చేయబడిన PIN (PBKDF2) తో స్థానిక SQLite లో పనిచేస్తుంది. <strong>ఎటువంటి OTP పంపబడదు.</strong> ఫోన్ నంబర్ మాత్రమే ధృవీకరణగా పరిగణించబడదు.",
        "auth_otp_ready": "SMS OTP ప్రొవైడర్ కాన్ఫిగరేషన్ గుర్తించబడింది.",
        "tab_login": "🔑 పాత రైతు లాగిన్",
        "tab_register": "📝 కొత్త రైతు నమోదు",
        "phone_label": "మొబైల్ ఫోన్ నంబర్ (10 అంకెలు)",
        "phone_placeholder": "ఉదా., 9876543210",
        "pin_label": "4+ అంకెల PIN (డెమో పాస్‌వర్డ్)",
        "pin_placeholder": "కనీసం 4 అక్షరాలు/అంకెలు ఇవ్వండి",
        "full_name_label": "పూర్తి పేరు *",
        "full_name_placeholder": "ఉదా., రమేష్ కుమార్",
        "village_label": "గ్రామం / పట్టణం *",
        "village_placeholder": "ఉదా., తెనాలి",
        "district_label": "జిల్లా *",
        "district_placeholder": "ఉదా., గుంటూరు",
        "state_label": "రాష్ట్రం *",
        "loc_perm_label": "సమీప మార్కెట్లు మరియు ఉమ్మడి రవాణాను చూపడానికి నా స్థానాన్ని ఉపయోగించడానికి అనుమతిస్తున్నాను",
        "login_btn": "లాగిన్ చేయండి",
        "register_btn": "రైతు ఖాతాను సృష్టించండి",
        "demo_login_heading": "తక్షణ డెమో రైతు ఖాతాను ప్రయత్నించండి",
        "demo_login_btn": "డెమో రైతుగా ప్రవేశించండి (రమేష్ — తెనాలి, గుంటూరు)",
        "demo_login_note": "స్థానిక SQLite లో స్పష్టంగా గుర్తించబడిన డెమో డేటాను ఉపయోగిస్తుంది.",
        "err_invalid_name": "దయచేసి మీ పూర్తి పేరును నమోదు చేయండి (కనీసం 2 అక్షరాలు).",
        "err_invalid_phone": "దయచేసి సరైన 10-అంకెల భారతీయ మొబైల్ నంబర్ (6–9 తో మొదలయ్యేది) నమోదు చేయండి.",
        "err_invalid_pin": "దయచేసి కనీసం 4 అక్షరాల PIN నమోదు చేయండి.",
        "err_missing_location": "దయచేసి గ్రామం/పట్టణం, జిల్లా మరియు రాష్ట్రం వివరాలను పూరించండి.",
        "err_phone_exists": "ఈ మొబైల్ నంబర్ ఇప్పటికే నమోదు చేయబడింది. దయచేసి లాగిన్ చేయండి.",
        "err_login_required": "దయచేసి మొబైల్ నంబర్ మరియు PIN రెండూ నమోదు చేయండి.",
        "err_login_failed": "మొబైల్ నంబర్ లేదా PIN తప్పు. మళ్లీ ప్రయత్నించండి.",
        "reg_success": "ఖాతా సృష్టించబడింది! మండిమిత్ర AI కి స్వాగతం.",
        "profile_updated": "ప్రొఫైల్ మరియు స్థానం విజయవంతంగా అప్‌డేట్ చేయబడ్డాయి.",

        # Navigation
        "nav_home": "🏠 హోమ్",
        "nav_nearby": "📍 సమీప మార్కెట్లు",
        "nav_analysis": "📊 మార్కెట్ విశ్లేషణ",
        "nav_calculator": "🧮 లాభం కాలిక్యులేటర్",
        "nav_simulator": "🔮 నిర్ణయ సిమ్యులేటర్",
        "nav_rescue": "🛟 హార్వెస్ట్ రెస్క్యూ",
        "nav_community": "🤝 రైతు కమ్యూనిటీ & ఉమ్మడి రవాణా",
        "nav_assistant": "🤖 మండిమిత్ర AI అసిస్టెంట్",
        "nav_sustainability": "🌱 సుస్థిర వ్యవసాయం",
        "nav_profile": "👤 నా ప్రొఫైల్",

        # Common Inputs & Buttons
        "crop_label": "పంటను ఎంచుకోండి *",
        "quantity_label": "అందుబాటులో ఉన్న పంట పరిమాణం (కిలోలు) *",
        "selling_req_label": "ప్రస్తుత అమ్మకపు అవసరం",
        "transport_pref_label": "రవాణా ఎంపిక / ఖర్చు",
        "custom_t_pkg": "కస్టమ్ రవాణా ఖర్చు (కిలోకు ₹)",
        "custom_t_flat": "కస్టమ్ మొత్తం రవాణా ఖర్చు (₹)",
        "farmer_name_opt": "రైతు పేరు",
        "district_opt": "గ్రామం / జిల్లా",
        "generate_advisory": "✨ AI సలహా సారాంశం రూపొందించండి",
        "download_csv": "⬇️ లెక్కించిన ఫలితాలు డౌన్‌లోడ్ (CSV)",
        "clear_chat": "🗑️ సంభాషణను క్లియర్ చేయండి",
        "save_profile": "💾 ప్రొఫైల్ & స్థానం సేవ్ చేయండి",
        "source_gemini": "మూలం: Gemini AI",
        "source_fallback": "స్థానిక పైథాన్ ఫాల్‌బ్యాక్ ద్వారా రూపొందించబడింది (కల్పిత డేటా లేదు).",
        "data_source_label": "డేటా మూలం",
        "price_date_label": "ధర తేదీ",
        "verified_status_unverified": "సిమ్యులేటెడ్ / డెమో (లైవ్ కాదు)",

        # Home Page
        "home_inputs_title": "👨‍🌾 రైతు & పంట వివరాలు",
        "home_rec_ready": "మార్కెట్ సిఫార్సు సిద్ధంగా ఉంది",
        "home_welcome": "స్వాగతం, {name}!",
        "home_rank1_badge": "సిఫార్సు చేసిన మార్కెట్ • ర్యాంక్ #1",
        "home_highest_net": "అత్యధిక అంచనా నికర లాభం",
        "home_net_per_kg": "కిలోకు నికర ఆదాయం",
        "home_trap_insight": "<strong>💡 ముఖ్య గమనిక:</strong> <em>{high_market}</em> లో అత్యధిక ధర (<strong>{high_price}/kg</strong>) ఉన్నప్పటికీ, ఖర్చులు మరియు వృధా పోగా <strong>{best_market}</strong> లో <strong>{diff} ఎక్కువ నికర లాభం</strong> వస్తుంది.",
        "home_runner_up": "రెండవ మార్కెట్ <strong>{market}</strong> కంటే <strong>{diff}</strong> ఎక్కువ.",
        "home_single_market": "ఈ పంటకు ఒకే ఒక్క మార్కెట్ డేటా అందుబాటులో ఉంది.",
        "kpi_total_qty": "మొత్తం పంట పరిమాణం",
        "kpi_best_market": "ఉత్తమ మార్కెట్",
        "kpi_highest_profit": "అత్యధిక నికర లాభం",
        "kpi_total_expenses": "మొత్తం అంచనా ఖర్చులు",
        "kpi_spoilage_loss": "అంచనా వృధా నష్టం",
        "home_quick_ai": "🤖 త్వరిత మార్కెట్ సలహా",
        "home_table_title": "📋 మార్కెట్ పోలిక సారాంశం",
        "home_modules_title": "🚀 స్మార్ట్ మాడ్యూల్స్",

        # Nearby Markets Page
        "nearby_hero": "స్థాన ఆధారిత మార్కెట్ అన్వేషణ  •  దూరం & నికర లాభం ఆధారంగా సమీప మార్కెట్లను కనుగొనండి.",
        "nearby_loc_card": "📍 మీ స్థాన వివరాలు",
        "nearby_perm_note": "బ్రౌజర్ GPS అనుమతి ఇవ్వండి లేదా మీ గ్రామం, జిల్లా, రాష్ట్రం మాన్యువల్‌గా నమోదు చేయండి.",
        "nearby_gps_btn_title": "బ్రౌజర్ లొకేషన్ (GPS) ఉపయోగించండి",
        "nearby_manual_title": "మాన్యువల్ స్థాన నమోదు",
        "nearby_apply_loc": "📌 శోధన స్థానాన్ని అప్‌డేట్ చేయండి",
        "nearby_map_title": "🗺️ సమీప మార్కెట్ల ఇంటరాక్టివ్ మ్యాప్",
        "nearby_table_title": "🏪 నికర లాభం & దూరం వారీగా సమీప మార్కెట్లు",
        "nearby_sort_label": "మార్కెట్లను క్రమబద్ధీకరించండి",
        "nearby_sort_profit": "అత్యధిక నికర లాభం (సిఫార్సు)",
        "nearby_sort_distance": "తక్కువ దూరం ముందుగా",
        "nearby_directions": "దారి చూడండి",
        "nearby_live_status_off": "లైవ్ ప్రభుత్వ మార్కెట్ API కాన్ఫిగర్ కాలేదు (`DATA_GOV_API_KEY`). స్పష్టంగా గుర్తించబడిన సిమ్యులేటెడ్ నమూనా మార్కెట్ డేటా మరియు అంచనా కోఆర్డినేట్లు చూపబడుతున్నాయి.",
        "nearby_no_coords": "ఖచ్చితమైన GPS కోఆర్డినేట్లు లేకపోవడంతో జిల్లా అంచనా కోఆర్డినేట్లు ఉపయోగించబడుతున్నాయి.",

        # Market Analysis & Profit Calculator
        "analysis_hero": "మార్కెట్ విశ్లేషణ  •  పైథాన్ లెక్కించిన నికర లాభం ఆధారంగా పోలిక.",
        "analysis_trap_title": "💡 అత్యధిక అమ్మకపు ధర ≠ అత్యధిక నికర లాభం!",
        "analysis_raw_data": "అసలు నమూనా డేటాసెట్ చూడండి (market_data.csv)",
        "calc_hero": "లాభం కాలిక్యులేటర్  •  ప్రతి దశకు స్పష్టమైన లెక్కలు & వృధా పరీక్ష.",
        "calc_adjust_exp": "✏️ పంట, పరిమాణం లేదా రవాణా ఎంపికను మార్చండి",
        "calc_select_market": "దశలవారీ లెక్కలు చూడటానికి మార్కెట్ ఎంచుకోండి",
        "calc_sensitivity_title": "🎛️ వృధా మార్పు ప్రభావం (What-If)",
        "calc_sensitivity_slider": "వృధా శాతాన్ని మార్చండి (శాతం పాయింట్లు)",

        # Decision Simulator
        "sim_hero": "భవిష్యత్ మార్కెట్ నిర్ణయ సిమ్యులేటర్  •  ధర, రవాణా, వృధా మార్పుల ప్రభావాన్ని పరీక్షించండి.",
        "sim_baseline_title": "📌 అసలు మూల విలువలు (పరిమాణానికి అనుగుణంగా)",
        "sim_sliders_title": "🎛️ భవిష్యత్ సినారియో స్లైడర్లు",
        "sim_impact_title": "📈 అసలు vs సిమ్యులేటెడ్ లాభం ప్రభావం",
        "sim_explain_btn": "✨ నా సినారియోను వివరించండి (Gemini AI)",
        "sim_price_slider": "సిమ్యులేటెడ్ అమ్మకపు ధర (కిలోకు ₹)",
        "sim_trans_slider": "సిమ్యులేటెడ్ రవాణా ఖర్చు (₹)",
        "sim_spoil_slider": "సిమ్యులేటెడ్ వృధా శాతం (%)",

        # Harvest Rescue
        "rescue_hero": "స్మార్ట్ హార్వెస్ట్ రెస్క్యూ  •  అమ్మకానికి మిగిలిన పంట అత్యవసరత & పరిష్కార మార్గాలు.",
        "rescue_notice": "<strong>నిజాయితీ గమనిక:</strong> అత్యవసరత <strong>మీరు ఇచ్చిన తాజాదనపు అంచనా</strong> ఆధారంగా లెక్కించబడుతుంది. కొనుగోలుదారుల రకాలు, ప్రాసెసింగ్ మరియు దాన మార్గాలు <strong>సాధారణ వర్గాలు మాత్రమే — ధృవీకరించిన లైవ్ అవకాశాలు కావు</strong>.",
        "rescue_unsold_qty": "మిగిలిన పంట పరిమాణం (కిలోలు)",
        "rescue_harvest_date": "పంట కోత తేదీ",
        "rescue_freshness": "అంచనా తాజాదనపు కాలం (రోజులు)",
        "rescue_min_price": "కనీస ఆమోదయోగ్య ధర (కిలోకు ₹)",
        "rescue_buyers_title": "👥 సంభావ్య కొనుగోలుదారుల రకాలు",
        "rescue_processing_title": "🏭 ప్రాసెసింగ్ ఎంపికలు",
        "rescue_donation_title": "❤️ ఆహార దాన మార్గాలు",
        "rescue_plan_btn": "✨ వ్యక్తిగత చర్యల ప్రణాళిక రూపొందించండి (Gemini AI)",

        # Community & Shared Transport
        "comm_hero": "రైతు కమ్యూనిటీ & ఉమ్మడి రవాణా  •  సరైన వాహనంలో పంటను పంచుకుని రవాణా ఖర్చు తగ్గించండి.",
        "comm_privacy_notice": "<strong>🔒 గోప్యత & డెమో గమనిక:</strong> పరస్పర ఆమోదం మరియు అనుమతి తర్వాతే ఫోన్ నంబర్లు మరియు ఖచ్చితమైన చిరునామాలు కనిపిస్తాయి. అంతవరకు <strong>సుమారు పికప్ ప్రాంతం</strong> మాత్రమే చూపబడుతుంది. ఏ రైతు, డ్రైవర్ లేదా వాహనం ధృవీకరించబడినట్లు పేర్కొనబడదు; నిజమైన బుకింగ్ జరగదు.",
        "comm_tab_discover": "🔍 సమీప అభ్యర్థనలు & మ్యాచింగ్",
        "comm_tab_create": "➕ కొత్త రవాణా అభ్యర్థన",
        "comm_tab_my_trips": "📋 నా అభ్యర్థనలు & జత అయిన ప్రయాణాలు",
        "comm_tab_vehicles": "🚐 వాహన సిఫార్సు & ఖర్చు కాలిక్యులేటర్",
        "comm_btn_interest": "ఆసక్తి చూపి జత కట్టండి",
        "comm_btn_accept": "ఆమోదించు",
        "comm_btn_decline": "తిరస్కరించు",
        "comm_btn_withdraw": "రద్దు చేయి",
        "comm_btn_post": "రవాణా అభ్యర్థనను ప్రచురించండి",
        "comm_consent_label": "ఇద్దరూ ఆమోదించిన తర్వాత మాత్రమే నా ఫోన్ నంబర్‌ను పంచుకోవడానికి అనుమతిస్తున్నాను",
        "comm_combined_qty": "మొత్తం ఉమ్మడి పరిమాణం",
        "comm_rec_vehicle": "సిఫార్సు చేసిన వాహనం",
        "comm_total_savings": "మొత్తం అంచనా ఆదా",
        "comm_alloc_method": "ఖర్చు విభజన విధానం",
        "comm_alloc_weight": "పంట బరువు ఆధారంగా (డిఫాల్ట్)",
        "comm_alloc_equal": "రైతులందరికీ సమాన వాటా",

        # Unified MandiMitra AI Assistant
        "assist_hero": "మండిమిత్ర AI అసిస్టెంట్  •  టెక్స్ట్ & వాయిస్ సలహాదారు (తెలుగు & ఇంగ్లీష్).",
        "assist_tts_toggle": "🔊 AI సమాధానాలను వాయిస్‌లో వినండి (ఐచ్ఛికం)",
        "assist_mic_help": "🎤 మైక్రోఫోన్ అనుమతులు & బ్రౌజర్ సహాయం",
        "assist_record_title": "1. మీ ప్రశ్నను మాట్లాడండి (మైక్రోఫోన్ — ఐచ్ఛికం)",
        "assist_input_title": "2. టైప్ చేయండి లేదా గుర్తించిన వాయిస్ టెక్స్ట్ సవరించండి",
        "assist_placeholder": "సమీప మార్కెట్లు, ధరలు, నికర లాభం, ఉమ్మడి రవాణా, హార్వెస్ట్ రెస్క్యూ గురించి అడగండి...",
        "assist_send_btn": "🤖 మండిమిత్ర AI కి పంపండి",
        "assist_quick_title": "త్వరిత ప్రశ్నలు",

        # Sustainability
        "sust_hero": "సుస్థిర వ్యవసాయం & వృధా తగ్గింపు  •  పంటను నష్టం కాకముందే రక్షించుకోండి.",
        "sust_best_spoil": "ఉత్తమ మార్కెట్ వృధా",
        "sust_low_spoil": "అత్యల్ప వృధా మార్కెట్",
        "sust_high_spoil": "అత్యధిక వృధా మార్కెట్",
        "sust_loss_avoided": "నివారించబడిన పంట నష్టం",
        "sust_no_fake_co2": "గమనిక: మండిమిత్ర AI కేవలం డేటాసెట్ నుండి లెక్కించిన పరిమాణం మరియు రూపాయల విలువలను మాత్రమే చూపుతుంది. కల్పిత CO₂ లేదా నీటి ఆదా గణాంకాలను చూపదు.",
        "sust_tips_title": "♻️ వృధా తగ్గించడానికి ఆచరణాత్మక సూచనలు",
        "sust_why_title": "🚚 సమర్థవంతమైన రవాణా & నిల్వ ఎందుకు ముఖ్యం",

        # Profile
        "profile_hero": "నా రైతు ప్రొఫైల్  •  ఖాతా, భాష ఎంపిక & స్థాన అనుమతులను నిర్వహించండి.",
        "profile_privacy_note": "మీ ఫోన్ నంబర్ మరియు ఖచ్చితమైన చిరునామా గోప్యంగా ఉంటాయి; పరస్పర అనుమతి లేకుండా ఇతరులకు కనిపించవు.",
    },
}


def t(key: str, lang: str = "English", **kwargs: object) -> str:
    """Translate a key into the selected language, falling back safely to English."""
    lang_dict = TRANSLATIONS.get(lang, TRANSLATIONS["English"])
    text = lang_dict.get(key) or TRANSLATIONS["English"].get(key) or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text


def crop_label(crop: str, lang: str = "English") -> str:
    return CROP_TRANSLATIONS.get(crop, {}).get(lang, crop)


def status_label(status: str, lang: str = "English") -> str:
    return STATUS_TRANSLATIONS.get(status, {}).get(lang, status.title())
