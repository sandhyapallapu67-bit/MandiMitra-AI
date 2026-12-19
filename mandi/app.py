"""
MandiMitra AI - Multilingual, Location-Aware Smart Agricultural Platform
------------------------------------------------------------------------
Tagline: Sell Smart, Not Fast.
Theme: AI for Agriculture and Sustainability.

Run locally with:
    streamlit run app.py
"""

from __future__ import annotations

import hashlib
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import streamlit as st

from advanced_engine import (
    DEFAULT_FRESHNESS_DAYS,
    DEFAULT_SHARED_TRUCK_FARMERS,
    evaluate_harvest_rescue,
    simulate_market_scenario,
)
from auth import (
    is_otp_provider_configured,
    login_farmer,
    logout_farmer,
    register_farmer,
    restore_session,
    update_farmer_language,
    update_farmer_profile,
)
from community_transport import (
    TIME_WINDOWS,
    calculate_shared_costs,
    create_transport_request,
    express_interest_in_request,
    list_my_joined_trips,
    list_my_requests,
    list_open_transport_requests,
    recommend_vehicles,
    respond_to_participant,
    update_request_status,
    withdraw_participation,
)
from database import (
    add_custom_vehicle_type,
    get_app_preference,
    init_db,
    list_vehicle_types,
    set_app_preference,
)
from gemini_helper import (
    ask_farmer_assistant,
    explain_simulator_scenario,
    generate_market_recommendation,
    generate_rescue_action_plan,
    is_gemini_configured,
)
from location_service import (
    INDIAN_STATES,
    PRICE_REFERENCE_DATE,
    SIMULATED_SOURCE_LABEL,
    discover_nearby_markets,
    is_live_market_api_configured,
    resolve_reference_coordinates,
)
from profit import (
    COST_BASE_KG,
    TRANSPORT_MODES,
    DataValidationError,
    build_analysis_context,
    calculate_market_profits,
    format_inr,
    format_kg,
    get_available_crops,
    load_market_data,
)
from translations import SUPPORTED_LANGUAGES, crop_label, status_label, t
from ui_components import (
    CROP_WASTE_TIPS,
    SELLING_REQUIREMENT_OPTIONS,
    build_expense_donut,
    build_price_vs_net_chart,
    build_profit_bar_chart,
    build_revenue_vs_expense_chart,
    build_shared_truck_farmer_chart,
    build_shared_truck_total_chart,
    build_simulator_comparison_chart,
    build_spoilage_chart,
    inject_css,
    make_formatted_table,
    render_browser_geolocation_button,
    render_demo_banner,
    render_earthy_note,
    render_farmer_inputs,
    render_hero,
    render_kpi_card,
    render_nearby_markets_map,
)
from voice_helper import (
    check_voice_capabilities,
    synthesize_speech_mp3,
    transcribe_audio_bytes,
)

# -----------------------------------------------------------------------------
# Initialization & Page Config
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="MandiMitra AI — Smart Agricultural Platform",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()
init_db()

APP_DIR = Path(__file__).parent
DATA_FILE = APP_DIR / "market_data.csv"

# Stable internal page keys (visible labels come from translations.py!)
# NOTE: Negotiation Coach & About Project are intentionally REMOVED from visible navigation.
# AI Assistant & Voice Assistant are UNIFIED into "assistant" (MandiMitra AI Assistant).
NAV_KEYS = [
    ("home", "nav_home"),
    ("nearby", "nav_nearby"),
    ("analysis", "nav_analysis"),
    ("calculator", "nav_calculator"),
    ("simulator", "nav_simulator"),
    ("rescue", "nav_rescue"),
    ("community", "nav_community"),
    ("assistant", "nav_assistant"),
    ("sustainability", "nav_sustainability"),
    ("profile", "nav_profile"),
]


