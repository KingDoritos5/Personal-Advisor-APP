import streamlit as st
import google.generativeai as genai
import requests
import json
import re
from datetime import datetime

# ============================================================
# CONSTANTS
# ============================================================

APP_VERSION = "2.0 — Web-Grounded"

OPENROUTER_MODELS = {
    "⚡ Gemini Flash 1.5 (GRATIS)":        "google/gemini-flash-1.5",
    "🔥 Gemini Flash 2.0":                  "google/gemini-2.0-flash-001",
    "🧠 Claude 3.5 Sonnet (Terbaik)":       "anthropic/claude-3.5-sonnet",
    "🤖 Claude 3.5 Haiku (Cepat)":          "anthropic/claude-3.5-haiku",
    "💚 GPT-4o Mini":                        "openai/gpt-4o-mini",
    "💫 GPT-4o":                             "openai/gpt-4o",
    "🦙 Llama 3.3 70B (GRATIS)":            "meta-llama/llama-3.3-70b-instruct:free",
    "🐬 DeepSeek V3 (GRATIS)":              "deepseek/deepseek-chat:free",
    "🏆 Qwen3.6 Plus (GRATIS)":             "qwen/qwen3.6-plus:free",
}

GEMINI_MODELS = {
    "Gemini 3.1 Pro Preview":        "gemini-3.1-pro-preview",
    "Gemini 3 Flash Preview":        "gemini-3-flash-preview",
    "Gemini 3.1 Flash-Lite Preview": "gemini-3.1-flash-lite-preview",
    "Gemini 2.5 Flash":              "gemini-2.5-flash",
    "Gemini 2.5 Flash-Lite":         "gemini-2.5-flash-lite",
    "Gemini 2.5 Pro":                "gemini-2.5-pro",
}

# Dedicated reliable search model — cheap, always online-capable
WEB_SEARCH_MODEL = "openai/gpt-4o-mini:online"

USER_LEVELS = {
    "🌱 Pemula (Baru mau mulai)":            "pemula",
    "📊 Menengah (Sudah pernah jualan)":     "menengah",
    "🚀 Advanced (Reseller / UMKM aktif)":   "advanced",
}

# ============================================================
# SESSION STATE
# ============================================================

def init_session():
    defaults = {
        "language":        "id",
        "analysis_data":   None,
        "chat_history":    [],
        "ingredients":     [],
        "provider":        "openrouter",
        "or_model":        "google/gemini-flash-1.5",
        "product_name":    "",
        "api_key":         "",
        "user_level":      "pemula",
        "web_search_on":   True,
        "search_evidence": {},
        # IDE 1 & 4 — Market Intelligence cache
        "price_radar":     None,
        "supplier_data":   None,
        "gemini_model":    "gemini-2.5-flash",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_session()

# ============================================================
# LLM LAYER
# ============================================================

def _openrouter_call(messages: list, model_id: str, max_tokens: int = 3500):
    """Raw OpenRouter API call. Returns (content, error)."""
    api_key = st.session_state.get("api_key", "")
    if not api_key:
        return None, "API Key kosong."
    try:
        resp = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type":  "application/json",
                "HTTP-Referer":  "https://personal-advisor-bisnis.app",
                "X-Title":       "Personal Advisor Business AI Indonesia",
            },
            json={"model": model_id, "messages": messages, "max_tokens": max_tokens},
            timeout=90,
        )
        data = resp.json()
        if "choices" in data:
            return data["choices"][0]["message"]["content"], None
        if "error" in data:
            return None, data["error"].get("message", str(data["error"]))
        return None, f"Unexpected: {str(data)[:200]}"
    except requests.exceptions.Timeout:
        return None, "Timeout — model sedang sibuk, coba lagi."
    except Exception as e:
        return None, str(e)


def generate_text(prompt: str, max_tokens: int = 3500) -> str:
    """Universal generation — routes to selected provider/model."""
    provider = st.session_state.get("provider", "openrouter")
    if provider == "gemini":
        api_key = st.session_state.get("api_key", "")
        if not api_key:
            return "ERROR_GEMINI: API Key kosong."
        try:
            genai.configure(api_key=api_key)
            selected_model = st.session_state.get("gemini_model", "gemini-2.5-flash")
            model_names = [
                selected_model,
                "gemini-3.1-pro-preview",
                "gemini-3-flash-preview",
                "gemini-3.1-flash-lite-preview",
                "gemini-2.5-flash",
                "gemini-2.5-flash-lite",
                "gemini-2.5-pro",
                "gemini-2.0-flash",
                "gemini-1.5-flash",
            ]
            last_error = ""
            for mn in model_names:
                try:
                    m = genai.GenerativeModel(mn)
                    response = m.generate_content(prompt)
                    return response.text
                except Exception as e:
                    last_error = f"{mn}: {str(e)}"
                    continue
            # Semua model gagal — kembalikan error terakhir yang informatif
            return f"ERROR_GEMINI: Semua model gagal. Error terakhir → {last_error}"
        except Exception as e:
            return f"ERROR_GEMINI: Konfigurasi gagal → {str(e)}"
    else:
        model_id = st.session_state.get("or_model", "google/gemini-flash-1.5")
        content, err = _openrouter_call([{"role": "user", "content": prompt}], model_id, max_tokens)
        return content if content else f"Error OpenRouter: {err}"


def fetch_web_data(query: str) -> str:
    """
    Fetch real-time web data via a dedicated :online model.
    Always uses WEB_SEARCH_MODEL regardless of user's main model choice,
    so web search reliability is consistent.
    """
    api_key = st.session_state.get("api_key", "")
    if not api_key or st.session_state.get("provider") == "gemini":
        return ""

    messages = [
        {
            "role": "system",
            "content": (
                "Kamu adalah web search assistant. Cari dari internet dan kembalikan HANYA "
                "data faktual terkini. Fokus pada pasar Indonesia. Berikan angka spesifik "
                "dalam Rupiah jika ada. Jangan tambahkan penjelasan panjang."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Cari data terkini dari web tentang: {query}\n\n"
                "Berikan:\n"
                "- Harga spesifik dalam Rupiah (jika ada)\n"
                "- Nama platform/toko (Shopee, Tokopedia, dll)\n"
                "- Data tahun 2024-2025\n"
                "- Angka dan fakta konkret\n"
                "Jawab ringkas dan langsung ke inti."
            ),
        },
    ]
    content, _ = _openrouter_call(messages, WEB_SEARCH_MODEL, max_tokens=700)
    return content.strip() if content else ""


# ============================================================
# WEB SEARCH PHASE
# ============================================================

def run_web_search_phase(product: str, lang: str) -> dict:
    """
    Execute 3 targeted web searches with live status display.
    Returns dict with keys: raw_materials, competitors, market_trends
    """
    steps = [
        {
            "key":   "raw_materials",
            "label": f"🛒 Mencari harga bahan baku '{product}' di Indonesia...",
            "query": f"harga bahan baku {product} Indonesia 2025 terbaru per kg per unit grosir eceran",
        },
        {
            "key":   "competitors",
            "label": f"🏪 Mengecek harga kompetitor Shopee, Tokopedia & toko offline...",
            "query": f"harga {product} Shopee Tokopedia GoFood GrabFood warung toko offline Indonesia 2025 kisaran harga",
        },
        {
            "key":   "market_trends",
            "label": f"📈 Menganalisis tren pasar & permintaan...",
            "query": f"tren bisnis {product} Indonesia 2025 peluang usaha UMKM permintaan pasar pertumbuhan",
        },
    ]

    evidence = {}

    with st.status("🌐 Mencari data real-time dari internet...", expanded=True) as status:
        for step in steps:
            st.write(step["label"])
            result = fetch_web_data(step["query"])
            if result and len(result.strip()) > 80:
                evidence[step["key"]] = result.strip()
                st.write(f"  ✅ Data ditemukan ({len(result):,} karakter)")
            else:
                evidence[step["key"]] = ""
                st.write("  ⚠️ Data terbatas — AI akan gunakan knowledge-nya")

        found = sum(1 for v in evidence.values() if v)
        if found > 0:
            status.update(
                label=f"✅ {found}/3 sumber data real-time berhasil dikumpulkan!",
                state="complete", expanded=False,
            )
        else:
            status.update(
                label="⚠️ Web search tidak berhasil — analisis tetap dilanjutkan",
                state="error", expanded=False,
            )

    st.session_state.search_evidence = evidence
    return evidence


# ============================================================
# BUSINESS ANALYSIS ENGINE
# ============================================================

def analyze_business(product: str, lang: str, web_context: dict):
    """Run main analysis with real web data injected into the prompt."""
    lang_text  = "Bahasa Indonesia" if lang == "id" else "English"
    user_level = st.session_state.get("user_level", "pemula")

    # Build web-data injection block
    parts = []
    if web_context.get("raw_materials"):
        parts.append(f"=== DATA HARGA BAHAN BAKU REAL-TIME ===\n{web_context['raw_materials']}")
    if web_context.get("competitors"):
        parts.append(f"=== DATA HARGA KOMPETITOR REAL-TIME (Shopee/Tokopedia/offline) ===\n{web_context['competitors']}")
    if web_context.get("market_trends"):
        parts.append(f"=== DATA TREN PASAR REAL-TIME ===\n{web_context['market_trends']}")

    web_block = ""
    if parts:
        web_block = (
            "\n\n⚠️ PENTING: Gunakan data REAL-TIME berikut sebagai PRIORITAS UTAMA "
            "untuk harga bahan baku dan harga pasar. Lebih akurat dari training data.\n\n"
            + "\n\n".join(parts) + "\n\n---\n"
        )

    detail_map = {
        "pemula":   "Simple language. Avoid jargon. Concrete first steps. Basic financials only.",
        "menengah": "Balanced detail. Business metrics. Practical and actionable.",
        "advanced": "Full analytical depth. Unit economics, ROI, growth metrics, competitive moat.",
    }

    prompt = f"""Kamu adalah konsultan bisnis senior ahli pasar Indonesia (UMKM, F&B, e-commerce).
{web_block}
Bisnis yang dianalisis: "{product}"
Level detail respons: {detail_map.get(user_level, detail_map['menengah'])}

Kembalikan HANYA JSON valid (tanpa markdown fence, tanpa teks sebelum/sesudah):

{{
  "data_quality": {{
    "has_real_data": <true jika menggunakan data web di atas>,
    "confidence": "high|medium|low",
    "note": "<kalimat singkat kualitas data, dalam {lang_text}>"
  }},
  "viability_score": {{
    "overall": <integer 0-100>,
    "market_demand": <integer 0-100>,
    "competition_level": <integer 0-100>,
    "profit_potential": <integer 0-100>,
    "ease_of_start": <integer 0-100>,
    "scalability": <integer 0-100>,
    "risk_level": "High|Medium|Low",
    "verdict": "<satu kalimat verdict, {lang_text}>"
  }},
  "ingredients": [
    {{"name":"<string>","quantity":<float>,"price":<integer Rp>,"unit":"<string>","source":"web|ai"}}
  ],
  "fixed_costs": [
    {{"name":"<string>","amount":<integer Rp>,"frequency":"per bulan|per tahun"}}
  ],
  "modal_awal": {{
    "minimum": <integer Rp>,
    "recommended": <integer Rp>,
    "breakdown": ["<string>"]
  }},
  "market_analysis": {{
    "average_market_price": <integer Rp>,
    "price_range_min": <integer Rp>,
    "price_range_max": <integer Rp>,
    "competitors": ["<string>"],
    "market_demand": "<string>",
    "target_demographics": "<string>",
    "online_platform_presence": "<string>"
  }},
  "pricing_tiers": {{
    "cheap":   {{"price":<integer Rp>,"target_market":"<string>","profit_margin":<integer 0-100>}},
    "medium":  {{"price":<integer Rp>,"target_market":"<string>","profit_margin":<integer 0-100>}},
    "premium": {{"price":<integer Rp>,"target_market":"<string>","profit_margin":<integer 0-100>}}
  }},
  "sales_channels": [
    {{
      "channel":"<string>","platform":"<platform spesifik>",
      "pros":["<string>"],"cons":["<string>"],"tips":"<string>",
      "setup_cost":<integer Rp>,"monthly_fee":<integer Rp>
    }}
  ],
  "marketing_tips": [
    {{
      "strategy":"<string>","description":"<string>",
      "cost":"low|medium|high","estimated_reach":"<string>","roi":"<string>"
    }}
  ],
  "action_plan": [
    {{"day":"<string misal Hari 1-2>","tasks":["<string>"],"goal":"<string>"}}
  ],
  "risks": [
    {{"risk":"<string>","probability":"High|Medium|Low","impact":"High|Medium|Low","mitigation":"<string>"}}
  ],
  "success_tips": ["<string>"]
}}

Aturan keras:
- Semua nilai moneter = integer Rupiah (bukan string, bukan float)
- ingredient source = "web" jika harga dari data real-time, "ai" jika estimasi
- Semua teks dalam {lang_text}
- Spesifik ke Indonesia: Shopee, Tokopedia, GoFood, GoPay, OVO, BPOM, dll
"""

    raw = generate_text(prompt, max_tokens=4000)

    # Detect API-level errors before trying to parse JSON
    if raw.startswith("ERROR_GEMINI:"):
        error_detail = raw.replace("ERROR_GEMINI:", "").strip()
        st.error("❌ **Gemini API Error** — tidak bisa terhubung ke model")
        with st.expander("🔍 Detail error (klik untuk lihat)"):
            st.code(error_detail)
            st.markdown("""
**Kemungkinan penyebab & solusi:**

1. **Library terlalu lama** → Jalankan:
   ```
   pip install --upgrade google-generativeai
   ```
2. **API Key salah / expired** → Buat key baru di:
   https://aistudio.google.com/app/apikey
3. **Model tidak tersedia di region kamu** → Coba pakai **OpenRouter** di sidebar
   (pilih Gemini Flash 1.5 — GRATIS, tidak perlu ganti API key type)
4. **Billing belum aktif** → Cek: https://console.cloud.google.com/billing
""")
        return None

    if raw.startswith("Error OpenRouter:"):
        st.error(f"❌ **OpenRouter Error:** {raw}")
        return None

    try:
        clean = re.sub(r"```(?:json)?\s*", "", raw).strip().strip("`").strip()
        m = re.search(r"\{.*\}", clean, re.DOTALL)
        if m:
            return json.loads(m.group())
    except json.JSONDecodeError as e:
        st.error(f"❌ Gagal parse JSON dari AI: {e}")
        with st.expander("🔍 Raw response (debug)"):
            st.code(raw[:3000])
    return None


