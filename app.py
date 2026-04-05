import streamlit as st
import google.generativeai as genai
import json
import re
from datetime import datetime

# ========================================
# 🔑 TARUH API KEY ANDA DI SINI
# ========================================
# Ganti 'YOUR_API_KEY_HERE' dengan API key Gemini Anda
# Contoh: GEMINI_API_KEY = "AIzaSyAbc123def456ghi789jkl012mno345pqr"

GEMINI_API_KEY = "YOUR_API_KEY_HERE"

# ========================================

# Configure page
st.set_page_config(
    page_title="Personal Advisor - Business Planning AI",
    page_icon="💼",
    layout="wide"
)

# Language configurations
LANGUAGES = {
    "🇮🇩 Indonesia": "id",
    "🇬🇧 English": "en"
}

TRANSLATIONS = {
    "id": {
        "title": "💼 Personal Advisor",
        "subtitle": "Asisten AI untuk Perencanaan Bisnis Anda",
        "api_key_label": "Masukkan Gemini API Key Anda",
        "api_key_help": "Dapatkan API key gratis di https://makersuite.google.com/app/apikey",
        "product_input": "Apa produk/bisnis yang ingin Anda jalankan?",
        "product_placeholder": "Contoh: Kopi susu kekinian, Baju thrift, Jasa desain grafis, dll",
        "analyze_button": "🚀 Analisis Bisnis Saya",
        "analyzing": "Sedang menganalisis bisnis Anda...",
        "ingredients_title": "📋 Bahan Baku & Estimasi Harga",
        "market_analysis": "📊 Analisis Harga Pasar",
        "pricing_strategy": "💰 Strategi Penetapan Harga",
        "profit_margin": "📈 Margin Keuntungan",
        "revenue_target": "🎯 Target Pendapatan",
        "sales_channel": "🏪 Rekomendasi Tempat Jualan",
        "marketing_tips": "📢 Tips Marketing",
        "consultation": "💬 Konsultasi AI",
        "ask_question": "Tanya sesuatu tentang bisnis Anda...",
        "pricing_tier": "Pilih Tier Harga",
        "cheap": "Murah",
        "medium": "Menengah",
        "premium": "Premium",
        "monthly_target": "Target Pendapatan per Bulan (Rp)",
        "calculate": "Hitung",
        "units_per_day": "Unit yang harus dijual per hari",
        "error_api": "Error: Masukkan API Key yang valid",
        "error_product": "Error: Masukkan nama produk/bisnis",
    },
    "en": {
        "title": "💼 Personal Advisor",
        "subtitle": "AI Assistant for Your Business Planning",
        "api_key_label": "Enter Your Gemini API Key",
        "api_key_help": "Get free API key at https://makersuite.google.com/app/apikey",
        "product_input": "What product/business do you want to start?",
        "product_placeholder": "Example: Coffee shop, Thrift clothing, Graphic design service, etc",
        "analyze_button": "🚀 Analyze My Business",
        "analyzing": "Analyzing your business...",
        "ingredients_title": "📋 Raw Materials & Price Estimate",
        "market_analysis": "📊 Market Price Analysis",
        "pricing_strategy": "💰 Pricing Strategy",
        "profit_margin": "📈 Profit Margin",
        "revenue_target": "🎯 Revenue Target",
        "sales_channel": "🏪 Sales Channel Recommendations",
        "marketing_tips": "📢 Marketing Tips",
        "consultation": "💬 AI Consultation",
        "ask_question": "Ask anything about your business...",
        "pricing_tier": "Select Price Tier",
        "cheap": "Budget",
        "medium": "Medium",
        "premium": "Premium",
        "monthly_target": "Monthly Revenue Target",
        "calculate": "Calculate",
        "units_per_day": "Units to sell per day",
        "error_api": "Error: Enter a valid API Key",
        "error_product": "Error: Enter product/business name",
    }
}

# Initialize session state
if 'language' not in st.session_state:
    st.session_state.language = 'id'
if 'analysis_data' not in st.session_state:
    st.session_state.analysis_data = None
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'ingredients' not in st.session_state:
    st.session_state.ingredients = []

def t(key):
    """Translation helper"""
    return TRANSLATIONS[st.session_state.language].get(key, key)

