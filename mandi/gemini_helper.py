"""
MandiMitra AI - Gemini AI Integration Helper
--------------------------------------------
Integrates the official `google-genai` Python SDK using the documented
Interactions API (`client.interactions.create`) with strict grounding so
Gemini only explains Python-calculated results and never alters numbers or
invents market prices/predictions.

Security:
- Loads GEMINI_API_KEY securely from `.env` via `python-dotenv`.
- Never hardcodes, logs, prints, or returns the API key value.
- Provides clear, accurate non-AI fallback explanations if the API key is
  missing or the Gemini service is unavailable.
"""

from __future__ import annotations

import base64
import json
import os
from typing import Any, Dict, List, Optional, Tuple

from dotenv import load_dotenv

from profit import format_inr, format_kg

# Load variables from .env into environment (does not overwrite existing env vars)
load_dotenv()

DEFAULT_MODEL = "gemini-3.6-flash"

SYSTEM_INSTRUCTION = """You are MandiMitra AI, an honest, beginner-friendly agricultural market advisor.
Tagline: "Sell Smart, Not Fast."

STRICT GROUNDING RULES (NEVER BREAK THESE):
1. Use ONLY the Python-calculated numbers and market data supplied in the user prompt JSON.
2. NEVER invent, guess, or estimate market prices, distances, weather, expenses, CO2 figures, or future price predictions.
3. NEVER modify, recalculate, or contradict the Python profit calculations. Quote them accurately in Indian Rupees (₹) and kilograms (kg).
4. Always remember and briefly acknowledge when helpful that the dataset is SIMULATED demonstration data, NOT live mandi prices.
5. If a farmer asks for information not present in the provided data (such as live prices, exact road distance in km, weather forecasts, buyer phone numbers, or future price trends), clearly state that this information is not available in the current data.
6. Give practical, simple, actionable advice grounded in the numbers (such as reducing transport expense via shared loads, protecting produce from spoilage, comparing net profit instead of selling price alone).
7. Keep tone supportive, respectful, clear, and concise so a farmer or hackathon judge can read it immediately.
8. When asked to respond in Telugu (తెలుగు), write clear, natural Telugu while keeping numeric values (₹, kg, %) and proper market names accurate and easy to read.
"""


def _get_api_key() -> str:
    """Safely read the Gemini API key without exposing it."""
    load_dotenv(override=False)
    key = os.getenv("GEMINI_API_KEY", "").strip()
    # Treat obvious template placeholders as unconfigured
    placeholder_tokens = {"your_gemini_api_key_here", "your_api_key_here", "replace_me", "changeme"}
    if key.lower() in placeholder_tokens:
        return ""
    return key


def get_model_name() -> str:
    """Return configured Gemini model name."""
    load_dotenv(override=False)
    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip()
    return model or DEFAULT_MODEL


def is_gemini_configured() -> Tuple[bool, str]:
    """
    Check whether google-genai is installed and a non-placeholder API key is set.
    Never returns the API key itself.
    """
    try:
        from google import genai  # noqa: F401
    except ImportError:
        return (
            False,
            "The 'google-genai' package is not installed. Run: pip install -r requirements.txt",
        )

    if not _get_api_key():
        return (
            False,
            "GEMINI_API_KEY is not configured in your .env file. Running in local fallback mode.",
        )

    return True, f"Gemini API key detected (model: {get_model_name()})"