def ask_consultation(question: str, product: str, context: dict, lang: str) -> str:
    """Contextual AI consultation with full analysis + web evidence context."""
    lang_text = "Bahasa Indonesia" if lang == "id" else "English"
    ctx_str   = json.dumps(context, ensure_ascii=False)[:2000]
    evidence  = st.session_state.get("search_evidence", {})
    ev_parts  = [v for v in evidence.values() if v]
    ev_text   = ("\n\nData real-time yang dikumpulkan:\n" + "\n---\n".join(ev_parts[:2])) if ev_parts else ""

    prompt = f"""Kamu konsultan bisnis senior ahli UMKM Indonesia.
Bisnis: {product}
Konteks analisis: {ctx_str}{ev_text}

Pertanyaan: {question}

Jawab dalam {lang_text}. Praktis, actionable, spesifik ke Indonesia.
Jika tentang harga/pasar, prioritaskan data real-time di atas."""

    return generate_text(prompt, max_tokens=900)


# ============================================================
# IDE 1 — SHOPEE / TOKOPEDIA LIVE PRICE RADAR
# ============================================================

def fetch_competitor_prices(product: str):
    """
    Mencari harga produk aktual dari Shopee, Tokopedia, dan offline Indonesia.
    Menggunakan WEB_SEARCH_MODEL (gpt-4o-mini:online) untuk data real-time.
    Returns parsed dict or None on failure.
    """
    api_key = st.session_state.get("api_key", "")
    if not api_key or st.session_state.get("provider") == "gemini":
        return None

    sys_msg = (
        "Kamu adalah market research assistant. Cari harga produk dari Shopee dan Tokopedia "
        "Indonesia secara real-time dari web. Kembalikan HANYA JSON valid, tanpa teks lain."
    )
    user_msg = f"""Cari dan list harga aktual "{product}" yang dijual di Shopee.co.id dan Tokopedia.com sekarang.

Kembalikan JSON ini (isi dengan data NYATA dari web, bukan perkiraan):
{{
  "shopee": [
    {{
      "nama_produk": "<string>",
      "harga": <integer Rp>,
      "terjual": "<misal: 1.2rb terjual>",
      "rating": <float 0-5>,
      "nama_toko": "<string>",
      "lokasi_toko": "<kota>"
    }}
  ],
  "tokopedia": [
    {{
      "nama_produk": "<string>",
      "harga": <integer Rp>,
      "terjual": "<string>",
      "rating": <float 0-5>,
      "nama_toko": "<string>",
      "lokasi_toko": "<kota>"
    }}
  ],
  "offline_estimasi": [
    {{
      "channel": "<Warung|Minimarket|Pasar Tradisional|Restoran>",
      "harga_min": <integer Rp>,
      "harga_max": <integer Rp>,
      "catatan": "<string>"
    }}
  ],
  "ringkasan": {{
    "harga_terendah_online": <integer Rp>,
    "harga_tertinggi_online": <integer Rp>,
    "rata_rata_online": <integer Rp>,
    "rekomendasi_harga_kompetitif": <integer Rp>,
    "posisi_harga_ideal": "<string penjelasan positioning>",
    "catatan_pasar": "<insight singkat kondisi pasar>"
  }}
}}

Cari minimal 3 listing dari Shopee dan 3 dari Tokopedia dengan berbagai varian harga.
Semua harga harus integer Rupiah."""

    content, err = _openrouter_call(
        [{"role": "system", "content": sys_msg},
         {"role": "user",   "content": user_msg}],
        WEB_SEARCH_MODEL,
        max_tokens=1400,
    )
    if not content:
        return {"error": err or "Tidak ada response dari web search"}

    try:
        clean = re.sub(r"```(?:json)?\s*", "", content).strip().strip("`")
        m = re.search(r"\{.*\}", clean, re.DOTALL)
        if m:
            return json.loads(m.group())
    except json.JSONDecodeError:
        pass
    return {"error": "Gagal parse response", "raw": content[:500]}


# ============================================================
# IDE 4 — SUPPLIER FINDER & COMPARISON AGENT
# ============================================================

def fetch_supplier_data(product: str, ingredients: list):
    """
    Mencari supplier nyata bahan baku dari Tokopedia, Shopee, Indotrading, dll.
    Membandingkan harga supplier real vs estimasi AI di COGS Calculator.
    Returns parsed dict or None on failure.
    """
    api_key = st.session_state.get("api_key", "")
    if not api_key or st.session_state.get("provider") == "gemini":
        return None

    # Build ingredient context string (max 7 bahan)
    if ingredients:
        ing_lines = "\n".join(
            f"- {i.get('name','')} ({i.get('unit','pcs')}): estimasi AI Rp {int(float(i.get('price',0))):,}".replace(",",".")
            for i in ingredients[:7]
        )
    else:
        ing_lines = f"Bahan baku umum untuk bisnis {product}"

    sys_msg = (
        "Kamu adalah procurement & sourcing assistant khusus UMKM Indonesia. "
        "Cari supplier bahan baku dari marketplace Indonesia secara real-time dari web. "
        "Kembalikan HANYA JSON valid."
    )
    user_msg = f"""Cari supplier/penjual untuk bahan baku bisnis "{product}" di marketplace Indonesia.

Bahan yang dibutuhkan (dengan estimasi harga AI sebagai benchmark):
{ing_lines}

Kembalikan JSON ini (data NYATA dari web — Tokopedia, Shopee, Indotrading, dll):
{{
  "suppliers": [
    {{
      "bahan": "<nama bahan>",
      "nama_toko": "<string>",
      "platform": "<Tokopedia|Shopee|Indotrading|Grab Mart|lainnya>",
      "harga_real": <integer Rp>,
      "satuan": "<per kg|per liter|per pcs|per pak|dll>",
      "moq": "<minimum order, misal: 1 kg, 1 karton>",
      "rating_toko": <float 0-5>,
      "lokasi_toko": "<kota>",
      "estimasi_ongkir_jabodetabek": <integer Rp>,
      "catatan": "<info penting: brand, kualitas, sertifikasi, dll>"
    }}
  ],
  "perbandingan_cogs": [
    {{
      "bahan": "<string>",
      "harga_estimasi_ai": <integer Rp>,
      "harga_supplier_terbaik": <integer Rp>,
      "selisih": <integer Rp>,
      "selisih_persen": <float>,
      "rekomendasi": "<string>"
    }}
  ],
  "total_cogs_ai": <integer Rp>,
  "total_cogs_supplier_real": <integer Rp>,
  "penghematan_potensial": <integer Rp>,
  "tips_procurement": [
    "<tip praktis negosiasi/sourcing di Indonesia>"
  ],
  "warning": "<catatan risiko atau hal yang perlu diwaspadai>"
}}

Prioritaskan toko dengan rating ≥ 4.5 dan sudah banyak terjual.
Cari minimal 1-2 supplier per bahan utama. Semua harga integer Rupiah."""

    content, err = _openrouter_call(
        [{"role": "system", "content": sys_msg},
         {"role": "user",   "content": user_msg}],
        WEB_SEARCH_MODEL,
        max_tokens=1800,
    )
    if not content:
        return {"error": err or "Tidak ada response dari web search"}

    try:
        clean = re.sub(r"```(?:json)?\s*", "", content).strip().strip("`")
        m = re.search(r"\{.*\}", clean, re.DOTALL)
        if m:
            return json.loads(m.group())
    except json.JSONDecodeError:
        pass
    return {"error": "Gagal parse response", "raw": content[:500]}


# ============================================================
# HELPERS
# ============================================================

def fmt_rp(v) -> str:
    try:
        return f"Rp {int(float(v)):,}".replace(",", ".")
    except Exception:
        return f"Rp {v}"

def score_color(s: int) -> str:
    return "#22c55e" if s >= 75 else "#f59e0b" if s >= 50 else "#ef4444"

def score_emoji(s: int) -> str:
    return "🟢" if s >= 75 else "🟡" if s >= 50 else "🔴"

def score_bar(label: str, score: int):
    c = score_color(score)
    st.markdown(f"""
<div style="margin-bottom:10px;">
  <div style="display:flex;justify-content:space-between;font-size:.85rem;margin-bottom:3px;">
    <span>{label}</span><span style="font-weight:700;color:{c};">{score}/100</span>
  </div>
  <div style="background:#e5e7eb;border-radius:99px;height:8px;">
    <div style="background:{c};width:{score}%;height:8px;border-radius:99px;"></div>
  </div>
</div>""", unsafe_allow_html=True)


# ============================================================
# PAGE CONFIG & CSS
# ============================================================