def init_gemini(api_key):
    """Initialize Gemini API"""
    try:
        genai.configure(api_key=api_key)
        
        # Daftar model yang akan dicoba (dari yang terbaru ke lama)
        model_names = [
            # Gemini 1.5 Flash (Recommended - Fast & Good)
            'models/gemini-1.5-flash-latest',
            'models/gemini-1.5-flash',
            'gemini-1.5-flash-latest',
            'gemini-1.5-flash',
            
            # Gemini 1.5 Flash dengan versi spesifik
            'models/gemini-1.5-flash-001',
            'gemini-1.5-flash-001',
            'models/gemini-1.5-flash-002',
            'gemini-1.5-flash-002',
            
            # Gemini 1.5 Pro (Slower but better quality)
            'models/gemini-1.5-pro-latest',
            'gemini-1.5-pro-latest',
            'models/gemini-1.5-pro',
            'gemini-1.5-pro',
            
            # Gemini Pro (Legacy)
            'models/gemini-pro',
            'gemini-pro',
            
            # Gemini 2.0 (Experimental)
            'models/gemini-2.0-flash-exp',
            'gemini-2.0-flash-exp'
        ]
        
        last_error = None
        
        # Coba setiap model sampai ada yang berhasil
        for model_name in model_names:
            try:
                model = genai.GenerativeModel(model_name)
                # Test dengan generate simple content
                test_response = model.generate_content("Hello")
                
                # Jika berhasil, tampilkan pesan sukses
                st.success(f"✅ Berhasil terhubung dengan model: **{model_name}**")
                return model
                
            except Exception as e:
                last_error = str(e)
                continue
        
        # Jika semua model gagal
        st.error("❌ Tidak dapat terhubung dengan model Gemini manapun")
        st.error(f"Error terakhir: {last_error}")
        
        with st.expander("🔍 Troubleshooting"):
            st.write("**Kemungkinan masalah:**")
            st.write("1. API key tidak valid atau expired")
            st.write("2. API belum diaktifkan di Google Cloud Console")
            st.write("3. Region Anda tidak support Gemini API")
            st.write("4. Quota API sudah habis")
            st.write("")
            st.write("**Solusi:**")
            st.write("1. Generate API key baru: https://aistudio.google.com/app/apikey")
            st.write("2. Enable Generative Language API di: https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com")
            st.write("3. Cek quota di: https://console.cloud.google.com/")
        
        return None
        
    except Exception as e:
        st.error(f"❌ Error initializing Gemini API: {str(e)}")
        st.info("💡 Tip: Pastikan API key Anda benar dan sudah diaktifkan")
        return None

def analyze_business(model, product_name, language):
    """Analyze business using Gemini"""
    prompt = f"""
    Analyze the following business idea comprehensively: {product_name}
    
    Provide analysis in {language} language (Indonesia if 'id', English if 'en') with the following structure in JSON format:
    
    {{
        "ingredients": [
            {{"name": "ingredient name", "quantity": "amount needed", "price": "estimated price", "unit": "unit measurement"}}
        ],
        "market_analysis": {{
            "average_market_price": "price range",
            "competitors": ["list of competitors"],
            "market_demand": "high/medium/low with explanation"
        }},
        "pricing_tiers": {{
            "cheap": {{"price": "amount", "target_market": "description", "profit_margin": "percentage"}},
            "medium": {{"price": "amount", "target_market": "description", "profit_margin": "percentage"}},
            "premium": {{"price": "amount", "target_market": "description", "profit_margin": "percentage"}}
        }},
        "sales_channels": [
            {{"channel": "channel name", "pros": ["advantages"], "cons": ["disadvantages"], "tips": "specific tips"}}
        ],
        "marketing_tips": [
            {{"strategy": "strategy name", "description": "detailed description", "cost": "low/medium/high"}}
        ]
    }}
    
    Make sure all prices are realistic and based on current market conditions. Use Indonesian Rupiah (Rp) for currency.
    """
    
    try:
        response = model.generate_content(prompt)
        text = response.text
        
        # Extract JSON from markdown code blocks if present
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_match:
            text = json_match.group(1)
        
        return json.loads(text)
    except Exception as e:
        st.error(f"Error during analysis: {str(e)}")
        return None

def ask_consultation(model, question, product_name, context, language):
    """Ask consultation question to AI"""
    lang_text = "Indonesia" if language == "id" else "English"
    prompt = f"""
    You are a business consultant helping with a {product_name} business.
    
    Business context: {json.dumps(context)}
    
    User question: {question}
    
    Provide a helpful, practical answer in {lang_text}. Be specific and actionable.
    """
    
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"Error: {str(e)}"

