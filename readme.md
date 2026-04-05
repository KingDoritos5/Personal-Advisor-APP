# 💼 Personal Advisor - Business Planning AI Agent

Aplikasi web berbasis AI yang membantu Anda merencanakan bisnis dengan analisis komprehensif menggunakan Google Gemini AI.

## 🚀 Fitur Utama

1. **Analisis Bahan Baku** - Estimasi bahan dan harga yang bisa dikustomisasi
2. **Analisis Harga Pasar** - Riset kompetitor dan permintaan pasar
3. **Strategi Penetapan Harga** - Tiga tier: Murah, Menengah, Premium dengan profit margin
4. **Kalkulator Target Pendapatan** - Hitung berapa unit yang harus dijual per hari
5. **Rekomendasi Tempat Jualan** - Saran sales channel dengan pros/cons
6. **Tips Marketing** - Strategi marketing praktis dengan estimasi biaya
7. **Konsultasi AI** - Chat langsung dengan AI untuk pertanyaan bisnis
8. **Bilingual** - Support Bahasa Indonesia & English

## 📋 Prerequisites

- Python 3.8 atau lebih tinggi
- Gemini API Key (gratis dari Google AI Studio)

## 🔧 Instalasi

### 1. Clone atau Download Project

```bash
# Buat folder project
mkdir personal-advisor
cd personal-advisor
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Dapatkan Gemini API Key

1. Kunjungi https://makersuite.google.com/app/apikey
2. Login dengan Google Account
3. Klik "Create API Key"
4. Copy API key Anda

⚠️ **PENTING**: Jangan pernah share API key Anda secara publik!

## ▶️ Cara Menjalankan

### Opsi 1: Langsung Run (Quick Start)

```bash
streamlit run app.py
```

### Opsi 2: Menggunakan Environment Variable (RECOMMENDED)

**Windows:**
```bash
set GEMINI_API_KEY=your_api_key_here
streamlit run app.py
```

**Mac/Linux:**
```bash
export GEMINI_API_KEY=your_api_key_here
streamlit run app.py
```

Aplikasi akan terbuka otomatis di browser pada `http://localhost:8501`

## 📖 Cara Menggunakan

### 1. Masukkan API Key
- Paste Gemini API key Anda di field yang tersedia
- API key hanya disimpan di sesi browser, tidak disimpan permanen

### 2. Pilih Bahasa
- Pilih 🇮🇩 Indonesia atau 🇬🇧 English di dropdown kanan atas

### 3. Input Produk/Bisnis
- Ketik nama produk atau bisnis yang ingin Anda jalankan
- Contoh: "Kopi susu kekinian", "Baju thrift online", "Jasa desain grafis"

### 4. Analisis Bisnis
- Klik tombol "🚀 Analisis Bisnis Saya"
- Tunggu beberapa detik hingga AI selesai menganalisis

### 5. Eksplorasi Hasil

**Tab 1: Bahan Baku & Estimasi Harga**
- Lihat daftar bahan yang dibutuhkan
- Edit jumlah dan harga sesuai kondisi real Anda
- Lihat analisis harga pasar dan kompetitor

**Tab 2: Strategi Penetapan Harga**
- Bandingkan 3 tier harga: Murah, Menengah, Premium
- Lihat target market dan profit margin masing-masing

**Tab 3: Target Pendapatan**
- Pilih tier harga yang Anda inginkan
- Masukkan target pendapatan per bulan
- Klik "Hitung" untuk melihat berapa unit yang harus dijual per hari

**Tab 4: Tempat Jualan & Marketing**
- Lihat rekomendasi sales channel (online marketplace, sosmed, toko fisik, dll)
- Baca pros & cons setiap channel
- Dapatkan tips marketing spesifik

**Tab 5: Konsultasi AI**
- Chat langsung dengan AI untuk tanya apapun
- Contoh pertanyaan:
  - "Bagaimana cara meningkatkan penjualan?"
  - "Modal awal yang dibutuhkan berapa?"
  - "Strategi promosi yang efektif untuk produk saya?"

## 🔒 Keamanan API Key

### ⚠️ JANGAN PERNAH:
- Share API key di chat publik
- Commit API key ke Git/GitHub
- Hardcode API key di source code

### ✅ BEST PRACTICES:

**1. Gunakan Environment Variables**

Buat file `.env`:
```
GEMINI_API_KEY=your_actual_api_key_here
```

Install python-dotenv:
```bash
pip install python-dotenv
```

Modifikasi `app.py` untuk load dari .env:
```python
from dotenv import load_dotenv
import os

load_dotenv()
api_key = os.getenv('GEMINI_API_KEY')
```

**2. Tambahkan .env ke .gitignore**
```
.env
*.env
```

**3. Untuk Production:**
- Gunakan secret management service (AWS Secrets Manager, GCP Secret Manager, dll)
- Set environment variables di platform hosting (Streamlit Cloud, Heroku, dll)

## 🐛 Troubleshooting

### Error: "Invalid API Key"
- Pastikan API key benar dan aktif
- Generate API key baru jika perlu

### Error: "Module not found"
- Jalankan: `pip install -r requirements.txt`

### Aplikasi tidak mau jalan
- Check Python version: `python --version` (harus 3.8+)
- Update streamlit: `pip install --upgrade streamlit`

### Analisis terlalu lama
- Gemini Flash biasanya cepat (1-5 detik)
- Check koneksi internet Anda
- Coba dengan produk yang lebih spesifik

## 📝 Catatan Pengembangan

### Struktur File
```
personal-advisor/
├── app.py              # Main application
├── requirements.txt    # Dependencies
├── README.md          # This file
└── .env               # API key (don't commit!)
```

### Teknologi yang Digunakan
- **Streamlit** - Web framework untuk Python
- **Google Generative AI** - Gemini Flash API untuk AI processing
- **JSON** - Data structure untuk analysis results

### Customization Ideas
- Tambahkan export ke PDF/Excel
- Integrasi dengan database untuk save history
- Multi-user support dengan authentication
- Add visualization charts (matplotlib/plotly)
- Integrate dengan e-commerce APIs untuk real-time pricing

## 🤝 Contributing

Feel free untuk improve aplikasi ini:
1. Fork the project
2. Create feature branch
3. Commit changes
4. Push to branch
5. Open Pull Request

## 📄 License

Free to use untuk personal dan commercial purposes.

## 👨‍💻 Support

Jika ada pertanyaan atau butuh bantuan:
- Buka issue di repository
- Contact developer

---

**Built with ❤️ using Streamlit & Gemini AI**