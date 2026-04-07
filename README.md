# 💼 Personal Advisor — Web-Grounded Business AI Indonesia

Aplikasi analisis bisnis berbasis AI yang mencari data real-time dari internet **sebelum** AI bekerja — sehingga harga bahan baku, harga kompetitor, dan tren pasar yang dianalisis adalah data aktual, bukan tebakan.

Video Preview : https://youtu.be/OwnnSSaLybE?si=As-4RSL0zzpeH0FZ

---

## 🌟 Apa yang Beda dari App Lain?

| Fitur | App Biasa | Personal Advisor v2 |
|-------|-----------|---------------------|
| Sumber data harga | Training data lama | 🌐 Web real-time 2025 |
| Pilihan model AI | 1 model | 400+ model (OpenRouter) |
| Model gratis | Terbatas | Banyak (Llama, DeepSeek, dll) |
| COGS Calculator | Statis | Live — edit → margin update otomatis |
| Scenario Planner | ❌ | ✅ Slider what-if instan |
| Adaptive UI | ❌ | ✅ 3 level (Pemula/Menengah/Advanced) |
| Action Plan | ❌ | ✅ 7 hari + checklist interaktif |
| Risk Matrix | ❌ | ✅ Probabilitas × dampak + mitigasi |
| Web Evidence Tab | ❌ | ✅ Lihat data mentah yang digunakan AI |
| Modal Awal Calculator | ❌ | ✅ Min vs rekomendasi + breakdown |

---

## 🚀 Cara Instalasi & Menjalankan

### 1. Persyaratan Sistem
- Python 3.8 atau lebih tinggi
- Koneksi internet
- API Key OpenRouter (gratis) atau Gemini

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Dapatkan API Key

**OpenRouter (Rekomendasi — 1 key untuk semua model):**
1. Buka https://openrouter.ai dan daftar gratis
2. Pergi ke https://openrouter.ai/workspaces/default/keys
3. Klik "Create Key" → copy key-nya (format: `sk-or-v1-...`)
4. Lihat `panduanAPI.txt` untuk instruksi lengkap

**Google Gemini (Alternatif):**
1. Buka https://aistudio.google.com/app/apikey
2. Klik "Create API key" → copy key-nya (format: `AIzaSy...`)

### 4. Jalankan Aplikasi

```bash
streamlit run app.py
```

Browser akan terbuka otomatis di `http://localhost:8501`

---

## 📖 Cara Menggunakan

### Setup di Sidebar (Kiri)

```
1. Pilih Provider:
   ├── 🌐 OpenRouter  → Akses 400+ model, web search tersedia
   └── 🔵 Gemini      → Langsung ke Google, tanpa web search

2. Pilih Model AI (jika OpenRouter):
   ├── Gratis: Gemini Flash 1.5, Llama 3.3, DeepSeek V3, Qwen3.6 Plus
   └── Berbayar: Claude 3.5, GPT-4o, Gemini Flash 2.0

3. Masukkan API Key

4. Toggle Web Search ON (rekomendasi)

5. Pilih Level Pengalaman:
   ├── 🌱 Pemula    → UI simpel, bahasa mudah, langkah konkret
   ├── 📊 Menengah  → Analisis lengkap + metrics bisnis
   └── 🚀 Advanced  → Unit economics + raw web evidence
```

### Proses Analisis

Ketika kamu klik **Analisis!**, app berjalan dalam 2 fase:

**Fase 1 — Web Search (live status):**
```
🛒 Mencari harga bahan baku di Indonesia...     ✅
🏪 Mengecek harga kompetitor Shopee/Tokopedia... ✅
📈 Menganalisis tren pasar & permintaan...       ✅
```

**Fase 2 — AI Analysis:**
```
🧠 AI menganalisis dengan data yang dikumpulkan...
```
Data web dari Fase 1 diinjeksikan ke prompt AI → hasil lebih akurat.

---

## 📊 Tab-tab Hasil Analisis

### Mode Pemula (5 tab)
| Tab | Konten |
|-----|--------|
| 📋 Bahan & Harga | Daftar bahan, COGS calculator, harga pasar |
| 💰 Harga Jual | 3 tier harga + kalkulator target penghasilan |
| 🗓️ Langkah Mulai | Action plan 7 hari + checklist |
| 🏪 Jualan Di Mana | Rekomendasi channel + tips marketing |
| 💬 Tanya AI | Chat dengan AI yang tahu konteks bisnismu |

### Mode Menengah & Advanced (8 tab)
| Tab | Konten |
|-----|--------|
| 📋 COGS Calculator | Live COGS + fixed costs + margin real-time |
| 💰 Strategi Harga | 3 tier + revenue calculator |
| 📊 Kelayakan & Risiko | Viability score 5 dimensi + risk matrix |
| 🎯 Scenario Planner | Simulator what-if dengan slider interaktif |
| 🗓️ Action Plan | 7-day plan + checklist + progress bar |
| 🏪 Channel & Marketing | Channel costs + strategi marketing + ROI |
| 🌐 Web Evidence | Data mentah dari internet yang digunakan AI |
| 💬 Konsultasi AI | Chat + suggested questions per level |

---

## 🌐 Tentang Web Search

### Cara Kerjanya