# UI Layout
col1, col2 = st.columns([3, 1])

with col1:
    st.title(t("title"))
    st.markdown(f"### {t('subtitle')}")

with col2:
    selected_lang = st.selectbox(
        "🌐 Language",
        options=list(LANGUAGES.keys()),
        index=0 if st.session_state.language == 'id' else 1
    )
    st.session_state.language = LANGUAGES[selected_lang]

# API Key input - Cek apakah sudah di-set di kode
if GEMINI_API_KEY != "YOUR_API_KEY_HERE":
    # Jika API key sudah di-set di kode, gunakan itu
    api_key = GEMINI_API_KEY
    st.success("✅ API Key sudah terkonfigurasi!" if st.session_state.language == 'id' else "✅ API Key configured!")
else:
    # Jika belum, tampilkan input field
    api_key = st.text_input(
        t("api_key_label"),
        type="password",
        help=t("api_key_help")
    )

if api_key and api_key != "YOUR_API_KEY_HERE":
    model = init_gemini(api_key)
    
    if model:
        # Product input
        product_name = st.text_input(
            t("product_input"),
            placeholder=t("product_placeholder")
        )
        
        if st.button(t("analyze_button"), type="primary"):
            if product_name:
                with st.spinner(t("analyzing")):
                    analysis = analyze_business(model, product_name, st.session_state.language)
                    if analysis:
                        st.session_state.analysis_data = analysis
                        st.session_state.ingredients = analysis.get('ingredients', [])
                        st.success("✅ Analisis selesai!" if st.session_state.language == 'id' else "✅ Analysis complete!")
            else:
                st.error(t("error_product"))
        
        # Display analysis results
        if st.session_state.analysis_data:
            data = st.session_state.analysis_data
            
            # Tabs for different sections
            tab1, tab2, tab3, tab4, tab5 = st.tabs([
                t("ingredients_title"),
                t("pricing_strategy"),
                t("revenue_target"),
                t("sales_channel"),
                t("consultation")
            ])
            
            with tab1:
                st.subheader(t("ingredients_title"))
                
                # Display ingredients in editable table
                if st.session_state.ingredients:
                    for idx, ing in enumerate(st.session_state.ingredients):
                        col1, col2, col3, col4 = st.columns([3, 2, 2, 2])
                        with col1:
                            st.text_input("Nama" if st.session_state.language == 'id' else "Name", 
                                        value=ing['name'], key=f"name_{idx}", disabled=True)
                        with col2:
                            st.text_input("Jumlah" if st.session_state.language == 'id' else "Quantity", 
                                        value=ing['quantity'], key=f"qty_{idx}")
                        with col3:
                            st.text_input("Harga" if st.session_state.language == 'id' else "Price", 
                                        value=ing['price'], key=f"price_{idx}")
                        with col4:
                            st.text_input("Unit", value=ing['unit'], key=f"unit_{idx}", disabled=True)
                
                # Market Analysis
                st.subheader(t("market_analysis"))
                market = data.get('market_analysis', {})
                st.write(f"**Harga Pasar:** {market.get('average_market_price', 'N/A')}")
                st.write(f"**Permintaan Pasar:** {market.get('market_demand', 'N/A')}")
                if market.get('competitors'):
                    st.write("**Kompetitor:**")
                    for comp in market['competitors']:
                        st.write(f"- {comp}")
            
            with tab2:
                st.subheader(t("pricing_strategy"))
                
                pricing = data.get('pricing_tiers', {})
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.markdown(f"### 💵 {t('cheap')}")
                    cheap = pricing.get('cheap', {})
                    st.metric("Harga" if st.session_state.language == 'id' else "Price", 
                            cheap.get('price', 'N/A'))
                    st.write(f"**Target:** {cheap.get('target_market', 'N/A')}")
                    st.write(f"**Margin:** {cheap.get('profit_margin', 'N/A')}")
                
                with col2:
                    st.markdown(f"### 💰 {t('medium')}")
                    medium = pricing.get('medium', {})
                    st.metric("Harga" if st.session_state.language == 'id' else "Price", 
                            medium.get('price', 'N/A'))
                    st.write(f"**Target:** {medium.get('target_market', 'N/A')}")
                    st.write(f"**Margin:** {medium.get('profit_margin', 'N/A')}")
                
                with col3:
                    st.markdown(f"### 💎 {t('premium')}")
                    premium = pricing.get('premium', {})
                    st.metric("Harga" if st.session_state.language == 'id' else "Price", 
                            premium.get('price', 'N/A'))
                    st.write(f"**Target:** {premium.get('target_market', 'N/A')}")
                    st.write(f"**Margin:** {premium.get('profit_margin', 'N/A')}")
            
            with tab3:
                st.subheader(t("revenue_target"))
                
                selected_tier = st.selectbox(
                    t("pricing_tier"),
                    options=[t("cheap"), t("medium"), t("premium")]
                )
                
                monthly_target = st.number_input(
                    t("monthly_target"),
                    min_value=0,
                    value=10000000 if st.session_state.language == 'id' else 1000,
                    step=100000 if st.session_state.language == 'id' else 100
                )
                
                if st.button(t("calculate")):
                    tier_map = {
                        t("cheap"): "cheap",
                        t("medium"): "medium",
                        t("premium"): "premium"
                    }
                    
                    tier_key = tier_map[selected_tier]
                    price_str = pricing.get(tier_key, {}).get('price', '0')
                    
                    # Extract number from price string
                    price = int(re.sub(r'[^\d]', '', price_str)) if price_str else 0
                    
                    if price > 0:
                        units_per_month = monthly_target / price
                        units_per_day = units_per_month / 30
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            st.metric(
                                "Unit per Bulan" if st.session_state.language == 'id' else "Units per Month",
                                f"{units_per_month:.0f}"
                            )
                        with col2:
                            st.metric(
                                t("units_per_day"),
                                f"{units_per_day:.0f}"
                            )
                        
                        # Visual breakdown
                        st.info(
                            f"💡 Untuk mencapai target Rp {monthly_target:,}, Anda perlu menjual **{units_per_day:.0f} unit per hari** dengan harga {price_str}."
                            if st.session_state.language == 'id' else
                            f"💡 To reach target of {monthly_target:,}, you need to sell **{units_per_day:.0f} units per day** at {price_str}."
                        )
            
            with tab4:
                st.subheader(t("sales_channel"))
                
                channels = data.get('sales_channels', [])
                for channel in channels:
                    with st.expander(f"🏪 {channel.get('channel', 'N/A')}"):
                        st.write("**Kelebihan:**" if st.session_state.language == 'id' else "**Pros:**")
                        for pro in channel.get('pros', []):
                            st.write(f"✅ {pro}")
                        
                        st.write("**Kekurangan:**" if st.session_state.language == 'id' else "**Cons:**")
                        for con in channel.get('cons', []):
                            st.write(f"⚠️ {con}")
                        
                        st.write(f"**Tips:** {channel.get('tips', 'N/A')}")
                
                st.subheader(t("marketing_tips"))
                marketing = data.get('marketing_tips', [])
                for tip in marketing:
                    st.write(f"**{tip.get('strategy', 'N/A')}** ({tip.get('cost', 'N/A')} cost)")
                    st.write(tip.get('description', 'N/A'))
                    st.write("---")
            
            with tab5:
                st.subheader(t("consultation"))
                
                # Display chat history
                for chat in st.session_state.chat_history:
                    with st.chat_message("user"):
                        st.write(chat['question'])
                    with st.chat_message("assistant"):
                        st.write(chat['answer'])
                
                # Chat input
                question = st.chat_input(t("ask_question"))
                
                if question:
                    with st.chat_message("user"):
                        st.write(question)
                    
                    with st.spinner("Thinking..."):
                        answer = ask_consultation(
                            model, 
                            question, 
                            product_name, 
                            st.session_state.analysis_data,
                            st.session_state.language
                        )
                    
                    with st.chat_message("assistant"):
                        st.write(answer)
                    
                    st.session_state.chat_history.append({
                        'question': question,
                        'answer': answer
                    })
else:
    st.warning(t("error_api"))

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center'>
        <p>💼 Personal Advisor - Powered by Gemini AI</p>
        <p style='font-size: 0.8em; color: gray;'>⚠️ Pastikan untuk menggunakan environment variable untuk API Key di production</p>
    </div>
    """,
    unsafe_allow_html=True
)