def _init_state(crops: List[str]) -> None:
    saved_lang = get_app_preference("preferred_language", default=None)
    lang_selected_already = saved_lang in SUPPORTED_LANGUAGES

    defaults: Dict[str, Any] = {
        "language": saved_lang if lang_selected_already else "English",
        "language_confirmed": lang_selected_already,
        "auth_farmer": None,
        "session_token": None,
        "nav_page_key": "home",
        # Core harvest inputs
        "farmer_name": "",
        "crop": crops[0] if crops else "Tomato",
        "quantity_kg": 1000.0,
        "location": "",
        "village": "",
        "district": "Guntur",
        "state": "Andhra Pradesh",
        "custom_lat": None,
        "custom_lon": None,
        "selling_requirements": SELLING_REQUIREMENT_OPTIONS[0],
        "transport_mode": "Market Baseline (Simulated)",
        "custom_transport_value": 2.0,
        # AI caches
        "ai_recommendation_cache": None,
        "ai_recommendation_key": None,
        "sim_ai_cache": None,
        "sim_ai_key": None,
        "rescue_ai_cache": None,
        "rescue_ai_key": None,
        # Unified Assistant (text + voice)
        "assistant_history": [],
        "last_audio_hash": None,
        "voice_transcript": "",
        "voice_transcript_source": None,
        "voice_transcript_error": None,
        "voice_tts_enabled": False,
        # Cross-feature active contexts
        "sim_result": None,
        "rescue_result": None,
        "nearby_summary": None,
        "truck_result": None,
        # Editable vehicle cost simulator pool
        "sim_pool_farmers": [dict(r) for r in DEFAULT_SHARED_TRUCK_FARMERS],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    # Restore persistent session token from query params (if present)
    if st.session_state["auth_farmer"] is None:
        qp_token = st.query_params.get("session")
        if isinstance(qp_token, str) and qp_token:
            restored = restore_session(qp_token)
            if restored:
                _apply_logged_in_profile(restored, qp_token)

    if crops and st.session_state["crop"] not in crops:
        st.session_state["crop"] = crops[0]


def _apply_logged_in_profile(profile: Dict[str, Any], token: str) -> None:
    st.session_state["auth_farmer"] = profile
    st.session_state["session_token"] = token
    st.session_state["farmer_name"] = profile["full_name"]
    st.session_state["village"] = profile["village"]
    st.session_state["district"] = profile["district"]
    st.session_state["state"] = profile["state"]
    st.session_state["location"] = f"{profile['village']}, {profile['district']}"
    st.session_state["custom_lat"] = profile["latitude"]
    st.session_state["custom_lon"] = profile["longitude"]
    if profile.get("preferred_language") in SUPPORTED_LANGUAGES:
        st.session_state["language"] = profile["preferred_language"]
        st.session_state["pending_language"] = profile["preferred_language"]
        st.session_state["language_confirmed"] = True
    try:
        st.query_params["session"] = token
    except Exception:
        pass


def _switch_language(new_lang: str, rerun: bool = True) -> None:
    """Switch language globally while preserving all user data and form progress."""
    if new_lang not in SUPPORTED_LANGUAGES:
        return
    st.session_state["language"] = new_lang
    st.session_state["language_confirmed"] = True
    st.session_state["pending_language"] = new_lang
    set_app_preference("preferred_language", new_lang)
    if st.session_state.get("auth_farmer"):
        update_farmer_language(st.session_state["auth_farmer"]["id"], new_lang)
        st.session_state["auth_farmer"]["preferred_language"] = new_lang
    if rerun:
        st.rerun()


def _on_sidebar_lang_change() -> None:
    chosen = st.session_state.get("sidebar_lang_select")
    if chosen in SUPPORTED_LANGUAGES and chosen != st.session_state.get("language"):
        _switch_language(chosen, rerun=False)


def _render_top_language_bar(lang: str) -> None:
    """Quick language switcher accessible at the top of every page."""
    c_spacer, c_label, c_en, c_te = st.columns([4.2, 1.3, 1.0, 1.2])
    with c_label:
        st.markdown(
            f"<div style='text-align:right; padding-top:0.35rem; font-size:0.84rem; color:#334155; font-weight:600;'>🌐 {t('language_label', lang)}:</div>",
            unsafe_allow_html=True,
        )
    with c_en:
        st.button(
            "English",
            type="primary" if lang == "English" else "secondary",
            width="stretch",
            key="top_lang_en",
            on_click=_switch_language,
            args=("English", False),
        )
    with c_te:
        st.button(
            "తెలుగు",
            type="primary" if lang == "Telugu" else "secondary",
            width="stretch",
            key="top_lang_te",
            on_click=_switch_language,
            args=("Telugu", False),
        )


def _render_ai_source_caption(result: Dict[str, Any], lang: str) -> None:
    if result.get("source") == "gemini":
        st.success(f"{t('source_gemini', lang)} (`{result.get('model')}`)")
    else:
        if result.get("error"):
            st.info(result["error"])
        st.caption(f"🧮 {t('source_fallback', lang)}")


# -----------------------------------------------------------------------------
# Load Core Market Dataset
# -----------------------------------------------------------------------------
try:
    market_df, dataset_warnings = load_market_data(DATA_FILE)
    crops = get_available_crops(market_df)
    if not crops:
        raise DataValidationError("No crops found in 'market_data.csv'.")
except DataValidationError as exc:
    render_hero("Setup Required — Dataset Error")
    st.error(f"**Could not load market dataset:** {exc}")
    st.stop()

_init_state(crops)
lang = st.session_state["language"]

# -----------------------------------------------------------------------------
# PART 1: Multilingual Onboarding Screen (First-Time Visit)
# -----------------------------------------------------------------------------
if not st.session_state["language_confirmed"]:
    render_hero(
        "Sell Smart, Not Fast.  •  తెలివిగా అమ్మండి, తొందరపడకండి.",
        tag="🌾 MANDIMITRA AI • SELECT LANGUAGE / భాషను ఎంచుకోండి",
    )
    st.markdown(f"<h2 style='text-align:center; color:#143618;'>{t('onboard_title', 'English')} / {t('onboard_title', 'Telugu')}</h2>", unsafe_allow_html=True)
    st.markdown(f"<p style='text-align:center; color:#475569; font-size:1.02rem;'>{t('onboard_subtitle', 'English')}</p>", unsafe_allow_html=True)

    lc1, lc2, lc3, lc4 = st.columns([0.6, 2.0, 2.0, 0.6])
    with lc2:
        with st.container(border=True):
            st.markdown("### 🇬🇧 English")
            st.write(t("onboard_english_desc", "English"))
            if st.button(t("onboard_btn_en", "English"), type="primary", width="stretch", key="onb_en"):
                _switch_language("English")
    with lc3:
        with st.container(border=True):
            st.markdown("### 🇮🇳 తెలుగు (Telugu)")
            st.write(t("onboard_telugu_desc", "Telugu"))
            if st.button(t("onboard_btn_te", "Telugu"), type="primary", width="stretch", key="onb_te"):
                _switch_language("Telugu")

    st.caption(f"ℹ️ {t('onboard_note', 'English')}")
    st.stop()

# -----------------------------------------------------------------------------
# PART 2: Farmer Registration & Login Gate
# -----------------------------------------------------------------------------
if st.session_state["auth_farmer"] is None:
    _render_top_language_bar(lang)
    render_hero(t("auth_subtitle", lang), tag=t("hero_tag", lang), title=t("app_name", lang))

    if is_otp_provider_configured():
        st.info(t("auth_otp_ready", lang))
    else:
        render_demo_banner(t("auth_demo_warning", lang))

    auth_col, demo_col = st.columns([1.65, 1])
    with auth_col:
        tab_login, tab_reg = st.tabs([t("tab_login", lang), t("tab_register", lang)])
        with tab_login:
            with st.form("login_form"):
                l_phone = st.text_input(t("phone_label", lang), placeholder=t("phone_placeholder", lang))
                l_pin = st.text_input(t("pin_label", lang), type="password", placeholder=t("pin_placeholder", lang))
                l_submit = st.form_submit_button(t("login_btn", lang), type="primary", width="stretch")
                if l_submit:
                    ok, profile, token, err_key = login_farmer(l_phone, l_pin)
                    if ok and profile and token:
                        _apply_logged_in_profile(profile, token)
                        st.rerun()
                    else:
                        st.error(t(err_key or "err_login_failed", lang))

        with tab_reg:
            with st.form("register_form"):
                r_name = st.text_input(t("full_name_label", lang), placeholder=t("full_name_placeholder", lang))
                rc1, rc2 = st.columns(2)
                with rc1:
                    r_phone = st.text_input(t("phone_label", lang), placeholder=t("phone_placeholder", lang), key="reg_phone")
                    r_village = st.text_input(t("village_label", lang), placeholder=t("village_placeholder", lang))
                    r_state = st.selectbox(t("state_label", lang), options=INDIAN_STATES, index=0)
                with rc2:
                    r_pin = st.text_input(t("pin_label", lang), type="password", placeholder=t("pin_placeholder", lang), key="reg_pin")
                    r_district = st.text_input(t("district_label", lang), placeholder=t("district_placeholder", lang))
                    r_lang = st.selectbox(
                        t("language_label", lang),
                        options=list(SUPPORTED_LANGUAGES.keys()),
                        format_func=lambda x: SUPPORTED_LANGUAGES[x],
                        index=0 if lang == "English" else 1,
                    )
                r_loc_perm = st.checkbox(t("loc_perm_label", lang), value=True)
                r_submit = st.form_submit_button(t("register_btn", lang), type="primary", width="stretch")
                if r_submit:
                    ref_lat, ref_lon, _ = resolve_reference_coordinates(r_village, r_district, r_state)
                    ok, profile, token, err_key = register_farmer(
                        full_name=r_name,
                        phone=r_phone,
                        pin=r_pin,
                        village=r_village,
                        district=r_district,
                        state=r_state,
                        preferred_language=r_lang,
                        location_permission=r_loc_perm,
                        latitude=ref_lat if r_loc_perm else None,
                        longitude=ref_lon if r_loc_perm else None,
                    )
                    if ok and profile and token:
                        _apply_logged_in_profile(profile, token)
                        st.success(t("reg_success", r_lang))
                        st.rerun()
                    else:
                        st.error(t(err_key or "err_login_failed", lang))

    with demo_col:
        with st.container(border=True):
            st.markdown(f"#### 🧪 {t('demo_login_heading', lang)}")
            st.caption(t("demo_login_note", lang))
            st.markdown("- **Demo Account:** `9000000001`  \n- **PIN:** `1234`")
            if st.button(t("demo_login_btn", lang), type="primary", width="stretch"):
                ok, profile, token, _ = login_farmer("9000000001", "1234")
                if ok and profile and token:
                    # Keep the language the user just picked during onboarding!
                    profile["preferred_language"] = lang
                    _apply_logged_in_profile(profile, token)
                    st.rerun()
    st.stop()

# -----------------------------------------------------------------------------
# Authenticated Workspace
# -----------------------------------------------------------------------------
farmer = st.session_state["auth_farmer"]
farmer_id = int(farmer["id"])

with st.sidebar:
    st.markdown(
        f"""
        <div style="padding: 0.3rem 0 0.65rem 0;">
            <div style="font-size: 1.35rem; font-weight: 800;">🌾 {t('app_name', lang)}</div>
            <div style="font-size: 0.8rem; opacity: 0.88;">{t('tagline', lang)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 3. Verify EXACT navigation list (Negotiation Coach & About Project REMOVED!)
    page_key_list = [k for k, _ in NAV_KEYS]
    curr_idx = page_key_list.index(st.session_state["nav_page_key"]) if st.session_state["nav_page_key"] in page_key_list else 0
    selected_key = st.radio(
        "Navigation",
        options=page_key_list,
        index=curr_idx,
        format_func=lambda k: t(dict(NAV_KEYS)[k], lang),
        label_visibility="collapsed",
        key="sidebar_nav_radio",
    )
    st.session_state["nav_page_key"] = selected_key

    st.markdown("---")
    lang_keys = list(SUPPORTED_LANGUAGES.keys())
    pending = st.session_state.pop("pending_language", None)
    if pending in lang_keys:
        st.session_state["sidebar_lang_select"] = pending
    elif st.session_state.get("sidebar_lang_select") not in lang_keys:
        st.session_state["sidebar_lang_select"] = lang
    st.selectbox(
        t("language_label", lang),
        options=lang_keys,
        format_func=lambda x: SUPPORTED_LANGUAGES[x],
        help=t("change_lang_help", lang),
        key="sidebar_lang_select",
        on_change=_on_sidebar_lang_change,
    )

    gemini_ok, gemini_msg = is_gemini_configured()
    status_badge = t("ai_connected", lang) if gemini_ok else t("ai_fallback", lang)
    demo_tag = f" • <span style='color:#FDE68A;'>{t('demo_account_badge', lang)}</span>" if farmer.get("is_demo") else ""

    st.markdown(
        f"""
        <div class="sidebar-pill">
            <div><strong>{t('logged_in_as', lang)}:</strong> {farmer['full_name']}{demo_tag}</div>
            <div style="margin-top:0.2rem;"><strong>{t('location_label', lang)}:</strong> {farmer['village']}, {farmer['district']}</div>
            <div style="margin-top:0.2rem;"><strong>{t('dataset_label', lang)}:</strong> {len(crops)} {t('crops_word', lang)} • {len(market_df)} {t('rows_word', lang)}</div>
            <div style="margin-top:0.2rem;"><strong>{t('ai_status_label', lang)}:</strong> {status_badge}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button(f"🚪 {t('logout_btn', lang)}", width="stretch", key="sidebar_logout"):
        logout_farmer(st.session_state.get("session_token") or "")
        st.session_state["auth_farmer"] = None
        st.session_state["session_token"] = None
        try:
            st.query_params.pop("session", None)
        except Exception:
            pass
        st.rerun()

# Top persistent language switcher on every page
_render_top_language_bar(lang)

# -----------------------------------------------------------------------------
# Compute Active Location & Core Profit Context
# -----------------------------------------------------------------------------
farmer_lat, farmer_lon, coord_source = resolve_reference_coordinates(
    village=st.session_state.get("village", farmer["village"]),
    district=st.session_state.get("district", farmer["district"]),
    state=st.session_state.get("state", farmer["state"]),
    explicit_lat=st.session_state.get("custom_lat", farmer.get("latitude")),
    explicit_lon=st.session_state.get("custom_lon", farmer.get("longitude")),
)

calc_error: str | None = None
results_df = pd.DataFrame()
context: Dict[str, Any] = {}
try:
    mode_cfg = TRANSPORT_MODES[st.session_state["transport_mode"]]
    custom_t = st.session_state["custom_transport_value"] if mode_cfg["mode"] in ("per_kg", "flat_total") else None
    results_df = calculate_market_profits(
        df=market_df,
        crop=st.session_state["crop"],
        quantity_kg=st.session_state["quantity_kg"],
        transport_mode=st.session_state["transport_mode"],
        custom_transport_value=custom_t,
    )
    context = build_analysis_context(
        results_df=results_df,
        crop=st.session_state["crop"],
        quantity_kg=st.session_state["quantity_kg"],
        farmer_name=farmer["full_name"],
        location=f"{st.session_state['village']}, {st.session_state['district']}, {st.session_state['state']}",
        selling_requirements=st.session_state["selling_requirements"],
        transport_mode=st.session_state["transport_mode"],
    )
except Exception as exc:
    calc_error = str(exc)

scenario_key = (
    st.session_state["crop"],
    round(float(st.session_state["quantity_kg"]), 2),
    st.session_state["transport_mode"],
    round(float(st.session_state["custom_transport_value"]), 2),
    st.session_state["selling_requirements"],
    lang,
)

page_key = st.session_state["nav_page_key"]

# =============================================================================
# PAGE 1: HOME
# =============================================================================
if page_key == "home":
    render_hero(t("hero_sub_home", lang), tag=t("hero_tag", lang), title=t("app_name", lang))
    render_demo_banner(t("demo_banner", lang))

    st.markdown(f"### {t('home_inputs_title', lang)}")
    with st.container(border=True):
        render_farmer_inputs(crops, key_prefix="home", lang=lang)

    if calc_error:
        st.error(calc_error)
        st.stop()

    best = context["best_market"]
    second = context.get("second_best_market")
    st.markdown(f"### 🏆 {t('home_welcome', lang, name=farmer['full_name'])}")

    trap_html = ""
    if context["highest_price_differs_from_best"]:
        hp = context["highest_price_market"]
        trap_html = (
            f"<div style='margin-top:0.5rem; font-size:0.9rem; color:#14532D;'>"
            + t(
                "home_trap_insight",
                lang,
                high_market=hp["market"],
                high_price=format_inr(hp["selling_price"]),
                best_market=best["market"],
                diff=format_inr(context["advantage_over_highest_price_market"]),
            )
            + "</div>"
        )

    runner_up = (
        t("home_runner_up", lang, market=second["market"], diff=format_inr(context["profit_gap_top_two"]))
        if second
        else t("home_single_market", lang)
    )

    st.markdown(
        f"""
        <div class="spotlight-card">
            <div class="spotlight-badge">{t('home_rank1_badge', lang)}</div>
            <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:1rem;">
                <div>
                    <div style="font-size:1.6rem; font-weight:800; color:#143618;">{best['market']}</div>
                    <div style="font-size:0.92rem; color:#334155; margin-top:0.2rem;">
                        {crop_label(context['crop'], lang)} • {format_kg(context['quantity_kg'])} • {runner_up}
                    </div>
                </div>
                <div style="text-align:right;">
                    <div style="font-size:0.75rem; font-weight:700; color:#475569; text-transform:uppercase;">{t('home_highest_net', lang)}</div>
                    <div style="font-size:1.95rem; font-weight:800; color:#1B5E20;">{format_inr(best['estimated_net_profit'])}</div>
                    <div style="font-size:0.85rem; color:#2E7D32; font-weight:600;">{format_inr(best['net_per_kg'])}/kg {t('home_net_per_kg', lang)}</div>
                </div>
            </div>
            {trap_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card(t("kpi_total_qty", lang), format_kg(context["quantity_kg"], 0), crop_label(context["crop"], lang))
    with k2:
        render_kpi_card(t("kpi_best_market", lang), best["market"], f"{format_inr(best['selling_price'])}/kg", "accent")
    with k3:
        render_kpi_card(t("kpi_highest_profit", lang), format_inr(best["estimated_net_profit"]), f"{best['profit_margin_pct']:.1f}%", "accent")
    with k4:
        render_kpi_card(t("kpi_total_expenses", lang), format_inr(best["total_expenses"]), "T + H + S")
    with k5:
        render_kpi_card(t("kpi_spoilage_loss", lang), format_inr(best["spoilage_loss_inr"]), f"{best['spoilage_percent']:.1f}% ({format_kg(best['spoiled_quantity_kg'])})", "warn")

    st.markdown("")
    col_ch, col_ai = st.columns([1.35, 1])
    with col_ch:
        with st.container(border=True):
            st.plotly_chart(build_profit_bar_chart(results_df), width="stretch")
    with col_ai:
        with st.container(border=True):
            st.markdown(f"#### {t('home_quick_ai', lang)}")
            if st.button(t("generate_advisory", lang), type="primary", width="stretch"):
                with st.spinner("..."):
                    st.session_state["ai_recommendation_cache"] = generate_market_recommendation(context, language=lang)
                    st.session_state["ai_recommendation_key"] = scenario_key
            cached = st.session_state.get("ai_recommendation_cache")
            if cached and st.session_state.get("ai_recommendation_key") == scenario_key:
                _render_ai_source_caption(cached, lang)
                st.markdown(cached["text"])
            else:
                st.markdown(
                    f"- **#1:** {best['market']} (**{format_inr(best['estimated_net_profit'])}**)\n"
                    f"- **{t('data_source_label', lang)}:** {t('verified_status_unverified', lang)}\n"
                    f"- **{t('price_date_label', lang)}:** `{PRICE_REFERENCE_DATE}`"
                )

    st.markdown(f"### {t('home_table_title', lang)}")
    st.dataframe(make_formatted_table(results_df), width="stretch", hide_index=True)

# =============================================================================
# PAGE 2: NEARBY MARKETS (Location-Based Market Discovery)
# =============================================================================
elif page_key == "nearby":
    render_hero(t("nearby_hero", lang), tag=t("hero_tag", lang), title=t("nav_nearby", lang))
    render_demo_banner(t("demo_banner", lang))

    if not is_live_market_api_configured():
        st.info(f"ℹ️ {t('nearby_live_status_off', lang)}")

    with st.container(border=True):
        st.markdown(f"#### {t('nearby_loc_card', lang)}")
        st.caption(t("nearby_perm_note", lang))
        render_browser_geolocation_button(t("nearby_gps_btn_title", lang))

        lc1, lc2, lc3, lc4 = st.columns(4)
        with lc1:
            n_vill = st.text_input(t("village_label", lang), value=st.session_state["village"], key="nm_vill")
        with lc2:
            n_dist = st.text_input(t("district_label", lang), value=st.session_state["district"], key="nm_dist")
        with lc3:
            st_idx = INDIAN_STATES.index(st.session_state["state"]) if st.session_state["state"] in INDIAN_STATES else 0
            n_state = st.selectbox(t("state_label", lang), options=INDIAN_STATES, index=st_idx, key="nm_state")
        with lc4:
            sort_choice = st.selectbox(
                t("nearby_sort_label", lang),
                options=["net_profit", "distance"],
                format_func=lambda s: t("nearby_sort_profit", lang) if s == "net_profit" else t("nearby_sort_distance", lang),
                key="nm_sort",
            )

        with st.expander("Optional: Enter Exact GPS Coordinates (Lat / Lon)", expanded=False):
            gc1, gc2 = st.columns(2)
            with gc1:
                in_lat = st.number_input("Latitude", value=float(farmer_lat), format="%.5f", key="nm_lat")
            with gc2:
                in_lon = st.number_input("Longitude", value=float(farmer_lon), format="%.5f", key="nm_lon")
            use_exact = st.checkbox("Use these exact coordinates instead of district lookup", value=(coord_source == "gps_or_user"), key="nm_use_exact")

        if st.button(t("nearby_apply_loc", lang), type="primary"):
            st.session_state["village"] = n_vill.strip()
            st.session_state["district"] = n_dist.strip()
            st.session_state["state"] = n_state
            st.session_state["location"] = f"{n_vill.strip()}, {n_dist.strip()}"
            if use_exact:
                st.session_state["custom_lat"] = float(in_lat)
                st.session_state["custom_lon"] = float(in_lon)
            else:
                st.session_state["custom_lat"] = None
                st.session_state["custom_lon"] = None
            st.rerun()

    farmer_lat, farmer_lon, coord_source = resolve_reference_coordinates(
        village=st.session_state["village"],
        district=st.session_state["district"],
        state=st.session_state["state"],
        explicit_lat=st.session_state.get("custom_lat"),
        explicit_lon=st.session_state.get("custom_lon"),
    )
    if coord_source != "gps_or_user":
        st.caption(f"ℹ️ {t('nearby_no_coords', lang)}")

    nearby_df = discover_nearby_markets(
        market_df=market_df,
        crop=st.session_state["crop"],
        quantity_kg=st.session_state["quantity_kg"],
        farmer_lat=farmer_lat,
        farmer_lon=farmer_lon,
        coord_source=coord_source,
        transport_mode=st.session_state["transport_mode"],
        custom_transport_value=st.session_state["custom_transport_value"] if TRANSPORT_MODES[st.session_state["transport_mode"]]["mode"] in ("per_kg", "flat_total") else None,
        sort_by=st.session_state.get("nm_sort", "net_profit"),
    )
    st.session_state["nearby_summary"] = nearby_df[["market", "distance_km", "selling_price", "estimated_net_profit", "price_date", "is_verified_live"]].to_dict(orient="records")

    st.markdown(f"### {t('nearby_map_title', lang)}")
    render_nearby_markets_map(nearby_df, farmer_lat, farmer_lon, farmer_label=f"{st.session_state['village'] or st.session_state['district']}")
    st.caption(f"**{t('data_source_label', lang)}:** {SIMULATED_SOURCE_LABEL}  •  **{t('price_date_label', lang)}:** `{PRICE_REFERENCE_DATE}`")

    st.markdown(f"### {t('nearby_table_title', lang)}")
    for idx, r in nearby_df.iterrows():
        with st.container(border=True):
            mc1, mc2, mc3, mc4 = st.columns([1.8, 1, 1.1, 0.9])
            with mc1:
                badge = "🏆 " if idx == 0 and st.session_state.get("nm_sort", "net_profit") == "net_profit" else ""
                st.markdown(f"#### {badge}{r['market']}")
                st.caption(f"🌾 {r['available_crops']}")
                st.caption(f"📅 `{r['price_date']}` • {t('verified_status_unverified', lang)}")
            with mc2:
                st.metric("Distance (Est.)", f"{r['distance_km']} km")
                st.caption(f"Price: {format_inr(r['selling_price'])}/kg")
            with mc3:
                st.metric("Est. Net Profit", format_inr(r["estimated_net_profit"]))
                st.caption(f"Transport: {format_inr(r['transport_expense'])}")
            with mc4:
                st.link_button(f"🧭 {t('nearby_directions', lang)}", r["directions_url"], width="stretch")

# =============================================================================
# PAGE 3: MARKET ANALYSIS (Preserved)
# =============================================================================
elif page_key == "analysis":
    render_hero(t("analysis_hero", lang), tag=t("hero_tag", lang), title=t("nav_analysis", lang))
    render_demo_banner(t("demo_banner", lang))
    if calc_error:
        st.error(calc_error)
        st.stop()

    if context["highest_price_differs_from_best"]:
        hp, bm = context["highest_price_market"], context["best_market"]
        st.markdown(
            f"<div class='insight-callout'><strong>{t('analysis_trap_title', lang)}</strong><br>"
            + t("home_trap_insight", lang, high_market=hp["market"], high_price=format_inr(hp["selling_price"]), best_market=bm["market"], diff=format_inr(context["advantage_over_highest_price_market"]))
            + "</div>",
            unsafe_allow_html=True,
        )

    st.caption(f"**{t('data_source_label', lang)}:** {SIMULATED_SOURCE_LABEL}  •  **{t('price_date_label', lang)}:** `{PRICE_REFERENCE_DATE}`")
    st.dataframe(make_formatted_table(results_df), width="stretch", hide_index=True)
    st.download_button(t("download_csv", lang), results_df.to_csv(index=False).encode("utf-8"), f"mandimitra_{st.session_state['crop'].lower()}.csv", "text/csv")

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.plotly_chart(build_profit_bar_chart(results_df), width="stretch")
    with c2:
        with st.container(border=True):
            st.plotly_chart(build_revenue_vs_expense_chart(results_df), width="stretch")
    with st.container(border=True):
        st.plotly_chart(build_price_vs_net_chart(results_df), width="stretch")
    with st.expander(t("analysis_raw_data", lang)):
        st.dataframe(market_df, width="stretch", hide_index=True)

# =============================================================================
# PAGE 4: PROFIT CALCULATOR (Preserved)
# =============================================================================
elif page_key == "calculator":
    render_hero(t("calc_hero", lang), tag=t("hero_tag", lang), title=t("nav_calculator", lang))
    render_demo_banner(t("demo_banner", lang))
    with st.expander(t("calc_adjust_exp", lang), expanded=False):
        render_farmer_inputs(crops, key_prefix="calc", lang=lang)
    if calc_error:
        st.error(calc_error)
        st.stop()

    selected_market = st.selectbox(t("calc_select_market", lang), options=results_df["market"].tolist())
    row = results_df[results_df["market"] == selected_market].iloc[0]

    left, right = st.columns([1.25, 1])
    with left:
        steps = [
            ("1. Gross Revenue = Quantity × Selling Price", f"{format_kg(row['quantity_kg'])} × {format_inr(row['selling_price'])}/kg", format_inr(row["gross_revenue"])),
            ("2. Spoiled Quantity = Quantity × Spoilage % ÷ 100", f"{format_kg(row['quantity_kg'])} × {row['spoilage_percent']:.2f}% ÷ 100", format_kg(row["spoiled_quantity_kg"])),
            ("3. Saleable Quantity = Quantity − Spoiled Quantity", f"{format_kg(row['quantity_kg'])} − {format_kg(row['spoiled_quantity_kg'])}", format_kg(row["saleable_quantity_kg"])),
            ("4. Actual Revenue = Saleable Quantity × Selling Price", f"{format_kg(row['saleable_quantity_kg'])} × {format_inr(row['selling_price'])}/kg", format_inr(row["actual_revenue"])),
            ("5. Total Expenses = Transport + Handling + Storage", f"{format_inr(row['transport_expense'])} + {format_inr(row['handling_expense'])} + {format_inr(row['storage_expense'])}", format_inr(row["total_expenses"])),
            ("6. Estimated Net Profit = Actual Revenue − Total Expenses", f"{format_inr(row['actual_revenue'])} − {format_inr(row['total_expenses'])}", format_inr(row["estimated_net_profit"])),
        ]
        for title, expr, result_str in steps:
            hl = "border-left:5px solid #1B5E20; background:#ECFDF5;" if title.startswith("6.") else ""
            st.markdown(
                f"<div class='formula-step' style='{hl}'><div style='font-weight:700;color:#143618;'>{title}</div>"
                f"<div style='display:flex;justify-content:space-between;'><span style='color:#475569;'>{expr}</span><strong style='color:#1B5E20;'>{result_str}</strong></div></div>",
                unsafe_allow_html=True,
            )
    with right:
        with st.container(border=True):
            st.plotly_chart(build_expense_donut(row), width="stretch")
        st.metric("Net / kg", format_inr(row["net_per_kg"]))
        st.metric(t("kpi_spoilage_loss", lang), format_inr(row["spoilage_loss_inr"]))

    st.markdown(f"### {t('calc_sensitivity_title', lang)}")
    spoil_delta = st.slider(t("calc_sensitivity_slider", lang), -5.0, 5.0, 0.0, 0.5, format="%+.1f%%")
    if spoil_delta != 0.0:
        sim_df = calculate_market_profits(market_df, st.session_state["crop"], st.session_state["quantity_kg"], spoilage_adjustment_pct=spoil_delta)
        st.dataframe(make_formatted_table(sim_df), width="stretch", hide_index=True)

# =============================================================================
# PAGE 5: DECISION SIMULATOR (Preserved)
# =============================================================================
elif page_key == "simulator":
    render_hero(t("sim_hero", lang), tag=t("hero_tag", lang), title=t("nav_simulator", lang))
    render_demo_banner(t("demo_banner", lang))

    with st.container(border=True):
        s1, s2, s3 = st.columns(3)
        with s1:
            sim_crop = st.selectbox(t("crop_label", lang), options=crops, format_func=lambda c: crop_label(c, lang), index=crops.index(st.session_state["crop"]), key="sim_crop")
        cm_df = market_df[market_df["crop"] == sim_crop].reset_index(drop=True)
        with s2:
            sim_market = st.selectbox("Market", options=cm_df["market"].tolist(), key="sim_market")
        with s3:
            sim_qty = st.number_input(t("quantity_label", lang), min_value=1.0, value=float(st.session_state["quantity_kg"]), step=50.0, key="sim_qty")

    base_row = cm_df[cm_df["market"] == sim_market].iloc[0].to_dict()
    scale = sim_qty / COST_BASE_KG
    orig_price = float(base_row["selling_price"])
    orig_trans = float(base_row["transport_cost"]) * scale
    orig_spoil = float(base_row["spoilage_percent"])

    st.markdown(f"### {t('sim_sliders_title', lang)}")
    with st.container(border=True):
        sl1, sl2, sl3 = st.columns(3)
        with sl1:
            sim_price = st.slider(t("sim_price_slider", lang), float(max(1.0, round(orig_price * 0.5, 1))), float(max(round(orig_price * 1.6, 1), orig_price + 10)), float(orig_price), 0.5, key=f"sp_{sim_crop}_{sim_market}")
        with sl2:
            sim_transport = st.slider(t("sim_trans_slider", lang), 0.0, float(max(round(orig_trans * 2.5, 0), 500.0)), float(round(orig_trans, 0)), 50.0, key=f"st_{sim_crop}_{sim_market}_{int(sim_qty)}")
        with sl3:
            sim_spoil = st.slider(t("sim_spoil_slider", lang), 0.0, 50.0, float(orig_spoil), 0.5, key=f"ss_{sim_crop}_{sim_market}")

    sim_result = simulate_market_scenario(base_row, sim_qty, sim_price, sim_transport, sim_spoil)
    st.session_state["sim_result"] = sim_result
    orig, sc, d = sim_result["original"], sim_result["simulated"], sim_result["deltas"]

    st.markdown(f"### {t('sim_impact_title', lang)}")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Saleable Qty", format_kg(sc["saleable_quantity_kg"]), f"{d['saleable_qty_delta_kg']:+.1f} kg")
    with k2:
        render_kpi_card("Actual Revenue", format_inr(sc["actual_revenue"]), format_inr(d["revenue_delta"], show_sign=True))
    with k3:
        render_kpi_card(t("kpi_total_expenses", lang), format_inr(sc["total_expenses"]), format_inr(d["expense_delta"], show_sign=True), "warn")
    with k4:
        render_kpi_card(t("kpi_highest_profit", lang), format_inr(sc["estimated_net_profit"]), f"{format_inr(d['profit_delta'], show_sign=True)} ({d['profit_delta_pct']:+.1f}%)", "accent" if d["profit_delta"] >= 0 else "danger")

    with st.container(border=True):
        st.plotly_chart(build_simulator_comparison_chart(sim_result), width="stretch")

    sim_key = (sim_crop, sim_market, round(sim_qty, 2), round(sim_price, 2), round(sim_transport, 2), round(sim_spoil, 2), lang)
    if st.button(t("sim_explain_btn", lang), type="primary"):
        with st.spinner("..."):
            st.session_state["sim_ai_cache"] = explain_simulator_scenario(sim_result, language=lang)
            st.session_state["sim_ai_key"] = sim_key
    if st.session_state.get("sim_ai_cache") and st.session_state.get("sim_ai_key") == sim_key:
        with st.container(border=True):
            _render_ai_source_caption(st.session_state["sim_ai_cache"], lang)
            st.markdown(st.session_state["sim_ai_cache"]["text"])

# =============================================================================
# PAGE 6: HARVEST RESCUE (Preserved)
# =============================================================================
elif page_key == "rescue":
    render_hero(t("rescue_hero", lang), tag=t("hero_tag", lang), title=t("nav_rescue", lang))
    render_earthy_note(t("rescue_notice", lang))

    with st.container(border=True):
        rc1, rc2, rc3 = st.columns(3)
        with rc1:
            r_crop = st.selectbox(t("crop_label", lang), options=crops, format_func=lambda c: crop_label(c, lang), index=crops.index(st.session_state["crop"]), key="res_crop")
            r_qty = st.number_input(t("rescue_unsold_qty", lang), min_value=1.0, value=300.0, step=25.0, key="res_qty")
        with rc2:
            r_hdate = st.date_input(t("rescue_harvest_date", lang), value=date.today() - timedelta(days=2), key="res_hdate")
            r_fresh = st.number_input(t("rescue_freshness", lang), min_value=1, max_value=365, value=int(DEFAULT_FRESHNESS_DAYS.get(r_crop, 7)), key=f"res_f_{r_crop}")
        with rc3:
            avg_p = float(market_df[market_df["crop"] == r_crop]["selling_price"].mean())
            r_minp = st.number_input(t("rescue_min_price", lang), min_value=0.0, value=round(avg_p * 0.75, 1), step=0.5, key=f"res_mp_{r_crop}")

    rescue_res = evaluate_harvest_rescue(r_crop, r_qty, r_hdate, int(r_fresh), r_minp, market_df=market_df)
    st.session_state["rescue_result"] = rescue_res

    st.markdown(
        f"<div class='urgency-banner' style='background:{rescue_res['urgency_color']};'>"
        f"<div style='font-size:1.4rem;font-weight:800;'>{rescue_res['urgency_level']} — {rescue_res['urgency_label']}</div>"
        f"<div>{rescue_res['urgency_reason']}</div></div>",
        unsafe_allow_html=True,
    )

    o1, o2, o3 = st.columns(3)
    with o1:
        with st.container(border=True):
            st.markdown(f"#### {t('rescue_buyers_title', lang)}")
            for x in rescue_res["general_buyer_types"]:
                st.markdown(f"- {x}")
    with o2:
        with st.container(border=True):
            st.markdown(f"#### {t('rescue_processing_title', lang)}")
            for x in rescue_res["processing_options"]:
                st.markdown(f"- {x}")
    with o3:
        with st.container(border=True):
            st.markdown(f"#### {t('rescue_donation_title', lang)}")
            for x in rescue_res["donation_channels"]:
                st.markdown(f"- {x}")

    rkey = (r_crop, round(r_qty, 2), r_hdate.isoformat(), int(r_fresh), round(r_minp, 2), lang)
    if st.button(t("rescue_plan_btn", lang), type="primary"):
        with st.spinner("..."):
            st.session_state["rescue_ai_cache"] = generate_rescue_action_plan(rescue_res, language=lang)
            st.session_state["rescue_ai_key"] = rkey
    if st.session_state.get("rescue_ai_cache") and st.session_state.get("rescue_ai_key") == rkey:
        with st.container(border=True):
            _render_ai_source_caption(st.session_state["rescue_ai_cache"], lang)
            st.markdown(st.session_state["rescue_ai_cache"]["text"])

# =============================================================================
# PAGE 7: FARMER COMMUNITY & SHARED TRANSPORT (Major New Feature!)
# =============================================================================
elif page_key == "community":
    render_hero(t("comm_hero", lang), tag="🤝 FARMER COMMUNITY & SHARED TRANSPORT", title=t("nav_community", lang))
    render_earthy_note(t("comm_privacy_notice", lang))

    vehicles = list_vehicle_types(active_only=True)
    vehicle_map = {v["code"]: v for v in vehicles}
    all_markets = sorted(market_df["market"].unique().tolist())

    tab_disc, tab_create, tab_mine, tab_veh = st.tabs([
        t("comm_tab_discover", lang),
        t("comm_tab_create", lang),
        t("comm_tab_my_trips", lang),
        t("comm_tab_vehicles", lang),
    ])

    # ---- Tab 1: Discover Nearby Requests & Join ----
    with tab_disc:
        fc1, fc2 = st.columns(2)
        with fc1:
            f_crop = st.selectbox("Filter by Crop", options=["All"] + crops, format_func=lambda c: "All Crops" if c == "All" else crop_label(c, lang), key="comm_f_crop")
        with fc2:
            f_dest = st.text_input("Filter by Destination Market", placeholder="e.g., Cold-Chain", key="comm_f_dest")

        open_reqs = list_open_transport_requests(
            viewer_farmer_id=farmer_id,
            viewer_lat=farmer_lat,
            viewer_lon=farmer_lon,
            destination_filter=f_dest,
            crop_filter=f_crop,
        )
        if not open_reqs:
            st.info("No matching transport-sharing requests found. Create one in the next tab!")
        for req in open_reqs:
            rec = req["recommended_vehicle"]
            with st.container(border=True):
                rc1, rc2, rc3 = st.columns([2, 1.3, 1.2])
                with rc1:
                    demo_lbl = " 🧪 `[DEMO]`" if req["is_demo_record"] else ""
                    st.markdown(f"#### {crop_label(req['crop'], lang)} → {req['destination_market']}{demo_lbl}")
                    dist_txt = f" • ~{req['distance_from_viewer_km']} km away" if req["distance_from_viewer_km"] is not None else ""
                    st.write(f"📍 **Pickup Area (Approx):** {req['approx_pickup_location']}{dist_txt}")
                    st.caption(f"👤 {req['owner_name']} • 📅 {req['pickup_date']} • 🕒 {req['time_window']} • Status: **{status_label(req['status'], lang)}**")
                    if req["owner_contact_visible"] and req["owner_contact_phone"]:
                        st.success(f"📞 Contact (consent granted): `{req['owner_contact_phone']}` • Exact pickup: {req['exact_pickup_location']}")
                    else:
                        st.caption(f"🔒 Phone hidden (`{req['owner_phone_masked']}`) — revealed only after mutual acceptance & consent.")
                with rc2:
                    st.metric(t("comm_combined_qty", lang), format_kg(req["combined_quantity_kg"]))
                    st.caption(f"Est. Individual Sum: {format_inr(req['combined_individual_cost'])}")
                with rc3:
                    st.metric(t("comm_rec_vehicle", lang), rec["summary_label"])
                    est_save = req["combined_individual_cost"] - rec["estimated_total_cost"]
                    st.caption(f"Est. Pool Cost: {format_inr(rec['estimated_total_cost'])} ({format_inr(est_save, show_sign=True)})")

                if not req["is_owner"]:
                    vp = req["viewer_participation"]
                    if vp and vp["status"] in ("interested", "accepted"):
                        st.info(f"Your status on this trip: **{status_label(vp['status'], lang)}** ({format_kg(vp['quantity_kg'])})")
                    else:
                        with st.expander(f"➕ {t('comm_btn_interest', lang)}"):
                            with st.form(f"join_form_{req['id']}"):
                                jc1, jc2, jc3 = st.columns(3)
                                with jc1:
                                    j_crop = st.selectbox(t("crop_label", lang), options=crops, format_func=lambda c: crop_label(c, lang), index=crops.index(st.session_state["crop"]), key=f"jc_{req['id']}")
                                with jc2:
                                    j_qty = st.number_input("Your Quantity (kg)", min_value=1.0, value=300.0, step=50.0, key=f"jq_{req['id']}")
                                with jc3:
                                    j_cost = st.number_input("Your Solo Transport Cost (₹)", min_value=0.0, value=1400.0, step=100.0, key=f"jcost_{req['id']}")
                                j_consent = st.checkbox(t("comm_consent_label", lang), value=False, key=f"jcon_{req['id']}")
                                if st.form_submit_button(t("comm_btn_interest", lang), type="primary"):
                                    try:
                                        express_interest_in_request(
                                            request_id=req["id"],
                                            farmer_id=farmer_id,
                                            crop=j_crop,
                                            quantity_kg=j_qty,
                                            approx_location=f"{farmer['village']} area, {farmer['district']}",
                                            exact_location=f"{farmer['village']}, {farmer['district']}, {farmer['state']}",
                                            individual_est_cost=j_cost,
                                            contact_shared_consent=j_consent,
                                        )
                                        st.success("Interest recorded! Waiting for the trip owner's response.")
                                        st.rerun()
                                    except DataValidationError as exc:
                                        st.error(str(exc))

    # ---- Tab 2: Create New Request ----
    with tab_create:
        with st.form("new_transport_req_form"):
            nc1, nc2, nc3 = st.columns(3)
            with nc1:
                nr_crop = st.selectbox(t("crop_label", lang), options=crops, format_func=lambda c: crop_label(c, lang), index=crops.index(st.session_state["crop"]))
                nr_qty = st.number_input("Produce Quantity (kg)", min_value=1.0, value=float(st.session_state["quantity_kg"]), step=50.0)
                nr_dest = st.selectbox("Destination Market", options=all_markets)
            with nc2:
                nr_approx = st.text_input("Approximate Pickup Area (shown publicly)", value=f"{farmer['village']} area, {farmer['district']}")
                nr_exact = st.text_input("Exact Pickup Address (private until mutual accept)", value=f"{farmer['village']}, {farmer['district']}, {farmer['state']}")
                nr_dist = st.number_input("Estimated Trip Distance (km)", min_value=1.0, max_value=1000.0, value=25.0, step=5.0)
            with nc3:
                nr_date = st.date_input("Preferred Pickup Date", value=date.today() + timedelta(days=1))
                nr_win = st.selectbox("Preferred Time Window", options=TIME_WINDOWS)
                nr_veh = st.selectbox(
                    "Preferred Vehicle Type (optional)",
                    options=[""] + [v["code"] for v in vehicles],
                    format_func=lambda c: "Auto-Recommend Best Fit" if c == "" else f"{vehicle_map[c]['name']} ({vehicle_map[c]['capacity_kg']:.0f} kg cap)",
                )
            nr_ind_cost = st.number_input("Your Estimated Solo Transport Cost (₹)", min_value=0.0, value=2200.0, step=100.0)
            nr_contact_pref = st.selectbox("Contact Preference", options=["Share after mutual acceptance", "App messages / pickup coordination only"])
            if st.form_submit_button(t("comm_btn_post", lang), type="primary"):
                try:
                    create_transport_request(
                        farmer_id=farmer_id,
                        crop=nr_crop,
                        quantity_kg=nr_qty,
                        approx_pickup_location=nr_approx,
                        exact_pickup_location=nr_exact,
                        destination_market=nr_dest,
                        pickup_date=nr_date,
                        time_window=nr_win,
                        preferred_vehicle_code=nr_veh or None,
                        contact_preference=nr_contact_pref,
                        individual_est_cost=nr_ind_cost,
                        est_distance_km=nr_dist,
                        pickup_lat=farmer_lat,
                        pickup_lon=farmer_lon,
                    )
                    st.success("Transport-sharing request published!")
                    st.rerun()
                except DataValidationError as exc:
                    st.error(str(exc))

    # ---- Tab 3: My Requests & Joined Trips ----
    with tab_mine:
        st.markdown("#### My Published Transport Requests")
        my_reqs = list_my_requests(farmer_id)
        if not my_reqs:
            st.caption("You haven't created any transport requests yet.")
        for mr in my_reqs:
            with st.container(border=True):
                st.markdown(f"**#{mr['id']} {crop_label(mr['crop'], lang)} → {mr['destination_market']}** • {format_kg(mr['quantity_kg'])} • `{mr['pickup_date']}` • Status: **{status_label(mr['status'], lang)}**")
                st.caption(f"Combined Load: {format_kg(mr['combined_quantity_kg'])} • Recommended: **{mr['recommended_vehicle']['summary_label']}** (est. {format_inr(mr['recommended_vehicle']['estimated_total_cost'])})")
                if mr["participants"]:
                    for p in mr["participants"]:
                        pc1, pc2 = st.columns([2.2, 1.3])
                        with pc1:
                            st.write(f"• **{p['farmer_name']}** — {format_kg(p['quantity_kg'])} ({p['crop']}) • {p['approx_location']} • **{status_label(p['status'], lang)}**")
                            if p["contact_visible"] and p["contact_phone"]:
                                st.success(f"📞 `{p['contact_phone']}`")
                        with pc2:
                            if p["status"] == "interested":
                                share_ok = st.checkbox("Share my phone on accept", value=True, key=f"sh_{p['id']}")
                                bc1, bc2 = st.columns(2)
                                with bc1:
                                    if st.button(t("comm_btn_accept", lang), key=f"acc_{p['id']}", type="primary"):
                                        respond_to_participant(p["id"], farmer_id, "accepted", share_owner_contact=share_ok)
                                        st.rerun()
                                with bc2:
                                    if st.button(t("comm_btn_decline", lang), key=f"dec_{p['id']}"):
                                        respond_to_participant(p["id"], farmer_id, "declined", False)
                                        st.rerun()
                if mr["status"] != "closed":
                    if st.button("Close Request", key=f"close_r_{mr['id']}"):
                        update_request_status(mr["id"], farmer_id, "closed")
                        st.rerun()

        st.markdown("#### Trips I Joined")
        joined = list_my_joined_trips(farmer_id)
        if not joined:
            st.caption("You haven't joined any shared trips yet.")
        for jt in joined:
            with st.container(border=True):
                st.markdown(f"**{jt['owner_name']} → {jt['destination_market']}** • Your share: {format_kg(jt['quantity_kg'])} • `{jt['pickup_date']}` • Status: **{status_label(jt['status'], lang)}**")
                if jt["contact_visible"] and jt["owner_contact_phone"]:
                    st.success(f"📞 Owner contact: `{jt['owner_contact_phone']}` • Exact pickup: {jt['owner_exact_location']}")
                else:
                    st.caption(f"Approx pickup: {jt['owner_approx_location']} • Phone hidden until owner accepts & consents.")
                if jt["status"] in ("interested", "accepted"):
                    if st.button(t("comm_btn_withdraw", lang), key=f"wd_{jt['participant_id']}"):
                        withdraw_participation(jt["participant_id"], farmer_id)
                        st.rerun()

    # ---- Tab 4: Multi-Vehicle Recommendation & Cost-Sharing Simulator ----
    with tab_veh:
        st.caption("Configured agricultural vehicle types (all payload capacities & costs are editable **simulated estimates**).")
        with st.expander("➕ Add Custom Agricultural Transport Vehicle", expanded=False):
            with st.form("add_custom_veh"):
                vc1, vc2, vc3, vc4 = st.columns(4)
                with vc1:
                    cv_name = st.text_input("Vehicle Name", placeholder="e.g., Tractor Trolley")
                with vc2:
                    cv_cap = st.number_input("Payload Capacity (kg)", min_value=50.0, value=2500.0, step=100.0)
                with vc3:
                    cv_base = st.number_input("Base Cost (₹)", min_value=0.0, value=1800.0, step=100.0)
                with vc4:
                    cv_km = st.number_input("Cost per km (₹)", min_value=0.0, value=28.0, step=2.0)
                if st.form_submit_button("Save Vehicle"):
                    if cv_name.strip():
                        add_custom_vehicle_type(cv_name, cv_cap, cv_base, cv_km)
                        st.success(f"Added '{cv_name.strip()}' to configurable vehicle catalog!")
                        st.rerun()

        v_disp = pd.DataFrame([
            {
                "Vehicle": v["name_te"] if lang == "Telugu" else v["name"],
                "Capacity (kg)": f"{v['capacity_kg']:,.0f} kg",
                "Est. Base Cost": format_inr(v["base_cost_inr"], 0),
                "Est. Rate / km": format_inr(v["cost_per_km_inr"], 0),
                "Type": "Simulated Estimate",
            }
            for v in vehicles
        ])
        st.dataframe(v_disp, width="stretch", hide_index=True)

        sc1, sc2 = st.columns(2)
        with sc1:
            pool_dist = st.number_input("Estimated Pooled Route Distance (km)", min_value=1.0, max_value=1000.0, value=30.0, step=5.0, key="pool_dist_sim")
        with sc2:
            alloc_method = st.selectbox(
                t("comm_alloc_method", lang),
                options=["proportional_weight", "equal_split"],
                format_func=lambda m: t("comm_alloc_weight", lang) if m == "proportional_weight" else t("comm_alloc_equal", lang),
            )

        edited_pool = st.data_editor(
            pd.DataFrame(st.session_state["sim_pool_farmers"]),
            num_rows="dynamic",
            width="stretch",
            column_config={
                "farmer_id": st.column_config.TextColumn("Farmer", required=True),
                "crop": st.column_config.TextColumn("Crop", required=True),
                "quantity_kg": st.column_config.NumberColumn("Quantity (kg)", min_value=1.0, step=100.0),
                "individual_cost": st.column_config.NumberColumn("Solo Cost (₹)", min_value=0.0, step=100.0),
            },
            key="pool_sim_editor",
        )
        pool_rows = edited_pool.dropna(subset=["quantity_kg", "individual_cost"]).to_dict(orient="records")
        st.session_state["sim_pool_farmers"] = pool_rows

        try:
            total_pool_qty = sum(float(r["quantity_kg"]) for r in pool_rows)
            rec_plan = recommend_vehicles(total_pool_qty, vehicles=vehicles, distance_km=pool_dist)
            cost_res = calculate_shared_costs(pool_rows, rec_plan["estimated_total_cost"], allocation_method=alloc_method)
            st.session_state["truck_result"] = {**cost_res, "recommended_vehicle": rec_plan["summary_label"]}

            st.markdown(
                f"<div class='spotlight-card'><div class='spotlight-badge'>PYTHON VEHICLE RECOMMENDATION ({rec_plan['mode'].upper().replace('_',' ')})</div>"
                f"<div style='font-size:1.4rem;font-weight:800;color:#143618;'>🚐 {rec_plan['summary_label']}</div>"
                f"<div style='color:#334155;'>{rec_plan['note']} • Capacity: <strong>{format_kg(rec_plan['total_capacity_kg'],0)}</strong> ({rec_plan['utilization_pct']:.1f}% utilized) • Est. Total: <strong>{format_inr(rec_plan['estimated_total_cost'])}</strong></div></div>",
                unsafe_allow_html=True,
            )

            ck1, ck2, ck3, ck4 = st.columns(4)
            with ck1:
                render_kpi_card(t("comm_combined_qty", lang), format_kg(cost_res["total_quantity_kg"], 0), f"{cost_res['farmer_count']} farmers")
            with ck2:
                render_kpi_card("Individual Total", format_inr(cost_res["total_individual_cost"]), "Separate trips", "earth")
            with ck3:
                render_kpi_card("Est. Shared Cost", format_inr(cost_res["shared_total_cost"]), rec_plan["summary_label"])
            with ck4:
                render_kpi_card(t("comm_total_savings", lang), format_inr(cost_res["combined_savings"], show_sign=True), f"{cost_res['combined_savings_pct']:.1f}%", "accent" if cost_res["combined_savings"] >= 0 else "danger")

            ch1, ch2 = st.columns([1.3, 1])
            with ch1:
                with st.container(border=True):
                    st.plotly_chart(build_shared_truck_farmer_chart(cost_res), width="stretch")
            with ch2:
                with st.container(border=True):
                    st.plotly_chart(build_shared_truck_total_chart(cost_res), width="stretch")
        except DataValidationError as exc:
            st.error(str(exc))

# =============================================================================
# PAGE 8: UNIFIED MANDIMITRA AI ASSISTANT (Text + Voice)
# =============================================================================
elif page_key == "assistant":
    render_hero(t("assist_hero", lang), tag="🤖 TEXT + VOICE UNIFIED ASSISTANT", title=t("nav_assistant", lang))
    render_demo_banner(t("demo_banner", lang))
    if calc_error:
        st.error(calc_error)
        st.stop()

    voice_caps = check_voice_capabilities()
    ac1, ac2 = st.columns([2, 1])
    with ac1:
        st.info(
            f"**AI:** {gemini_msg if gemini_ok else t('source_fallback', lang)}  \n"
            f"**STT:** {voice_caps['stt_status']}  \n"
            f"**TTS:** {'✅ Ready' if voice_caps['tts_ready'] else '⚠️ Not installed'}  \n"
            f"**{t('language_label', lang)}:** {SUPPORTED_LANGUAGES[lang]}"
        )
    with ac2:
        tts_on = st.toggle(t("assist_tts_toggle", lang), value=bool(st.session_state["voice_tts_enabled"]))
        st.session_state["voice_tts_enabled"] = tts_on

    with st.expander(t("assist_mic_help", lang), expanded=False):
        st.markdown(
            "- Works best on **Chrome, Edge, or Firefox** over `http://localhost` or `https://`.\n"
            "- Allow microphone permission when prompted. If blocked, click the address-bar lock icon → allow Microphone.\n"
            "- No API keys are ever sent to browser code. Manual typing always works below."
        )

    st.markdown(f"### {t('assist_record_title', lang)}")
    audio_file = st.audio_input(f"🎤 {t('language_label', lang)}: {SUPPORTED_LANGUAGES[lang]}", sample_rate=16000, key="unified_audio_rec")
    if audio_file is not None:
        raw = audio_file.getvalue()
        h = hashlib.md5(raw).hexdigest()
        if h != st.session_state["last_audio_hash"]:
            with st.spinner("Transcribing..."):
                stt = transcribe_audio_bytes(raw, language=lang, mime_type="audio/wav")
            st.session_state["last_audio_hash"] = h
            if stt["ok"]:
                st.session_state["voice_transcript"] = stt["text"]
                st.session_state["voice_transcript_source"] = stt["source"]
                st.session_state["voice_transcript_error"] = None
            else:
                st.session_state["voice_transcript_error"] = stt["error"]

    if st.session_state.get("voice_transcript_error"):
        st.warning(st.session_state["voice_transcript_error"])

    st.markdown(f"### {t('assist_quick_title', lang)}")
    quick_qs = [
        "Which nearby market gives the highest net profit?",
        "How does spoilage affect my profit?",
        "How can I save money with shared transportation?",
        "How can I reduce crop wastage?",
        "How do I use MandiMitra AI?",
    ] if lang == "English" else [
        "ఏ సమీప మార్కెట్‌లో అత్యధిక నికర లాభం వస్తుంది?",
        "పంట వృధా నా లాభంపై ఎలా ప్రభావం చూపుతుంది?",
        "ఉమ్మడి రవాణాతో ఖర్చు ఎలా తగ్గించుకోవాలి?",
        "పంట వృధాను ఎలా తగ్గించాలి?",
        "మండిమిత్ర AI ఎలా వాడాలి?",
    ]
    qcols = st.columns(3)
    pending_q = None
    for i, qtxt in enumerate(quick_qs):
        with qcols[i % 3]:
            if st.button(qtxt, key=f"uqq_{i}", width="stretch"):
                pending_q = qtxt

    st.markdown(f"### {t('assist_input_title', lang)}")
    with st.form("unified_assistant_form", clear_on_submit=True):
        if st.session_state.get("voice_transcript_source"):
            st.caption(f"Recognized speech via `{st.session_state['voice_transcript_source']}`")
        typed_q = st.text_area("Message", value=st.session_state["voice_transcript"], placeholder=t("assist_placeholder", lang), height=80, label_visibility="collapsed")
        sent = st.form_submit_button(t("assist_send_btn", lang), type="primary")

    final_q = pending_q or (typed_q if sent else None)
    if final_q and final_q.strip():
        st.session_state["voice_transcript"] = ""
        st.session_state["voice_transcript_source"] = None
        st.session_state["assistant_history"].append({"role": "user", "content": final_q.strip()})
        extra_ctx = {
            "nearby_markets": st.session_state.get("nearby_summary"),
            "simulator": st.session_state.get("sim_result"),
            "harvest_rescue": st.session_state.get("rescue_result"),
            "shared_truck": st.session_state.get("truck_result"),
        }
        with st.spinner("..."):
            ans = ask_farmer_assistant(
                question=final_q.strip(),
                context=context,
                language=lang,
                chat_history=st.session_state["assistant_history"][:-1],
                extra_context=extra_ctx,
            )
        entry: Dict[str, Any] = {
            "role": "assistant",
            "content": ans["text"],
            "source": ans["source"],
            "model": ans.get("model"),
            "error": ans.get("error"),
            "audio_bytes": None,
            "tts_error": None,
        }
        if st.session_state["voice_tts_enabled"]:
            tts_r = synthesize_speech_mp3(ans["text"], language=lang)
            if tts_r["ok"]:
                entry["audio_bytes"] = tts_r["audio_bytes"]
            else:
                entry["tts_error"] = tts_r["error"]
        st.session_state["assistant_history"].append(entry)

    for msg in st.session_state["assistant_history"]:
        with st.chat_message(msg["role"]):
            if msg["role"] == "assistant":
                st.caption(f"Gemini AI ({msg.get('model')})" if msg.get("source") == "gemini" else t("source_fallback", lang))
            st.markdown(msg["content"])
            if msg.get("audio_bytes"):
                st.audio(msg["audio_bytes"], format="audio/mp3")
            elif msg.get("tts_error"):
                st.caption(f"🔇 {msg['tts_error']}")

    if st.session_state["assistant_history"] and st.button(t("clear_chat", lang)):
        st.session_state["assistant_history"] = []
        st.session_state["voice_transcript"] = ""
        st.rerun()

# =============================================================================
# PAGE 9: SUSTAINABILITY (Preserved)
# =============================================================================
elif page_key == "sustainability":
    render_hero(t("sust_hero", lang), tag=t("hero_tag", lang), title=t("nav_sustainability", lang))
    render_demo_banner(t("demo_banner", lang))
    if calc_error:
        st.error(calc_error)
        st.stop()

    best = context["best_market"]
    low_s, high_s = context["lowest_spoilage_market"], context["highest_spoilage_market"]
    saved_kg = max(0.0, float(high_s["spoiled_quantity_kg"]) - float(low_s["spoiled_quantity_kg"]))
    saved_val = max(0.0, float(high_s["spoilage_loss_inr"]) - float(low_s["spoilage_loss_inr"]))

    s1, s2, s3, s4 = st.columns(4)
    with s1:
        render_kpi_card(t("sust_best_spoil", lang), f"{best['spoilage_percent']:.1f}%", format_kg(best["spoiled_quantity_kg"]), "warn")
    with s2:
        render_kpi_card(t("sust_low_spoil", lang), f"{low_s['spoilage_percent']:.1f}%", low_s["market"], "accent")
    with s3:
        render_kpi_card(t("sust_high_spoil", lang), f"{high_s['spoilage_percent']:.1f}%", high_s["market"])
    with s4:
        render_kpi_card(t("sust_loss_avoided", lang), format_kg(saved_kg), format_inr(saved_val), "accent")

    with st.container(border=True):
        st.plotly_chart(build_spoilage_chart(results_df), width="stretch")
    st.caption(t("sust_no_fake_co2", lang))

    cl, cr = st.columns(2)
    with cl:
        with st.container(border=True):
            st.markdown(f"### {t('sust_tips_title', lang)} ({crop_label(context['crop'], lang)})")
            for tip in CROP_WASTE_TIPS.get(context["crop"], []):
                st.markdown(f"- {tip}")
    with cr:
        with st.container(border=True):
            st.markdown(f"### {t('sust_why_title', lang)}")
            st.markdown(
                "- Shorter transit exposure lowers heat stress and bruising.\n"
                "- Proper storage preserves saleable weight.\n"
                "- Shared transport (**Community & Shared Transport**) cuts per-kg hauling effort."
            )

# =============================================================================
# PAGE 10: MY PROFILE (Edit Profile, Location & Language)
# =============================================================================
else:
    render_hero(t("profile_hero", lang), tag=t("hero_tag", lang), title=t("nav_profile", lang))
    render_earthy_note(t("profile_privacy_note", lang))

    with st.form("edit_profile_form"):
        pc1, pc2 = st.columns(2)
        with pc1:
            ep_name = st.text_input(t("full_name_label", lang), value=farmer["full_name"])
            st.text_input(t("phone_label", lang), value=farmer["phone_masked"], disabled=True, help="Mobile number is masked and acts as your account ID.")
            ep_vill = st.text_input(t("village_label", lang), value=farmer["village"])
            ep_dist = st.text_input(t("district_label", lang), value=farmer["district"])
        with pc2:
            st_idx = INDIAN_STATES.index(farmer["state"]) if farmer["state"] in INDIAN_STATES else 0
            ep_state = st.selectbox(t("state_label", lang), options=INDIAN_STATES, index=st_idx)
            ep_lang = st.selectbox(
                t("language_label", lang),
                options=list(SUPPORTED_LANGUAGES.keys()),
                format_func=lambda x: SUPPORTED_LANGUAGES[x],
                index=0 if farmer["preferred_language"] == "English" else 1,
            )
            ep_perm = st.checkbox(t("loc_perm_label", lang), value=bool(farmer["location_permission"]))
        if st.form_submit_button(t("save_profile", lang), type="primary"):
            rlat, rlon, _ = resolve_reference_coordinates(ep_vill, ep_dist, ep_state)
            ok, updated, err_k = update_farmer_profile(
                farmer_id=farmer_id,
                full_name=ep_name,
                village=ep_vill,
                district=ep_dist,
                state=ep_state,
                preferred_language=ep_lang,
                location_permission=ep_perm,
                latitude=rlat if ep_perm else None,
                longitude=rlon if ep_perm else None,
            )
            if ok and updated:
                _apply_logged_in_profile(updated, st.session_state["session_token"] or "")
                st.success(t("profile_updated", ep_lang))
                st.rerun()
            else:
                st.error(t(err_k or "err_missing_location", lang))