```
Pengguna ketik bisnis
        ↓
[FASE 1: WEB SEARCH — 3 query paralel]
  Query 1: "harga bahan baku {bisnis} Indonesia 2025"
  Query 2: "harga {bisnis} Shopee Tokopedia offline 2025"
  Query 3: "tren bisnis {bisnis} Indonesia 2025 UMKM"
        ↓
[Data dikumpulkan & disimpan]
        ↓
[FASE 2: AI ANALYSIS]
  Prompt AI = Template + DATA WEB REAL-TIME + instruksi JSON
        ↓
[Hasil analisis berbasis data aktual]
```

### Web Search Engine

App menggunakan model **`openai/gpt-4o-mini:online`** khusus untuk pencarian — model ini selalu bisa akses internet real-time, terpisah dari model analisis utama.

Biaya pencarian: ~$0.001 per analisis (≈ Rp 0,016) — hampir gratis.

### Badge Data Quality

Setelah analisis, kamu akan lihat salah satu badge ini:
- `🌐 DATA REAL-TIME` — AI menggunakan data web yang dikumpulkan
- `🤖 AI KNOWLEDGE` — AI hanya pakai training data (web search tidak aktif/gagal)

---

## 💰 Model AI yang Tersedia

### Gratis via OpenRouter

| Model | ID | Kualitas | Kecepatan |
|-------|-----|---------|-----------|
| Gemini Flash 1.5 | `google/gemini-flash-1.5` | ⭐⭐⭐⭐ | ⚡⚡⚡ |
| Llama 3.3 70B | `meta-llama/llama-3.3-70b-instruct:free` | ⭐⭐⭐⭐ | ⚡⚡ |
| DeepSeek V3 | `deepseek/deepseek-chat:free` | ⭐⭐⭐⭐ | ⚡⚡ |
| Qwen3.6 Plus | `qwen/qwen3.6-plus:free` | ⭐⭐⭐ | ⚡⚡ |

### Berbayar via OpenRouter (kualitas premium)

| Model | ID | Harga/1M token |
|-------|-----|---------------|
| Claude 3.5 Sonnet | `anthropic/claude-3.5-sonnet` | ~$3 |
| Claude 3.5 Haiku | `anthropic/claude-3.5-haiku` | ~$0.25 |
| GPT-4o | `openai/gpt-4o` | ~$2.50 |
| GPT-4o Mini | `openai/gpt-4o-mini` | ~$0.15 |
| Gemini Flash 2.0 | `google/gemini-2.0-flash-001` | ~$0.10 |

---

## 🗂️ Struktur File

```
personal-advisor-v2/
├── app.py              ← Aplikasi utama (satu file, all-in-one)
├── requirements.txt    ← Dependencies Python
├── README.md           ← File ini
└── panduanAPI.txt      ← Panduan lengkap setup API key
```

---

## 🔒 Keamanan API Key

**Jangan pernah:**
- Share API key secara publik
- Commit ke Git/GitHub
- Hardcode di kode yang bisa diakses orang lain

**Cara aman (untuk production/deploy):**

```bash
# Buat file .env
echo "OPENROUTER_API_KEY=sk-or-v1-..." > .env

# Tambah ke .gitignore
echo ".env" >> .gitignore
```

Untuk deploy di Streamlit Cloud:
- Pergi ke Settings → Secrets
- Tambahkan: `OPENROUTER_API_KEY = "sk-or-v1-..."`

---

## 🐛 Troubleshooting Cepat

| Error | Solusi |
|-------|--------|
| 401 Unauthorized | API key salah / expired → buat key baru |
| 402 Payment Required | Kredit habis → top-up atau pakai model gratis |
| Timeout | Coba lagi / ganti model |
| JSON parse error | Ganti model (model gratis kadang tidak ikuti format) |
| Module not found | `pip install -r requirements.txt` |
| Web search kosong | Pastikan OpenRouter + toggle ON + ada kredit kecil |

Lihat `panduanAPI.txt` untuk troubleshooting lengkap.

---

## 🛠️ Teknologi yang Digunakan

- **Streamlit** — Web framework Python untuk UI
- **OpenRouter API** — Gateway ke 400+ model AI
- **Google Generative AI** — Akses langsung Gemini (opsional)
- **`gpt-4o-mini:online`** — Engine web search real-time
- **JSON** — Format data structured dari AI

---

## 📝 Changelog

### v2.0 — Web-Grounded (Current)
- ✅ Integrasi OpenRouter (400+ model, banyak gratis)
- ✅ Web search real-time 3 fase sebelum analisis
- ✅ Live status web search (bukan silent background)
- ✅ Adaptive UI 3 level (Pemula/Menengah/Advanced)
- ✅ Live COGS Calculator (edit → margin real-time)
- ✅ Scenario Planner / What-If Simulator
- ✅ Business Viability Score 5 dimensi
- ✅ Risk Assessment Matrix + mitigasi
- ✅ Action Plan 7 hari + checklist interaktif
- ✅ Web Evidence tab (lihat data mentah yang dipakai AI)
- ✅ Modal Awal Calculator + breakdown
- ✅ Suggested questions per level di chat
- ✅ Export JSON + Export laporan teks
- ✅ Data quality badge (Real-Time vs AI Knowledge)
- ✅ Badge 🌐/🤖 per ingredient (web vs AI estimate)

### v1.0 — Original
- Gemini only, analisis statis, tanpa web search

---

**Built with ❤️ for Indonesian UMKM**  
*Powered by OpenRouter + 400+ AI Models + Real-Time Web Intelligence*