st.set_page_config(
    page_title="Personal Advisor — Business AI Indonesia",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.stTabs [data-baseweb="tab-list"] { gap:6px; }
.stTabs [data-baseweb="tab"]      { padding:8px 14px; border-radius:8px; font-weight:600; }
.badge-web { background:#dbeafe; color:#1e40af; border:1px solid #93c5fd;
             border-radius:6px; padding:2px 8px; font-size:.72rem; font-weight:700; }
.badge-ai  { background:#f3f4f6; color:#6b7280; border:1px solid #d1d5db;
             border-radius:6px; padding:2px 8px; font-size:.72rem; font-weight:700; }
.ev-box    { background:#f8fafc; border-left:3px solid #3b82f6; padding:10px 14px;
             border-radius:0 8px 8px 0; font-size:.83rem; margin:8px 0; white-space:pre-wrap; }
</style>
""", unsafe_allow_html=True)

# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.markdown("## ⚙️ Konfigurasi AI")

    prov_choice = st.radio(
        "🔌 Provider",
        ["🌐 OpenRouter (Rekomendasi)", "🔵 Google Gemini (Langsung)"],
        index=0,
    )
    st.session_state.provider = "openrouter" if "OpenRouter" in prov_choice else "gemini"

    if st.session_state.provider == "openrouter":
        model_label = st.selectbox("🤖 Model AI", list(OPENROUTER_MODELS.keys()), index=0)
        st.session_state.or_model = OPENROUTER_MODELS[model_label]
        if ":free" in st.session_state.or_model:
            st.caption(
                "ℹ️ Model gratis untuk analisis. Web search memakai "
                f"`{WEB_SEARCH_MODEL}` (biaya ~Rp 0,001/pencarian)."
            )
    else:
        st.session_state.or_model = ""

    provider_name = "OpenRouter" if st.session_state.provider == "openrouter" else "Gemini"
    api_key_in = st.text_input(
        f"🔑 {provider_name} API Key",
        type="password",
        value=st.session_state.api_key,
    )
    if api_key_in:
        st.session_state.api_key = api_key_in

    if st.session_state.provider == "openrouter":
        st.markdown("[🔑 Daftar OpenRouter gratis →](https://openrouter.ai/keys)  \n[💰 Harga model →](https://openrouter.ai/models)")
    else:
        gemini_model_label = st.selectbox(
            "🤖 Model Gemini (Direct)",
            list(GEMINI_MODELS.keys()),
            index=list(GEMINI_MODELS.values()).index(st.session_state.get("gemini_model", "gemini-2.5-flash")),
        )
        st.session_state.gemini_model = GEMINI_MODELS[gemini_model_label]
        st.caption("Pilih model Gemini yang didukung oleh Google AI Studio. Jika error, coba model yang lebih rendah versi.")
        st.markdown("[🔑 Dapatkan Gemini Key →](https://aistudio.google.com/app/apikey)")
        # Test koneksi tombol — khusus Gemini
        if st.session_state.api_key and st.button("🧪 Test Koneksi Gemini", use_container_width=True):
            with st.spinner("Mencoba koneksi ke Gemini..."):
                model_names = [
                    "gemini-3.1-pro-preview",
                    "gemini-3-flash-preview",
                    "gemini-3.1-flash-lite-preview",
                    "gemini-2.5-flash",
                    "gemini-2.5-flash-lite",
                    "gemini-2.5-pro",
                    "gemini-2.0-flash",
                    "gemini-1.5-flash",
                ]
                try:
                    genai.configure(api_key=st.session_state.api_key)
                    success_model = None
                    last_err = ""
                    for mn in model_names:
                        try:
                            m = genai.GenerativeModel(mn)
                            r = m.generate_content("Reply with: OK")
                            if r.text:
                                success_model = mn
                                break
                        except Exception as e:
                            last_err = f"{mn}: {str(e)[:80]}"
                            continue
                    if success_model:
                        st.success(f"✅ Berhasil! Model aktif: `{success_model}`")
                    else:
                        st.error("❌ Semua model gagal")
                        st.code(last_err)
                        st.info("💡 Coba: `pip install --upgrade google-generativeai`")
                except Exception as e:
                    st.error(f"❌ Konfigurasi gagal: {e}")

    st.markdown("---")

    web_on = st.toggle(
        "🌐 Web Search (Akurasi Tinggi)",
        value=st.session_state.web_search_on,
        help=(
            "Sebelum analisis, app mencari harga bahan baku, harga kompetitor "
            "Shopee/Tokopedia, dan tren pasar dari internet. "
            "Hanya tersedia dengan OpenRouter."
        ),
    )
    st.session_state.web_search_on = web_on

    if web_on:
        if st.session_state.provider == "gemini":
            st.warning("⚠️ Web search butuh OpenRouter. Switch provider dulu.")
        else:
            st.success("✅ Web search aktif")
            st.caption(f"Search engine: `{WEB_SEARCH_MODEL}`")

    st.markdown("---")

    level_label = st.select_slider(
        "👤 Level Pengalaman",
        options=list(USER_LEVELS.keys()),
        value=list(USER_LEVELS.keys())[0],
    )
    st.session_state.user_level = USER_LEVELS[level_label]

    lang_choice = st.radio("🌐 Bahasa", ["🇮🇩 Indonesia", "🇬🇧 English"])
    st.session_state.language = "id" if "🇮🇩" in lang_choice else "en"

    st.markdown("---")
    if st.session_state.api_key:
        st.success("✅ Siap digunakan")
        if st.session_state.provider == "openrouter":
            st.caption(f"Model analisis: `{st.session_state.or_model}`")
    else:
        st.warning("⚠️ Masukkan API Key untuk mulai")

    st.markdown("---")
    if st.button("🔄 Reset Analisis", use_container_width=True):
        st.session_state.analysis_data   = None
        st.session_state.chat_history    = []
        st.session_state.ingredients     = []
        st.session_state.product_name    = ""
        st.session_state.search_evidence = {}
        st.session_state.price_radar     = None
        st.session_state.supplier_data   = None
        st.rerun()

# ============================================================
# MAIN HEADER
# ============================================================

lang       = st.session_state.language
user_level = st.session_state.user_level

st.title("💼 Personal Advisor")

taglines = {
    "pemula":   "🌱 Mode Pemula — Panduan bisnis mudah dipahami, step-by-step",
    "menengah": "📊 Mode Menengah — Analisis komprehensif + data pasar real-time",
    "advanced": "🚀 Mode Advanced — Deep-dive unit economics berbasis web intelligence",
}
st.markdown(f"#### {taglines.get(user_level, '')}")

can_search = (
    st.session_state.web_search_on
    and st.session_state.provider == "openrouter"
    and bool(st.session_state.api_key)
)

if can_search:
    st.markdown(
        '<span class="badge-web">🌐 WEB-GROUNDED MODE</span>'
        "&nbsp; Analisis didukung data real-time dari internet sebelum AI bekerja",
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        '<span class="badge-ai">🤖 AI KNOWLEDGE MODE</span>'
        "&nbsp; Aktifkan Web Search + OpenRouter untuk akurasi lebih tinggi",
        unsafe_allow_html=True,
    )

# ============================================================
# LANDING PAGE — no API key
# ============================================================

if not st.session_state.api_key:
    st.markdown("---")
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("### 🌟 Apa yang Beda dari App Ini?")
        diffs = [
            ("🌐 Analisis Berbasis Web Real-Time",
             "Sebelum AI bekerja, app mencari harga bahan baku terkini, "
             "harga kompetitor di Shopee/Tokopedia, dan tren pasar 2025. "
             "Bukan tebakan — data aktual dari internet."),
            ("🔌 400+ Model AI via OpenRouter",
             "Claude, GPT-4o, Gemini, Llama, DeepSeek — banyak GRATIS. "
             "Satu API key untuk semua model terbaik dunia."),
            ("📊 Live COGS Calculator",
             "Edit harga bahan baku → margin profit update OTOMATIS real-time. "
             "Tidak perlu re-run AI."),
            ("🎯 Scenario Planner (What-If Simulator)",
             "Slider interaktif: bahan baku naik 30%? Volume turun 50%? "
             "Lihat dampak profit dalam hitungan detik."),
            ("👤 Adaptive UI 3 Level",
             "Pemula: bahasa sederhana, langkah konkret. "
             "Advanced: unit economics + raw web evidence."),
            ("🗓️ Action Plan + Checklist Interaktif",
             "Rencana harian 7 hari dengan checkbox. Dari rencana langsung jadi aksi."),
            ("⚠️ Risk Matrix + Mitigasi Spesifik Indonesia",
             "Bukan template generik — risiko dan mitigasi kontekstual "
             "untuk pasar Indonesia."),
            ("💰 Modal Awal Calculator",
             "Estimasi modal minimum vs rekomendasi dengan breakdown per komponen."),
        ]
        for title, desc in diffs:
            with st.expander(f"**{title}**"):
                st.write(desc)

    with c2:
        st.markdown("### 🚀 Cara Mulai (5 Langkah)")
        st.markdown("""
1. **Pilih OpenRouter** di sidebar kiri  
2. **Daftar gratis** di [openrouter.ai/keys](https://openrouter.ai/keys)  
3. **Masukkan API Key** → paste di sidebar  
4. **Aktifkan Web Search** → toggle ON  
5. **Ketik nama bisnis** → klik Analisis!
""")
        st.markdown("### 💰 Model Gratis Tersedia")
        st.markdown("""
| Model | Kualitas |
|-------|---------|
| Gemini Flash 1.5 | ⭐⭐⭐⭐ |
| Llama 3.3 70B | ⭐⭐⭐⭐ |
| DeepSeek V3 | ⭐⭐⭐⭐ |
| Qwen 3.6 Plus | ⭐⭐⭐ |
""")
        st.info(
            f"Web search engine selalu: `{WEB_SEARCH_MODEL}`  \n"
            "Biaya pencarian < Rp 1 per analisis."
        )
        st.warning("👈 Masukkan API Key di sidebar untuk memulai")

    st.stop()

# ============================================================
# PRODUCT INPUT
# ============================================================

st.markdown("---")

placeholders = {
    "pemula":   "Contoh: Kopi susu kekinian, Gorengan pinggir jalan, Jualan baju bekas...",
    "menengah": "Contoh: Frozen food homemade, Jasa cuci sofa, Dropship skincare...",
    "advanced": "Contoh: Cloud kitchen multi-brand, Private label snack, Reseller elektronik...",
}

col_inp, col_btn = st.columns([5, 1])
with col_inp:
    product_input = st.text_input(
        "🏪 Produk atau bisnis yang ingin dianalisis",
        placeholder=placeholders.get(user_level, ""),
        value=st.session_state.get("product_name", ""),
    )
with col_btn:
    st.markdown("<br>", unsafe_allow_html=True)
    run_btn = st.button("🚀 Analisis!", type="primary", use_container_width=True)

if run_btn:
    if not product_input.strip():
        st.error("⚠️ Masukkan nama produk/bisnis terlebih dahulu.")
    else:
        st.session_state.product_name    = product_input.strip()
        st.session_state.chat_history    = []
        st.session_state.search_evidence = {}

        # Phase 1 — Web Search
        web_ctx = {}
        if can_search:
            web_ctx = run_web_search_phase(st.session_state.product_name, lang)

        # Phase 2 — AI Analysis
        with st.spinner("🧠 AI menganalisis dengan data yang dikumpulkan... (15–45 detik)"):
            result = analyze_business(st.session_state.product_name, lang, web_ctx)

        if result:
            st.session_state.analysis_data = result
            st.session_state.ingredients   = result.get("ingredients", [])
            dq = result.get("data_quality", {})
            if dq.get("has_real_data"):
                st.success(
                    f"✅ Analisis selesai! Berbasis data web real-time. "
                    f"Confidence: **{dq.get('confidence','?').upper()}**"
                )
            else:
                st.success(
                    "✅ Analisis selesai! (Menggunakan AI knowledge — "
                    "aktifkan Web Search untuk akurasi lebih tinggi)"
                )
        else:
            st.error(
                "❌ Analisis gagal — lihat detail error di atas. "
                "Jika pakai Gemini, coba klik **🧪 Test Koneksi Gemini** di sidebar. "
                "Atau switch ke **OpenRouter** (model gratis tersedia)."
            )

# ============================================================
# RESULTS GUARD
# ============================================================

if not st.session_state.analysis_data:
    if st.session_state.api_key:
        st.info("👆 Masukkan nama bisnis dan klik **Analisis!** untuk memulai.")
    st.stop()

data         = st.session_state.analysis_data
product_name = st.session_state.get("product_name", "Bisnis Anda")
evidence     = st.session_state.get("search_evidence", {})
pricing      = data.get("pricing_tiers", {})
market       = data.get("market_analysis", {})
ingredients  = st.session_state.ingredients
vs           = data.get("viability_score", {})
overall      = int(vs.get("overall", 0))

st.markdown(f"## 📊 Hasil Analisis: **{product_name}**")

# Data quality badge
dq = data.get("data_quality", {})
if dq.get("has_real_data"):
    st.markdown(f'<span class="badge-web">🌐 DATA REAL-TIME</span>&nbsp; {dq.get("note","")}', unsafe_allow_html=True)
else:
    st.markdown(f'<span class="badge-ai">🤖 AI KNOWLEDGE</span>&nbsp; {dq.get("note","Aktifkan Web Search untuk akurasi lebih tinggi")}', unsafe_allow_html=True)

# Top metrics
cols6 = st.columns(6)
for col, (lbl, val) in zip(cols6, [
    ("🎯 Overall",      f"{overall}/100"),
    ("📈 Demand",       f"{vs.get('market_demand',0)}/100"),
    ("💰 Profit",       f"{vs.get('profit_potential',0)}/100"),
    ("🚀 Mudah Mulai",  f"{vs.get('ease_of_start',0)}/100"),
    ("📊 Skalabilitas", f"{vs.get('scalability',0)}/100"),
    ("⚠️ Risiko",       vs.get("risk_level","N/A")),
]):
    col.metric(lbl, val)

verdict = vs.get("verdict", "")
if verdict:
    bg = "#dcfce7" if overall >= 70 else "#fef9c3" if overall >= 50 else "#fee2e2"
    st.markdown(
        f'<div style="background:{bg};padding:12px 16px;border-radius:10px;'
        f'font-weight:600;margin:8px 0;">💬 {verdict}</div>',
        unsafe_allow_html=True,
    )

st.markdown("---")

# ============================================================
# TABS — adapted by user level
# ============================================================

if user_level == "pemula":
    tabs = st.tabs(["📋 Bahan & Harga", "💰 Harga Jual", "🗓️ Langkah Mulai", "🏪 Jualan Di Mana", "💬 Tanya AI"])
    TI   = {"cogs": 0, "pricing": 1, "action": 2, "channels": 3, "chat": 4}
else:
    tabs = st.tabs([
        "📋 COGS Calculator", "💰 Strategi Harga", "📊 Kelayakan & Risiko",
        "🎯 Scenario Planner", "🗓️ Action Plan", "🏪 Channel & Marketing",
        "🌐 Web Evidence", "💬 Konsultasi AI",
    ])
    TI = {"cogs": 0, "pricing": 1, "viability": 2, "scenario": 3,
          "action": 4, "channels": 5, "evidence": 6, "chat": 7}

# ================================================================
# COGS TAB
# ================================================================
with tabs[TI["cogs"]]:
    if user_level == "pemula":
        st.subheader("📋 Bahan-bahan yang Dibutuhkan")
        st.caption("💡 Kamu bisa ubah harga sesuai kondisi di daerahmu — angka margin di bawah ikut berubah!")
    else:
        st.subheader("📋 Live COGS Calculator")
        st.caption("✏️ Edit harga/kuantitas → margin update OTOMATIS.  🌐 = harga dari web   🤖 = estimasi AI")

    total_cogs = 0.0
    if ingredients:
        h_cols = st.columns([3, 2, 2, 2, 1])
        for hc, hl in zip(h_cols, ["🥬 Nama Bahan", "💵 Harga/Unit (Rp)", "📦 Kuantitas", "🧮 Subtotal", "📡"]):
            hc.markdown(f"**{hl}**")
        st.markdown('<hr style="margin:4px 0">', unsafe_allow_html=True)

        for i, ing in enumerate(ingredients):
            c1, c2, c3, c4, c5 = st.columns([3, 2, 2, 2, 1])
            with c1:
                st.markdown(f"{ing.get('name','')} `{ing.get('unit','')}`")
            with c2:
                pv = st.number_input("harga", value=float(ing.get("price", 0)),
                                     min_value=0.0, step=500.0, key=f"lp_{i}",
                                     label_visibility="collapsed")
            with c3:
                qv = st.number_input("qty", value=float(ing.get("quantity", 1)),
                                     min_value=0.0, step=0.5, key=f"lq_{i}",
                                     label_visibility="collapsed")
            with c4:
                sub = pv * qv
                total_cogs += sub
                st.markdown(f'<div style="padding:8px 0;font-weight:600;">{fmt_rp(sub)}</div>',
                            unsafe_allow_html=True)
            with c5:
                src   = ing.get("source", "ai")
                badge = "🌐" if src == "web" else "🤖"
                tip   = "Harga dari web real-time" if src == "web" else "Estimasi AI"
                st.markdown(
                    f'<div title="{tip}" style="text-align:center;font-size:1.2rem;padding:6px 0;">{badge}</div>',
                    unsafe_allow_html=True,
                )

    st.markdown("---")
    if user_level == "pemula":
        st.markdown(f"### 💸 Total Biaya Bahan per Unit: **{fmt_rp(total_cogs)}**")
        st.info(f"💡 Harga jualmu harus **lebih dari {fmt_rp(total_cogs)}** per unit agar tidak rugi!")
    else:
        st.markdown(f"### 🧮 Total COGS per Unit: **{fmt_rp(total_cogs)}**")

    # Fixed costs
    if user_level != "pemula":
        fixed_costs = data.get("fixed_costs", [])
        if fixed_costs:
            st.markdown("---")
            st.subheader("🏢 Fixed Costs")
            total_fixed = 0
            for fc in fixed_costs:
                amt = fc.get("amount", 0)
                total_fixed += amt
                fc1, fc2, fc3 = st.columns([4, 2, 1])
                fc1.write(f"• {fc.get('name','')}")
                fc2.write(f"**{fmt_rp(amt)}**")
                fc3.write(fc.get("frequency", ""))
            st.info(f"Total biaya tetap: **{fmt_rp(total_fixed)}/bulan**")

    # Modal Awal
    modal = data.get("modal_awal", {})
    if modal:
        st.markdown("---")
        st.subheader("💰 Estimasi Modal Awal")
        mm1, mm2 = st.columns(2)
        mm1.metric("Modal Minimum",     fmt_rp(modal.get("minimum", 0)))
        mm2.metric("Modal Rekomendasi", fmt_rp(modal.get("recommended", 0)))
        bd = modal.get("breakdown", [])
        if bd:
            with st.expander("📋 Rincian biaya" if user_level != "pemula" else "Rincian biaya:"):
                for item in bd:
                    st.write(f"• {item}")

    # Live margin (non-pemula)
    if user_level != "pemula" and total_cogs > 0:
        st.markdown("---")
        st.subheader("📊 Margin Real-Time")
        mc1, mc2, mc3 = st.columns(3)
        for col, (lbl, tkey) in zip([mc1, mc2, mc3],
                                     [("💵 Murah","cheap"),("💰 Menengah","medium"),("💎 Premium","premium")]):
            t      = pricing.get(tkey, {})
            sell   = float(t.get("price", 0))
            ai_m   = float(t.get("profit_margin", 0))
            live_m = ((sell - total_cogs) / sell * 100) if sell > 0 else ai_m
            delta  = live_m - ai_m
            with col:
                st.metric(lbl, f"{live_m:.1f}%",
                          delta=f"{delta:+.1f}% vs AI" if abs(delta) > 0.5 else None)
                st.caption(f"Jual {fmt_rp(sell)} | Profit {fmt_rp(sell-total_cogs)}/unit")

    # Market analysis
    st.markdown("---")
    st.subheader("🏷️ Harga di Pasaran" if user_level == "pemula" else "📊 Analisis Harga Pasar")
    ma1, ma2, ma3 = st.columns(3)
    ma1.metric("Rata-rata Pasar",   fmt_rp(market.get("average_market_price", 0)))
    ma2.metric("Range Minimum",     fmt_rp(market.get("price_range_min", 0)))
    ma3.metric("Range Maksimum",    fmt_rp(market.get("price_range_max", 0)))
    st.write(f"**Target Pembeli:** {market.get('target_demographics','N/A')}")
    if user_level != "pemula":
        st.write(f"**Permintaan:** {market.get('market_demand','N/A')}")
        st.write(f"**Online Presence:** {market.get('online_platform_presence','N/A')}")
        comps = market.get("competitors", [])
        if comps:
            st.write("**Kompetitor:**")
            for c in comps:
                st.write(f"• {c}")

# ================================================================
# PRICING TAB
# ================================================================
with tabs[TI["pricing"]]:
    if user_level == "pemula":
        st.subheader("💰 Pilihan Harga Jual")
        st.caption("💡 Ada 3 strategi harga — pilih yang paling cocok buat kamu!")
    else:
        st.subheader("💰 Strategi Penetapan Harga")

    pc1, pc2, pc3 = st.columns(3)
    for col, (lbl, tkey, desc) in zip([pc1, pc2, pc3], [
        ("💵 Murah",    "cheap",   "Volume tinggi, margin tipis. Cocok penetrasi pasar."),
        ("💰 Menengah", "medium",  "Sweet spot — balance pembeli & keuntungan."),
        ("💎 Premium",  "premium", "Margin tebal. Butuh branding kuat."),
    ]):
        t      = pricing.get(tkey, {})
        price  = float(t.get("price", 0))
        margin = float(t.get("profit_margin", 0))
        profit = price * margin / 100
        with col:
            st.markdown(f"### {lbl}")
            st.metric("Harga Jual",  fmt_rp(price))
            st.metric("Untung/Unit" if user_level == "pemula" else "Profit/Unit", fmt_rp(profit))
            if user_level != "pemula":
                st.metric("Margin", f"{margin:.0f}%")
            st.write(f"**Target:** {t.get('target_market','N/A')}")
            st.caption(desc)

    st.markdown("---")
    st.subheader("🎯 Kalkulator Target Penghasilan")
    if user_level == "pemula":
        st.caption("Masukkan penghasilan yang kamu mau per bulan → app hitung berapa unit yang harus dijual per hari.")

    rc1, rc2 = st.columns(2)
    with rc1:
        tier_opts  = {"💵 Murah": "cheap", "💰 Menengah": "medium", "💎 Premium": "premium"}
        sel        = st.selectbox("Pilih Tier Harga", list(tier_opts.keys()))
    with rc2:
        def_target = 5_000_000 if user_level == "pemula" else 10_000_000
        monthly_t  = st.number_input("Target per Bulan (Rp)", value=def_target, step=500_000, min_value=0)

    tkey    = tier_opts[sel]
    t_price = float(pricing.get(tkey, {}).get("price", 0))
    t_marg  = float(pricing.get(tkey, {}).get("profit_margin", 0))
    if t_price > 0:
        u_mo  = monthly_t / t_price
        u_day = u_mo / 30
        net   = monthly_t * t_marg / 100
        rcc1, rcc2, rcc3 = st.columns(3)
        rcc1.metric("Harus Jual/Hari",  f"{u_day:.0f} unit")
        rcc2.metric("Harus Jual/Bulan", f"{u_mo:.0f} unit")
        rcc3.metric("Estimasi Untung Bersih", fmt_rp(net))
        if user_level == "pemula":
            st.info(
                f"💡 Jual {fmt_rp(t_price)}/unit → perlu **{u_day:.0f} unit/hari** "
                f"untuk dapat {fmt_rp(monthly_t)}/bulan. Untung bersih ≈ {fmt_rp(net)}/bulan."
            )

# ================================================================
# VIABILITY + RISK (non-pemula)
# ================================================================
if user_level != "pemula":
    with tabs[TI["viability"]]:
        v1, v2 = st.columns(2)
        with v1:
            st.subheader("📊 Skor Kelayakan Bisnis")
            for dim, key in [
                ("🛒 Permintaan Pasar", "market_demand"),
                ("🏆 Level Persaingan", "competition_level"),
                ("💰 Potensi Profit",   "profit_potential"),
                ("🚀 Kemudahan Mulai",  "ease_of_start"),
                ("📈 Skalabilitas",     "scalability"),
            ]:
                score_bar(f"{score_emoji(int(vs.get(key,0)))} {dim}", int(vs.get(key,0)))
            st.markdown(f"### 🎯 Overall: **{overall}/100** {score_emoji(overall)}")
            if overall >= 75:
                st.success("✅ Bisnis ini sangat layak!")
            elif overall >= 50:
                st.warning("⚠️ Layak, tapi butuh persiapan matang.")
            else:
                st.error("❌ Risiko tinggi. Pertimbangkan niche lebih spesifik.")

        with v2:
            st.subheader("⚠️ Penilaian Risiko")
            rc_map = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}
            for risk in data.get("risks", []):
                p  = risk.get("probability", "Medium")
                im = risk.get("impact", "Medium")
                with st.expander(f"{rc_map.get(im,'🟡')} **{risk.get('risk','')}**"):
                    rr1, rr2 = st.columns(2)
                    rr1.metric("Probabilitas", f"{rc_map.get(p,'🟡')} {p}")
                    rr2.metric("Dampak",       f"{rc_map.get(im,'🟡')} {im}")
                    st.info(f"🛡️ **Mitigasi:** {risk.get('mitigation','N/A')}")

        tips = data.get("success_tips", [])
        if tips:
            st.markdown("---")
            st.subheader("✨ Tips Sukses")
            tc1, tc2 = st.columns(2)
            for i, tip in enumerate(tips):
                (tc1 if i % 2 == 0 else tc2).markdown(f"• {tip}")

# ================================================================
# SCENARIO PLANNER (non-pemula)
# ================================================================
if user_level != "pemula":
    with tabs[TI["scenario"]]:
        st.subheader("🎯 Scenario Planner — Simulasi What-If")
        st.caption("Geser slider → dampak ke profit muncul **instan** tanpa re-run AI.")

        base_price  = float(pricing.get("medium", {}).get("price", 0))
        base_margin = float(pricing.get("medium", {}).get("profit_margin", 40))
        base_cogs_s = base_price * (1 - base_margin / 100) if base_price > 0 else 0

        sp1, sp2 = st.columns([1, 1])
        with sp1:
            st.markdown("#### ⚙️ Parameter")
            cost_chg  = st.slider("📦 Bahan Baku (%)",     -30, 80,  0)
            price_chg = st.slider("💰 Harga Jual (%)",     -25, 50,  0)
            vol_chg   = st.slider("📊 Volume (%)",          -60, 150, 0)
            base_u    = st.number_input("📦 Baseline Unit/Bulan", value=300, min_value=1, step=50)

        with sp2:
            st.markdown("#### 📈 Hasil Simulasi")
            new_cogs_s  = base_cogs_s  * (1 + cost_chg  / 100)
            new_price_s = base_price   * (1 + price_chg / 100)
            new_units_s = base_u       * (1 + vol_chg   / 100)
            new_marg_s  = ((new_price_s - new_cogs_s) / new_price_s * 100) if new_price_s > 0 else 0
            base_prof   = (base_price   - base_cogs_s) * base_u
            new_prof    = (new_price_s  - new_cogs_s)  * new_units_s
            delta_p     = new_prof - base_prof

            s1, s2 = st.columns(2)
            s1.metric("Harga Jual Baru", fmt_rp(new_price_s), delta=fmt_rp(new_price_s - base_price))
            s2.metric("COGS Baru",       fmt_rp(new_cogs_s),  delta=fmt_rp(new_cogs_s  - base_cogs_s))
            s3, s4 = st.columns(2)
            s3.metric("Margin Baru",  f"{new_marg_s:.1f}%",    delta=f"{new_marg_s - base_margin:+.1f}%")
            s4.metric("Volume Baru",  f"{new_units_s:.0f} unit", delta=f"{new_units_s - base_u:+.0f}")
            st.markdown("---")
            st.metric("💰 Profit Bulanan", fmt_rp(new_prof),
                      delta=f"{fmt_rp(abs(delta_p))} ({'naik' if delta_p >= 0 else 'turun'})")
            if delta_p > 0:
                st.success(f"✅ Profit naik **{fmt_rp(delta_p)}/bulan** (+{delta_p/max(base_prof,1)*100:.1f}%)")
            elif delta_p < 0:
                st.error(f"❌ Profit turun **{fmt_rp(abs(delta_p))}/bulan** ({delta_p/max(base_prof,1)*100:.1f}%)")
            st.caption(
                f"*Baseline: Menengah @ {fmt_rp(base_price)}/unit, "
                f"margin {base_margin:.0f}%, {base_u} unit/bulan*"
            )

# ================================================================
# ACTION PLAN TAB
# ================================================================
with tabs[TI["action"]]:
    if user_level == "pemula":
        st.subheader("🗓️ Langkah-langkah Memulai Bisnis")
        st.caption("💡 Ikuti satu per satu. Centang kalau sudah selesai!")
    else:
        st.subheader("🗓️ 7-Day Launch Action Plan")
        st.caption("Rencana harian konkret. Centang task saat selesai!")

    action_plan = data.get("action_plan", [])
    if action_plan:
        for item in action_plan:
            day   = item.get("day", "")
            goal  = item.get("goal", "")
            tasks = item.get("tasks", [])
            done  = sum(1 for t in tasks if st.session_state.get(f"ck_{day}_{t[:10]}", False))
            pct   = int(done / len(tasks) * 100) if tasks else 0
            bc    = "#22c55e" if pct == 100 else "#3b82f6"
            with st.expander(f"📅 **{day}** — {goal}  [{done}/{len(tasks)} ✅]", expanded=(pct < 100)):
                st.markdown(
                    f'<div style="background:#e5e7eb;border-radius:99px;height:6px;margin-bottom:10px;">'
                    f'<div style="background:{bc};width:{pct}%;height:6px;border-radius:99px;"></div></div>',
                    unsafe_allow_html=True,
                )
                for task in tasks:
                    st.checkbox(task, key=f"ck_{day}_{task[:10]}")
    else:
        st.info("Action plan tidak tersedia. Coba analisis ulang.")

# ================================================================
# CHANNELS + MARKETING TAB
# ================================================================
with tabs[TI["channels"]]:
    ch1, ch2 = st.columns(2)

    with ch1:
        st.subheader("🏪 Jualan Di Mana?" if user_level == "pemula" else "🏪 Rekomendasi Saluran Penjualan")
        for ch in data.get("sales_channels", []):
            with st.expander(f"🏪 **{ch.get('channel','')}** — *{ch.get('platform','')}*"):
                if user_level != "pemula":
                    cc1, cc2 = st.columns(2)
                    cc1.metric("Biaya Setup",  fmt_rp(ch.get("setup_cost", 0)))
                    cc2.metric("Fee Bulanan",  fmt_rp(ch.get("monthly_fee", 0)))
                st.write("**✅ Keuntungan:**")
                for pro in ch.get("pros", []):
                    st.write(f"  • {pro}")
                st.write("**⚠️ Kekurangan:**")
                for con in ch.get("cons", []):
                    st.write(f"  • {con}")
                st.info(f"💡 **Tips:** {ch.get('tips','N/A')}")

    with ch2:
        st.subheader("📢 Strategi Marketing")
        cost_sty = {
            "low":    ("🟢 BIAYA RENDAH", "#dcfce7", "#166534"),
            "medium": ("🟡 BIAYA SEDANG", "#fef9c3", "#854d0e"),
            "high":   ("🔴 BIAYA TINGGI", "#fee2e2", "#991b1b"),
        }
        for tip in data.get("marketing_tips", []):
            ck = tip.get("cost", "medium").lower()
            blbl, bg, fg = cost_sty.get(ck, cost_sty["medium"])
            with st.expander(f"**{tip.get('strategy','')}**"):
                st.markdown(
                    f'<span style="background:{bg};color:{fg};padding:2px 8px;'
                    f'border-radius:6px;font-size:.75rem;font-weight:700;">{blbl}</span>',
                    unsafe_allow_html=True,
                )
                st.write("")
                st.write(tip.get("description", ""))
                if user_level != "pemula":
                    tm1, tm2 = st.columns(2)
                    tm1.write(f"**📣 Jangkauan:** {tip.get('estimated_reach','N/A')}")
                    tm2.write(f"**📈 ROI:** {tip.get('roi','N/A')}")

# ================================================================
# WEB EVIDENCE TAB (non-pemula)
# ================================================================
if user_level != "pemula":
    with tabs[TI["evidence"]]:
        st.subheader("🌐 Data Real-Time yang Dikumpulkan Sebelum Analisis")
        if not evidence or not any(evidence.values()):
            st.info(
                "Tidak ada data web tersimpan. Aktifkan **Web Search** di sidebar "
                "dan klik **Analisis!** ulang untuk melihat data real-time yang digunakan."
            )
        else:
            st.caption(
                "Data mentah dari internet yang diinjeksikan ke prompt AI sebelum analisis. "
                "Inilah yang membuat harga dan data lebih akurat dibanding AI biasa."
            )
            ev_info = {
                "raw_materials": ("🛒 Harga Bahan Baku Real-Time",
                                  "Basis COGS — lihat badge 🌐 di tab COGS Calculator"),
                "competitors":   ("🏪 Harga Kompetitor Real-Time",
                                  "Basis analisis harga pasar & positioning strategi harga"),
                "market_trends": ("📈 Tren Pasar Real-Time",
                                  "Basis viability score & rekomendasi channel"),
            }
            for key, (title, desc) in ev_info.items():
                ev_text = evidence.get(key, "")
                if ev_text:
                    with st.expander(f"✅ {title}"):
                        st.caption(desc)
                        st.markdown(f'<div class="ev-box">{ev_text}</div>', unsafe_allow_html=True)
                else:
                    with st.expander(f"⚠️ {title} — tidak berhasil dikumpulkan"):
                        st.write("AI menggunakan knowledge dari training data untuk bagian ini.")

# ================================================================
# AI CONSULTATION TAB
# ================================================================
with tabs[TI["chat"]]:
    if user_level == "pemula":
        st.subheader("💬 Tanya AI Tentang Bisnismu")
        st.caption(f"AI sudah tahu semua tentang bisnis **{product_name}** kamu. Tanya apapun!")
    else:
        st.subheader("💬 Konsultasi AI")
        st.caption(
            f"AI tahu konteks penuh bisnis **{product_name}** + data web real-time. "
            "Jawaban lebih akurat dan spesifik."
        )

    # Suggested questions
    if not st.session_state.chat_history:
        sugg_map = {
            "pemula":   ["Berapa modal yang saya butuhkan?", "Dari mana saya harus mulai jualan?", "Bagaimana cara dapat pembeli pertama?"],
            "menengah": ["Strategi apa untuk meningkatkan margin?", "Bagaimana scale ke 100 unit/hari?", "Channel mana yang ROI-nya paling bagus?"],
            "advanced": ["Strategi pricing untuk penetrasi Shopee?", "Bagaimana struktur COGS jika scale 10x?", "Risiko apa paling kritis dan cara hedge-nya?"],
        }
        st.write("**💡 Pertanyaan yang sering ditanya:**")
        for s in sugg_map.get(user_level, sugg_map["menengah"]):
            if st.button(s, key=f"sq_{s[:12]}"):
                with st.spinner("🤔 AI sedang menjawab..."):
                    ans = ask_consultation(s, product_name, data, lang)
                st.session_state.chat_history.append({"question": s, "answer": ans})
                st.rerun()

    for msg in st.session_state.chat_history:
        with st.chat_message("user"):
            st.write(msg["question"])
        with st.chat_message("assistant"):
            st.write(msg["answer"])

    question = st.chat_input("Tanya apapun tentang bisnis ini...")
    if question:
        with st.chat_message("user"):
            st.write(question)
        with st.spinner("🤔 Sedang berpikir..."):
            answer = ask_consultation(question, product_name, data, lang)
        with st.chat_message("assistant"):
            st.write(answer)
        st.session_state.chat_history.append({"question": question, "answer": answer})

# ============================================================
# MARKET INTELLIGENCE — IDE 1 & IDE 4
# ============================================================

st.markdown("---")
st.markdown("## 🔍 Market Intelligence")
st.caption(
    "Fitur eksklusif: cek harga produk kamu vs kompetitor nyata di Shopee/Tokopedia, "
    "dan temukan supplier bahan baku terbaik dengan harga real dari marketplace Indonesia."
)

if st.session_state.provider == "gemini" or not st.session_state.api_key:
    st.warning(
        "⚠️ Market Intelligence membutuhkan **OpenRouter** + **API Key** aktif. "
        "Switch provider ke OpenRouter di sidebar."
    )
else:
    mi_tab1, mi_tab2 = st.tabs([
        "📡 Price Radar — Harga Kompetitor Live",
        "🏭 Supplier Finder — Cari Bahan Baku Nyata",
    ])

    # IDE 1 — PRICE RADAR
    with mi_tab1:
        st.subheader("📡 Shopee & Tokopedia Live Price Radar")
        st.caption(
            "Cari harga produk **" + product_name + "** yang aktual dijual di marketplace "
            "Indonesia saat ini. Gunakan sebagai benchmark apakah harga rencana kamu kompetitif."
        )
        col_btn1, col_info1 = st.columns([2, 3])
        with col_btn1:
            run_radar = st.button(
                "🔍 Cari Harga Kompetitor Sekarang",
                key="btn_price_radar",
                type="primary",
                use_container_width=True,
            )
        with col_info1:
            st.markdown(
                f'<span class="badge-web">🌐 REAL-TIME</span>'
                f"&nbsp; Engine: `{WEB_SEARCH_MODEL}` | Biaya ~Rp 0,02/pencarian",
                unsafe_allow_html=True,
            )

        if run_radar:
            with st.status(f"🔍 Mencari harga '{product_name}' di Shopee & Tokopedia...", expanded=True) as rs:
                st.write("🟠 Mengakses Shopee.co.id...")
                st.write("🟢 Mengakses Tokopedia.com...")
                st.write("📊 Menganalisis pricing kompetitor...")
                radar_data = fetch_competitor_prices(product_name)
                st.session_state.price_radar = radar_data
                if radar_data and "error" not in radar_data:
                    rs.update(label="✅ Data harga kompetitor berhasil dikumpulkan!", state="complete", expanded=False)
                else:
                    rs.update(label="⚠️ Pencarian selesai (data mungkin terbatas)", state="error", expanded=False)

        rd = st.session_state.get("price_radar")
        if rd:
            if "error" in rd:
                st.error(f"❌ {rd.get('error','Error tidak diketahui')}")
                if rd.get("raw"):
                    with st.expander("Raw response"):
                        st.code(rd["raw"])
            else:
                summary = rd.get("ringkasan", {})
                if summary:
                    st.markdown("### 📊 Ringkasan Harga Pasar")
                    sc1, sc2, sc3, sc4 = st.columns(4)
                    sc1.metric("💰 Terendah Online",   fmt_rp(summary.get("harga_terendah_online", 0)))
                    sc2.metric("💎 Tertinggi Online",  fmt_rp(summary.get("harga_tertinggi_online", 0)))
                    sc3.metric("📊 Rata-rata Online",  fmt_rp(summary.get("rata_rata_online", 0)))
                    sc4.metric("🎯 Rekomendasi Harga", fmt_rp(summary.get("rekomendasi_harga_kompetitif", 0)))
                    pos = summary.get("posisi_harga_ideal", "")
                    if pos:
                        st.info(f"💡 **Positioning:** {pos}")
                    if summary.get("catatan_pasar"):
                        st.write(f"**📝 Insight:** {summary['catatan_pasar']}")

                    # Bandingkan vs pricing tier
                    avg_online = summary.get("rata_rata_online", 0)
                    if avg_online > 0:
                        st.markdown("---")
                        st.markdown("#### 🆚 Rencana Harga Kamu vs Pasar")
                        tier_cols = st.columns(3)
                        for col, (lbl, tkey) in zip(tier_cols, [
                            ("💵 Murah", "cheap"), ("💰 Menengah", "medium"), ("💎 Premium", "premium")
                        ]):
                            tp = float(pricing.get(tkey, {}).get("price", 0))
                            if tp > 0 and avg_online > 0:
                                diff_pct = (tp - avg_online) / avg_online * 100
                                delta_s  = f"{diff_pct:+.1f}% vs pasar"
                            else:
                                delta_s = None
                            col.metric(lbl, fmt_rp(tp), delta=delta_s)

                # Shopee & Tokopedia listings
                shopee_l = rd.get("shopee", [])
                tokped_l = rd.get("tokopedia", [])
                offline_l = rd.get("offline_estimasi", [])

                st.markdown("---")
                lc, rc = st.columns(2)

                with lc:
                    st.markdown("### 🟠 Shopee")
                    for item in shopee_l:
                        price = item.get("harga", 0)
                        st.markdown(
                            f'<div style="background:#fff7ed;border:1px solid #fed7aa;border-radius:10px;'
                            f'padding:12px;margin-bottom:8px;">'
                            f'<div style="font-weight:700;">{item.get("nama_produk","Produk")}</div>'
                            f'<div style="font-size:1.1rem;color:#ea580c;font-weight:800;">{fmt_rp(price)}</div>'
                            f'<div style="font-size:.78rem;color:#6b7280;">'
                            f'⭐ {item.get("rating","?")} | {item.get("terjual","?")} | '
                            f'🏪 {item.get("nama_toko","?")} | 📍 {item.get("lokasi_toko","?")}'
                            f'</div></div>',
                            unsafe_allow_html=True,
                        )
                    if not shopee_l:
                        st.info("Data Shopee tidak tersedia.")

                with rc:
                    st.markdown("### 🟢 Tokopedia")
                    for item in tokped_l:
                        price = item.get("harga", 0)
                        st.markdown(
                            f'<div style="background:#f0fdf4;border:1px solid #bbf7d0;border-radius:10px;'
                            f'padding:12px;margin-bottom:8px;">'
                            f'<div style="font-weight:700;">{item.get("nama_produk","Produk")}</div>'
                            f'<div style="font-size:1.1rem;color:#16a34a;font-weight:800;">{fmt_rp(price)}</div>'
                            f'<div style="font-size:.78rem;color:#6b7280;">'
                            f'⭐ {item.get("rating","?")} | {item.get("terjual","?")} | '
                            f'🏪 {item.get("nama_toko","?")} | 📍 {item.get("lokasi_toko","?")}'
                            f'</div></div>',
                            unsafe_allow_html=True,
                        )
                    if not tokped_l:
                        st.info("Data Tokopedia tidak tersedia.")

                if offline_l:
                    st.markdown("---")
                    st.markdown("### 🏪 Estimasi Harga Offline")
                    off_cols = st.columns(len(offline_l) or 1)
                    for col, off in zip(off_cols, offline_l):
                        col.metric(
                            off.get("channel", "Offline"),
                            f"{fmt_rp(off.get('harga_min',0))} – {fmt_rp(off.get('harga_max',0))}",
                        )
                        col.caption(off.get("catatan", ""))
        else:
            st.info("👆 Klik tombol di atas untuk mencari harga kompetitor real-time dari Shopee & Tokopedia.")

    # IDE 4 — SUPPLIER FINDER
    with mi_tab2:
        st.subheader("🏭 Supplier Finder — Bahan Baku Terbaik di Marketplace Indonesia")
        st.caption(
            "Cari supplier nyata di Tokopedia, Shopee, dan Indotrading, "
            "lalu bandingkan harganya vs estimasi COGS dari AI."
        )
        col_btn2, col_info2 = st.columns([2, 3])
        with col_btn2:
            run_supplier = st.button(
                "🏭 Cari Supplier Sekarang",
                key="btn_supplier",
                type="primary",
                use_container_width=True,
            )
        with col_info2:
            st.markdown(
                f'<span class="badge-web">🌐 REAL-TIME</span>'
                f"&nbsp; Engine: `{WEB_SEARCH_MODEL}` | Biaya ~Rp 0,02/pencarian",
                unsafe_allow_html=True,
            )
            if ingredients:
                st.caption(f"Akan mencari supplier untuk {len(ingredients[:7])} bahan baku dari analisis kamu")

        if run_supplier:
            with st.status("🏭 Mencari supplier bahan baku di marketplace Indonesia...", expanded=True) as ss:
                st.write("🔍 Mengakses Tokopedia...")
                st.write("🔍 Mengakses Shopee...")
                st.write("🔍 Mengakses Indotrading & grosir online...")
                st.write("📊 Membandingkan harga vs estimasi AI...")
                sup_data = fetch_supplier_data(product_name, ingredients)
                st.session_state.supplier_data = sup_data
                if sup_data and "error" not in sup_data:
                    ss.update(label="✅ Data supplier berhasil dikumpulkan!", state="complete", expanded=False)
                else:
                    ss.update(label="⚠️ Pencarian selesai (data mungkin terbatas)", state="error", expanded=False)

        sd = st.session_state.get("supplier_data")
        if sd:
            if "error" in sd:
                st.error(f"❌ {sd.get('error','Error tidak diketahui')}")
                if sd.get("raw"):
                    with st.expander("Raw response"):
                        st.code(sd["raw"])
            else:
                # COGS comparison banner
                total_ai  = sd.get("total_cogs_ai", 0)
                total_sup = sd.get("total_cogs_supplier_real", 0)
                saving    = sd.get("penghematan_potensial", 0)
                if total_ai > 0 and total_sup > 0:
                    st.markdown("### 💰 Perbandingan COGS: AI Estimate vs Supplier Nyata")
                    bc1, bc2, bc3 = st.columns(3)
                    bc1.metric("🤖 Estimasi AI", fmt_rp(total_ai))
                    bc2.metric(
                        "🌐 Harga Supplier Real", fmt_rp(total_sup),
                        delta=f"{fmt_rp(abs(total_sup - total_ai))} {'lebih murah' if total_sup < total_ai else 'lebih mahal'}"
                    )
                    bc3.metric("💵 Potensi Penghematan", fmt_rp(abs(saving)))
                    saving_pct = (saving / total_ai * 100) if total_ai > 0 else 0
                    if saving > 0:
                        st.success(
                            f"✅ Sourcing yang tepat bisa hemat **{fmt_rp(saving)}/unit** "
                            f"({saving_pct:.1f}%) vs estimasi AI!"
                        )
                    else:
                        st.info("ℹ️ Estimasi AI sudah akurat. Coba negosiasi volume/MOQ untuk harga lebih baik.")

                # Supplier cards
                suppliers = sd.get("suppliers", [])
                if suppliers:
                    st.markdown("---")
                    st.markdown("### 🏪 Supplier Ditemukan")
                    bahan_groups = {}
                    for sup in suppliers:
                        bahan_groups.setdefault(sup.get("bahan", "Bahan Lain"), []).append(sup)

                    for bahan, sups in bahan_groups.items():
                        st.markdown(f"#### 🥬 {bahan}")
                        sup_cols = st.columns(min(len(sups), 3))
                        plat_style = {
                            "Tokopedia":   ("#f0fdf4", "#16a34a", "🟢"),
                            "Shopee":      ("#fff7ed", "#ea580c", "🟠"),
                            "Indotrading": ("#eff6ff", "#1d4ed8", "🔵"),
                        }
                        for col, sup in zip(sup_cols, sups[:3]):
                            bg, fg, ico = plat_style.get(sup.get("platform",""), ("#f9fafb","#374151","⚫"))
                            rating = sup.get("rating_toko", 0)
                            stars  = "⭐" * int(rating) if rating else "—"
                            col.markdown(
                                f'<div style="background:{bg};border:1px solid #e5e7eb;border-radius:12px;padding:14px;">'
                                f'<div style="font-size:.72rem;color:{fg};font-weight:700;">{ico} {sup.get("platform","")}</div>'
                                f'<div style="font-weight:700;margin:4px 0;">{sup.get("nama_toko","")}</div>'
                                f'<div style="font-size:1.1rem;font-weight:800;color:{fg};">'
                                f'{fmt_rp(sup.get("harga_real",0))}'
                                f'<span style="font-size:.8rem;font-weight:400;color:#6b7280;"> / {sup.get("satuan","unit")}</span></div>'
                                f'<div style="font-size:.78rem;color:#6b7280;margin-top:6px;">'
                                f'{stars} {rating} | MOQ: {sup.get("moq","1 pcs")}<br>'
                                f'📍 {sup.get("lokasi_toko","?")} | 🚚 {fmt_rp(sup.get("estimasi_ongkir_jabodetabek",0))}</div>'
                                f'<div style="font-size:.77rem;color:#374151;margin-top:8px;border-top:1px solid #e5e7eb;padding-top:6px;">'
                                f'{sup.get("catatan","")}</div></div>',
                                unsafe_allow_html=True,
                            )

                # Comparison table
                comparisons = sd.get("perbandingan_cogs", [])
                if comparisons:
                    st.markdown("---")
                    st.markdown("### 📊 Tabel Perbandingan Harga per Bahan")
                    th = st.columns([3, 2, 2, 2, 3])
                    for h, l in zip(th, ["🥬 Bahan", "🤖 Est. AI", "🌐 Supplier Real", "💰 Selisih", "💡 Rekomendasi"]):
                        h.markdown(f"**{l}**")
                    st.markdown('<hr style="margin:4px 0">', unsafe_allow_html=True)
                    for comp in comparisons:
                        diff = comp.get("selisih", 0)
                        pct  = comp.get("selisih_persen", 0)
                        dc   = "#16a34a" if diff > 0 else "#dc2626"
                        dlbl = f"Hemat {fmt_rp(abs(diff))} ({abs(pct):.1f}%)" if diff > 0 else f"Lebih mahal {fmt_rp(abs(diff))}"
                        row  = st.columns([3, 2, 2, 2, 3])
                        row[0].write(comp.get("bahan","—"))
                        row[1].write(fmt_rp(comp.get("harga_estimasi_ai",0)))
                        row[2].write(fmt_rp(comp.get("harga_supplier_terbaik",0)))
                        row[3].markdown(f'<span style="color:{dc};font-weight:600;">{dlbl}</span>', unsafe_allow_html=True)
                        row[4].write(comp.get("rekomendasi","—"))

                # Tips & warning
                tips_p  = sd.get("tips_procurement", [])
                warning = sd.get("warning", "")
                if tips_p or warning:
                    st.markdown("---")
                    tw1, tw2 = st.columns(2)
                    with tw1:
                        if tips_p:
                            st.markdown("### 💡 Tips Procurement")
                            for tip in tips_p:
                                st.write(f"• {tip}")
                    with tw2:
                        if warning:
                            st.warning(f"⚠️ **Perhatikan:** {warning}")
        else:
            st.info("👆 Klik tombol di atas untuk mencari supplier bahan baku dari marketplace Indonesia.")


# ============================================================
# IDE 2 — CASH FLOW SURVIVAL RUNWAY
# IDE 5 — WEEKLY BUSINESS HEALTH MONITOR
# ============================================================

st.markdown("---")
st.markdown("## 💸 Cash Flow & Business Health")
st.caption(
    "**IDE 2:** Hitung berapa bulan uangmu bertahan sebelum habis (survival runway). "
    "**IDE 5:** Pantau kesehatan bisnis mingguan — bandingkan penjualan aktual vs proyeksi AI."
)

cf_tab1, cf_tab2 = st.tabs([
    "💸 Cash Flow Survival Runway",
    "📅 Weekly Health Monitor",
])

# ─────────────────────────────────────────────
# IDE 2 — CASH FLOW RUNWAY
# ─────────────────────────────────────────────
with cf_tab1:
    st.subheader("💸 Cash Flow Survival Runway Calculator")
    st.caption(
        "70% UMKM gagal bukan karena produk jelek, tapi karena **kehabisan cash sebelum break-even**. "
        "Simulasi ini menunjukkan kapan itu terjadi — dan bagaimana menghindarinya."
    )

    # Pre-fill from AI analysis where possible
    ai_medium_price  = float(pricing.get("medium",  {}).get("price",  0))
    ai_medium_margin = float(pricing.get("medium",  {}).get("profit_margin", 40))
    ai_modal_min     = float(data.get("modal_awal", {}).get("minimum", 0))
    ai_modal_rec     = float(data.get("modal_awal", {}).get("recommended", 0))
    ai_fixed_total   = sum(float(fc.get("amount", 0)) for fc in data.get("fixed_costs", []))
    ai_cogs_unit     = ai_medium_price * (1 - ai_medium_margin / 100) if ai_medium_price > 0 else 0

    st.markdown("#### ⚙️ Parameter (sudah diisi dari analisis AI — bisa diubah)")

    rw1, rw2 = st.columns(2)
    with rw1:
        modal_input = st.number_input(
            "💰 Modal Awal yang Dimiliki (Rp)",
            value=int(ai_modal_rec) if ai_modal_rec > 0 else 5_000_000,
            min_value=0, step=500_000,
            help="Total uang yang siap kamu investasikan"
        )
        fixed_cost_mo = st.number_input(
            "🏢 Fixed Cost per Bulan (Rp)",
            value=int(ai_fixed_total) if ai_fixed_total > 0 else 2_000_000,
            min_value=0, step=100_000,
            help="Sewa, gaji, listrik, dll — biaya yang tetap meski tidak jualan"
        )
        price_unit = st.number_input(
            "🏷️ Harga Jual per Unit (Rp)",
            value=int(ai_medium_price) if ai_medium_price > 0 else 20_000,
            min_value=0, step=1_000,
            help="Harga jual rata-rata produk kamu"
        )

    with rw2:
        cogs_unit = st.number_input(
            "📦 COGS per Unit (Rp)",
            value=int(ai_cogs_unit) if ai_cogs_unit > 0 else 10_000,
            min_value=0, step=500,
            help="Total biaya bahan baku + produksi per unit"
        )
        units_day = st.number_input(
            "📊 Target Penjualan per Hari (unit)",
            value=10, min_value=0, step=5,
            help="Berapa unit yang kamu rencanakan jual per hari"
        )
        burn_reserve = st.slider(
            "🛡️ Cadangan Darurat (% dari modal)",
            min_value=0, max_value=40, value=20,
            help="Berapa persen modal yang disimpan sebagai cadangan darurat"
        )

    # ── Kalkulasi ──
    margin_unit     = price_unit - cogs_unit
    revenue_daily   = price_unit  * units_day
    cogs_daily      = cogs_unit   * units_day
    fixed_daily     = fixed_cost_mo / 30
    net_daily       = revenue_daily - cogs_daily - fixed_daily
    net_monthly     = net_daily * 30
    reserve_amount  = modal_input * burn_reserve / 100
    deployable_cash = modal_input - reserve_amount

    # Break-even units/day
    if margin_unit > 0:
        bep_units_day = fixed_daily / margin_unit
    else:
        bep_units_day = float("inf")

    st.markdown("---")
    st.markdown("#### 📊 Hasil Simulasi")

    # Metrics row
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("📈 Profit Bersih/Bulan", fmt_rp(net_monthly),
              delta="Surplus" if net_monthly > 0 else "Defisit")
    m2.metric("💰 Cash Bisa Dipakai", fmt_rp(deployable_cash),
              delta=f"Reserve {fmt_rp(reserve_amount)} terkunci")
    m3.metric("⚖️ Break-Even/Hari", f"{bep_units_day:.0f} unit",
              delta=f"Kamu plan {units_day} unit/hari")
    m4.metric("📉 Burn Rate/Bulan",
              fmt_rp(abs(min(net_monthly, 0))),
              delta="Aman" if net_monthly >= 0 else "Sedang burn cash")

    st.markdown("---")

    # ── Runway projection per scenario ──
    st.markdown("#### 🗓️ Runway per Skenario Penjualan")

    scenarios = [
        ("🔴 Skenario Buruk",    int(units_day * 0.30), "#fee2e2", "#dc2626"),
        ("🟡 Skenario Sedang",   int(units_day * 0.60), "#fef9c3", "#d97706"),
        ("🟢 Skenario Rencana",  int(units_day),        "#dcfce7", "#16a34a"),
        ("🚀 Skenario Optimis",  int(units_day * 1.50), "#dbeafe", "#1d4ed8"),
    ]

    for label, u_day, bg, fg in scenarios:
        r_net_daily   = (price_unit - cogs_unit) * u_day - fixed_daily
        r_net_monthly = r_net_daily * 30
        if r_net_daily >= 0:
            runway_label = "♾️ Tidak habis (profitable)"
            runway_months = None
        else:
            burn_mo       = abs(r_net_monthly)
            runway_months = deployable_cash / burn_mo if burn_mo > 0 else None
            runway_label  = f"⏳ Cash habis dalam ~{runway_months:.1f} bulan" if runway_months else "—"

        # Visual bar
        if runway_months and runway_months <= 12:
            bar_pct   = int(runway_months / 12 * 100)
            bar_color = fg
        else:
            bar_pct   = 100
            bar_color = "#16a34a"

        st.markdown(
            f'''<div style="background:{bg};border:1px solid {fg}33;border-radius:12px;
            padding:14px 18px;margin-bottom:10px;">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <div>
                <span style="font-weight:700;color:{fg};">{label}</span>
                <span style="color:#6b7280;font-size:.85rem;margin-left:8px;">
                  ({u_day} unit/hari | {fmt_rp(r_net_monthly)}/bln)</span>
              </div>
              <span style="font-weight:700;color:{fg};">{runway_label}</span>
            </div>
            <div style="background:#e5e7eb;border-radius:99px;height:6px;margin-top:8px;">
              <div style="background:{bar_color};width:{bar_pct}%;height:6px;border-radius:99px;"></div>
            </div>
            </div>''',
            unsafe_allow_html=True,
        )

    # Break-even callout
    st.markdown("---")
    if net_monthly >= 0:
        st.success(
            f"✅ **Dengan {units_day} unit/hari, kamu sudah PROFITABLE!** "
            f"Profit bersih: **{fmt_rp(net_monthly)}/bulan**. "
            f"Break-even hanya butuh **{bep_units_day:.0f} unit/hari**."
        )
    elif bep_units_day != float("inf"):
        gap = bep_units_day - units_day
        st.warning(
            f"⚠️ **Belum break-even.** Kamu perlu tambah **{gap:.0f} unit/hari lagi** "
            f"(dari {units_day} → {bep_units_day:.0f} unit/hari) untuk mulai profit. "
            f"Dengan modal {fmt_rp(modal_input)}, cash bisa bertahan "
            f"**~{deployable_cash / abs(net_monthly):.1f} bulan** di pace sekarang."
        )
    else:
        st.error("❌ Harga jual ≤ COGS. Kamu rugi per unit — cek kembali harga dan COGS.")

    # Monthly cash projection table
    if net_monthly != 0 and bep_units_day != float("inf"):
        with st.expander("📋 Proyeksi Cash Flow 12 Bulan"):
            cash_now = deployable_cash
            hdr      = st.columns([1, 2, 2, 2])
            for h, l in zip(hdr, ["Bulan", "Cash Awal", "Net Cashflow", "Cash Akhir"]):
                h.markdown(f"**{l}**")
            st.markdown('<hr style="margin:4px 0">', unsafe_allow_html=True)

            for mo in range(1, 13):
                cash_end = cash_now + net_monthly
                c_color  = "#16a34a" if cash_end > 0 else "#dc2626"
                row      = st.columns([1, 2, 2, 2])
                row[0].write(f"Bulan {mo}")
                row[1].write(fmt_rp(cash_now))
                row[2].write(fmt_rp(net_monthly))
                row[3].markdown(
                    f'<span style="color:{c_color};font-weight:600;">{fmt_rp(cash_end)}</span>',
                    unsafe_allow_html=True,
                )
                if cash_end <= 0:
                    st.error(f"🚨 Cash habis di Bulan {mo}!")
                    break
                cash_now = cash_end

# ─────────────────────────────────────────────
# IDE 5 — WEEKLY HEALTH MONITOR
# ─────────────────────────────────────────────
with cf_tab2:
    st.subheader("📅 Weekly Business Health Monitor")
    st.caption(
        "Input penjualan aktual tiap minggu → app bandingkan vs proyeksi AI → "
        "deteksi dini apakah bisnis on-track, perlu tindakan, atau menuju krisis."
    )

    # Session state for weekly data
    if "weekly_sales" not in st.session_state:
        st.session_state.weekly_sales = []

    # Target per week from analysis (medium tier)
    ai_price_week   = float(pricing.get("medium", {}).get("price", 0))
    ai_margin_week  = float(pricing.get("medium", {}).get("profit_margin", 40))

    # Input form
    st.markdown("#### ➕ Input Penjualan Minggu Ini")
    wk1, wk2, wk3 = st.columns(3)
    with wk1:
        week_num   = st.number_input("Minggu ke-", min_value=1, max_value=52, value=len(st.session_state.weekly_sales) + 1)
    with wk2:
        actual_rev = st.number_input("Omzet Aktual (Rp)", min_value=0, step=100_000, value=0)
    with wk3:
        actual_u   = st.number_input("Unit Terjual", min_value=0, step=10, value=0)

    wk4, wk5 = st.columns(2)
    with wk4:
        catatan_w = st.text_input("Catatan (opsional)", placeholder="Misal: ada promo, cuaca buruk, dll")
    with wk5:
        st.markdown("<br>", unsafe_allow_html=True)
        add_week = st.button("➕ Tambah Data Minggu Ini", use_container_width=True)

    if add_week:
        if actual_rev > 0 or actual_u > 0:
            # Target: price × 7 days × units/day (from scenario planner or default 10)
            target_units_week = 10 * 7  # default
            target_rev_week   = ai_price_week * target_units_week if ai_price_week > 0 else actual_rev * 1.2

            st.session_state.weekly_sales.append({
                "minggu":        week_num,
                "omzet_aktual":  actual_rev,
                "unit_aktual":   actual_u,
                "target_omzet":  target_rev_week,
                "catatan":       catatan_w,
                "timestamp":     datetime.now().strftime("%d/%m/%Y"),
            })
            st.success(f"✅ Data Minggu {week_num} ditambahkan!")
            st.rerun()
        else:
            st.error("Masukkan omzet atau unit terjual terlebih dahulu.")

    if st.session_state.weekly_sales:
        # ── Summary metrics ──
        weeks    = st.session_state.weekly_sales
        total_rv = sum(w["omzet_aktual"]  for w in weeks)
        total_u  = sum(w["unit_aktual"]   for w in weeks)
        total_tg = sum(w["target_omzet"]  for w in weeks)
        avg_ach  = (total_rv / total_tg * 100) if total_tg > 0 else 0
        est_profit = total_rv * ai_margin_week / 100

        st.markdown("---")
        st.markdown("#### 📊 Ringkasan Performa")
        sm1, sm2, sm3, sm4 = st.columns(4)
        sm1.metric("💰 Total Omzet",       fmt_rp(total_rv))
        sm2.metric("📦 Total Unit Terjual", f"{total_u:,}")
        sm3.metric("🎯 Pencapaian Target",  f"{avg_ach:.1f}%",
                   delta="On track" if avg_ach >= 80 else "Di bawah target")
        sm4.metric("💵 Est. Profit Bersih", fmt_rp(est_profit))

        # ── Status assessment ──
        if avg_ach >= 100:
            status_color, status_emoji, status_msg = "#dcfce7", "🚀", "EXCELLENT — Melebihi target! Pertimbangkan ekspansi."
        elif avg_ach >= 80:
            status_color, status_emoji, status_msg = "#dbeafe", "✅", "ON TRACK — Performa sesuai proyeksi, pertahankan!"
        elif avg_ach >= 60:
            status_color, status_emoji, status_msg = "#fef9c3", "⚠️", "PERLU PERHATIAN — Di bawah target 20-40%. Review strategi marketing."
        else:
            status_color, status_emoji, status_msg = "#fee2e2", "🚨", "KRITIS — Di bawah target >40%. Perlu tindakan segera."

        st.markdown(
            f'<div style="background:{status_color};padding:14px 18px;border-radius:12px;'
            f'font-weight:700;font-size:1rem;margin:8px 0;">{status_emoji} {status_msg}</div>',
            unsafe_allow_html=True,
        )

        # ── Weekly performance visual ──
        st.markdown("---")
        st.markdown("#### 📈 Performa per Minggu")

        for w in weeks:
            ach_pct = (w["omzet_aktual"] / w["target_omzet"] * 100) if w["target_omzet"] > 0 else 0
            bar_w   = min(int(ach_pct), 100)
            bar_c   = "#16a34a" if ach_pct >= 80 else "#f59e0b" if ach_pct >= 60 else "#ef4444"
            ach_txt = f"{ach_pct:.0f}%"

            wr1, wr2 = st.columns([4, 2])
            with wr1:
                st.markdown(
                    f'<div style="margin-bottom:12px;">' +
                    f'<div style="display:flex;justify-content:space-between;font-size:.85rem;margin-bottom:4px;">' +
                    f'<span><b>Minggu {w["minggu"]}</b> <span style="color:#6b7280;">({w["timestamp"]})</span></span>' +
                    f'<span style="color:{bar_c};font-weight:700;">{ach_txt} dari target | {fmt_rp(w["omzet_aktual"])}</span>' +
                    f'</div>' +
                    f'<div style="background:#e5e7eb;border-radius:99px;height:10px;">' +
                    f'<div style="background:{bar_c};width:{bar_w}%;height:10px;border-radius:99px;"></div>' +
                    f'</div>' +
                    (f'<div style="font-size:.75rem;color:#6b7280;margin-top:3px;">📝 {w["catatan"]}</div>' if w.get("catatan") else '') +
                    f'</div>',
                    unsafe_allow_html=True,
                )
            with wr2:
                st.caption(f"Target: {fmt_rp(w['target_omzet'])}")
                st.caption(f"Unit: {w['unit_aktual']:,}")

        # ── Trend detection ──
        if len(weeks) >= 3:
            recent_3   = [w["omzet_aktual"] for w in weeks[-3:]]
            trend_diff = recent_3[-1] - recent_3[0]
            trend_pct  = (trend_diff / recent_3[0] * 100) if recent_3[0] > 0 else 0

            st.markdown("---")
            st.markdown("#### 📉 Deteksi Tren (3 Minggu Terakhir)")
            if trend_pct > 10:
                st.success(f"📈 Tren **NAIK** {trend_pct:.1f}% — Pertahankan momentum!")
            elif trend_pct < -10:
                st.error(f"📉 Tren **TURUN** {abs(trend_pct):.1f}% — Perlu tindakan segera!")
            else:
                st.info(f"➡️ Tren **STABIL** ({trend_pct:+.1f}%) — Coba strategi baru untuk tumbuh.")

        # ── AI Health Recommendation ──
        st.markdown("---")
        if st.button("🤖 Minta Rekomendasi AI Berdasarkan Data Mingguan", use_container_width=True, key="btn_health_ai"):
            if st.session_state.provider == "gemini" or not st.session_state.api_key:
                st.warning("Butuh OpenRouter atau Gemini API key untuk fitur ini.")
            else:
                summary_ctx = {
                    "bisnis":          product_name,
                    "minggu_data":     len(weeks),
                    "total_omzet":     total_rv,
                    "pencapaian_pct":  round(avg_ach, 1),
                    "est_profit":      est_profit,
                    "tren":            f"{trend_pct:+.1f}%" if len(weeks) >= 3 else "Data belum cukup",
                    "catatan_terakhir": weeks[-1].get("catatan","") if weeks else "",
                }
                health_prompt = f"""Kamu konsultan bisnis Indonesia. Ini data mingguan bisnis "{product_name}":
{json.dumps(summary_ctx, ensure_ascii=False, indent=2)}

Berikan rekomendasi singkat (3-5 poin bullet) dalam Bahasa Indonesia:
1. Apakah performa ini normal untuk bisnis baru?
2. Apa 2-3 tindakan konkret yang paling penting minggu depan?
3. Ada red flag yang perlu diwaspadai?

Format: bullet point, langsung ke inti, spesifik dan actionable."""
                with st.spinner("🤔 AI menganalisis data performa kamu..."):
                    health_rec = generate_text(health_prompt, max_tokens=600)
                st.markdown("**💡 Rekomendasi AI:**")
                st.write(health_rec)

        # Clear data button
        st.markdown("---")
        if st.button("🗑️ Hapus Semua Data Mingguan", key="btn_clear_weekly"):
            st.session_state.weekly_sales = []
            st.rerun()

    else:
        st.info("👆 Mulai input data penjualan mingguan di atas untuk memantau kesehatan bisnis kamu secara real-time.")
        st.markdown("**Contoh penggunaan:**")
        st.markdown("""
- Setiap akhir minggu, input total omzet & unit yang terjual
- App akan otomatis bandingkan vs proyeksi AI
- Setelah 3 minggu, deteksi tren naik/turun otomatis
- Klik "Minta Rekomendasi AI" untuk advice berdasarkan data aktualmu
""")

# ============================================================
# EXPORT
# ============================================================



st.markdown("---")
ex1, ex2 = st.columns(2)

export_payload = {
    "product":         product_name,
    "timestamp":       datetime.now().isoformat(),
    "app_version":     APP_VERSION,
    "provider":        st.session_state.provider,
    "model":           st.session_state.get("or_model", "gemini"),
    "user_level":      user_level,
    "web_search_used": bool(any(evidence.values())),
    "analysis":        st.session_state.analysis_data,
    "search_evidence": {k: v[:500] for k, v in evidence.items() if v},
}

with ex1:
    st.download_button(
        "📥 Export JSON",
        data=json.dumps(export_payload, ensure_ascii=False, indent=2),
        file_name=f"analisis_{product_name.replace(' ','_')}_{datetime.now().strftime('%Y%m%d')}.json",
        mime="application/json",
        use_container_width=True,
    )

with ex2:
    report_lines = [
        f"LAPORAN ANALISIS BISNIS: {product_name.upper()}",
        f"Dibuat: {datetime.now().strftime('%d %B %Y %H:%M')}",
        f"Sumber data: {'Real-time web + AI' if any(evidence.values()) else 'AI Knowledge'}",
        "=" * 60,
        f"SKOR KELAYAKAN: {overall}/100 — Risiko: {vs.get('risk_level','')}",
        f"Verdict: {vs.get('verdict','')}",
        "",
        "ANALISIS PASAR",
        f"Harga rata-rata: {fmt_rp(market.get('average_market_price',0))}",
        f"Range: {fmt_rp(market.get('price_range_min',0))} – {fmt_rp(market.get('price_range_max',0))}",
        "",
        "STRATEGI HARGA",
    ]
    for tk, tl in [("cheap","Murah"),("medium","Menengah"),("premium","Premium")]:
        t = pricing.get(tk, {})
        report_lines.append(f"  {tl}: {fmt_rp(t.get('price',0))} | Margin {t.get('profit_margin',0)}%")
    modal = data.get("modal_awal", {})
    if modal:
        report_lines += [
            "",
            f"MODAL AWAL: Min {fmt_rp(modal.get('minimum',0))} | Rekomendasi {fmt_rp(modal.get('recommended',0))}"
        ]
    for risk in data.get("risks", []):
        report_lines.append(
            f"RISIKO [{risk.get('probability','?')}/{risk.get('impact','?')}]: "
            f"{risk.get('risk','')} → {risk.get('mitigation','')}"
        )

    st.download_button(
        "📄 Export Laporan Teks",
        data="\n".join(report_lines),
        file_name=f"laporan_{product_name.replace(' ','_')}_{datetime.now().strftime('%Y%m%d')}.txt",
        mime="text/plain",
        use_container_width=True,
    )

st.markdown(
    f"""<div style='text-align:center;color:#9ca3af;font-size:.78rem;margin-top:16px;'>
    💼 Personal Advisor {APP_VERSION} — Pasar Indonesia 🇮🇩 |
    Powered by <a href="https://openrouter.ai" style="color:#6b7280;">OpenRouter</a> + 400+ AI Models |
    Search engine: <code>{WEB_SEARCH_MODEL}</code>
    </div>""",
    unsafe_allow_html=True,
)