def _compact_context_for_prompt(context: Dict[str, Any]) -> str:
    """Serialize only relevant structured market data cleanly for the Gemini prompt."""
    payload = {
        "data_notice": context.get("data_label"),
        "cost_scaling_note": context.get("cost_scaling_note"),
        "farmer_name": context.get("farmer_name"),
        "location": context.get("location"),
        "selling_requirements": context.get("selling_requirements"),
        "crop": context.get("crop"),
        "quantity_kg": context.get("quantity_kg"),
        "transport_preference": context.get("transport_mode"),
        "recommended_market": context.get("best_market"),
        "second_best_market": context.get("second_best_market"),
        "highest_selling_price_market": context.get("highest_price_market"),
        "highest_price_differs_from_best": context.get("highest_price_differs_from_best"),
        "profit_gap_top_two_inr": context.get("profit_gap_top_two"),
        "profit_gap_vs_worst_inr": context.get("profit_gap_vs_worst"),
        "advantage_over_highest_price_market_inr": context.get("advantage_over_highest_price_market"),
        "ranked_markets": [
            {
                "rank": m["rank"],
                "market": m["market"],
                "selling_price_per_kg": m["selling_price"],
                "spoilage_percent": m["spoilage_percent"],
                "spoiled_quantity_kg": m["spoiled_quantity_kg"],
                "saleable_quantity_kg": m["saleable_quantity_kg"],
                "gross_revenue_inr": m["gross_revenue"],
                "spoilage_loss_inr": m["spoilage_loss_inr"],
                "actual_revenue_inr": m["actual_revenue"],
                "transport_expense_inr": m["transport_expense"],
                "handling_expense_inr": m["handling_expense"],
                "storage_expense_inr": m["storage_expense"],
                "total_expenses_inr": m["total_expenses"],
                "estimated_net_profit_inr": m["estimated_net_profit"],
                "net_per_kg_inr": m["net_per_kg"],
            }
            for m in context.get("all_markets", [])
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def _friendly_api_error(exc: Exception) -> str:
    """Convert SDK exceptions into clear, safe user-facing messages (never exposing secrets)."""
    raw = str(exc)
    lower = raw.lower()
    if "api key" in lower or "api_key" in lower or "unauthorized" in lower or "401" in lower:
        return "Gemini authentication failed. Please verify your GEMINI_API_KEY in the .env file."
    if "quota" in lower or "rate limit" in lower or "429" in lower or "resource_exhausted" in lower:
        return "Gemini API rate limit or quota reached. Please wait a moment and try again."
    if "not found" in lower or "404" in lower or "unsupported" in lower or "model" in lower:
        return (
            f"Model '{get_model_name()}' may not be available for your API key. "
            "You can set a supported model via GEMINI_MODEL in your .env file."
        )
    if "connection" in lower or "timeout" in lower or "network" in lower or "dns" in lower:
        return "Could not reach the Gemini API service due to a network or timeout issue."
    return f"Gemini API request failed: {type(exc).__name__}. Please check your connection and .env configuration."


def _extract_interaction_text(interaction: Any) -> str:
    """Safely extract generated text from an Interactions API response object."""
    text = getattr(interaction, "output_text", None)
    if isinstance(text, str) and text.strip():
        return text.strip()

    # Fallback inspection of outputs/steps lists if output_text is not populated
    for attr in ("outputs", "steps"):
        items = getattr(interaction, attr, None)
        if not items:
            continue
        parts: List[str] = []
        for item in items:
            t = getattr(item, "text", None)
            if isinstance(t, str) and t.strip():
                parts.append(t.strip())
            content = getattr(item, "content", None)
            if isinstance(content, list):
                for c in content:
                    ct = getattr(c, "text", None)
                    if isinstance(ct, str) and ct.strip():
                        parts.append(ct.strip())
        if parts:
            return "\n".join(parts)

    return ""


def _call_gemini_interaction(prompt: Any) -> Tuple[bool, str, Optional[str]]:
    """
    Invoke Google Gemini using the official `google-genai` Interactions API.
    Supports plain text prompts or multimodal content lists (e.g., inline audio).
    Returns (success, response_text, error_message).
    """
    api_key = _get_api_key()
    if not api_key:
        return (
            False,
            "",
            "GEMINI_API_KEY is not configured in .env. Showing local rule-based analysis instead.",
        )

    try:
        from google import genai
    except ImportError:
        return (
            False,
            "",
            "The 'google-genai' package is not installed. Run: pip install -r requirements.txt",
        )

    model_name = get_model_name()

    try:
        client = genai.Client(api_key=api_key)
        interaction = client.interactions.create(
            model=model_name,
            system_instruction=SYSTEM_INSTRUCTION,
            input=prompt,
        )
        text = _extract_interaction_text(interaction)
        if not text:
            return False, "", "Gemini returned an empty response. Please try again."
        return True, text, None
    except Exception as exc:
        return False, "", _friendly_api_error(exc)


def generate_market_recommendation(
    context: Dict[str, Any],
    language: str = "English",
) -> Dict[str, Any]:
    """
    Generate an AI-powered market advisory explanation using Gemini Interactions API.
    Falls back cleanly to a deterministic Python summary if Gemini is unavailable.
    """
    lang_label = "Telugu (తెలుగు)" if language == "Telugu" else "English"
    data_json = _compact_context_for_prompt(context)

    prompt = f"""Write a structured, practical agricultural market advisory report in {lang_label} based ONLY on the Python-calculated results below.

Cover these 6 short sections with clear markdown headings:
1. **Why the Recommended Market Is Better** (use exact net profit, expenses, and spoilage figures; mention if the highest selling price market is NOT the best net profit option).
2. **Top Two Markets Comparison** (side-by-side comparison of #1 vs #2 using exact INR and kg numbers; if only 1 market exists, state that).
3. **Impact of Transportation Expenses** (show how transport cost reduces profit across the options).
4. **Impact of Spoilage on Revenue** (show exact spoiled kg and INR lost vs gross revenue).
5. **Ways to Reduce Agricultural Waste** (practical, realistic post-harvest handling, sorting, packaging, and storage steps without inventing quantified savings).
6. **Practical Selling Considerations** (incorporate the farmer's selling requirements if provided, remind clearly that prices/costs are simulated demonstration data and should be verified locally before transport).

DATA (Python-calculated, simulated demo dataset):
{data_json}
"""

    ok, text, error = _call_gemini_interaction(prompt)
    if ok:
        return {"ok": True, "text": text, "source": "gemini", "model": get_model_name(), "error": None}

    fallback_text = build_non_ai_fallback_summary(context, language=language)
    return {"ok": False, "text": fallback_text, "source": "fallback", "model": None, "error": error}


def ask_farmer_assistant(
    question: str,
    context: Dict[str, Any],
    language: str = "English",
    chat_history: Optional[List[Dict[str, str]]] = None,
    extra_context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Answer a farmer's question strictly using the supplied market calculation data
    plus any active advanced module contexts (simulator, harvest rescue,
    negotiation coach, shared truck optimizer).
    """
    clean_q = (question or "").strip()
    if not clean_q:
        return {
            "ok": False,
            "text": "Please enter a question about your crop or market options.",
            "source": "fallback",
            "model": None,
            "error": "Empty question.",
        }

    lang_label = "Telugu (తెలుగు)" if language == "Telugu" else "English"
    data_json = _compact_context_for_prompt(context)

    extra_block = ""
    if extra_context:
        non_empty = {k: v for k, v in extra_context.items() if v}
        if non_empty:
            extra_block = (
                "\nADDITIONAL ACTIVE MANDIMITRA MODULE DATA (Python-calculated):\n"
                + json.dumps(non_empty, indent=2, ensure_ascii=False)
                + "\n"
            )

    history_block = ""
    if chat_history:
        recent = chat_history[-4:]
        lines = []
        for msg in recent:
            role = "Farmer" if msg.get("role") == "user" else "MandiMitra AI"
            lines.append(f"{role}: {msg.get('content', '')}")
        history_block = "\nRECENT CONVERSATION:\n" + "\n".join(lines) + "\n"

    prompt = f"""Answer the farmer's question in {lang_label}.
You are the unified **MandiMitra AI Assistant** (supporting both text and voice questions).
You have access to the farmer's core market analysis AND any active MandiMitra modules (Nearby Markets, Future Market Decision Simulator, Smart Harvest Rescue, Farmer Community & Shared Transport, Sustainability).
Use ONLY the Python-calculated data below. Do NOT invent prices, distances, buyers, truck availability, weather, predictions, or numbers.
If the question asks for missing data (like live mandi rates, weather, buyer contacts, or exact private phone numbers), politely state that it is not available in the current data.
Keep the answer clear, friendly, and concise (use bullet points where helpful).
{history_block}
CORE MARKET ANALYSIS (Python-calculated, simulated demo dataset):
{data_json}
{extra_block}
FARMER'S QUESTION:
{clean_q}
"""

    ok, text, error = _call_gemini_interaction(prompt)
    if ok:
        return {"ok": True, "text": text, "source": "gemini", "model": get_model_name(), "error": None}

    fallback_text = build_non_ai_assistant_answer(clean_q, context, language=language, extra_context=extra_context)
    return {"ok": False, "text": fallback_text, "source": "fallback", "model": None, "error": error}


def build_non_ai_fallback_summary(context: Dict[str, Any], language: str = "English") -> str:
    """Deterministic Python-based recommendation report used when Gemini is unavailable."""
    best = context["best_market"]
    second = context.get("second_best_market")
    highest_price = context["highest_price_market"]
    worst = context["worst_market"]
    crop = context["crop"]
    qty = context["quantity_kg"]

    if language == "Telugu":
        lines = [
            f"### 1. సిఫార్సు చేసిన మార్కెట్ ఎందుకు ఉత్తమం?",
            f"**{crop}** ({format_kg(qty)}) కోసం **{best['market']}** మార్కెట్ అత్యధిక అంచనా నికర లాభం **{format_inr(best['estimated_net_profit'])}** (కిలోకు {format_inr(best['net_per_kg'])}) ఇస్తోంది.",
            f"- స్థూల ఆదాయం (Gross Revenue): {format_inr(best['gross_revenue'])}",
            f"- వృధా నష్టం ({best['spoilage_percent']}% / {format_kg(best['spoiled_quantity_kg'])}): {format_inr(best['spoilage_loss_inr'])}",
            f"- మొత్తం ఖర్చులు (రవాణా + హ్యాండ్లింగ్ + స్టోరేజ్): {format_inr(best['total_expenses'])}",
        ]
        if context.get("highest_price_differs_from_best"):
            lines.append(
                f"- **గమనిక:** **{highest_price['market']}** లో అత్యధిక ధర {format_inr(highest_price['selling_price'])}/kg ఉన్నప్పటికీ, ఎక్కువ ఖర్చులు మరియు వృధా కారణంగా **{best['market']}** కంటే **{format_inr(context['advantage_over_highest_price_market'])}** తక్కువ నికర లాభం వస్తుంది."
            )

        lines.append("\n### 2. టాప్-2 మార్కెట్ల పోలిక")
        if second:
            lines.append(
                f"- **#1 {best['market']}:** ధర {format_inr(best['selling_price'])}/kg | ఖర్చులు {format_inr(best['total_expenses'])} | వృధా {best['spoilage_percent']}% | నికర లాభం **{format_inr(best['estimated_net_profit'])}**"
            )
            lines.append(
                f"- **#2 {second['market']}:** ధర {format_inr(second['selling_price'])}/kg | ఖర్చులు {format_inr(second['total_expenses'])} | వృధా {second['spoilage_percent']}% | నికర లాభం **{format_inr(second['estimated_net_profit'])}**"
            )
            lines.append(f"- లాభం వ్యత్యాసం: **{format_inr(context['profit_gap_top_two'])}** ఎక్కువ.")
        else:
            lines.append("ఈ పంటకు పోలిక కోసం ఒకే ఒక్క మార్కెట్ డేటా అందుబాటులో ఉంది.")

        lines.extend(
            [
                "\n### 3. రవాణా ఖర్చుల ప్రభావం",
                f"- **{best['market']}** రవాణా ఖర్చు: {format_inr(best['transport_expense'])} (మొత్తం ఖర్చులలో భాగం).",
                f"- అత్యల్ప నికర లాభం ఉన్న **{worst['market']}** రవాణా ఖర్చు: {format_inr(worst['transport_expense'])}. ఎక్కువ దూరం లేదా ఖర్చు ఎక్కువైనప్పుడు అధిక ధర ఉన్నా నికర లాభం తగ్గుతుంది.",
                "\n### 4. పంట వృధా (Spoilage) ప్రభావం",
                f"- **{best['market']}** లో {best['spoilage_percent']}% ({format_kg(best['spoiled_quantity_kg'])}) వృధా అవుతుంది. దీనివల్ల {format_inr(best['spoilage_loss_inr'])} ఆదాయం తగ్గుతుంది.",
                "\n### 5. వృధా తగ్గించడానికి సూచనలు",
                "- పంటను గ్రేడింగ్ చేసి, దెబ్బతిన్న ఉత్పత్తులను వేరుగా ప్యాక్ చేయండి.",
                "- వేడి సమయాల్లో కాకుండా చల్లని వేళల్లో రవాణా చేయండి మరియు సరైన క్రేట్లు/సంచులు వాడండి.",
                "- పొరుగు రైతులతో కలిసి షేర్డ్ లోడ్ (Shared Load) ద్వారా రవాణా ఖర్చు తగ్గించుకోండి.",
                "\n### 6. ముఖ్య గమనిక",
                "- ఇవి **నమూనా (Simulated Demonstration)** గణాంకాలు మాత్రమే, లైవ్ మండి ధరలు కావు. పంట తరలించే ముందు స్థానిక మండి ధరలను నిర్ధారించుకోండి.",
            ]
        )
        return "\n".join(lines)

    # English fallback
    lines = [
        "### 1. Why the Recommended Market Is Better",
        f"For **{format_kg(qty)}** of **{crop}**, **{best['market']}** delivers the highest estimated net profit at **{format_inr(best['estimated_net_profit'])}** ({format_inr(best['net_per_kg'])}/kg net realization).",
        f"- **Gross Revenue:** {format_inr(best['gross_revenue'])} (at {format_inr(best['selling_price'])}/kg)",
        f"- **Spoilage Loss:** {format_inr(best['spoilage_loss_inr'])} ({best['spoilage_percent']}% / {format_kg(best['spoiled_quantity_kg'])} lost)",
        f"- **Total Expenses:** {format_inr(best['total_expenses'])} (Transport {format_inr(best['transport_expense'])}, Handling {format_inr(best['handling_expense'])}, Storage {format_inr(best['storage_expense'])})",
    ]
    if context.get("highest_price_differs_from_best"):
        lines.append(
            f"- **Why highest price is not best:** **{highest_price['market']}** quotes the highest selling price ({format_inr(highest_price['selling_price'])}/kg), "
            f"but higher expenses and spoilage leave you with **{format_inr(context['advantage_over_highest_price_market'])} less net profit** than **{best['market']}**."
        )

    lines.append("\n### 2. Top Two Markets Comparison")
    if second:
        lines.extend(
            [
                f"- **#1 {best['market']}:** Price {format_inr(best['selling_price'])}/kg | Expenses {format_inr(best['total_expenses'])} | Spoilage {best['spoilage_percent']}% ({format_kg(best['spoiled_quantity_kg'])}) | Net Profit **{format_inr(best['estimated_net_profit'])}**",
                f"- **#2 {second['market']}:** Price {format_inr(second['selling_price'])}/kg | Expenses {format_inr(second['total_expenses'])} | Spoilage {second['spoilage_percent']}% ({format_kg(second['spoiled_quantity_kg'])}) | Net Profit **{format_inr(second['estimated_net_profit'])}**",
                f"- **Advantage of #1 over #2:** **{format_inr(context['profit_gap_top_two'])}** higher estimated net profit.",
            ]
        )
    else:
        lines.append("Only one market is available in the current dataset for comparison.")

    lines.extend(
        [
            "\n### 3. Impact of Transportation Expenses",
            f"- Transport at **{best['market']}** costs **{format_inr(best['transport_expense'])}**, compared with **{format_inr(worst['transport_expense'])}** at the lowest-ranked market (**{worst['market']}**).",
            "- High transportation costs directly subtract from actual revenue even when a distant market offers a higher per-kg price.",
            "\n### 4. Impact of Spoilage on Revenue",
            f"- At **{best['market']}**, an estimated **{best['spoilage_percent']}%** ({format_kg(best['spoiled_quantity_kg'])}) is lost to spoilage, reducing gross revenue by **{format_inr(best['spoilage_loss_inr'])}**.",
            f"- Choosing **{best['market']}** instead of **{worst['market']}** improves estimated net profit by **{format_inr(context['profit_gap_vs_worst'])}**.",
            "\n### 5. Ways to Reduce Agricultural Waste",
            "- Sort and grade produce before packing so damaged items do not spoil healthy stock during transit.",
            "- Use breathable crates/sacks and avoid over-stacking soft or perishable crops.",
            "- Schedule loading and transport during cooler hours (early morning or evening) to limit heat-related deterioration.",
            "- Confirm buyer readiness and storage availability before dispatching large loads.",
            "\n### 6. Practical Selling Considerations",
            f"- **Recorded selling requirement:** {context.get('selling_requirements', 'Not specified')}.",
            "- **Data Disclaimer:** These figures are calculated from **simulated demonstration data**, not live mandi prices. Verify current rates, transport quotes, and grading terms locally before dispatching.",
        ]
    )
    return "\n".join(lines)


def build_non_ai_assistant_answer(
    question: str,
    context: Dict[str, Any],
    language: str = "English",
    extra_context: Optional[Dict[str, Any]] = None,
) -> str:
    """Grounded rule-based Q&A fallback using current Python-calculated market & module data."""
    q = question.lower()
    best = context["best_market"]
    second = context.get("second_best_market")
    highest_price = context["highest_price_market"]
    lowest_spoil = context["lowest_spoilage_market"]
    highest_spoil = context["highest_spoilage_market"]

    is_telugu = language == "Telugu"
    extra = extra_context or {}

    if any(k in q for k in ["simulator", "scenario", "future", "what-if", "what if", "సిమ్యులేటర్"]):
        sim = extra.get("simulator")
        if sim:
            return _build_simulator_fallback(sim, language=language)
        return (
            "ముందుగా **Decision Simulator** పేజీలో ఒక సినారియోను ఎంచుకోండి, అప్పుడు దాని ఫలితాలను వివరిస్తాను."
            if is_telugu
            else "Open the **Decision Simulator** page to run a scenario first, and I can explain your simulated vs baseline profit here."
        )

    if any(k in q for k in ["rescue", "unsold", "freshness", "donate", "donation", "రెస్క్యూ", "మిగిలిన"]):
        res = extra.get("harvest_rescue")
        if res:
            return _build_rescue_fallback(res, language=language)
        return (
            "ముందుగా **Harvest Rescue** పేజీలో మిగిలిన పంట వివరాలను నమోదు చేయండి."
            if is_telugu
            else "Open the **Harvest Rescue** page to enter your unsold produce details, and I can guide your urgency and rescue options."
        )

    if any(k in q for k in ["negotiat", "offer", "buyer", "break-even", "breakeven", "బేరం", "ధర అడిగిన"]):
        neg = extra.get("negotiation")
        if neg:
            return _build_negotiation_fallback(neg, language=language)
        return (
            "ముందుగా **Negotiation Coach** పేజీలో కొనుగోలుదారుని ధరను నమోదు చేయండి."
            if is_telugu
            else "Open the **Negotiation Coach** page to evaluate a buyer's offer and calculate your break-even and target prices."
        )

    if any(k in q for k in ["nearby", "near me", "location", "map", "సమీప", "దగ్గర", "లొకేషన్"]):
        nm = extra.get("nearby_markets")
        if nm:
            top = nm[0]
            if is_telugu:
                return (
                    f"మీ స్థానానికి అనుగుణంగా సమీప మార్కెట్ల అంచనా (**సిమ్యులేటెడ్ డేటా**):\n"
                    f"- **ఉత్తమ నికర లాభం మార్కెట్:** {top['market']} — దూరం **{top['distance_km']} km** | నికర లాభం **{format_inr(top['estimated_net_profit'])}**\n"
                    f"- ధర మూల తేదీ: {top.get('price_date', 'N/A')} (లైవ్ API కాదు)."
                )
            return (
                f"Based on your location and Python profit calculations (**simulated demo data**):\n"
                f"- **Top Recommended Nearby Market:** {top['market']} — **{top['distance_km']} km** away | Est. Net Profit **{format_inr(top['estimated_net_profit'])}**\n"
                f"- **Selling Price:** {format_inr(top['selling_price'])}/kg | **Reference Date:** {top.get('price_date', 'N/A')}\n"
                "Open **📍 Nearby Markets** to inspect the interactive map and directions links."
            )
        return (
            "మీ సమీప మార్కెట్లను చూడటానికి **సమీప మార్కెట్లు** పేజీని తెరవండి."
            if is_telugu
            else "Open the **📍 Nearby Markets** page to discover nearby markets ranked by net profit and distance."
        )

    if any(k in q for k in ["how to use", "help", "app", "feature", "వాడాలి", "సహాయం"]):
        if is_telugu:
            return (
                "మండిమిత్ర AI ఉపయోగించే విధానం:\n"
                "- **హోమ్:** పంట & పరిమాణం నమోదు చేసి ఉత్తమ నికర లాభం మార్కెట్ చూడండి.\n"
                "- **సమీప మార్కెట్లు:** మ్యాప్, దూరం & దిశలను చూడండి.\n"
                "- **నిర్ణయ సిమ్యులేటర్:** ధర, రవాణా, వృధా మార్చి పరీక్షించండి.\n"
                "- **రైతు కమ్యూనిటీ & ఉమ్మడి రవాణా:** తగిన వాహనం & ఖర్చు విభజన లెక్కించండి."
            )
        return (
            "Quick guide to **MandiMitra AI**:\n"
            "- **Home & Market Analysis:** Enter crop & quantity to compare estimated net profit.\n"
            "- **Nearby Markets:** Check distance, interactive map & directions.\n"
            "- **Decision Simulator:** Slide price, transport & spoilage to test scenarios.\n"
            "- **Harvest Rescue:** Assess unsold produce urgency and general rescue options.\n"
            "- **Community & Shared Transport:** Pool loads with farmers & get vehicle recommendations."
        )

    if any(k in q for k in ["pool", "shared truck", "share truck", "shared transport", "vehicle", "combine", "లారీ", "షేర్డ్", "వాహనం"]):
        tr = extra.get("shared_truck")
        if tr:
            shared_val = tr.get("shared_vehicle_cost", tr.get("shared_total_cost", 0.0))
            rec_lbl = tr.get("recommended_vehicle", "")
            if is_telugu:
                return (
                    f"**ఉమ్మడి రవాణా** ఫలితాల ప్రకారం ({tr['farmer_count']} రైతులు, {format_kg(tr['total_quantity_kg'])}):\n"
                    f"- విడివిడి రవాణా ఖర్చు: **{format_inr(tr['total_individual_cost'])}**\n"
                    f"- షేర్డ్ వాహన ఖర్చు: **{format_inr(shared_val)}**\n"
                    f"- ఉమ్మడి ఆదా: **{format_inr(tr['combined_savings'], show_sign=True)}** ({tr['combined_savings_pct']:.1f}%)\n"
                    + (f"- సిఫార్సు వాహనం: **{rec_lbl}**\n" if rec_lbl else "")
                    + "*(ఇవి నమూనా రవాణా అంచనాలు మాత్రమే.)*"
                )
            return (
                f"From your **Community & Shared Transport** calculation ({tr['farmer_count']} farmers, {format_kg(tr['total_quantity_kg'])}):\n"
                f"- **Combined Individual Cost:** {format_inr(tr['total_individual_cost'])}\n"
                f"- **Shared Vehicle Cost:** {format_inr(shared_val)}\n"
                f"- **Combined Savings:** {format_inr(tr['combined_savings'], show_sign=True)} ({tr['combined_savings_pct']:.1f}%)\n"
                + (f"- **Recommended Vehicle:** {rec_lbl}\n" if rec_lbl else "")
                + "*(Simulated demonstration estimates — actual vehicle availability is not verified.)*"
            )
        return (
            "ముందుగా **రైతు కమ్యూనిటీ & ఉమ్మడి రవాణా** పేజీలో రైతుల వివరాలను నమోదు చేయండి."
            if is_telugu
            else "Open the **🤝 Community & Shared Transport** page to get a vehicle recommendation and calculate fair cost sharing."
        )

    if any(k in q for k in ["second", "2nd", "runner", "alternative", "next", "రెండవ", "రెండో"]):
        if not second:
            return (
                "ప్రస్తుత డేటాలో పోలిక కోసం రెండవ మార్కెట్ అందుబాటులో లేదు."
                if is_telugu
                else "There is no second market available for this crop in the current dataset."
            )
        if is_telugu:
            return (
                f"మీ రెండవ ఉత్తమ మార్కెట్ **{second['market']}**.\n"
                f"- అంచనా నికర లాభం: **{format_inr(second['estimated_net_profit'])}** (కిలోకు {format_inr(second['net_per_kg'])})\n"
                f"- అమ్మకపు ధర: {format_inr(second['selling_price'])}/kg | వృధా: {second['spoilage_percent']}% | మొత్తం ఖర్చులు: {format_inr(second['total_expenses'])}\n"
                f"- #1 **{best['market']}** కంటే ఇది **{format_inr(context['profit_gap_top_two'])}** తక్కువ నికర లాభం ఇస్తుంది."
            )
        return (
            f"Your second-best option is **{second['market']}**.\n"
            f"- **Estimated Net Profit:** {format_inr(second['estimated_net_profit'])} ({format_inr(second['net_per_kg'])}/kg)\n"
            f"- **Selling Price:** {format_inr(second['selling_price'])}/kg | **Spoilage:** {second['spoilage_percent']}% | **Total Expenses:** {format_inr(second['total_expenses'])}\n"
            f"- It earns **{format_inr(context['profit_gap_top_two'])} less** than #1 **{best['market']}**."
        )

    if any(k in q for k in ["transport", "truck", "fuel", "shipping", "delivery", "రవాణా"]):
        if is_telugu:
            return (
                f"**{best['market']}** లో ప్రస్తుత రవాణా ఖర్చు **{format_inr(best['transport_expense'])}**.\n"
                "రవాణా ఖర్చు తగ్గించడానికి:\n"
                "- పక్క రైతులతో కలిసి షేర్డ్ లోడ్ (Shared Tempo) వాడండి.\n"
                "- పూర్తి లోడ్ సామర్థ్యంతో వాహనాన్ని ప్లాన్ చేయండి.\n"
                "- ఎక్కువ దూరపు మార్కెట్లో అధిక ధర ఉన్నా, రవాణా ఖర్చు + వృధా పోగా మిగిలే నికర లాభాన్ని పోల్చుకోండి."
            )
        return (
            f"At **{best['market']}**, your estimated transport expense is **{format_inr(best['transport_expense'])}** (out of {format_inr(best['total_expenses'])} total expenses).\n"
            "Practical ways to reduce transport cost:\n"
            "- **Shared loading:** Pool harvest with neighboring farmers to split vehicle charges.\n"
            "- **Compare net profit, not sticker price:** Note how transport adds up at higher-priced distant markets.\n"
            "- **Avoid partial trips:** Dispatch when quantity matches vehicle capacity efficiently.\n"
            "- Try switching the **Transportation Preference** on the Home / Profit Calculator page to model savings."
        )

    if any(k in q for k in ["spoil", "waste", "loss", "rot", "decay", "వృధా", "నష్టం"]):
        if is_telugu:
            return (
                f"**{best['market']}** లో అంచనా వృధా **{best['spoilage_percent']}%** ({format_kg(best['spoiled_quantity_kg'])}), దీనివల్ల **{format_inr(best['spoilage_loss_inr'])}** నష్టం జరుగుతుంది.\n"
                f"- అత్యల్ప వృధా మార్కెట్: **{lowest_spoil['market']}** ({lowest_spoil['spoilage_percent']}%).\n"
                f"- అత్యధిక వృధా మార్కెట్: **{highest_spoil['market']}** ({highest_spoil['spoilage_percent']}%).\n"
                "వృధా తగ్గించడానికి: పంటను గ్రేడింగ్ చేయండి, గాలి ఆడే క్రేట్లు వాడండి, చల్లని వేళల్లో రవాణా చేయండి."
            )
        return (
            f"Spoilage directly lowers your **saleable quantity** and **actual revenue**:\n"
            f"- At **{best['market']}**, **{best['spoilage_percent']}%** ({format_kg(best['spoiled_quantity_kg'])}) is lost, costing **{format_inr(best['spoilage_loss_inr'])}**.\n"
            f"- Lowest spoilage option: **{lowest_spoil['market']}** ({lowest_spoil['spoilage_percent']}% / {format_kg(lowest_spoil['spoiled_quantity_kg'])}).\n"
            f"- Highest spoilage option: **{highest_spoil['market']}** ({highest_spoil['spoilage_percent']}% / {format_kg(highest_spoil['spoiled_quantity_kg'])}).\n"
            "Reduce wastage by pre-sorting damaged produce, using ventilated crates/bags, minimizing transfers, and transporting during cooler hours."
        )

    if any(k in q for k in ["why", "best", "choose", "recommend", "ఎందుకు", "ఉత్తమం", "సిఫార్సు"]):
        msg = (
            f"**{best['market']}** is recommended because it yields the highest estimated net profit of **{format_inr(best['estimated_net_profit'])}** "
            f"(Actual Revenue {format_inr(best['actual_revenue'])} minus Total Expenses {format_inr(best['total_expenses'])})."
        )
        if context.get("highest_price_differs_from_best"):
            msg += (
                f"\n\nEven though **{highest_price['market']}** offers a higher selling price ({format_inr(highest_price['selling_price'])}/kg vs {format_inr(best['selling_price'])}/kg), "
                f"**{best['market']}** earns **{format_inr(context['advantage_over_highest_price_market'])} more** after accounting for expenses and spoilage."
            )
        if second:
            msg += f"\n\nIt beats the runner-up **{second['market']}** by **{format_inr(context['profit_gap_top_two'])}**."
        if is_telugu:
            return (
                f"**{best['market']}** అత్యధిక అంచనా నికర లాభం **{format_inr(best['estimated_net_profit'])}** ఇస్తున్నందున దీనిని సిఫార్సు చేస్తున్నాము.\n"
                f"- వాస్తవ ఆదాయం: {format_inr(best['actual_revenue'])} − మొత్తం ఖర్చులు: {format_inr(best['total_expenses'])}\n"
                + (
                    f"- **{highest_price['market']}** లో ఎక్కువ ధర ఉన్నా, నికర లాభం పరంగా **{best['market']}** **{format_inr(context['advantage_over_highest_price_market'])}** మెరుగ్గా ఉంది."
                    if context.get("highest_price_differs_from_best")
                    else ""
                )
            )
        return msg

    # Questions asking about external/missing info (live prices, weather, distance, etc.)
    if any(k in q for k in ["live", "today", "tomorrow", "forecast", "weather", "rain", "phone", "address", "km", "distance"]):
        if is_telugu:
            return (
                "క్షమించండి, ప్రస్తుత నమూనా డేటాలో లైవ్ మండి ధరలు, వాతావరణ సమాచారం, దూరం (కి.మీ) లేదా మార్కెట్ సంప్రదింపు వివరాలు అందుబాటులో లేవు. "
                "ప్రస్తుత లెక్కలు కేవలం అంచనా/నమూనా (simulated) డేటాపై ఆధారపడి ఉన్నాయి."
            )
        return (
            "That information (such as live mandi prices, future forecasts, weather, exact road distance in km, or buyer contacts) "
            "is **not available** in the current dataset. MandiMitra AI currently uses simulated demonstration figures, so please verify live conditions locally before selling."
        )

    # Default grounded summary response
    if is_telugu:
        return (
            f"ప్రస్తుత డేటా ప్రకారం ({context['crop']}, {format_kg(context['quantity_kg'])}):\n"
            f"- **ఉత్తమ మార్కెట్:** {best['market']} — నికర లాభం **{format_inr(best['estimated_net_profit'])}**\n"
            f"- **మొత్తం ఖర్చులు:** {format_inr(best['total_expenses'])} | **వృధా:** {best['spoilage_percent']}% ({format_kg(best['spoiled_quantity_kg'])})\n"
            + (
                f"- **రెండవ ఉత్తమ మార్కెట్:** {second['market']} ({format_inr(second['estimated_net_profit'])})\n"
                if second
                else ""
            )
            + "గమనిక: ఇది సిమ్యులేటెడ్ నమూనా డేటా. పూర్తి AI వివరణ కోసం `.env` ఫైల్‌లో `GEMINI_API_KEY` ను కాన్ఫిగర్ చేయండి."
        )

    return (
        f"Based on your current Python-calculated results for **{format_kg(context['quantity_kg'])}** of **{context['crop']}**:\n"
        f"- **Best Market:** {best['market']} (**{format_inr(best['estimated_net_profit'])}** estimated net profit)\n"
        f"- **Expenses:** {format_inr(best['total_expenses'])} | **Spoilage:** {best['spoilage_percent']}% ({format_kg(best['spoiled_quantity_kg'])})\n"
        + (
            f"- **Second-Best Market:** {second['market']} ({format_inr(second['estimated_net_profit'])})\n"
            if second
            else ""
        )
        + "\n*(Local fallback mode active. Add a valid `GEMINI_API_KEY` in `.env` for richer Gemini AI answers.)*"
    )


# -----------------------------------------------------------------------------
# Advanced Feature Gemini Helpers (Audio STT + Features 1, 2, 3)
# -----------------------------------------------------------------------------
def transcribe_audio_with_gemini(
    audio_bytes: bytes,
    mime_type: str = "audio/wav",
    language: str = "English",
) -> Dict[str, Any]:
    """
    Transcribe recorded speech using the existing Gemini Interactions API
    with inline base64 audio. Never exposes API keys.
    """
    if not audio_bytes:
        return {"ok": False, "text": "", "error": "Empty audio recording."}

    lang_hint = "Telugu (తెలుగు) or English" if language == "Telugu" else "English (or Telugu if spoken)"
    b64_audio = base64.b64encode(audio_bytes).decode("utf-8")

    content_input = [
        {
            "type": "text",
            "text": (
                f"Transcribe the spoken agricultural question accurately in {lang_hint}. "
                "Output ONLY the transcribed question text without quotes or commentary. "
                "If the audio is silent or unintelligible, reply with exactly: [UNINTELLIGIBLE]"
            ),
        },
        {
            "type": "audio",
            "data": b64_audio,
            "mime_type": mime_type,
        },
    ]

    ok, text, error = _call_gemini_interaction(content_input)
    if not ok:
        return {"ok": False, "text": "", "error": error}

    cleaned = text.strip()
    if not cleaned or "[UNINTELLIGIBLE]" in cleaned.upper():
        return {
            "ok": False,
            "text": "",
            "error": "Could not detect clear speech in the recording. Try speaking closer to the mic or type below.",
        }
    return {"ok": True, "text": cleaned, "error": None}


def _build_simulator_fallback(sim: Dict[str, Any], language: str = "English") -> str:
    orig = sim["original"]
    sc = sim["simulated"]
    d = sim["deltas"]
    if language == "Telugu":
        return (
            f"### సినారియో విశ్లేషణ — {sim['market']} ({sim['crop']}, {format_kg(sim['quantity_kg'])})\n"
            f"- **మూల నికర లాభం (Original):** {format_inr(orig['estimated_net_profit'])}\n"
            f"- **సిమ్యులేటెడ్ నికర లాభం:** **{format_inr(sc['estimated_net_profit'])}**\n"
            f"- **లాభం మార్పు:** **{format_inr(d['profit_delta'], show_sign=True)}** ({d['profit_delta_pct']:+.1f}%)\n"
            f"- **ధర మార్పు:** {format_inr(orig['selling_price'])}/kg → {format_inr(sc['selling_price'])}/kg\n"
            f"- **రవాణా ఖర్చు మార్పు:** {format_inr(orig['transport_expense'])} → {format_inr(sc['transport_expense'])}\n"
            f"- **వృధా మార్పు:** {orig['spoilage_percent']:.1f}% → {sc['spoilage_percent']:.1f}% ({format_kg(sc['spoiled_quantity_kg'])})\n"
            "\n*(గమనిక: ఇది నమూనా డేటా మరియు మీ అంచనాల ఆధారంగా చేసిన లెక్కింపు మాత్రమే, భవిష్యత్ ధర హామీ కాదు.)*"
        )

    direction = "improves" if d["profit_delta"] > 0 else "reduces" if d["profit_delta"] < 0 else "does not change"
    return (
        f"### Scenario Explanation — {sim['market']} ({sim['crop']}, {format_kg(sim['quantity_kg'])})\n"
        f"Your simulated scenario **{direction}** estimated net profit by **{format_inr(abs(d['profit_delta']))}** "
        f"({d['profit_delta_pct']:+.1f}%): from **{format_inr(orig['estimated_net_profit'])}** to **{format_inr(sc['estimated_net_profit'])}**.\n\n"
        f"- **Selling Price:** {format_inr(orig['selling_price'])}/kg → {format_inr(sc['selling_price'])}/kg ({format_inr(d['selling_price_delta'], show_sign=True)}/kg)\n"
        f"- **Actual Revenue:** {format_inr(orig['actual_revenue'])} → {format_inr(sc['actual_revenue'])} ({format_inr(d['revenue_delta'], show_sign=True)})\n"
        f"- **Transport Expense:** {format_inr(orig['transport_expense'])} → {format_inr(sc['transport_expense'])} ({format_inr(d['transport_delta'], show_sign=True)})\n"
        f"- **Spoilage:** {orig['spoilage_percent']:.1f}% ({format_kg(orig['spoiled_quantity_kg'])}) → "
        f"{sc['spoilage_percent']:.1f}% ({format_kg(sc['spoiled_quantity_kg'])})\n"
        f"- **Saleable Quantity:** {format_kg(sc['saleable_quantity_kg'])} of {format_kg(sim['quantity_kg'])}\n\n"
        "*(Note: These are Python-calculated what-if figures based on simulated baseline data, not live market forecasts.)*"
    )


def explain_simulator_scenario(sim_result: Dict[str, Any], language: str = "English") -> Dict[str, Any]:
    """Explain Feature 1 Future Market Decision Simulator results via Gemini."""
    lang_label = "Telugu (తెలుగు)" if language == "Telugu" else "English"
    data_json = json.dumps(sim_result, indent=2, ensure_ascii=False)
    prompt = f"""Explain the Future Market Decision Simulator results in {lang_label}.
Use ONLY the Python-calculated JSON values below. Never alter numbers or claim simulated changes are real market forecasts.

Cover concisely:
1. **Net Profit Impact** (Original vs Simulated net profit and exact ₹ delta).
2. **Which Change Drove the Result Most** (selling price vs transport vs spoilage).
3. **Practical Takeaway** (what the farmer should watch out for before choosing this market).

DATA:
{data_json}
"""
    ok, text, error = _call_gemini_interaction(prompt)
    if ok:
        return {"ok": True, "text": text, "source": "gemini", "model": get_model_name(), "error": None}
    return {
        "ok": False,
        "text": _build_simulator_fallback(sim_result, language=language),
        "source": "fallback",
        "model": None,
        "error": error,
    }


def _build_rescue_fallback(res: Dict[str, Any], language: str = "English") -> str:
    alt = res.get("simulated_alternative_markets", [])
    top_alt = alt[0] if alt else None
    if language == "Telugu":
        lines = [
            f"### స్మార్ట్ హార్వెస్ట్ రెస్క్యూ ప్రణాళిక — {res['crop']} ({format_kg(res['unsold_quantity_kg'])})",
            f"- **అత్యవసర స్థాయి (మీ అంచనా ఆధారంగా):** **{res['urgency_label']}** ({res['days_remaining']} రోజులు మిగిలి ఉన్నాయి)",
            f"- **కనీస అంచనా విలువ:** **{format_inr(res['estimated_value_at_min_price'])}** ({format_inr(res['min_acceptable_price'])}/kg వద్ద)",
            "\n**సాధారణ చర్యల ప్రణాళిక (స్థానికంగా ధృవీకరించుకోండి):**",
            "- ముందుగా దెబ్బతిన్న పంటను వేరు చేసి నాణ్యమైన సరుకును గ్రేడింగ్ చేయండి.",
            f"- **స్థానిక కొనుగోలుదారుల వర్గాలు:** {'; '.join(res['general_buyer_types'])}",
            f"- **ప్రాసెసింగ్ ఎంపికలు:** {'; '.join(res['processing_options'])}",
            f"- **దాన/కమ్యూనిటీ మార్గాలు:** {'; '.join(res['donation_channels'])}",
        ]
        if top_alt:
            lines.append(
                f"\n- **సిమ్యులేటెడ్ ప్రత్యామ్నాయ మార్కెట్ ఉదాహరణ:** {top_alt['market']} (అంచనా ధర {format_inr(top_alt['selling_price'])}/kg, నికర లాభం {format_inr(top_alt['estimated_net_profit'])})."
            )
        lines.append("\n*(గమనిక: ఇవి సాధారణ సూచనలు మాత్రమే — ధృవీకరించిన లైవ్ కొనుగోలుదారుల జాబితా కాదు.)*")
        return "\n".join(lines)

    lines = [
        f"### Smart Harvest Rescue Action Plan — {res['crop']} ({format_kg(res['unsold_quantity_kg'])})",
        f"- **Urgency (based on your freshness assumption):** **{res['urgency_label']}** — {res['urgency_reason']}",
        f"- **Estimated Value at Minimum Price:** **{format_inr(res['estimated_value_at_min_price'])}** (at {format_inr(res['min_acceptable_price'])}/kg)",
        "\n**Recommended Next Steps (Verify Locally):**",
        "1. **Inspect & Grade Immediately:** Separate prime stock from slightly bruised produce to slow spoilage spread.",
        f"2. **General Buyer Types to Check Locally:** {'; '.join(res['general_buyer_types'])}.",
        f"3. **Processing Options to Explore:** {'; '.join(res['processing_options'])}.",
        f"4. **Food Donation / Recovery Channels:** {'; '.join(res['donation_channels'])}.",
    ]
    if top_alt:
        lines.append(
            f"\n**Simulated Market Reference (NOT live):** Among demo markets, **{top_alt['market']}** shows "
            f"{format_inr(top_alt['selling_price'])}/kg and **{format_inr(top_alt['estimated_net_profit'])}** estimated net profit."
        )
    lines.append(
        "\n*(Disclaimer: Buyer types, processing ideas, and donation channels are general categories — NOT verified live availability or buyers.)*"
    )
    return "\n".join(lines)


def generate_rescue_action_plan(rescue_result: Dict[str, Any], language: str = "English") -> Dict[str, Any]:
    """Generate a personalized Smart Harvest Rescue action plan via Gemini."""
    lang_label = "Telugu (తెలుగు)" if language == "Telugu" else "English"
    data_json = json.dumps(rescue_result, indent=2, ensure_ascii=False)
    prompt = f"""Create a practical, personalized Smart Harvest Rescue action plan in {lang_label} based ONLY on the JSON data below.

STRICT RULES:
- NEVER invent real buyer names, phone numbers, NGO names, or live market availability.
- Clearly distinguish GENERAL suggestions to investigate locally from VERIFIED opportunities (state plainly that live availability is not verified).
- Quote exact Python-calculated urgency days, quantity, and minimum-price value accurately.
- Structure into short actionable steps: Immediate Quality Check, Priority Selling Channels, Processing Backup, Donation Backup (note if non-food crop like Cotton).

DATA:
{data_json}
"""
    ok, text, error = _call_gemini_interaction(prompt)
    if ok:
        return {"ok": True, "text": text, "source": "gemini", "model": get_model_name(), "error": None}
    return {
        "ok": False,
        "text": _build_rescue_fallback(rescue_result, language=language),
        "source": "fallback",
        "model": None,
        "error": error,
    }


def _build_negotiation_fallback(neg: Dict[str, Any], language: str = "English") -> str:
    if language == "Telugu":
        return (
            f"### ధర బేరసారాల విశ్లేషణ — {neg['crop']}\n"
            f"- **ఫలితం:** **{neg['verdict']}**\n"
            f"- **అమ్మకానికి అనువైన పరిమాణం:** {format_kg(neg['saleable_quantity_kg'])}\n"
            f"- **మొత్తం ఖర్చులు:** {format_inr(neg['total_expenses'])}\n"
            f"- **బ్రేక్-ఈవెన్ ధర (నష్టం లేని ధర):** **{format_inr(neg['break_even_price'])}/kg**\n"
            f"- **కొనుగోలుదారుని ఆఫర్:** **{format_inr(neg['buyer_offer_price'])}/kg** (అంచనా నికర లాభం: **{format_inr(neg['estimated_net_profit'], show_sign=True)}**)\n"
            f"- **లక్ష్య ధర (Target Price):** **{format_inr(neg['target_selling_price'])}/kg**\n\n"
            "**ఆచరణాత్మక బేరసారాల సూచనలు:**\n"
            f"- మీ బ్రేక్-ఈవెన్ ధర ({format_inr(neg['break_even_price'])}/kg) మరియు ఖర్చులను గౌరవంగా చూపించండి.\n"
            "- నాణ్యత/గ్రేడింగ్ మరియు తక్కువ వృధాను బలంగా ప్రస్తావించండి.\n"
            "- పెద్ద పరిమాణంలో తీసుకుంటే చిన్న రాయితీ ఇచ్చేలా ప్రత్యామ్నాయ ఆఫర్ చేయండి.\n"
            "*(గమనిక: కొనుగోలుదారు అంగీకరిస్తారని ఎటువంటి హామీ లేదు.)*"
        )

    lines = [
        f"### Buyer Offer Evaluation & Negotiation Tips — {neg['crop']}",
        f"- **Verdict:** **{neg['verdict']}**",
        f"- **Saleable Quantity:** {format_kg(neg['saleable_quantity_kg'])} (after {neg['spoilage_percent']:.1f}% / {format_kg(neg['spoiled_quantity_kg'])} spoilage)",
        f"- **Total Expenses:** {format_inr(neg['total_expenses'])} (Transport {format_inr(neg['transport_cost'])} + Handling & Storage {format_inr(neg['handling_and_storage_cost'])})",
        f"- **Break-Even Price:** **{format_inr(neg['break_even_price'])}/kg**",
        f"- **Buyer's Offer:** **{format_inr(neg['buyer_offer_price'])}/kg** → Est. Revenue {format_inr(neg['estimated_revenue'])}, Net Profit/Loss **{format_inr(neg['estimated_net_profit'], show_sign=True)}**",
        f"- **Target Price (for {format_inr(neg['desired_profit'])} desired profit):** **{format_inr(neg['target_selling_price'])}/kg**",
        "\n**Practical Negotiation Tips:**",
    ]
    if neg["verdict_code"] == "LOSS":
        lines.append(
            f"- This offer is **{format_inr(abs(neg['offer_vs_breakeven_per_kg']))}/kg below break-even**. Calmly explain your real handling/transport expenses and anchor a counter-offer above **{format_inr(neg['break_even_price'])}/kg** (ideally near **{format_inr(neg['target_selling_price'])}/kg**)."
        )
    elif neg["verdict_code"] == "BELOW_TARGET":
        lines.append(
            f"- The offer covers costs but falls **{format_inr(abs(neg['offer_vs_target_per_kg']))}/kg short** of your target. Counter with a figure closer to **{format_inr(neg['target_selling_price'])}/kg**, highlighting graded quality or prompt loading."
        )
    else:
        lines.append(
            "- This offer meets or exceeds your target price. Confirm payment timing, weighing method, and deduction terms in writing before loading."
        )
    lines.extend(
        [
            "- Separate top-grade produce to justify a stronger price per kg.",
            "- Ask if the buyer can share or absorb loading/transport charges instead of lowering your per-kg rate.",
            "- Keep a second option ready (alternative mandi or processor) so you negotiate calmly.",
            "\n*(Note: Negotiation tips do not guarantee that a buyer will accept a counter-offer.)*",
        ]
    )
    return "\n".join(lines)


def generate_negotiation_tips(neg_result: Dict[str, Any], language: str = "English") -> Dict[str, Any]:
    """Generate practical negotiation guidance for Feature 3 via Gemini."""
    lang_label = "Telugu (తెలుగు)" if language == "Telugu" else "English"
    data_json = json.dumps(neg_result, indent=2, ensure_ascii=False)
    prompt = f"""Act as a respectful, practical agricultural price negotiation coach. Respond in {lang_label}.
Use ONLY the Python-calculated numbers below. Do NOT alter any calculation and NEVER guarantee that a buyer will accept an offer.

Cover concisely:
1. **Offer Assessment** (quote exact break-even price, buyer offer, estimated net profit/loss, and target price).
2. **Suggested Counter-Offer Framing** (calm, respectful phrasing the farmer can use).
3. **Practical Negotiation Levers** (quality grading, payment terms, weighing transparency, transport cost sharing).
4. Briefly remind the farmer that buyer acceptance is never guaranteed.

DATA:
{data_json}
"""
    ok, text, error = _call_gemini_interaction(prompt)
    if ok:
        return {"ok": True, "text": text, "source": "gemini", "model": get_model_name(), "error": None}
    return {
        "ok": False,
        "text": _build_negotiation_fallback(neg_result, language=language),
        "source": "fallback",
        "model": None,
        "error": error,
    }
