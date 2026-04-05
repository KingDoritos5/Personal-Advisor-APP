#!/usr/bin/env python3
"""
Script untuk mengecek model Gemini yang tersedia dengan API key Anda
Jalankan dengan: python check_gemini_models.py
"""

import google.generativeai as genai

# ========================================
# 🔑 TARUH API KEY ANDA DI SINI
# ========================================
GEMINI_API_KEY = "AIzaSyDcdP0UCPIxI_WNIYvIqQEFvMmjbhjHghI"

def check_available_models():
    """Check all available Gemini models"""
    try:
        # Configure API
        genai.configure(api_key=GEMINI_API_KEY)
        
        print("=" * 70)
        print("🔍 Mengecek Model Gemini yang Tersedia")
        print("=" * 70)
        print()
        
        # List all models
        print("📋 Daftar SEMUA Model yang Tersedia:\n")
        
        models = list(genai.list_models())
        
        if not models:
            print("❌ Tidak ada model yang ditemukan!")
            print("   Kemungkinan API key tidak valid.\n")
            return
        
        generate_content_models = []
        
        for model in models:
            print(f"📦 {model.name}")
            print(f"   Display Name: {model.display_name}")
            print(f"   Supported Methods: {', '.join(model.supported_generation_methods)}")
            
            # Check if model supports generateContent
            if 'generateContent' in model.supported_generation_methods:
                print(f"   ✅ SUPPORT generateContent")
                generate_content_models.append(model.name)
            else:
                print(f"   ⚠️  Tidak support generateContent")
            
            print()
        
        print("=" * 70)
        print("✨ Model yang Support generateContent:")
        print("=" * 70)
        print()
        
        if generate_content_models:
            for model_name in generate_content_models:
                print(f"✅ {model_name}")
        else:
            print("❌ Tidak ada model yang support generateContent")
        
        print()
        print("=" * 70)
        print("🧪 Testing Model yang Bisa Digunakan:")
        print("=" * 70)
        print()
        
        # Test recommended models with different naming conventions
        test_models = [
            # With 'models/' prefix
            'models/gemini-1.5-flash-latest',
            'models/gemini-1.5-flash',
            'models/gemini-1.5-flash-001',
            'models/gemini-1.5-pro-latest',
            'models/gemini-1.5-pro',
            'models/gemini-pro',
            
            # Without 'models/' prefix
            'gemini-1.5-flash-latest',
            'gemini-1.5-flash',
            'gemini-1.5-flash-001',
            'gemini-1.5-pro-latest',
            'gemini-1.5-pro',
            'gemini-pro',
            
            # Experimental
            'models/gemini-2.0-flash-exp',
            'gemini-2.0-flash-exp'
        ]
        
        working_models = []
        
        for model_name in test_models:
            try:
                print(f"Testing: {model_name}...", end=" ")
                model = genai.GenerativeModel(model_name)
                # Try a simple test
                response = model.generate_content("Say 'OK'")
                print(f"✅ WORKING! Response: {response.text[:20]}...")
                working_models.append(model_name)
            except Exception as e:
                error_msg = str(e)[:60]
                print(f"❌ Error: {error_msg}...")
        
        print()
        print("=" * 70)
        print("🎉 HASIL AKHIR:")
        print("=" * 70)
        print()
        
        if working_models:
            print(f"✅ Ditemukan {len(working_models)} model yang bisa digunakan:\n")
            for idx, model in enumerate(working_models, 1):
                print(f"   {idx}. {model}")
            
            print()
            print("=" * 70)
            print("📝 REKOMENDASI UNTUK app.py:")
            print("=" * 70)
            print()
            print(f"Gunakan model ini di app.py:")
            print(f"    genai.GenerativeModel('{working_models[0]}')")
            print()
            
        else:
            print("❌ TIDAK ADA model yang bisa digunakan!")
            print()
            print("Kemungkinan masalah:")
            print("1. API key tidak valid atau expired")
            print("2. API belum diaktifkan untuk project ini")
            print("3. Region tidak support Gemini API")
            print("4. Quota sudah habis")
            print()
            print("Solusi:")
            print("1. Generate API key baru: https://aistudio.google.com/app/apikey")
            print("2. Enable API: https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com")
            print("3. Cek quota: https://console.cloud.google.com/")
        
        print("=" * 70)
        
    except Exception as e:
        print(f"❌ Error Fatal: {str(e)}")
        print()
        print("Troubleshooting:")
        print("1. Pastikan google-generativeai sudah terinstall:")
        print("   pip install --upgrade google-generativeai")
        print()
        print("2. Cek API key Anda di:")
        print("   https://aistudio.google.com/app/apikey")
        print()
        print("3. Pastikan koneksi internet stabil")

if __name__ == "__main__":
    print()
    print("🚀 Starting Gemini Model Checker...")
    print()
    check_available_models()