import streamlit as st
import pandas as pd
import sqlite3
import os
import shutil
import json
import random
import urllib.parse
from PIL import Image
from datetime import datetime
import altair as alt
from werkzeug.security import generate_password_hash, check_password_hash
import datetime
import uuid
import io
from google import genai
from google.genai import types

# --- YENİ EKLENEN BULUT BAĞLANTISI ---
from supabase import create_client, Client

SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"] 

@st.cache_resource
def init_connection():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

supabase: Client = init_connection()
# ------------------------------------

# --- ÖZEL CSS ---
st.set_page_config(page_title="ÖTS - Öğrenci Takip Sistemi", page_icon="🎓", layout="wide")

st.markdown("""
<style>
    /* ================= SOL PANEL (SİMSARİ ve ASİL ALTIN SARISI DÖNÜŞÜMÜ) ================= */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #c5a059 0%, #a37d3d 100%) !important;
    }

    /* Sol menüdeki tüm ana başlıklar ve logolu yazılar */
    [data-testid="stSidebar"] *, 
    [data-testid="stSidebar"] p, 
    [data-testid="stSidebar"] span, 
    [data-testid="stSidebar"] label, 
    [data-testid="stSidebar"] h1, 
    [data-testid="stSidebar"] h2, 
    [data-testid="stSidebar"] h3 {
        color: #1a1a1a !important; /* Altın fon üzerinde muazzam duran koyu kontrast tonu */
        font-weight: 600 !important;
    }

    /* Sol paneldeki seçim kutularının ve radyo butonlarının arka planını şeffaf yapıp yazıları beyaz yapma */
    [data-testid="stSidebar"] div[role="radiogroup"],
    [data-testid="stSidebar"] div[data-baseweb="select"] > div,
    [data-testid="stSidebar"] input {
        background-color: transparent !important; /* Kutunun içindeki siyahlığı kaldırır, arka plan görünür */
        border: 1px solid rgba(255, 255, 255, 0.4) !important; /* Hafif şeffaf beyaz çerçeve */
        border-radius: 8px !important;
    }

    /* Kutunun içindeki tüm yazıları net beyaz yapma */
    [data-testid="stSidebar"] div[role="radiogroup"] label p,
    [data-testid="stSidebar"] div[role="radiogroup"] label span,
    [data-testid="stSidebar"] div[data-baseweb="select"] * {
        color: #ffffff !important; /* Yazılar pırıl pırıl beyaz */
    }

    /* Kutuların içindeki yazıları SİMSİYAH ZEMİN ÜZERİNDE BEYAZ YAPALIM */
    [data-testid="stSidebar"] div[role="radiogroup"] label p,
    [data-testid="stSidebar"] div[role="radiogroup"] label span,
    [data-testid="stSidebar"] div[data-baseweb="select"] * {
        color: #ffffff !important; /* Kutunun içindeki yazılar net beyaz */
    }

    /* Seçili olan menü öğesi */
    [data-testid="stSidebar"] div[role="radiogroup"] label[data-checked="true"] p {
        color: #ebd197 !important; /* Seçilince altın sarısı parlasın */
        font-weight: 700 !important;
    }


    /* ================= SAĞ TARAF (ANA SAYFA VE SAYAÇLAR) ================= */
    .stApp {
        background-color: #f8fafc !important;
    }

    /* Üst Karşılama Bannerı (Altın ve Koyu Asil Uyumlu) */
    .ots-header {
        background: linear-gradient(135deg, #141a24 0%, #222e42 100%);
        padding: 22px 28px;
        border-radius: 14px;
        color: white;
        border-left: 6px solid #c5a059;
        box-shadow: 0 10px 25px rgba(0,0,0,0.1);
        margin-bottom: 20px;
    }
    .ots-header h1 {
        color: #ebd197 !important;
        font-size: 25px !important;
        margin: 0 0 6px 0 !important;
        font-weight: 700 !important;
    }
    .ots-header p {
        color: #cbd5e1 !important;
        margin: 0 !important;
        font-size: 14px !important;
    }

    /* Sayaç Kutuları */
    .sayac-kutu {
        background: #ffffff;
        border-radius: 12px;
        padding: 16px;
        text-align: center;
        border: 1px solid #e2e8f0;
        border-top: 4px solid #c5a059;
        box-shadow: 0 4px 12px rgba(0,0,0,0.05);
    }
    .sayac-baslik {
        font-size: 13px;
        font-weight: 700;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .sayac-sayi {
        font-size: 32px;
        font-weight: 800;
        color: #1e293b;
        margin: 6px 0;
    }
    .sayac-alt {
        font-size: 12px;
        color: #94a3b8;
    }

    /* Buton Tasarımları */
    .stButton > button {
        background: linear-gradient(90deg, #c5a059 0%, #ebd197 100%) !important;
        color: #0f172a !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
        box-shadow: 0 4px 12px rgba(197, 160, 89, 0.3) !important;
        transition: all 0.3s ease !important;
    }
    .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 18px rgba(197, 160, 89, 0.5) !important;
    }
</style>
""", unsafe_allow_html=True)

# --- 0. GÜVENLİK VE GİRİŞ (LOGIN) EKRANI ---
if 'giris_yapildi' not in st.session_state:
    st.session_state['giris_yapildi'] = False
if 'rol' not in st.session_state:
    st.session_state['rol'] = None
if 'kilitli_ogrenci_id' not in st.session_state:
    st.session_state['kilitli_ogrenci_id'] = None
if 'aktif_ogretmen_id' not in st.session_state:
    st.session_state['aktif_ogretmen_id'] = None
if 'ad_soyad' not in st.session_state:
    st.session_state['ad_soyad'] = None

if not st.session_state['giris_yapildi']:
    import base64

    def get_base64_of_bin_file(bin_file):
        try:
            with open(bin_file, 'rb') as f:
                data = f.read()
            return base64.b64encode(data).decode()
        except:
            return None

    arkaplan_base64 = get_base64_of_bin_file("arkaplan.jpg")
    if arkaplan_base64:
        bg_css = f"background-image: url('data:image/jpeg;base64,{arkaplan_base64}');"
    else:
        bg_css = "background: #0f172a;"

    # ==========================================
    # 🌌 SEKMELİ & KUSURSUZ LÜKS GLASSMORPHISM
    # ==========================================
    st.markdown(f"""
    <style>
    /* 1. Tam Ekran Arka Plan */
    .stApp {{
        {bg_css}
        background-size: cover;
        background-position: center;
        background-attachment: fixed;
    }}
    header {{visibility: hidden;}}
    
    /* 2. ANA FORM KUTUSU (Buzlu Cam ve İnce Altın Çerçeve) */
    [data-testid="stForm"] {{
        background: rgba(18, 18, 20, 0.5) !important;
        backdrop-filter: blur(24px) !important;
        -webkit-backdrop-filter: blur(24px) !important;
        border: 1px solid rgba(220, 180, 100, 0.25) !important;
        border-radius: 16px !important;
        padding: 30px 40px !important;
        box-shadow: 0 30px 60px rgba(0,0,0,0.8) !important;
        margin-top: 20px;
    }}
    
    /* 3. SEKMELER (TABS) - Kutunun içine entegre şık tasarım */
    .stTabs [data-baseweb="tab-list"] {{
        background-color: rgba(0, 0, 0, 0.3) !important;
        border-radius: 10px !important;
        padding: 4px !important;
        gap: 4px !important;
        border: 1px solid rgba(255,255,255,0.05) !important;
        margin-bottom: 25px !important;
        justify-content: center;
    }}
    .stTabs [data-baseweb="tab"] {{
        background-color: transparent !important;
        color: #94a3b8 !important;
        border-radius: 6px !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        padding: 8px 12px !important;
        border: none !important;
    }}
    .stTabs [aria-selected="true"] {{
        background: linear-gradient(90deg, #f0c36b, #c2913e) !important;
        color: #111111 !important;
        font-weight: 700 !important;
        box-shadow: 0 4px 10px rgba(194, 145, 62, 0.3) !important;
    }}
    
    /* 4. İNPUT ALANLARI (İkonlar ve Dikey Çizgi) */
    div[data-baseweb="input"] {{
        background-color: rgba(20, 20, 25, 0.4) !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 8px !important;
        position: relative;
        height: 52px;
        margin-bottom: 5px;
    }}
    div[data-baseweb="input"] input {{
        background-color: transparent !important;
        color: #ffffff !important;
        padding-left: 55px !important;
        font-size: 14px !important;
        font-weight: 500 !important;
    }}
    div[data-baseweb="input"] input::placeholder {{
        color: #94a3b8 !important;
        opacity: 0.8 !important;
    }}
    div[data-baseweb="input"]:focus-within {{
        border-color: rgba(220, 180, 100, 0.6) !important;
        box-shadow: 0 0 0 1px rgba(220, 180, 100, 0.6) !important;
    }}

    /* Kullanıcı / Ad Soyad İkonu */
    div[data-testid="stTextInput"]:nth-of-type(1) div[data-baseweb="input"]::before {{
        content: '';
        position: absolute;
        left: 0; top: 0; bottom: 0; width: 45px;
        background: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="%23ffffff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>') no-repeat center center;
        border-right: 1px solid rgba(255, 255, 255, 0.1);
        z-index: 10;
        opacity: 0.8;
    }}
    
    /* Kilit / Şifre İkonu */
    div[data-testid="stTextInput"]:nth-of-type(2) div[data-baseweb="input"]::before,
    div[data-testid="stTextInput"]:nth-of-type(3) div[data-baseweb="input"]::before {{
        content: '';
        position: absolute;
        left: 0; top: 0; bottom: 0; width: 45px;
        background: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="%23ffffff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>') no-repeat center center;
        border-right: 1px solid rgba(255, 255, 255, 0.1);
        z-index: 10;
        opacity: 0.8;
    }}
    
    /* Göz İkonu Rengi */
    div[data-baseweb="input"] svg {{
        color: #a0aab5 !important;
    }}

    /* 5. ALTIN GRADIENT GİRİŞ BUTONU */
    [data-testid="stFormSubmitButton"] button {{
        background: linear-gradient(90deg, #f0c36b, #c2913e) !important;
        color: #111111 !important;
        font-weight: 700 !important;
        font-size: 16px !important;
        border-radius: 8px !important;
        height: 52px !important;
        width: 100% !important;
        border: none !important;
        margin-top: 15px !important;
        transition: 0.3s;
    }}
    [data-testid="stFormSubmitButton"] button:hover {{
        background: linear-gradient(90deg, #fcd581, #d6a451) !important;
        transform: translateY(-2px);
        box-shadow: 0 8px 20px rgba(194, 145, 62, 0.4) !important;
    }}
    
    /* 6. CHECKBOX */
    [data-testid="stCheckbox"] label {{ color: #94a3b8 !important; font-size: 13px !important; }}
    [data-testid="stCheckbox"] div[role="checkbox"] {{ border-color: #c2913e !important; background: transparent; }}
    [data-testid="stCheckbox"] div[role="checkbox"][aria-checked="true"] {{ background: #c2913e !important; border-color: #c2913e !important; }}
    
    [data-testid="stVerticalBlock"] > div {{ padding-bottom: 0 !important; }}
    </style>
    """, unsafe_allow_html=True)

    st.write("<br><br>", unsafe_allow_html=True)

    # İki Kolonlu Düzen (Sol Tanıtım, Sağ Form)
    col_tanitim, col_bosluk, col_giris = st.columns([1.3, 0.2, 1.1])

    with col_tanitim:
        st.write("<br><br>", unsafe_allow_html=True)
        # 1. Logo
        try:
            st.image("yenı_logo.png", width=240)
        except:
            st.markdown("<h1 style='color: #d4af37;'>EMİR HOCA</h1>", unsafe_allow_html=True)
            
        # 2. Slogan ve Açıklama
        st.markdown("<h2 style='font-size: 3.2rem; color: #ffffff; font-weight: 800; line-height: 1.1; margin-top: 25px;'>Daha iyi bir gelecek<br>için, <span style='color: #d4af37;'>doğru takip.</span></h2>", unsafe_allow_html=True)
        st.markdown("<p style='font-size: 1.15rem; color: #cbd5e1; margin-top: 20px; line-height: 1.7; max-width: 85%; font-weight: 400;'>Öğrencilerinizin gelişimini adım adım takip edin. Hedeflerine ulaşmaları için onlarla birlikte, profesyonelce ilerleyin.</p>", unsafe_allow_html=True)

    with col_giris:
        # --- BÜYÜTÜLMÜŞ VE ORTALANMIŞ HOŞ GELDİNİZ ---
        st.markdown("""
        <div style='text-align: center; margin-bottom: 20px;'>
            <h2 style='color: #ffffff; font-weight: 800; font-size: 34px; margin-bottom: 3px; letter-spacing: -0.5px;'>Hoş Geldiniz</h2>
            <p style='color: #a0aab5; font-size: 14px; font-weight: 400;'>Hesabınıza giriş yapın</p>
        </div>
        """, unsafe_allow_html=True)

        # --- ÖĞRETMEN / ÖĞRENCİ / KAYIT SEKMELERİ ---
        tab_ogretmen, tab_ogrenci, tab_kayit = st.tabs(["👨‍🏫 Öğretmen", "🎓 Öğrenci / Veli", "✨ Kayıt Ol"])

        with tab_ogretmen:
            with st.form("form_ogretmen_giris"):
                k_adi = st.text_input("Kullanıcı adı / E-posta", placeholder="Kullanıcı adı / E-posta", label_visibility="collapsed")
                k_sifre = st.text_input("Şifre", placeholder="Şifre", type="password", label_visibility="collapsed")
                
                submit_btn = st.form_submit_button("Giriş Yap ➔")
                
                c1, c2 = st.columns([1, 1])
                with c1:
                    st.checkbox("Beni hatırla", value=False, key="chk_ogr")
                
                if submit_btn:
                    temiz_k_adi = str(k_adi).replace(" ", "").strip()
                    temiz_k_sifre = str(k_sifre).replace(" ", "").strip()
                    
                    # Sadece kullanıcı adına göre kişiyi veritabanından bul
                    ogretmen_sorgu = supabase.table("ogretmenler").select("*").eq("kullanici_adi", temiz_k_adi).execute()
                    
                    if len(ogretmen_sorgu.data) > 0:
                        user_data = ogretmen_sorgu.data[0]
                        db_sifre = user_data['sifre']
                        
                        giris_dogru_mu = False
                        eski_sifreyi_guncelle = False
                        
                        # Eğer şifre zaten kriptoluysa (yeni sisteme geçmişse)
                        if db_sifre.startswith("pbkdf2:") or db_sifre.startswith("scrypt:"):
                            if check_password_hash(db_sifre, temiz_k_sifre):
                                giris_dogru_mu = True
                        # Eğer şifre hala düz metinse (eski sistem)
                        else:
                            if db_sifre == temiz_k_sifre:
                                giris_dogru_mu = True
                                eski_sifreyi_guncelle = True 
                        
                        if giris_dogru_mu:
                            if user_data['onayli']:
                                # Kişi eski sistemdeyse, şifresini hissettirmeden kriptola ve DB'yi güncelle
                                if eski_sifreyi_guncelle:
                                    yeni_hash = generate_password_hash(temiz_k_sifre)
                                    supabase.table("ogretmenler").update({"sifre": yeni_hash}).eq("id", user_data['id']).execute()
                                
                                st.session_state['giris_yapildi'] = True
                                st.session_state['rol'] = "ADMIN"
                                st.session_state['yetki_seviyesi'] = user_data['rol']
                                st.session_state['aktif_ogretmen_id'] = user_data['id']
                                st.session_state['ad_soyad'] = user_data['ad_soyad']
                                st.rerun()
                            else:
                                st.error("⚠️ Hesabınız henüz onaylanmamış.")
                        else:
                            st.error("❌ Hatalı kullanıcı adı veya şifre!")
                    else:
                        st.error("❌ Hatalı kullanıcı adı veya şifre!")

        with tab_ogrenci:
            with st.form("form_ogrenci_giris"):
                veli_tel = st.text_input("Kayıtlı Telefon Numarası", placeholder="Kayıtlı Telefon Numarası", label_visibility="collapsed")
                ogrenci_sifre_input = st.text_input("Şifre", placeholder="Şifre", type="password", label_visibility="collapsed")
                
                submit_btn = st.form_submit_button("Giriş Yap ➔")
                
                c1, c2 = st.columns([1, 1])
                with c1:
                    st.checkbox("Beni hatırla", value=False, key="chk_stu")
                
                if submit_btn:
                    temiz_tel = str(veli_tel).replace(" ", "").strip()
                    temiz_sifre = str(ogrenci_sifre_input).replace(" ", "").strip().lower()
                    ogrenci_sorgu = supabase.table("ogrenciler").select("id, ad_soyad, veli_telefon, ogretmen_id").eq("veli_telefon", temiz_tel).execute()
                    giris_basarili = False
                    for row in ogrenci_sorgu.data:
                        db_ad_temiz = str(row['ad_soyad']).replace(" ", "").strip().lower()
                        beklenen_sifre = f"{db_ad_temiz}42."
                        if temiz_sifre == beklenen_sifre:
                            st.session_state['giris_yapildi'] = True
                            st.session_state['rol'] = "OGRENCI"
                            st.session_state['kilitli_ogrenci_id'] = row['id']
                            st.session_state['aktif_ogretmen_id'] = row['ogretmen_id']
                            st.session_state['ad_soyad'] = row['ad_soyad']
                            giris_basarili = True
                            break
                    if giris_basarili:
                        st.rerun()
                    else:
                        st.error("❌ Bilgiler eşleşmedi. Telefonu veya şifreyi kontrol edin.")

        with tab_kayit:
            with st.form("form_kayit_ol"):
                yeni_ad = st.text_input("Ad Soyad", placeholder="Ad Soyad", label_visibility="collapsed")
                yeni_kadi = st.text_input("Kullanıcı Adı Belirleyin", placeholder="Kullanıcı Adı Belirleyin", label_visibility="collapsed")
                yeni_sifre = st.text_input("Şifre Belirleyin", placeholder="Şifre Belirleyin", type="password", label_visibility="collapsed")
                
                submit_btn = st.form_submit_button("Kayıt Ol ➔")
                
                if submit_btn:
                    if yeni_ad and yeni_kadi and yeni_sifre:
                        kontrol = supabase.table("ogretmenler").select("*").eq("kullanici_adi", yeni_kadi).execute()
                        if len(kontrol.data) > 0:
                            st.error("❌ Bu kullanıcı adı zaten alınmış.")
                        else:
                            kriptolu_sifre = generate_password_hash(yeni_sifre)
                            yeni_data = {
                                "ad_soyad": yeni_ad,
                                "kullanici_adi": yeni_kadi,
                                "sifre": kriptolu_sifre,
                                "onayli": False,
                                "rol": "OGRETMEN"
                            }
                            try:
                                supabase.table("ogretmenler").insert(yeni_data).execute()
                                st.success("✅ Talebiniz alındı! Onaylandıktan sonra giriş yapabilirsiniz.")
                            except Exception as e:
                                st.error(f"Hata: {e}")
                    else:
                        st.warning("Lütfen tüm alanları doldurun.")
                        
        # Footer Çizgisi ve Logo Metni
        st.markdown("""
        <div style='margin-top: 30px; border-top: 1px solid rgba(255,255,255,0.05); padding-top: 20px; display: flex; flex-direction: column; align-items: center;'>
            <div style='display: flex; align-items: center; gap: 15px;'>
                <div style='height: 1px; width: 30px; background-color: rgba(255,255,255,0.2);'></div>
                <span style='color: #ffffff; font-weight: 700; font-size: 15px; letter-spacing: 1px;'>EMİR HOCA</span>
                <div style='height: 1px; width: 30px; background-color: rgba(255,255,255,0.2);'></div>
            </div>
            <div style='color: #a0aab5; font-size: 9px; letter-spacing: 2px; margin-top: 4px;'>ÖĞRENCİ TAKİP SİSTEMİ</div>
        </div>
        """, unsafe_allow_html=True)

    st.stop()
# --- GİRİŞ YAPILDIYSA UYGULAMA BURADAN DEVAM EDER ---
# --- PROFİL AYARLARI (SİDEBAR AÇILIR KUTU) ---
with st.sidebar.expander("⚙️ Profil Ayarları"):
    st.info("Bilgilerinizi buradan güncelleyebilirsiniz.")
    
    # Supabase'den öğretmenin güncel bilgilerini çekiyoruz
    mevcut_bilgi_sorgusu = supabase.table("ogretmenler").select("ad_soyad, kullanici_adi, sifre").eq("id", st.session_state['aktif_ogretmen_id']).execute()
    
    if len(mevcut_bilgi_sorgusu.data) > 0:
        mevcut = mevcut_bilgi_sorgusu.data[0]
        
        with st.form("profil_guncelleme_formu"):
            yeni_ad = st.text_input("Ad Soyad", value=mevcut['ad_soyad'])
            yeni_kadi = st.text_input("Kullanıcı Adı / E-posta", value=mevcut['kullanici_adi'])
            
            st.markdown("---")
            st.caption("🔒 Şifre Değiştirme (İstemiyorsanız boş bırakın)")
            eski_sifre = st.text_input("Mevcut Şifreniz", type="password", placeholder="Sadece şifre değiştirecekseniz girin")
            yeni_sifre = st.text_input("Yeni Şifre", type="password")
            yeni_sifre_tekrar = st.text_input("Yeni Şifre (Tekrar)", type="password")
            
            if st.form_submit_button("💾 Değişiklikleri Kaydet", use_container_width=True):
                # Başka biri bu kullanıcı adını almış mı kontrolü
                kadi_kontrol = supabase.table("ogretmenler").select("id").eq("kullanici_adi", yeni_kadi).neq("id", st.session_state['aktif_ogretmen_id']).execute()
                
                if len(kadi_kontrol.data) > 0:
                    st.error("❌ Bu kullanıcı adı başkası tarafından kullanılıyor.")
                else:
                    guncellenecek_veriler = {
                        "ad_soyad": yeni_ad,
                        "kullanici_adi": yeni_kadi
                    }
                    
                    sifre_hatasi = False
                    
                    # Eğer şifre alanlarından herhangi birine bir şey yazıldıysa:
                    if eski_sifre or yeni_sifre or yeni_sifre_tekrar:
                        if not eski_sifre:
                            st.error("❌ Şifrenizi değiştirmek için 'Mevcut Şifrenizi' girmelisiniz.")
                            sifre_hatasi = True
                        elif not check_password_hash(mevcut['sifre'], eski_sifre):
                            st.error("❌ Mevcut şifrenizi yanlış girdiniz!")
                            sifre_hatasi = True
                        elif yeni_sifre != yeni_sifre_tekrar:
                            st.error("❌ Yeni girdiğiniz şifreler birbiriyle uyuşmuyor.")
                            sifre_hatasi = True
                        elif len(yeni_sifre) < 6:
                            st.error("❌ Yeni şifreniz en az 6 karakter olmalıdır.")
                            sifre_hatasi = True
                        else:
                            # Her şey doğruysa yeni şifreyi hash'le ve eklenecek verilere kat
                            guncellenecek_veriler["sifre"] = generate_password_hash(yeni_sifre)
                    
                    # Hata yoksa veritabanını güncelle
                    if not sifre_hatasi:
                        try:
                            supabase.table("ogretmenler").update(guncellenecek_veriler).eq("id", st.session_state['aktif_ogretmen_id']).execute()
                            
                            st.session_state['ad_soyad'] = yeni_ad
                            st.success("✅ Bilgileriniz başarıyla güncellendi!")
                            st.rerun()
                        except Exception as e:
                            st.error("Bir hata oluştu, lütfen tekrar deneyin.")

# --- ÇIKIŞ YAP BUTONU ---
c_ust1, c_ust2 = st.columns([10, 1])
with c_ust2:
    if st.button("🚪 Çıkış"):
        st.session_state.clear()
        st.rerun()

# --- SADECE EMİR HOCA'NIN GÖRECEĞİ KURUCU (SUPER_ADMIN) YÖNETİM PANELİ ---
if st.session_state.get('yetki_seviyesi') == 'SUPER_ADMIN':
    st.sidebar.markdown("---")
    st.sidebar.markdown("<h3 style='text-align:center; color:#d4af37;'>👑 Kurucu Paneli</h3>", unsafe_allow_html=True)
    
    # Yönetim panelini iki sekmeye bölüyoruz
    kurucu_tab1, kurucu_tab2 = st.sidebar.tabs(["⏳ Bekleyenler", "👥 Öğretmenler"])
    
    with kurucu_tab1:
        # Onay bekleyen öğretmenler
        onay_bekleyenler = supabase.table("ogretmenler").select("*").eq("onayli", False).execute()
        
        if len(onay_bekleyenler.data) > 0:
            st.warning(f"🔔 {len(onay_bekleyenler.data)} Yeni Kayıt Bekliyor!")
            
            for ogrt in onay_bekleyenler.data:
                st.markdown(f"👤 **{ogrt['ad_soyad']}**<br><small>@{ogrt['kullanici_adi']}</small>", unsafe_allow_html=True)
                
                col_onay1, col_onay2 = st.columns(2)
                with col_onay1:
                    if st.button("✅ Onayla", key=f"onay_{ogrt['id']}", use_container_width=True):
                        supabase.table("ogretmenler").update({"onayli": True}).eq("id", ogrt['id']).execute()
                        st.toast(f"{ogrt['ad_soyad']} sisteme onaylandı!", icon="✅")
                        st.rerun()
                with col_onay2:
                    if st.button("❌ Reddet", key=f"red_{ogrt['id']}", use_container_width=True):
                        supabase.table("ogretmenler").delete().eq("id", ogrt['id']).execute()
                        st.toast("Kayıt reddedildi ve silindi.", icon="🗑️")
                        st.rerun()
                st.markdown("---")
        else:
            st.success("Bekleyen onay yok.")
            
    with kurucu_tab2:
        # Sistemdeki TÜM öğretmenleri listeleyelim
        tum_ogretmenler = supabase.table("ogretmenler").select("*").execute()
        
        if len(tum_ogretmenler.data) > 0:
            st.caption("Sistemdeki tüm kayıtlı öğretmenler:")
            for ogrt in tum_ogretmenler.data:
                st.markdown(f"👤 **{ogrt['ad_soyad']}**<br><small>@{ogrt['kullanici_adi']} | Rol: {ogrt['rol']}</small>", unsafe_allow_html=True)
                
                # Kurucu (Sen) kendi hesabını yanlışlıkla silmesin diye koruma koyuyoruz
                if ogrt['rol'] != 'SUPER_ADMIN':
                    if st.button("🗑️ Öğretmeni Sil", key=f"sil_ogrt_{ogrt['id']}", use_container_width=True):
                        try:
                            # 1. Adım: Silinen öğretmenin öğrencilerini sana (Emir Hoca'ya, id=1) devret
                            supabase.table("ogrenciler").update({"ogretmen_id": 1}).eq("ogretmen_id", ogrt['id']).execute()
                            
                            # 2. Adım: Öğretmeni veritabanından tamamen sil
                            supabase.table("ogretmenler").delete().eq("id", ogrt['id']).execute()
                            
                            st.toast(f"{ogrt['ad_soyad']} silindi. Öğrencileri size aktarıldı.", icon="🗑️")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Silme hatası: {e}")
                else:
                    st.caption("🔒 Kurucu Hesap (Dokunulmaz)")
                st.markdown("---")


# --- 1. MÜFREDAT HARİTASI (SENİN GÜNCELLEDİĞİN LİSANS KONULARIYLA) ---
SINAV_MÜFREDATI = {
    "TYT": {
        "TYT Türkçe": ["Ses Bilgisi", "Yazım Kuralları", "Noktalama İşaretleri", "Sözcükte Yapı","İsim(Ad)","Sıfat(Ön Ad)","Zamir(Adıl)","Tamlamalar","Zarf(Belirteç)","Edat-Bağlaç-Ünlem","Fiilde Yapı-Ek Fiil","Fiilimsiler","Fiilde Çatı","Söz Grupları","Cümlenin Ögeleri","Cümle Türleri","Anlatım Bozuklukları","Sözcükte Anlam","Cümlede Anlam","Paragrafta Anlatım Biçimleri ve Düşünceyi Geliştirme Yolları","Paragrafta Anlam","Paragrafta Yapı","Paragrafta Öncüllü Sorular","Paragrafta Yeni Nesil Yorumlama ", "Sözcük Türleri",],
        "TYT Matematik": ["Temel Kavramlar", "Sayı Basamakları", "Bölünebilme Kuralları", "EBOB-EKOK", "Rasyonel Sayılar", "Basit Eşitsizlikler", "Mutlak Değer", "Üslü Sayılar", "Köklü Sayılar", "Çarpanlara Ayırma", "Oran-Orantı", "Problemler", "Kümeler", "Mantık", "Fonksiyonlar", "Polinomlar", "2. Dereceden Denklemler", "Permütasyon-Kombinasyon-Olasılık", "Veri-İstatistik"],
        "TYT Geometri": ["Doğruda ve Üçgende Açılar", "Özel Üçgenler", "Çokgenler", "Dörtgenler", "Çember ve Daire", "Analitik Geometri", "Katı Cisimler"],
        "TYT Fizik": ["Fizik Bilimine Giriş", "Madde ve Özellikleri", "Hareket ve Kuvvet", "İş, Güç ve Enerji", "Isı, Sıcaklık ve Genleşme", "Elektrostatik", "Elektrik ve Manyetizma", "Basınç ve Kaldırma Kuvveti", "Dalgalar", "Optik"],
        "TYT Kimya": ["Kimya Bilimi", "Atom ve Periyodik Sistem", "Kimyasal Türler Arası Etkileşimler", "Maddenin Halleri", "Doğa ve Kimya", "Kimyanın Temel Kanunları", "Karışımlar", "Asitler, Bazlar ve Tuzlar", "Kimya Her Yerde"],
        "TYT Biyoloji": ["Canlıların Ortak Özellikleri", "Temel Bileşenler", "Hücre", "Madde Geçişleri", "Canlıların Sınıflandırılması", "Hücre Bölünmeleri", "Kalıtım", "Ekoloji"],
        "TYT Tarih": ["Tarih Bilimi", "İlk ve Orta Çağlarda Türk Dünyası", "İslam Medeniyeti", "Türklerin İslamiyet'i Kabulü", "Osmanlı Devleti", "Atatürk İlke ve İnkılapları", "Milli Mücadele Dönemi"],
        "TYT Coğrafya": ["Doğa ve İnsan", "Dünya'nın Şekli ve Hareketleri", "Harita Bilgisi", "İklim Bilgisi", "İç ve Dış Kuvvetler", "Nüfus ve Yerleşme", "Ekonomik Faaliyetler", "Bölgeler", "Doğal Afetler"]
    },
    "AYT Sayısal": {
        "AYT Matematik": ["Fonksiyonlarda Uygulamalar", "Denklem ve Eşitsizlik Sistemleri", "Parabol", "Trigonometri", "Logaritma", "Diziler", "Limit ve Süreklilik", "Türev", "İntegral"],
        "AYT Geometri": ["Çemberin Analitik İncelenmesi", "Dönüşüm Geometrisi", "Trigonometrik Geometri", "Uzay Geometrisi"],
        "AYT Fizik": ["Vektörler ve Bağıl Hareket", "Newton’ın Hareket Yasaları", "Atışlar", "İtme ve Momentum", "Tork ve Denge", "Elektriksel Kuvvet ve Alan", "Manyetizma", "Çembersel Hareket", "Basit Harmonik Hareket", "Dalga Mekaniği", "Modern Fizik"],
        "AYT Kimya": ["Modern Atom Teorisi", "Gazlar", "Sıvı Çözeltiler", "Kimyasal Tepkimelerde Enerji", "Tepkimelerde Hız ve Denge", "Asit-Baz Dengesi", "KÇÇ", "Kimya ve Elektrik (Elektrokimya)", "Organik Kimyaya Giriş", "Organik Bileşikler"],
        "AYT Biyoloji": ["İnsan Fizyolojisi (Sistemler)", "Komünite ve Popülasyon Ekolojisi", "Genden Proteine", "Hücresel Solunum ve Fotosentez", "Bitki Biyolojisi", "Canlılar ve Çevre"]
    },
    "AYT Eşit Ağırlık": {
        "AYT Matematik": ["Fonksiyonlarda Uygulamalar", "Denklem ve Eşitsizlik Sistemleri", "Parabol", "Trigonometri", "Logaritma", "Diziler", "Limit ve Süreklilik", "Türev", "İntegral"],
        "AYT Edebiyat": ["Anlam Bilgisi", "Şiir Bilgisi", "Edebi Sanatlar", "Halk Edebiyatı", "Divan Edebiyatı", "Tanzimat, Servetifünun, Fecriati", "Milli Edebiyat", "Cumhuriyet Dönemi Türk Edebiyatı", "Edebi Akımlar"],
        "AYT Tarih-1": ["İlk Çağ Uygarlıkları", "İslamiyet Öncesi Türk Tarihi", "İslam Tarihi", "Türkiye Selçuklu Devleti", "Osmanlı Siyasi Tarihi ve Kültür Medeniyeti", "20. Yüzyıl Başlarında Osmanlı", "Milli Mücadele", "Atatürkçülük ve Türk İnkılabı"],
        "AYT Coğrafya-1": ["Ekstrem Doğa Olayları", "Küresel İklim Değişimi", "Şehirler ve Etki Alanları", "Türkiye'de Nüfus, Tarım ve Hayvancılık", "Türkiye'de Madenler ve Sanayi", "Küresel ve Bölgesel Örgütler", "Çevre Sorunları"]
    },
    "AYT Sözel": {
        "AYT Edebiyat": ["Anlam Bilgisi", "Şiir Bilgisi", "Edebi Sanatlar", "Halk Edebiyatı", "Divan Edebiyatı", "Tanzimat, Servetifünun, Fecriati", "Milli Edebiyat", "Cumhuriyet Dönemi Türk Edebiyatı", "Edebi Akımlar"],
        "AYT Tarih (Tüm)": ["Tarih ve Zaman", "İslamiyet Öncesi Türk Tarihi", "İslam Tarihi", "Türkiye Selçuklu Devleti", "Osmanlı Devleti", "İnkılap Tarihi", "Çağdaş Türk ve Dünya Tarihi"],
        "AYT Coğrafya (Tüm)": ["Biyoçeşitlilik", "Şehirlerin Etki Alanları", "Türkiye'nin Ekonomi Politikaları", "Türkiye'de Tarım, Maden ve Sanayi", "Hizmet Sektörü", "Küresel ve Bölgesel Örgütler", "Çevre ve Toplum"],
        "AYT Felsefe Grubu": ["Psikolojinin Temel Süreçleri", "Öğrenme, Bellek, Düşünme", "Ruh Sağlığı", "Sosyolojiye Giriş", "Birey ve Toplum", "Toplumsal Kurumlar", "Klasik Mantık", "Sembolik Mantık"],
        "AYT Din Kültürü": ["İslam ve Bilim", "Anadolu'da İslam", "İslam Düşüncesinde Tasavvufi Yorumlar", "Güncel Dini Meseleler", "Hint ve Çin Dinleri"]
    },
    "KPSS Lisans (GK-GY)": {
        "Lisans Türkçe": ["Ses Bilgisi", "Yazım Kuralları", "Noktalama İşaretleri", "Sözcükte Yapı(Kök Bilgisi)", "Sözcükte Yapı(Ekler)", "Sözcükte Yapı(Yapı Bilgisi)", "Sözcük Türleri(İsim ve Tamlamalar)", "Sözcük Türleri(Zamirler)", "Sözcük Türleri(Sıfatlar)", "Sözcük Türleri(Zarflar)", "Sözcük Türleri(Edat)", "Fiiler", "Fiilimsiler", "Cümle Türleri", "Cümlenin Ögeleri", "Anlatım Bozukluğu", "Sözcükte Anlam", "Cümlede Anlam", "Paragrafta Anlam", "Sözel Mantık"],
        "Lisans Matematik": ["İşlem Yeteneği", "Temel Kavramlar", "Tek - Çift - Pozitif - Negatif Sayılar", "Ardışık Sayılar", "Faktöriyel", "Sayı Basamakları ve Taban Aritmetiği", "Bölme - Bölünebilme", "Asal Çarpanlara Ayırma", "EBOB - EKOK", "Rasyonel Sayılar", "Basit Eşitsizlikler", "Mutlak Değer", "Üslü Sayılar", "Köklü Sayılar", "Çarpanlara Ayırma", "Oran - Orantı", "Birinci Dereceden Denklemler", "Sayı Problemleri", "Kesir Problemleri", "Yaş Problemleri", "Hareket Problemleri", "İşçi - Havuz Problemleri", "Yüzde - Kâr - Zarar - Faiz Problemleri", "Karışım Problemleri", "Grafik Problemleri", "Kümeler", "İşlem - Modüler Aritmetik", "Permütasyon - Kombinasyon - Olasılık", "Fonksiyonlar", "Sayısal Mantık", "Üçgenler", "Çokgenler - Dörtgenler", "Çember - Daire", "Katı Cisimler", "Analitik Geometri"],
        "Lisans Tarih": ["İslamiyet Öncesi Türk Tarihi", "İlk Türk - İslam Devletleri", "Anadolu (Türkiye) Selçuklu Devleti", "Osmanlı Devleti Kültür ve Medeniyeti", "Osmanlı Devleti Kuruluş Dönemi (1299 - 1453)", "Osmanlı Devleti Yükselme Dönemi (1453 - 1595)", "XVII. Yüzyılda Osmanlı Devleti (Duraklama Dönemi) (1595 - 1699)", "XVIII. Yüzyılda Osmanlı Devleti (Gerileme Dönemi) (1699 - 1792)", "XIX. Yüzyılda Osmanlı Devleti (Dağılma Dönemi) (1792 - 1922)", "XX. Yüzyıl Başlarında Osmanlı Devleti", "Mondros Ateşkes Antlaşması ve İlk İşgaller", "Millî Mücadele Hazırlık Dönemi", "I. TBMM Dönemi ve Gelişmeleri (1920 - 1923)", "Millî Mücadele Muharebeler Dönemi", "Atatürk'ün Hayatı", "Atatürk Dönemi İç Politika", "Atatürk İlkeleri", "Atatürk İnkılapları", "Atatürk Dönemi Türk Dış Politikası", "Cumhuriyet Dönemi Kültür ve Medeniyeti", "XX. Yüzyıl Başlarında Dünya (1918 - 1939)", "II. Dünya Savaşı (1939 - 1945)", "Soğuk Savaş Dönemi (1947 - 1990)", "Yumuşama Dönemi (1961 - 1990)", "Küreselleşen Dünya"],
        "Lisans Coğrafya": ["Türkiye'nin Coğrafi Konumu", "İklim", "Türkiye'nin Yeryüzü Şekilleri", "Dağlar", "Akarsular", "Platolar", "Ovalar", "Göller", "Doğal Afetler", "Dış Kuvvetler", "Türkiye'de Nüfus", "Türkiye'de Tarım", "Türkiye'de Hayvancılık", "Madenler", "Sanayi", "Ulaşım - Ticaret - Turizm", "Projeler"],
        "Lisans Vatandaşlık": ["Hukukun Temel Kavramları", "Anayasa Hukukuna Giriş", "1982 Anayasası Genel Esasları", "Temel Hak ve Hürriyetler", "Yasama", "Yürütme", "Yargı", "İdare Hukuku", "İnsan Hakları"]
    },
    "KPSS Eğitim Bilimleri": {
        "Gelişim Psikolojisi": ["Bilişsel Gelişim", "Kişilik Gelişimi", "Ahlak Gelişimi", "Fiziksel Gelişim"],
        "Öğrenme Psikolojisi": ["Klasik Koşullanma", "Edimsel Koşullanma", "Sosyal Öğrenme", "Bilgi İşleme Kuramı", "Gestalt Kuramı"],
        "Öğretim İlke ve Yöntemleri": ["Öğretim İlkeleri", "Öğretim Modelleri", "Öğretim Stratejileri", "Öğretim Yöntem ve Teknikleri", "Kavram Öğretimi"],
        "Ölçme ve Değerlendirme": ["Temel Kavramlar", "Hata Türleri ve Korelasyon", "Güvenilirlik ve Geçerlilik", "Ölçme Araçları", "Test ve Madde İstatistikleri"],
        "Program Geliştirme": ["Eğitimin Temel Kavramları", "Program Tasarımı ve Modelleri", "İhtiyaç Belirleme", "İçerik Düzenleme Yaklaşımları"],
        "Rehberlik": ["Rehberlik Türleri ve İlkeleri", "Öğrenci Kişilik Hizmetleri", "Bireyi Tanıma Teknikleri", "Özel Eğitim"]
    },
    "KPSS ÖABT Lise Matematik": {
        "ÖABT Analiz (%24)": ["Fonksiyonlar, Limit ve Süreklilik", "Türev ve Uygulamaları", "İntegral ve Uygulamaları", "Diziler ve Seriler", "Çok Değişkenli Fonksiyonlar"],
        "ÖABT Cebir (%16)": ["Mantık, Kümeler ve Bağıntı", "Soyut Cebir (Grup, Halka, Cisim)", "Lineer Cebir (Matris, Determinant)", "Vektör Uzayları ve Lineer Dönüşümler", "Sayılar Teorisi"],
        "ÖABT Geometri (%16)": ["Analitik Geometri (Düzlem ve Uzay)", "Sentetik Geometri (Çokgenler, Çember)", "Dönüşümler Geometrisi"],
        "ÖABT Uygulamalı Matematik (%24)": ["Diferansiyel Denklemler (1. ve Yüksek Mertebe)", "Laplace Dönüşümleri", "Olasılık ve İstatistik (Dağılımlar)"],
        "ÖABT Alan Eğitimi (%20)": ["Matematik Öğretim Yaklaşımları", "Kavram Yanılgıları ve Giderilmesi", "Lise Matematik Öğretim Programı", "Problem Çözme Süreçleri"]
    },
    "KPSS ÖABT İlköğretim Matematik": {
        "ÖABT Analiz": ["Fonksiyonlar ve Limit", "Türev ve Uygulamaları", "İntegral ve Uygulamaları", "Diziler ve Seriler"],
        "ÖABT Cebir": ["Soyut Matematik (Kümeler, Mantık)", "Lineer Cebir (Matris, Determinant, Vektör)", "Sayılar Teorisi", "Soyut Cebir"],
        "ÖABT Geometri": ["Düzlem Geometrisi", "Analitik Geometri", "Dönüşümler Geometrisi"],
        "ÖABT Uygulamalı Matematik": ["Diferansiyel Denklemler", "Olasılık ve İstatistik"],
        "ÖABT Alan Eğitimi": ["Ortaokul Matematik Öğretim Programı", "Kavram Yanılgıları", "Öğretim Yöntem ve Teknikleri"]
    },
    "AGS (Akademi Giriş Sınavı)": {
        "Sözel Yetenek": ["Sözcükte Anlam", "Cümlede Anlam", "Anlatımın Oluşması", "Paragrafta Anlam", "Sözel Mantık"],
        "Sayısal Yetenek": ["Temel Matematik", "Grafik ve Tablo Yorumlama", "Mantıksal Muhakeme Problemleri"],
        "Tarih": ["Osmanlı Öncesi Türk Devletleri Tarihi (Siyasal, sosyal, ekonomik ve kültürel gelişmeler)", "Osmanlı Tarihi (XIII. yüzyıldan XX. yüzyıl başlarına kadar yaşanan siyasal, sosyal, ekonomik ve kültürel gelişmeler)", "Atatürk İlkeleri ve İnkılap Tarihi (XX. yüzyıl başından XX. yüzyılın ortalarına kadar, Osmanlı Devleti'nin yıkılışından İkinci Dünya Savaşı'nın sonuna kadar Türkiye tarihinde yaşanan siyasal, sosyal, ekonomik ve kültürel gelişmeler)", "Çağdaş Türk ve Dünya Tarihi (XX. yüzyılın başlangıcından günümüze kadar dünyada; İkinci Dünya Savaşı'ndan günümüze kadar Türkiye'de yaşanan siyasal, sosyal, ekonomik ve kültürel gelişmeler)"],
        "Türkiye Coğrafyası": ["Türkiye Fiziki Coğrafyası", "Türkiye Beşerî ve Ekonomik Coğrafyası"],
        "Eğitim Bilimleri ve Türk Millî Eğitim Sistemi": ["Eğitim Tarihi, Felsefi, Toplumsal, Ekonomik ve Politik Temelleri", "Öğretim Yöntem ve Teknikleri", "Sınıf Yönetimi", "Program Okuryazarlığı", "Eğitimde Ölçme ve Değerlendirme", "Öğrenme Psikolojisi", "Gelişim Psikolojisi", "Rehberlik", "Eğitim ve Öğretim Teknolojileri", "Türk Millî Eğitim Sisteminin Genel Yapısı", "Türkiye Yüzyılı Maarif Modeli"],
        "Mevzuat": ["Türkiye Cumhuriyeti Anayasası (Kanun Numarası: 2709, Kabul Tarihi: 18/10/1982), İnsan Hakları Hukuku", "1739 sayılı Millî Eğitim Temel Kanunu", "222 sayılı İlköğretim ve Eğitim Kanunu", "7528 sayılı Öğretmenlik Mesleği Kanunu"]
    },
    "YDT(DİL)": {
        "İngilizce": [
            "Vocabulary (Kelime Bilgisi)",
            "Grammar (Gramer & Dilbilgisi)",
            "Cloze Test",
            "Cümle Tamamlama",
            "İngilizce - Türkçe Çeviri",
            "Türkçe - İngilizce Çeviri",
            "Paragraf Okuduğunu Anlama",
            "Diyalog Tamamlama",
            "Anlamca En Yakın Cümleyi Bulma (Restatement)",
            "Duruma Uygun Düşen Cümle (Situation)",
            "Paragraf Tamamlama",
            "Anlam Bütünlüğünü Bozan Cümle (Irrelevant)"
        ]
    },
    # ... AGS ve diğer mevcut sınavların burada bitiyor. Sonuna virgül koymayı unutma!
    
    "5. Sınıf": {
        "5. Sınıf Türkçe": [],
        "5. Sınıf Matematik": [],
        "5. Sınıf Fen Bilimleri": [],
        "5. Sınıf Sosyal Bilgiler": [],
        "5. Sınıf İngilizce": [],
        "5. Sınıf Din Kültürü": []
    },
    "6. Sınıf": {
        "6. Sınıf Türkçe": [],
        "6. Sınıf Matematik": [],
        "6. Sınıf Fen Bilimleri": [],
        "6. Sınıf Sosyal Bilgiler": [],
        "6. Sınıf İngilizce": [],
        "6. Sınıf Din Kültürü": []
    },
    "7. Sınıf": {
        "7. Sınıf Türkçe": [],
        "7. Sınıf Matematik": [],
        "7. Sınıf Fen Bilimleri": [],
        "7. Sınıf Sosyal Bilgiler": [],
        "7. Sınıf İngilizce": [],
        "7. Sınıf Din Kültürü": []
    },
    "8. Sınıf (LGS)": {
        "8. Sınıf Türkçe": [],
        "8. Sınıf Matematik": [],
        "8. Sınıf Fen Bilimleri": [],
        "8. Sınıf T.C. İnkılap Tarihi": [],
        "8. Sınıf İngilizce": [],
        "8. Sınıf Din Kültürü": []
    },
    "9. Sınıf": {
        "9. Sınıf Türk Dili ve Edebiyatı": [],
        "9. Sınıf Matematik": [],
        "9. Sınıf Fizik": [],
        "9. Sınıf Kimya": [],
        "9. Sınıf Biyoloji": [],
        "9. Sınıf Tarih": [],
        "9. Sınıf Coğrafya": [],
        "9. Sınıf İngilizce": []
    },
    "10. Sınıf": {
        "10. Sınıf Türk Dili ve Edebiyatı": [],
        "10. Sınıf Matematik": [],
        "10. Sınıf Fizik": [],
        "10. Sınıf Kimya": [],
        "10. Sınıf Biyoloji": [],
        "10. Sınıf Tarih": [],
        "10. Sınıf Coğrafya": [],
        "10. Sınıf İngilizce": []
    },
    "11. Sınıf": {
        "11. Sınıf Türk Dili ve Edebiyatı": [],
        "11. Sınıf Matematik": [],
        "11. Sınıf Fizik": [],
        "11. Sınıf Kimya": [],
        "11. Sınıf Biyoloji": [],
        "11. Sınıf Tarih": [],
        "11. Sınıf Coğrafya": [],
        "11. Sınıf İngilizce": []
    },
    "12. Sınıf": {
        "12. Sınıf Türk Dili ve Edebiyatı": [],
        "12. Sınıf Matematik": [],
        "12. Sınıf Fizik": [],
        "12. Sınıf Kimya": [],
        "12. Sınıf Biyoloji": [],
        "12. Sınıf T.C. İnkılap Tarihi": [],
        "12. Sınıf Coğrafya": [],
        "12. Sınıf İngilizce": []
    }
}

if not os.path.exists("ogrenci_fotolar"):
    os.makedirs("ogrenci_fotolar")

# --- 2. PUAN TAHMİN ALGORİTMASI ---
def puan_ve_siralama_tahmin_et(deneme_turu, toplam_net, netler_dict=None):
    if not netler_dict: netler_dict = {}
    if deneme_turu == "TYT Denemesi":
        puan = 100 + (toplam_net * 3.33)
        if toplam_net >= 100: sira = "1K - 20K"
        elif toplam_net >= 80: sira = "20K - 100K"
        elif toplam_net >= 60: sira = "100K - 300K"
        elif toplam_net >= 40: sira = "300K - 800K"
        else: sira = "800K+"
        return min(500, round(puan, 2)), sira
    elif "AGS" in deneme_turu:
        puan = 50.0 + (toplam_net * 0.625)
        return min(100, round(puan, 2)), "Belirsiz"
    elif "KPSS" in deneme_turu:
        puan = 45.0 + (toplam_net * 0.5)
        return min(100, round(puan, 2)), "Belirsiz"
    elif deneme_turu == "AYT Sayısal Denemesi":
        tyt_neti = netler_dict.get("TYT Toplam Neti", 0)
        ayt_neti = toplam_net - tyt_neti
        puan = 100 + (tyt_neti * 1.33) + (ayt_neti * 3.0) 
        if puan >= 450: sira = "1K - 20K"
        elif puan >= 350: sira = "20K - 100K"
        elif puan >= 250: sira = "100K - 300K"
        else: sira = "300K+"
        return min(500, round(puan, 2)), sira
    return 0, "-"

# --- 3. VERİTABANI İŞLEMLERİ (SUPABASE BULUT SİSTEMİ) ---
# UYARI: init_db() fonksiyonu kaldırıldı çünkü tablolar doğrudan Supabase bulutunda oluşturuldu.

def program_getir(ogrenci_id, hafta_adi):
    res = supabase.table("calisma_programi").select("*").eq("ogrenci_id", ogrenci_id).eq("hafta_adi", hafta_adi).execute()
    if len(res.data) > 0:
        row = res.data[0]
        return (row['pazartesi'], row['sali'], row['carsamba'], row['persembe'], row['cuma'], row['cumartesi'], row['pazar'], row['haftalik_not'])
    return None

def program_kaydet(ogrenci_id, hafta_adi, p, sa, ca, pe, cu, ct, pa, notu):
    res = supabase.table("calisma_programi").select("id").eq("ogrenci_id", ogrenci_id).eq("hafta_adi", hafta_adi).execute()
    data = {
        "ogrenci_id": ogrenci_id, "hafta_adi": hafta_adi,
        "pazartesi": p, "sali": sa, "carsamba": ca, "persembe": pe,
        "cuma": cu, "cumartesi": ct, "pazar": pa, "haftalik_not": notu
    }
    if len(res.data) > 0:
        supabase.table("calisma_programi").update(data).eq("ogrenci_id", ogrenci_id).eq("hafta_adi", hafta_adi).execute()
    else:
        supabase.table("calisma_programi").insert(data).execute()

def odev_ekle(ogrenci_id, ders, kaynak_konu, verilen_soru):
    tarih_bugun = datetime.now().strftime("%d.%m.%Y")
    data = {
        "ogrenci_id": ogrenci_id, "tarih": tarih_bugun, "ders": ders,
        "kaynak_konu": kaynak_konu, "verilen_soru": verilen_soru,
        "durum": "Bekleniyor"
    }
    supabase.table("odev_takip").insert(data).execute()

def konulari_ata(ogrenci_id, sinav_turleri_str):
    # 1. Veritabanındaki mevcut konuları alıyoruz
    res = supabase.table("konu_takip").select("id, ders, konu").eq("ogrenci_id", ogrenci_id).execute()
    mevcut_konular = {f"{row['ders']}-{row['konu']}": row['id'] for row in res.data}
    
    gruplar = sinav_turleri_str.split(', ') if sinav_turleri_str else []
    guncel_konular = set()
    
    # 2. Kodda şu an yazılı olan konuları bul ve Ekle
    for grup in gruplar:
        if grup in SINAV_MÜFREDATI:
            for ders, konular in SINAV_MÜFREDATI[grup].items():
                for konu in konular:
                    key = f"{ders}-{konu}"
                    guncel_konular.add(key)
                    if key not in mevcut_konular:
                        supabase.table("konu_takip").insert({"ogrenci_id": ogrenci_id, "ders": ders, "konu": konu, "durum": "Başlanmadı"}).execute()
                        
    # 3. Silinmiş/Eski Konuları Temizle
    for key, kayit_id in mevcut_konular.items():
        if key not in guncel_konular:
            supabase.table("konu_takip").delete().eq("id", kayit_id).execute()

def ogrenci_ekle(ogrenci_no, ad, tur_str, tel, v_ad, v_tel, hedef):
    # ÇOKLU ÖĞRETMEN KİLİDİ: Öğrenci, o an giriş yapan öğretmenin ID'si ile kaydedilir
    aktif_ogretmen = st.session_state.get('aktif_ogretmen_id') 
    
    data = {
        "ogretmen_id": aktif_ogretmen,
        "ogrenci_no": ogrenci_no, "ad_soyad": ad, "sinav_turu": tur_str,
        "telefon": tel, "veli_ad": v_ad, "veli_telefon": v_tel
    }
    res = supabase.table("ogrenciler").insert(data).execute()
    if res.data:
        ogr_id = res.data[0]['id']
        konulari_ata(ogr_id, tur_str)

def deneme_ekle(ogrenci_id, deneme_adi, deneme_turu, kapsam, net_sozlugu, cozulen_soru):
    tarih_bugun = pd.Timestamp.now().strftime("%Y-%m-%d")
    netler_json = json.dumps(net_sozlugu, ensure_ascii=False)
    toplam_net = sum(net_sozlugu.values()) if net_sozlugu else 0.0
    
    data = {
        "ogrenci_id": int(ogrenci_id),
        "deneme_adi": str(deneme_adi),
        "kapsam": str(kapsam),
        "deneme_turu": str(deneme_turu),
        "netler_json": netler_json,
        "toplam_net": float(toplam_net),
        "raporlandi": 0,
        "tarih": tarih_bugun,
        "cozulen_soru": int(cozulen_soru)
    }
    
    supabase.table("denemeler").insert(data).execute()

def ogrenci_sil(ogrenci_id):
    supabase.table("denemeler").delete().eq("ogrenci_id", ogrenci_id).execute()
    supabase.table("konu_takip").delete().eq("ogrenci_id", ogrenci_id).execute()
    supabase.table("calisma_programi").delete().eq("ogrenci_id", ogrenci_id).execute()
    supabase.table("odev_takip").delete().eq("ogrenci_id", ogrenci_id).execute()
    supabase.table("haftalik_analiz").delete().eq("ogrenci_id", ogrenci_id).execute()
    supabase.table("ogrenci_kaynaklari").delete().eq("ogrenci_id", ogrenci_id).execute()
    # En son öğrenciyi siliyoruz
    supabase.table("ogrenciler").delete().eq("id", ogrenci_id).execute()

# --- 4. SAYFA AYARLARI ---

st.title("🎓 ÖĞRENCİ TAKİP SİSTEMİ")
st.markdown("---")
secenekler = list(SINAV_MÜFREDATI.keys())

# --- 5. SOL MENÜ ---
logo_yolu = "yenı_logo.png"
if os.path.exists(logo_yolu):
    c1, c2, c3 = st.sidebar.columns([1, 50, 1]) 
    with c2: st.image(Image.open(logo_yolu), use_container_width=True)

MOTIVASYON_SOZLERI = [
    ("Matematik, evrenin yazıldığı dildir.", "Galileo Galilei"),
    ("Başarı, küçük çabaların her gün tekrar edilmesidir.", "Robert Collier"),
    ("Matematikte zeka, sabırdan sonra gelir.", "Cahit Arf"),
    ("Hayatta en hakiki mürşit ilimdir.", "Mustafa Kemal Atatürk"),
("Bütün ümidim gençliktedir.", "Mustafa Kemal Atatürk"),
("Muallimler! Yeni nesil sizlerin eseri olacaktır.", "Mustafa Kemal Atatürk"),
("En büyük savaş, cahilliğe karşı yapılan savaştır.", "Mustafa Kemal Atatürk"),
("İstikbal göklerdedir.", "Mustafa Kemal Atatürk"),
("Milletleri kurtaranlar yalnız ve ancak öğretmenlerdir.", "Mustafa Kemal Atatürk"),
("Hayatta en hakiki mürşit ilimdir, fendir.", "Mustafa Kemal Atatürk"),
("Türk milletinin yürümekte olduğu terakki ve medeniyet yolunda elinde ve kafasında tuttuğu meşale, müspet ilimdir.", "Mustafa Kemal Atatürk"),

("Matematik, bilimlerin kraliçesi, aritmetik de matematiğin kraliçesidir.", "Carl Friedrich Gauss"),
("Matematiksel keşifler, ilkbaharda ormanda açan menekşeler gibidir; onların mevsimini hiçbir insan ne öne çekebilir ne de geciktirebilir.", "Carl Friedrich Gauss"),
("Matematiğin özü özgürlüğünde yatar.", "Georg Cantor"),
("Matematikte bir soru ortaya koyma sanatı, onu çözme sanatından daha yüksek bir değere sahip olmalıdır.", "Georg Cantor"),
("Bilmeliyiz. Bileceğiz.", "David Hilbert"),
("Matematikte ilerleme, fikirlerle sağlanır; uzun hesaplamalarla değil.", "David Hilbert"),
("Matematik yapma sanatı, genelliğin bütün tohumlarını içinde barındıran özel durumu bulmaktır.", "David Hilbert"),
("Matematiksel bilim benim görüşüme göre bölünmez bir bütündür.", "David Hilbert"),
("Bir matematikçi, bir ressam veya şair gibi, desenlerin yaratıcısıdır.", "G. H. Hardy"),
("Matematikle yalnızca yaratıcı bir sanat olarak ilgileniyorum.", "G. H. Hardy"),
("Büyük matematikte, kaçınılmazlık ve ekonomi ile birleşmiş çok yüksek derecede beklenmediklik vardır.", "G. H. Hardy"),
("Matematikçinin desenleri, ressamın veya şairin desenleri gibi güzel olmalıdır.", "G. H. Hardy"),
("Matematik, en çeşitli olayları karşılaştırır ve onları birleştiren gizli benzerlikleri ortaya çıkarır.", "Joseph Fourier"),
("Doğa yasaları matematiğin diliyle yazılmıştır; bu dilin sembolleri üçgenler, daireler ve diğer geometrik şekillerdir.", "Galileo Galilei"),
("Matematikte güzellik duygusu, sayıların ve şekillerin uyumu ve geometrik zarafet vardır.", "Henri Poincaré"),
("Matematik, farklı şeylere aynı adı verme sanatıdır.", "Henri Poincaré"),
("Matematikteki güzellik, matematikçilerin bildiği gerçek bir estetik duygudur.", "Henri Poincaré"),
("Matematik, yaratıcı bir sanattır.", "G. H. Hardy"),
("Bir matematiksel teori, onu sokakta karşılaştığınız ilk kişiye açıklayabilecek kadar açık hale getirilmedikçe tamamlanmış sayılmaz.", "David Hilbert"),
("Sonsuzluk! Başka hiçbir soru insan ruhunu bu kadar derinden harekete geçirmemiştir.", "David Hilbert"),
("Matematiksel bilimler ırk veya coğrafi sınır tanımaz; matematik için kültürel dünya tek bir ülkedir.", "David Hilbert"),

("Hayal gücü bilgiden daha önemlidir.", "Albert Einstein"),
("Her şey mümkün olduğunca basit yapılmalıdır, ama daha basit değil.", "Albert Einstein"),
("Bilgi sınırlıdır. Hayal gücü ise bütün dünyayı kuşatır.", "Albert Einstein"),

("Eğitim, dünyayı değiştirmek için kullanabileceğiniz en güçlü silahtır.", "Nelson Mandela"),
("Başarı, coşkunuzu kaybetmeden başarısızlıktan başarısızlığa yürümektir.", "Winston Churchill"),
("Dünyada hiçbir şey azim ve kararlılığın yerini tutamaz.", "Calvin Coolidge"),
("Başarılı olmak için yeteneğinizden çok kararlılığınız önemlidir.", "Anonim"),
("Başarı, küçük çabaların her gün tekrarlanmasının sonucudur.", "Anonim"),
("Ne kadar yavaş gittiğiniz önemli değil; yeter ki durmayın.", "Anonim"),
("Başlamak için mükemmel olmayı bekleme.", "Anonim"),
("Bugünkü emeğin, yarının özgüvenidir.", "Anonim"),
("Zor olduğu için vazgeçme; vazgeçtiğin için zor kalır.", "Anonim"),
("Başarısızlık son değildir; vazgeçmek sondur.", "Anonim"),
("Bugün yapmadığın çalışma, yarının stresidir.", "Anonim"),
("Her gün biraz daha iyi olmak, zamanla büyük bir fark yaratır.", "Anonim"),
("Küçük adımlar da seni hedefe götürür.", "Anonim"),
("Düştüğün yer, kalktığın yer olabilir.", "Anonim"),
("Henüz başaramamış olman, başaramayacağın anlamına gelmez.", "Anonim"),
("Çözemediğin soru, henüz çözmediğin sorudur.", "Anonim"),
("Her yanlış, doğruya giden yolda bir adımdır.", "Anonim"),
("Zor sorular, güçlü düşünmeyi öğretir.", "Anonim"),
("Matematikte başarı, en zeki olmak değil; vazgeçmeden düşünmeye devam etmektir.", "Anonim"),
("Bir soruyu çözemiyorsan, pes etmeden önce farklı bir yoldan dene.", "Anonim"),
("Her çözdüğün soru, bir sonraki soruyu biraz daha kolaylaştırır.", "Anonim"),
("Bugün çözemediğin soru, yarın çözdüğün soru olabilir.", "Anonim"),
("Çalışmanın karşılığı bazen hemen görünmez; ama hiçbir emek kaybolmaz.", "Anonim"),
("Hedefin büyükse, sabrın da büyük olmalı.", "Anonim"),
("Bir gün çok çalışmak yerine, her gün biraz çalış.", "Anonim"),
("Başarı, mükemmel olmaktan değil, devam etmekten geçer.", "Anonim"),
("Kendinle yarış; dün olduğundan daha iyi olman yeter.", "Anonim"),
("Bugün attığın küçük bir adım, yarın büyük bir fark yaratabilir.", "Anonim"),
("Disiplin, motivasyonun olmadığı günlerde seni hedefinde tutar.", "Anonim"),
("Hedeflerine ulaşmak için her gün yeniden başlamayı göze al.", "Anonim"),
("Zorlanıyorsan gelişiyorsun.", "Anonim"),
("Kendine zaman tanı; hiçbir başarı bir gecede oluşmaz.", "Anonim"),
("Başarı, bir gecede değil, her gün verilen emekle oluşur.", "Anonim"),
("Bugün çalışırsan yarın kendine teşekkür edersin.", "Anonim"),
("Bahane bulmak zamanı tüketir, çalışmak zamanı değerlendirir.", "Anonim"),
("Kendine verdiğin sözü tuttuğun her gün biraz daha güçlenirsin.", "Anonim"),
("Hedefine ulaşmanın yolu, her gün biraz daha yaklaşmaktır.", "Anonim"),
("Bir soru daha çöz. Bir konu daha öğren. Bir adım daha at.", "Anonim"),
("Kazanmak isteyen önce vazgeçmemeyi öğrenir.", "Anonim"),
("Senin sınırın, çoğu zaman düşündüğünden daha ileridedir.", "Anonim"),
("Başarı, kendini başkalarıyla değil, dünkü halinle kıyaslamaktır.", "Anonim"),
("Büyük hedefler, küçük ama sürekli adımlarla gerçekleşir.", "Anonim"),
("Bugünün çalışması, yarının başarısına dönüşür.", "Anonim"),
("Her çözdüğün problem, zihnini biraz daha güçlendirir.", "Anonim"),
("Soruyu çözemediğin an, öğrenmenin başladığı andır.", "Anonim"),
("Bir problemi çözmek için önce onu anlamak gerekir.", "Anonim"),
("Matematik ezberlemekten çok, düşünmeyi öğrenmektir.", "Anonim"),
("Yanlış yaptığın soru, sana doğru yaptığın sorudan daha fazlasını öğretebilir.", "Anonim"),
("Matematikte hızdan önce düşünmeyi öğren.", "Anonim"),
("Bugün zor olan, yarın senin gücün olacak.", "Anonim"),
("Mücadele ettiğin şey, sonunda seni güçlendirir.", "Anonim"),
("Yol uzun olabilir; önemli olan yürümeye devam etmektir.", "Anonim"),
("Hedefine ulaşmak için her gün biraz daha iyi ol.", "Anonim"),
("Çalışmak, gelecekteki kendine yapacağın en büyük iyiliklerden biridir.", "Anonim"),
("Kendine inanmadığın günlerde bile çalışmaya devam et.", "Anonim"),
("Başarı, yetenekten önce süreklilik ister.", "Anonim"),
("Bir gün değil, her gün çalış.", "Anonim"),
("Hiçbir soru, üzerinde yeterince düşündüğün zaman sonsuza kadar zor kalmaz.", "Anonim"),
("Her deneme seni sonuca biraz daha yaklaştırır.", "Anonim"),
("Bugünkü küçük fedakârlıklar, yarının büyük sonuçlarını oluşturur.", "Anonim"),
("Kendini geliştirmek için her gün bir fırsattır.", "Anonim"),
("Başarının en önemli adımı, başlamaya karar vermektir.", "Anonim"),
("Pes etmek için bir sebep arama; devam etmek için bir sebep bul.", "Anonim"),
("Hedefin seni korkutuyorsa, doğru büyüklüktedir.", "Anonim"),
("Bugün verdiğin emek, yarın karşına sonuç olarak çıkar.", "Anonim"),
("Bir yanlış cevap, doğru cevaba giden yolda değerli bir adımdır.", "Anonim"),
("Her gün attığın adımlar küçük olabilir; önemli olan geriye gitmemendir.", "Anonim"),
("Başarı, vazgeçmeyenlerin hikâyesidir.", "Anonim"),
("Zorlandığın yerde pes etmek yerine biraz daha düşün.", "Anonim"),
("Kendine yatırım yaptığın hiçbir gün boşa gitmez.", "Anonim"),
("Bugün çalışmak istememen, bugün çalışmaman gerektiği anlamına gelmez.", "Anonim"),
("Motivasyon başlatır, disiplin devam ettirir.", "Anonim"),
("Hedefine ulaşmak için önce bugününü kazan.", "Anonim"),
("Her gün bir önceki günden biraz daha iyi ol.", "Anonim"),
("Çözdüğün her soru, hedefindeki sana biraz daha yaklaştırır.", "Anonim"),
("Başarı, tekrar tekrar denemeye cesaret etmektir.", "Anonim"),
("Zor soruların karşısında kalmak, zihnini güçlendirir.", "Anonim"),
("Bugün yapabileceğin şeyi yarına bırakma.", "Anonim"),
("Küçük ilerlemeleri küçümseme; büyük başarılar onlardan oluşur.", "Anonim"),
("Hedefine giden yolda hızından çok sürekliliğin önemlidir.", "Anonim"),
("Çalıştığın her konu, gelecekteki yükünü biraz daha azaltır.", "Anonim"),
("Bugün vazgeçmezsen, yarın daha güçlü başlayacaksın.", "Anonim"),
("Kendine güvenmek, çalışmanın yerini tutmaz; ama çalışmaya başlamanı sağlar.", "Anonim"),
("Başarılı olmak istiyorsan, zorlandığın yerde kalmayı öğren.", "Anonim"),
("Her soru bir engel değil, bir antrenmandır.", "Anonim"),
("Sınav günü geldiğinde keşke dememek için bugün elinden geleni yap.", "Anonim"),
("Bugünkü çalışma, sınav günündeki rahatlığındır.", "Anonim"),
("Hedefin için yaptığın hiçbir çalışma küçük değildir.", "Anonim"),
("Kendine verdiğin sözleri tutmak, başarıya giden yolun başlangıcıdır.", "Anonim"),
("Biraz daha sabret. Biraz daha çalış. Biraz daha dene.", "Anonim")
]
secilen_soz = random.choice(MOTIVASYON_SOZLERI)

st.sidebar.markdown(f"""
<div style="background-color: #f8f9fa; border-left: 4px solid #d35400; padding: 12px; border-radius: 4px; margin-bottom: 25px;">
    <p style="color: #2c3e50; font-size: 13px; font-style: italic; margin: 0;">"{secilen_soz[0]}"</p>
    <p style="color: #7f8c8d; font-size: 11px; margin-top: 6px; font-weight: bold; text-align: right;">- {secilen_soz[1]}</p>
</div>
""", unsafe_allow_html=True)

if st.session_state['rol'] == "ADMIN":
    st.sidebar.header("➕ Yeni Öğrenci Ekle")
    with st.sidebar.form("ogrenci_ekle_form", clear_on_submit=True):
        ogrenci_no = st.text_input("Öğrenci Numarası (Özel ID)")
        ad_soyad = st.text_input("Öğrenci Adı Soyadı")
        secilen_turler = st.multiselect("Öğrenciye Yüklenecek Müfredatlar", secenekler, default=["TYT"])
        telefon = st.text_input("Öğrenci Telefonu")
        veli_ad = st.text_input("Veli Adı Soyadı")
        veli_telefon = st.text_input("Veli Telefonu")
        hedef_net = st.number_input("Hedeflenen Toplam Net", min_value=0, max_value=120, value=80)
        
        if st.form_submit_button("Öğrenciyi Kaydet"):
            if ad_soyad:
                ogrenci_ekle(ogrenci_no if ogrenci_no else "-", ad_soyad, ", ".join(secilen_turler), telefon, veli_ad, veli_telefon, hedef_net)
                st.sidebar.success(f"{ad_soyad} eklendi!")
                st.rerun()
            else:
                st.sidebar.error("Lütfen öğrenci adını giriniz!")

# ==============================================================================
# ANA SAYFA ÜST KISIM: EŞİT BOYUTLU TARİH VE CANLI AKAN SAAT KUTULARI
# ==============================================================================
from datetime import date
import streamlit.components.v1 as components

bugun = date.today()
yks_tarihi = date(2027, 6, 19)
lgs_tarihi = date(2027, 6, 6)

kalan_yks = max(0, (yks_tarihi - bugun).days)
kalan_lgs = max(0, (lgs_tarihi - bugun).days)

# Sisteme giren öğretmenin adını alıyoruz (Eğer isim bulamazsa varsayılan olarak EMİR HOCA yazar)
aktif_ogretmen_adi = st.session_state.get('ad_soyad', 'EMİR HOCA')

# 1. Üst Kurumsal Karşılama Bannerı (Dinamik Hale Getirildi)
st.markdown(f"""
<div class="ots-header">
    <h1>🎓 {aktif_ogretmen_adi.upper()} — ÖĞRENCİ TAKİP & KOÇLUK PANELİ</h1>
    <p>Öğrenci gelişimini, haftalık çalışma programlarını, ödevleri ve sınav netlerini tek ekrandan yönetin.</p>
</div>
""", unsafe_allow_html=True)
# 2. Sayaç Sütunları (4'lü Sabit Yapı - HİÇ BOZULMADI)
col_sayac1, col_sayac2, col_sayac3, col_sayac4 = st.columns(4)

with col_sayac1:
    st.markdown(f"""
    <div class="sayac-kutu">
        <div class="sayac-baslik">⏳ YKS'YE</div>
        <div class="sayac-sayi">{kalan_yks}</div>
        <div class="sayac-alt">GÜN KALDI</div>
    </div>
    """, unsafe_allow_html=True)

with col_sayac2:
    st.markdown(f"""
    <div class="sayac-kutu">
        <div class="sayac-baslik">🎯 LGS'YE</div>
        <div class="sayac-sayi">{kalan_lgs}</div>
        <div class="sayac-alt">GÜN KALDI</div>
    </div>
    """, unsafe_allow_html=True)

# 3. Kutu: Bugünün Tarihi
with col_sayac3:
    st.markdown(f"""
    <div class="sayac-kutu">
        <div class="sayac-baslik">📅 BUGÜNÜN TARİHİ</div>
        <div class="sayac-sayi" style="font-size: 20px; padding: 6px 0; color: #1e293b;">{bugun.strftime('%d.%m.%Y')}</div>
        <div class="sayac-alt">ÇALIŞMA GÜNÜ</div>
    </div>
    """, unsafe_allow_html=True)

# 4. Kutu: Canlı Akan Saat ve Saniye
with col_sayac4:
    components.html("""
    <style>
        body { margin: 0; background-color: transparent; }
        .sayac-kutu {
            background: #ffffff; border-radius: 12px; padding: 16px; text-align: center;
            border: 1px solid #e2e8f0; border-top: 4px solid #c5a059;
            box-shadow: 0 4px 12px rgba(0,0,0,0.05); font-family: sans-serif; box-sizing: border-box;
        }
        .sayac-baslik { font-size: 13px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; }
        .sayac-sayi { font-size: 22px; font-weight: 800; color: #1e293b; margin: 6px 0; }
        .sayac-alt { font-size: 12px; color: #94a3b8; }
    </style>
    <div class="sayac-kutu">
        <div class="sayac-baslik">🕒 ANLIK SAAT</div>
        <div id="canli-saat" class="sayac-sayi">00:00:00</div>
        <div class="sayac-alt">AKTARIM AKTİF</div>
    </div>
    <script>
        function saatGuncelle() {
            const simdi = new Date();
            const saat = String(simdi.getHours()).padStart(2, '0');
            const dakika = String(simdi.getMinutes()).padStart(2, '0');
            const saniye = String(simdi.getSeconds()).padStart(2, '0');
            document.getElementById('canli-saat').innerHTML = saat + ":" + dakika + ":" + saniye;
        }
        setInterval(saatGuncelle, 1000);
        saatGuncelle();
    </script>
    """, height=128)

# --- YENİ NESİL ÖSYM HABER BANDI ---
import datetime

# ÖSYM 2026/2027 Resmi Sınav Takvimi
diger_sinavlar = {
    "KPSS Önlisans": datetime.date(2026, 10, 4),
    "KPSS Ortaöğretim": datetime.date(2026, 10, 25),
    "KPSS DHBT": datetime.date(2026, 11, 1),
    "ALES/3": datetime.date(2026, 11, 22),
    "YÖKDİL/1": datetime.date(2027, 2, 28),
    "MSÜ": datetime.date(2027, 3, 28),
    "YDS/1": datetime.date(2027, 4, 18),
    "ALES/1": datetime.date(2027, 4, 25),
    "DGS": datetime.date(2027, 6, 30),
    "KPSS Lisans (GY-GK)": datetime.date(2027, 7, 18),
    "KPSS Alan Bilgisi": datetime.date(2027, 7, 24),
    "KPSS ÖABT": datetime.date(2027, 8, 1)
}

ticker_metni = ""
for s_adi, s_tarih in diger_sinavlar.items():
    k_gun = (s_tarih - bugun).days
    if k_gun > 0:
        ticker_metni += f"&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; 📌 <b>{s_adi}:</b> <span style='color:#d4af37;'>{k_gun} GÜN</span>"

if ticker_metni:
    st.markdown(f"""
    <div style="background-color: #1e293b; border-radius: 8px; padding: 10px 15px; margin-top: 5px; margin-bottom: 25px; display: flex; align-items: center; box-shadow: 0 4px 6px rgba(0,0,0,0.1); border: 1px solid #334155;">
        <div style="background-color: #c5a059; color: #fff; padding: 5px 12px; border-radius: 6px; font-weight: 800; font-size: 13px; letter-spacing: 0.5px; margin-right: 15px; white-space: nowrap; box-shadow: 0 2px 4px rgba(0,0,0,0.2);">
            📢 ÖSYM TAKVİMİ
        </div>
        <marquee scrollamount="6" scrolldelay="40" style="color: #f8fafc; font-family: sans-serif; font-size: 15px; font-weight: 500;">
            {ticker_metni}
        </marquee>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown("<br>", unsafe_allow_html=True)
# --- 6. ANA EKRAN VE PROFİL PANELİ ---
# 1. BULUTTAN ÖĞRENCİ LİSTESİNİ ÇEK (Çoklu Öğretmen Filtresiyle)
if st.session_state['rol'] == "ADMIN":
    res = supabase.table("ogrenciler").select("*").eq("ogretmen_id", st.session_state['aktif_ogretmen_id']).execute()
else:
    res = supabase.table("ogrenciler").select("*").eq("id", st.session_state['kilitli_ogrenci_id']).execute()

df = pd.DataFrame(res.data) if res.data else pd.DataFrame()

if not df.empty:
    st.subheader("⚙️ Öğrenci Koçluk Paneli")
    
    # 1. ÖĞRENCİ SEÇİMİ KİLİDİ
    if st.session_state['rol'] == "ADMIN":
        # Admin tüm öğrencileri listeden seçebilir
        secili_id = st.selectbox(
            "İşlem Yapılacak Öğrenciyi Seçin:", 
            df['id'].tolist(), 
            format_func=lambda x: f"{df[df['id'] == x].iloc[0]['ad_soyad']}"
        )
    else:
        # Öğrenci listeyi göremez, sistem otomatik kendi ID'sini tanımlar
        secili_id = st.session_state['kilitli_ogrenci_id']
        secili_isim = df[df['id'] == secili_id].iloc[0]['ad_soyad']
        st.info(f"👤 Aktif Profil: {secili_isim} (Sadece Okuma Modu)")
        
    secili_ogrenci = df[df['id'] == secili_id].iloc[0]
    
    # KODUN KALBİ: Mevcut öğrencilerin eski verilerini silmeden, yeni eklenen dersleri otomatik atar.
    konulari_ata(secili_id, secili_ogrenci['sinav_turu'])
    
        # 2. SEKMELERİN KİLİTLENMESİ
    if st.session_state['rol'] == "ADMIN":
        sekme_listesi = [
            "📷 Profil", "📚 Kaynak Yönetimi", "📅 Çalışma Programı", "📝 Ödev Takibi", "🧠 MatKoç AI",
            "📊 Deneme Puanı", "📖 Ders Konuları", "📈 Haftalık Analiz", "👨‍👩‍👧 Veli Bilgilendirme",
            "🗓️ Ajanda", "✏️ Güncelle", "🗑️ Sil"
        ]
    else:
        # Öğrenci girdiğinde son 2 sekme (Güncelle ve Sil) kilitli görünür
        sekme_listesi = [
            "📷 Profil", "📚 Kaynak Yönetimi", "📅 Çalışma Programı", "📝 Ödev Takibi", "🧠 MatKoç AI",
            "📊 Deneme Puanı", "📖 Ders Konuları", "📈 Haftalık Analiz", "👨‍👩‍👧 Veli Bilgilendirme",
            "🗓️ Ajanda", "✏️ Güncelle", "🗑️ Sil"
        ]
    
    tab1, tab2, tab3, tab4, tab_ai, tab5, tab6, tab7, tab8, tab_ajanda, tab9, tab10 = st.tabs(sekme_listesi)
    
    # --- 1. PROFİL ---
    with tab1:
        col_foto, col_bilgi = st.columns([1, 2])
        with col_foto:
            foto_isim = f"{secili_id}.jpg"
            
            # 1. Resim Supabase'de var mı kontrol et
            mevcut_dosyalar = supabase.storage.from_("fotograflar").list()
            dosya_var_mi = False
            if mevcut_dosyalar:
                dosya_var_mi = any(dosya['name'] == foto_isim for dosya in mevcut_dosyalar)
            
            # Varsa fotoğrafı getir ve göster
            if dosya_var_mi:
                foto_url = supabase.storage.from_("fotograflar").get_public_url(foto_isim)
                st.image(foto_url, use_container_width=True)

            # 2. Yeni fotoğraf yükleme (Geçici hafıza yerine Supabase'e yükler)
            yuklenen_foto = st.file_uploader("Fotoğraf Yükle", type=['jpg', 'png', 'jpeg'], key=f"foto_{secili_id}")
            if yuklenen_foto:
                dosya_byte = yuklenen_foto.getvalue()
                supabase.storage.from_("fotograflar").upload(
                    file=dosya_byte,
                    path=foto_isim,
                    file_options={"content-type": yuklenen_foto.type, "upsert": "true"}
                )
                st.rerun()

        with col_bilgi:
            st.write(f"### {secili_ogrenci['ad_soyad']}")
            st.write(f"📚 **Sınav Grubu:** {secili_ogrenci['sinav_turu']} | 🆔 **No:** {secili_ogrenci['ogrenci_no']}")
            st.write(f"📞 **Öğrenci Tel:** {secili_ogrenci['telefon']}")
            st.write(f"👨‍👩‍👦 **Veli:** {secili_ogrenci['veli_ad']} ({secili_ogrenci['veli_telefon']})")
            
            hedef_degeri = secili_ogrenci.get('hedef_net', 80)
            if pd.isna(hedef_degeri) or hedef_degeri is None: hedef_degeri = 80
            st.write(f"🎯 **Hedef Toplam Net:** {int(hedef_degeri)}")
        
        # --- 2. KAYNAK YÖNETİMİ ---
    with tab2:
        st.markdown("### 📚 Öğrencinin Kaynakları ve İlerleme Durumu")
        
        # --- 1. YENİ KAYNAK EKLEME (SADECE ADMİN GÖRÜR) ---
        if st.session_state['rol'] == "ADMIN":
            with st.expander("➕ Yeni Kaynak / Soru Bankası Ekle", expanded=False):
                with st.form("kaynak_ekle_form", clear_on_submit=True):
                    col_k1, col_k2 = st.columns(2)
                    with col_k1:
                        k_ders = st.selectbox("Ders:", ["Matematik", "Geometri", "Fizik", "Kimya", "Biyoloji", "Türkçe", "Tarih", "Coğrafya", "Felsefe", "İngilizce"])
                        k_adi = st.text_input("Kaynak / Kitap Adı:", placeholder="Örn: 3D TYT Matematik Soru Bankası")
                        k_toplam = st.number_input("Kitabın Toplam Sayfa Sayısı:", min_value=1, value=300)
                    with col_k2:
                        k_yayin = st.text_input("Yayın Evi:", placeholder="Örn: 3D Yayınları")
                        k_foto = st.file_uploader("Kaynak Fotoğrafı Seçiniz (İsteğe Bağlı):", type=['png', 'jpg', 'jpeg'])
                    
                    if st.form_submit_button("Kaynağı Kaydet"):
                        if k_adi:
                            # Fotoğraf İşlemi (Supabase Storage'a Yükleme)
                            foto_ismi = ""
                            if k_foto is not None:
                                dosya_uzantisi = k_foto.name.split('.')[-1]
                                # ÇÖZÜM: Türkçe karakter hatasını engellemek için kitap adını dosya isminden çıkardık.
                                zaman_etiketi = pd.Timestamp.now().strftime("%H%M%S")
                                foto_ismi = f"yeni_kaynak_{secili_id}_{zaman_etiketi}.{dosya_uzantisi}"
                                
                                # Dosyayı Supabase'e yükle (Hata Yakalayıcı ile)
                                dosya_byte = k_foto.getvalue()
                                try:
                                    supabase.storage.from_("kaynaklar").upload(
                                        file=dosya_byte,
                                        path=foto_ismi,
                                        file_options={"content-type": k_foto.type, "upsert": "true"}
                                    )
                                except Exception as e:
                                    st.error(f"Fotoğraf yüklenirken Supabase Hatası: {str(e)}")
                                    st.stop()
                                    
                            # Supabase'e Kaydet
                            yeni_kaynak_data = {
                                "ogrenci_id": int(secili_id), "ders": k_ders, "kaynak_adi": k_adi,
                                "yayin_evi": k_yayin, "durum": "Aktif", "toplam_sayfa": int(k_toplam),
                                "mevcut_sayfa": 0, "foto_yolu": foto_ismi
                            }
                            supabase.table("ogrenci_kaynaklari").insert(yeni_kaynak_data).execute()
                            
                            st.success(f"'{k_adi}' başarıyla eklendi!")
                            st.rerun()
                        else:
                            st.error("Lütfen kaynak adını boş bırakmayın.")

        # --- KAYNAKLARI LİSTELEME ---
        res_kaynak = supabase.table("ogrenci_kaynaklari").select("*").eq("ogrenci_id", secili_id).order("id", desc=True).execute()
        df_kaynak = pd.DataFrame(res_kaynak.data) if res_kaynak.data else pd.DataFrame()

        if not df_kaynak.empty:
            for idx, row in df_kaynak.iterrows():
                
                t_sayfa = row.get('toplam_sayfa', 1) or 1 
                m_sayfa = row.get('mevcut_sayfa', 0) or 0
                yuzde = min((m_sayfa / t_sayfa) * 100, 100.0) 
                    
                # Kart tasarımı için border=True kullanıyoruz
                with st.container(border=True):
                    c1, c2, c3, c4 = st.columns([1.2, 3, 3, 2.5], vertical_alignment="center")
                    
                    with c1:
                        if row.get('foto_yolu'):
                            mevcut_dosyalar = supabase.storage.from_("kaynaklar").list()
                            dosya_var_mi = any(dosya['name'] == row['foto_yolu'] for dosya in mevcut_dosyalar) if mevcut_dosyalar else False
                            
                            if dosya_var_mi:
                                foto_url = supabase.storage.from_("kaynaklar").get_public_url(row['foto_yolu'])
                                st.image(foto_url, use_container_width=True)
                            else:
                                st.markdown("<div style='text-align: center; font-size: 40px; padding: 10px; border: 1px dashed #e2e8f0; border-radius: 8px; color: #cbd5e1;'>📘</div>", unsafe_allow_html=True)
                        else:
                            st.markdown("<div style='text-align: center; font-size: 40px; padding: 10px; border: 1px dashed #e2e8f0; border-radius: 8px; color: #cbd5e1;'>📘</div>", unsafe_allow_html=True)
                            
                    with c2:
                        st.markdown(f"<h4 style='margin-bottom: 0px; color: #1e293b;'>{row['kaynak_adi']}</h4>", unsafe_allow_html=True)
                        st.caption(f"**{row['ders']}** | {row['yayin_evi']}")
                             
                    with c3:
                        if yuzde == 100:
                            st.success("🎉 **KAYNAK BİTTİ**")
                        else:
                            st.markdown(f"**İlerleme:** %{int(yuzde)}")
                            st.progress(int(yuzde))
                            st.caption(f"{m_sayfa} / {t_sayfa} Sayfa Çözüldü")

                    with c4:
                        if st.session_state['rol'] == "ADMIN":
                            yeni_sayfa = st.number_input("Sayfa Güncelle:", min_value=0, max_value=int(t_sayfa), value=int(m_sayfa), key=f"sayfa_{row['id']}")
                            if st.button("Kaydet", key=f"btn_k_{row['id']}", use_container_width=True, type="primary"):
                                supabase.table("ogrenci_kaynaklari").update({"mevcut_sayfa": int(yeni_sayfa)}).eq("id", row['id']).execute()
                                st.rerun()

                    # YENİ EKLENEN KISIM: KAYNAK DÜZENLEME MENÜSÜ
                    if st.session_state['rol'] == "ADMIN":
                        with st.expander("✏️ Kaynağı Düzenle", expanded=False):
                            with st.form(key=f"duzenle_form_{row['id']}", clear_on_submit=True):
                                col_d1, col_d2 = st.columns(2)
                                with col_d1:
                                    g_adi = st.text_input("Kaynak Adı:", value=row['kaynak_adi'])
                                    g_yayin = st.text_input("Yayın Evi:", value=row['yayin_evi'])
                                with col_d2:
                                    g_toplam = st.number_input("Toplam Sayfa:", min_value=1, value=int(t_sayfa))
                                    g_foto = st.file_uploader("Yeni Fotoğraf (Değiştirmek istemiyorsanız boş bırakın):", type=['png', 'jpg', 'jpeg'], key=f"yeni_foto_{row['id']}")
                                
                                if st.form_submit_button("Değişiklikleri Kaydet"):
                                    guncellenecek_veri = {
                                        "kaynak_adi": g_adi,
                                        "yayin_evi": g_yayin,
                                        "toplam_sayfa": g_toplam
                                    }
                                    
                                    # Eğer yeni bir fotoğraf yüklendiyse Supabase'e gönder ve yolu güncelle
                                    if g_foto is not None:
                                        dosya_uzantisi = g_foto.name.split('.')[-1]
                                        
                                        # ÇÖZÜM: Türkçe karakter hatasını engellemek için sadece ID'ler ve saat kullanılıyor.
                                        zaman_etiketi = pd.Timestamp.now().strftime("%H%M%S")
                                        yeni_foto_ismi = f"guncel_kaynak_{secili_id}_{row['id']}_{zaman_etiketi}.{dosya_uzantisi}"
                                        
                                        dosya_byte = g_foto.getvalue()
                                        
                                        # HATA YAKALAYICI
                                        try:
                                            supabase.storage.from_("kaynaklar").upload(
                                                file=dosya_byte,
                                                path=yeni_foto_ismi,
                                                file_options={"content-type": g_foto.type}
                                            )
                                            guncellenecek_veri["foto_yolu"] = yeni_foto_ismi
                                        except Exception as e:
                                            st.error(f"Supabase Yükleme Hatası: {str(e)}")
                                            st.stop()
                                    
                                    # Veritabanında güncelleme işlemini yap
                                    supabase.table("ogrenci_kaynaklari").update(guncellenecek_veri).eq("id", row['id']).execute()
                                    st.success("Kaynak başarıyla güncellendi!")
                                    st.rerun()
        else:
            if st.session_state['rol'] == "ADMIN":
                st.info("Öğrenciye tanımlanmış kaynak bulunmuyor. Yukarıdaki butondan ekleyebilirsiniz.")
            else:
                st.info("Henüz eklenmiş bir kaynak bulunmuyor.")
    # --- 3. ÇALIŞMA PROGRAMI ---
    with tab3:
        import re
        import streamlit.components.v1 as components

        st.markdown("""
            <style>
            div[data-testid="stCheckbox"] label p {
                white-space: normal !important;
                word-break: break-word !important;
                font-size: 14px;
            }
            div[data-testid="stForm"] {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
                padding: 20px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.02);
            }
            textarea {
                background-color: #ffffff !important;
                border-radius: 8px !important;
            }
            </style>
        """, unsafe_allow_html=True)

        st.markdown("### 📅 Haftalık Çalışma Programı")

        saat_secenekleri = [f"{saat:02d}:{dakika:02d}" for saat in range(6, 24) for dakika in (0, 15, 30, 45)]
        gun_tanimi = [
            ("pazartesi", "📌 Pazartesi", "pazartesi", "📌"),
            ("sali", "📌 Salı", "sali", "📌"),
            ("carsamba", "📌 Çarşamba", "carsamba", "📌"),
            ("persembe", "📌 Perşembe", "persembe", "📌"),
            ("cuma", "📌 Cuma", "cuma", "📌"),
            ("cumartesi", "🔥 Cumartesi", "cumartesi", "🔥"),
            ("pazar", "🍀 Pazar", "pazar", "🍀"),
        ]
        hafiza_keys = [g[0] for g in gun_tanimi] + ["not"]

        def satir_tik_temizle(satir):
            if not satir:
                return ""
            return re.sub(r"^\s*\[[xX\s]?\]\s*", "", str(satir)).strip()

        def metin_tiklerini_temizle(metin):
            if not metin:
                return ""
            temiz_satirlar = []
            for ham in str(metin).split("\n"):
                if not ham.strip():
                    continue
                temiz = satir_tik_temizle(ham)
                if temiz:
                    temiz_satirlar.append(temiz)
            return "\n".join(temiz_satirlar)

        def blok_satirlarini_ayir(metin):
            if not metin:
                return []
            satirlar = []
            for ham in str(metin).split("\n"):
                temiz = satir_tik_temizle(ham)
                if temiz:
                    satirlar.append(temiz)
            return satirlar

        def wp_formatla(metin):
            return str(metin).replace("[X] ", "✅ ").replace("[x] ", "✅ ").replace("[ ] ", "⬜ ") if metin else ""

        def html_formatla(metin):
            satir_listesi = blok_satirlarini_ayir(metin)
            if not satir_listesi:
                return '<div class="empty-day">Serbest Gün...</div>'

            satirlar = str(metin).split('\n')
            toplam_karakter = sum(len(s) for s in satir_listesi)
            yogun_sinif = ""
            if len(satir_listesi) >= 5 or toplam_karakter > 190:
                yogun_sinif = " compact-high"
            elif len(satir_listesi) >= 3 or toplam_karakter > 110:
                yogun_sinif = " compact-mid"

            html_liste = f'<ul class="task-list{yogun_sinif}">'
            for satir in satirlar:
                if satir.strip() == "":
                    continue

                is_checked = bool(re.match(r"^\s*\[[xX]\]\s*", satir))
                temiz_satir = satir_tik_temizle(satir)

                if is_checked:
                    html_liste += f'<li class="task done"><span class="check-box checked">✔</span><span class="task-text">{temiz_satir}</span></li>'
                else:
                    html_liste += f'<li class="task"><span class="check-box empty"></span><span class="task-text">{temiz_satir}</span></li>'
            html_liste += '</ul>'
            return html_liste

        def pdf_html_olustur(ogrenci_adi, hafta_adi, gunler_dict, not_metni, yazdir_otomatik=True, onizleme_modu=False):
            not_icerik = not_metni if not_metni else "Öğrencimize iyi çalışmalar dilerim..."
            not_compact = " not-compact" if len(str(not_icerik)) > 160 else ""
            onload_attr = ' onload="setTimeout(function() { window.print(); }, 800);"' if yazdir_otomatik else ''
            onizleme_css = """
                body { background-color: #f1f5f9; padding: 10px; }
                .container { border: 1.5px solid #d4af37; border-radius: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.06); }
            """ if onizleme_modu else ""

            gunler_html_bloklari = ""
            for g_isim, g_metin in gunler_dict:
                gunler_html_bloklari += f'<div class="gun-kutu"><div class="gun-baslik">{g_isim}</div>{html_formatla(g_metin)}</div>'

            return f"""
            <!DOCTYPE html>
            <html lang="tr">
            <head>
                <meta charset="UTF-8">
                <title>{ogrenci_adi} - {hafta_adi}</title>
                <link href="https://fonts.googleapis.com/css2?family=Nunito:wght@500;600;700;800;900&display=swap" rel="stylesheet">
                <style>
                    * {{ box-sizing: border-box; }}
                    html, body {{
                        margin: 0;
                        padding: 0;
                        background-color: #ffffff;
                        font-family: 'Nunito', 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                        color: #1e293b;
                    }}
                    .container {{
                        width: 100%;
                        max-width: 100%;
                        background-color: #ffffff;
                        padding: 8px 12px;
                        display: flex;
                        flex-direction: column;
                    }}
                    .header {{
                        text-align: center;
                        border-bottom: 2px solid #d4af37;
                        padding-bottom: 6px;
                        margin-bottom: 8px;
                    }}
                    .header h1 {{
                        margin: 0;
                        color: #b8860b;
                        font-size: clamp(15px, 1.7vw, 20px);
                        font-weight: 900;
                        letter-spacing: 0.5px;
                    }}
                    .header p {{
                        margin: 2px 0 0 0;
                        font-size: clamp(11px, 1.1vw, 13px);
                        font-weight: 800;
                        color: #475569;
                    }}
                    .grid-container {{
                        display: grid;
                        grid-template-columns: repeat(4, minmax(0, 1fr));
                        grid-template-rows: repeat(2, minmax(0, 1fr));
                        gap: 8px;
                        width: 100%;
                    }}
                    .gun-kutu {{
                        border: 1.5px solid #cbd5e1;
                        border-radius: 7px;
                        padding: 7px 8px;
                        background-color: #f8fafc;
                        display: flex;
                        flex-direction: column;
                        min-width: 0;
                        overflow: hidden;
                    }}
                    .gun-baslik {{
                        font-size: clamp(11.5px, 1.15vw, 13.5px);
                        font-weight: 900;
                        color: #b8860b;
                        margin-bottom: 5px;
                        border-bottom: 1px solid #e2e8f0;
                        padding-bottom: 3px;
                        white-space: nowrap;
                        overflow: hidden;
                        text-overflow: ellipsis;
                    }}
                    .empty-day {{
                        color: #94a3b8;
                        font-style: italic;
                        font-size: clamp(10.5px, 1vw, 12px);
                        margin-top: 4px;
                    }}
                    .task-list {{
                        list-style: none;
                        padding: 0;
                        margin: 0;
                        flex: 1;
                        overflow-wrap: break-word;
                        word-wrap: break-word;
                    }}
                    .task {{
                        display: flex;
                        align-items: flex-start;
                        margin-bottom: 4px;
                        font-size: clamp(10.5px, 1vw, 12.2px);
                        font-weight: 600;
                        color: #1e293b;
                        line-height: 1.28;
                        overflow-wrap: break-word;
                        word-break: break-word;
                    }}
                    .task-list.compact-mid .task {{
                        font-size: clamp(9.5px, 0.9vw, 11px);
                        line-height: 1.22;
                        margin-bottom: 3px;
                    }}
                    .task-list.compact-high .task {{
                        font-size: clamp(8.5px, 0.82vw, 10px);
                        line-height: 1.18;
                        margin-bottom: 2px;
                    }}
                    .task.done {{
                        text-decoration: line-through;
                        color: #94a3b8;
                    }}
                    .check-box {{
                        display: inline-block;
                        width: 12px;
                        height: 12px;
                        border: 1.4px solid #b8860b;
                        border-radius: 2px;
                        text-align: center;
                        line-height: 11px;
                        font-size: 9px;
                        margin-right: 5px;
                        margin-top: 1px;
                        flex-shrink: 0;
                        font-family: sans-serif;
                    }}
                    .check-box.checked {{
                        background-color: #d4af37;
                        color: #ffffff;
                        font-weight: bold;
                        border-color: #d4af37;
                    }}
                    .check-box.empty {{
                        background-color: #ffffff;
                    }}
                    .task-text {{
                        flex: 1;
                        min-width: 0;
                        overflow-wrap: break-word;
                        word-break: break-word;
                    }}
                    .not-kutu {{
                        border: 1.5px solid #b8860b;
                        border-radius: 7px;
                        padding: 7px 8px;
                        background-color: #fffbeb;
                        display: flex;
                        flex-direction: column;
                        min-width: 0;
                        overflow: hidden;
                    }}
                    .not-metin {{
                        font-size: clamp(10.5px, 1vw, 12px);
                        font-weight: 600;
                        color: #92400e;
                        white-space: pre-wrap;
                        line-height: 1.28;
                        overflow-wrap: break-word;
                        word-break: break-word;
                    }}
                    .not-metin.not-compact {{
                        font-size: clamp(9px, 0.85vw, 10.5px);
                        line-height: 1.2;
                    }}

                    @page {{
                        size: A4 landscape;
                        margin: 6mm;
                    }}
                    @media print {{
                        html, body {{
                            width: 285mm;
                            height: 197mm;
                            margin: 0 !important;
                            padding: 0 !important;
                            overflow: hidden !important;
                            -webkit-print-color-adjust: exact !important;
                            print-color-adjust: exact !important;
                            background-color: #ffffff !important;
                        }}
                        .container {{
                            width: 100% !important;
                            height: 100% !important;
                            padding: 0 !important;
                            justify-content: space-between;
                        }}
                        .grid-container {{
                            flex: 1;
                            height: 100%;
                            gap: 6px;
                        }}
                        .gun-kutu, .not-kutu {{
                            height: 100%;
                            padding: 6px 7px;
                            page-break-inside: avoid;
                            break-inside: avoid;
                        }}
                    }}
                    {onizleme_css}
                </style>
            </head>
            <body{onload_attr}>
                <div class="container">
                    <div class="header">
                        <h1>🎓 HAFTALIK ÇALIŞMA PROGRAMI</h1>
                        <p>👤 {ogrenci_adi} | 📅 {hafta_adi}</p>
                    </div>
                    <div class="grid-container">
                        {gunler_html_bloklari}
                        <div class="not-kutu"><div class="gun-baslik">💡 Emir Hocanın Notu</div><div class="not-metin{not_compact}">{not_icerik}</div></div>
                    </div>
                </div>
            </body>
            </html>
            """

        # --- 1. YENİ PROGRAM HAZIRLAMA (SADECE ADMİN GÖRÜR) ---
        if st.session_state['rol'] == "ADMIN":
            with st.expander("➕ Yeni Program Hazırla", expanded=False):
                versiyon_key = f"ta_ver_{secili_id}"
                if versiyon_key not in st.session_state:
                    st.session_state[versiyon_key] = 0

                aktif_ver = st.session_state[versiyon_key]

                for k in hafiza_keys:
                    depo_key = f"depo_{k}_{secili_id}"
                    widget_key = f"ta_{k}_{secili_id}_v{aktif_ver}"
                    if depo_key not in st.session_state:
                        st.session_state[depo_key] = ""
                    if widget_key not in st.session_state:
                        st.session_state[widget_key] = st.session_state[depo_key]

                uyari_key = f"blok_uyari_{secili_id}"
                if uyari_key not in st.session_state:
                    st.session_state[uyari_key] = ""

                durum_mesaj_key = f"manuel_durum_{secili_id}"
                if durum_mesaj_key not in st.session_state:
                    st.session_state[durum_mesaj_key] = ""

                def mevcut_kutulari_depoya_al(ogr_id, ver_no):
                    for k in hafiza_keys:
                        w_key = f"ta_{k}_{ogr_id}_v{ver_no}"
                        if w_key in st.session_state:
                            st.session_state[f"depo_{k}_{ogr_id}"] = metin_tiklerini_temizle(st.session_state[w_key])

                def gecen_haftayi_kopyala_cb(ogr_id):
                    res_last = supabase.table("calisma_programi").select("*").eq("ogrenci_id", ogr_id).order("id", desc=True).limit(1).execute()
                    if res_last.data:
                        last = res_last.data[0]
                        for g_key, _, _, _ in gun_tanimi:
                            st.session_state[f"depo_{g_key}_{ogr_id}"] = metin_tiklerini_temizle(last.get(g_key, "") or "")
                        st.session_state[f"depo_not_{ogr_id}"] = last.get("haftalik_not", "") or ""
                        st.session_state[f"blok_uyari_{ogr_id}"] = ""
                        st.session_state[f"manuel_durum_{ogr_id}"] = "Geçen haftanın programı yüklendi."
                        v_key = f"ta_ver_{ogr_id}"
                        st.session_state[v_key] = st.session_state.get(v_key, 0) + 1
                    else:
                        st.session_state[f"blok_uyari_{ogr_id}"] = "Bu öğrenci için kopyalanacak geçmiş bir hafta bulunamadı."

                def saat_blogu_ekle_cb(ogr_id):
                    v_key = f"ta_ver_{ogr_id}"
                    cur_ver = st.session_state.get(v_key, 0)
                    mevcut_kutulari_depoya_al(ogr_id, cur_ver)

                    sec_gun = st.session_state.get(f"blok_gun_{ogr_id}", "pazartesi")
                    b_saat = st.session_state.get(f"blok_bas_{ogr_id}", "17:00")
                    e_saat = st.session_state.get(f"blok_bit_{ogr_id}", "17:45")
                    b_tur = st.session_state.get(f"blok_tur_{ogr_id}", "Türkçe")
                    b_detay = (st.session_state.get(f"blok_detay_{ogr_id}", "") or "").strip()

                    if saat_secenekleri.index(e_saat) <= saat_secenekleri.index(b_saat):
                        st.session_state[f"blok_uyari_{ogr_id}"] = "Bitiş saati başlangıç saatinden sonra olmalıdır."
                        return

                    st.session_state[f"blok_uyari_{ogr_id}"] = ""
                    st.session_state[f"manuel_durum_{ogr_id}"] = ""
                    detay_kismi = f": {b_detay}" if b_detay else ""
                    yeni_blok = f"{b_saat} - {e_saat} | {b_tur}{detay_kismi}"
                    hedef_depo_key = f"depo_{sec_gun}_{ogr_id}"
                    mevcut_metin = metin_tiklerini_temizle(st.session_state.get(hedef_depo_key, "") or "")
                    st.session_state[hedef_depo_key] = f"{mevcut_metin}\n{yeni_blok}".strip() if mevcut_metin.strip() else yeni_blok
                    st.session_state[f"blok_detay_{ogr_id}"] = ""
                    st.session_state[v_key] = cur_ver + 1

                def manuel_duzenleme_guncelle_cb(ogr_id):
                    v_key = f"ta_ver_{ogr_id}"
                    cur_ver = st.session_state.get(v_key, 0)
                    mevcut_kutulari_depoya_al(ogr_id, cur_ver)
                    st.session_state[f"blok_uyari_{ogr_id}"] = ""
                    st.session_state[f"manuel_durum_{ogr_id}"] = "Manuel düzenlemelerin güncellendi; yeni blok eklersen sildiklerin geri gelmez."
                    st.session_state[v_key] = cur_ver + 1

                col_ipucu, col_buton = st.columns([2, 1], vertical_alignment="center")
                with col_ipucu:
                    st.info("💡 **İpucu:** Aşağıdaki gün kutularından elle satır silip 'Manuel Düzenlemeyi Güncelle' butonuna basarsan değişikliklerin sabitlenir.")
                with col_buton:
                    st.button(
                        "🔄 Geçen Haftayı Kopyala",
                        use_container_width=True,
                        type="secondary",
                        key=f"btn_kopyala_{secili_id}",
                        on_click=gecen_haftayi_kopyala_cb,
                        args=(secili_id,)
                    )

                bas_tarih_str = pd.Timestamp.now().strftime("%d.%m.%Y")
                bit_tarih_str = (pd.Timestamp.now() + pd.Timedelta(days=6)).strftime("%d.%m.%Y")
                secili_hafta = st.text_input("Tarih Aralığı Girin:", value=f"{bas_tarih_str} - {bit_tarih_str}", key=f"h_input_{secili_id}")

                with st.container(border=True):
                    st.markdown("##### ⏱️ Hızlı Saat Aralığı & Görev Bloğu Ekle")
                    b_c1, b_c2, b_c3 = st.columns([1.4, 1, 1])
                    with b_c1:
                        st.selectbox(
                            "Gün Seç:",
                            options=[g[0] for g in gun_tanimi],
                            format_func=lambda x: dict((g[0], g[1]) for g in gun_tanimi)[x],
                            key=f"blok_gun_{secili_id}"
                        )
                    with b_c2:
                        idx_bas = saat_secenekleri.index("17:00") if "17:00" in saat_secenekleri else 0
                        st.selectbox("Başlangıç (15 dk):", saat_secenekleri, index=idx_bas, key=f"blok_bas_{secili_id}")
                    with b_c3:
                        idx_bit = saat_secenekleri.index("17:45") if "17:45" in saat_secenekleri else 0
                        st.selectbox("Bitiş (15 dk):", saat_secenekleri, index=idx_bit, key=f"blok_bit_{secili_id}")

                    b_d1, b_d2 = st.columns([1.3, 2.7])
                    with b_d1:
                        st.selectbox(
                            "Çalışma Türü:",
                            [
                                "Türkçe", "Matematik", "Geometri", "Fizik",
                                "Kimya", "Biyoloji", "Tarih", "Coğrafya",
                                "Felsefe", "İngilizce", "Soru Çözümü", "Deneme Analizi",
                                "Konu Tekrarı", "Mola"
                            ],
                            key=f"blok_tur_{secili_id}"
                        )
                    with b_d2:
                        st.text_input(
                            "İçerik / Video Sayısı & Süre Notu:",
                            placeholder="Örn: Paragraf kitabından 20 soru veya Sözcükte Anlam 2 Video (56.58 dk)",
                            key=f"blok_detay_{secili_id}"
                        )

                    if st.session_state.get(uyari_key):
                        st.warning(st.session_state[uyari_key])

                    st.button(
                        "➕ Saat Bloğunu İlgili Güne Ekle",
                        use_container_width=True,
                        type="primary",
                        key=f"btn_blok_ekle_{secili_id}",
                        on_click=saat_blogu_ekle_cb,
                        args=(secili_id,)
                    )

                st.markdown("#### 🎯 Günlük Görev Dağılımı")
                st.caption("Kutuların içinden elle satır silebilir veya değiştirebilirsin. Sonrasında alttaki 'Manuel Düzenlemeyi Güncelle' butonuyla sabitleyebilir ya da doğrudan programı kaydedebilirsin.")

                if st.session_state.get(durum_mesaj_key):
                    st.success(st.session_state[durum_mesaj_key])

                with st.form("program_form", clear_on_submit=False):
                    c_g1, c_g2 = st.columns(2)
                    gun_degerleri = {}

                    sol_gunler = ["pazartesi", "carsamba", "cuma", "pazar"]
                    sag_gunler = ["sali", "persembe", "cumartesi"]
                    baslik_haritasi = {g[0]: g[1] for g in gun_tanimi}

                    with c_g1:
                        for g_k in sol_gunler:
                            gun_degerleri[g_k] = st.text_area(
                                baslik_haritasi[g_k],
                                height=120,
                                key=f"ta_{g_k}_{secili_id}_v{aktif_ver}"
                            )
                    with c_g2:
                        for g_k in sag_gunler:
                            gun_degerleri[g_k] = st.text_area(
                                baslik_haritasi[g_k],
                                height=120,
                                key=f"ta_{g_k}_{secili_id}_v{aktif_ver}"
                            )
                        haftalik_not = st.text_area(
                            "💡 Koçluk Notu",
                            height=120,
                            placeholder="Öğrenciye özel motivasyon veya dikkat etmesi gerekenler...",
                            key=f"ta_not_{secili_id}_v{aktif_ver}"
                        )

                    f_col1, f_col2 = st.columns(2)
                    with f_col1:
                        st.form_submit_button(
                            "✏️ Manuel Düzenlemeyi Güncelle",
                            use_container_width=True,
                            on_click=manuel_duzenleme_guncelle_cb,
                            args=(secili_id,)
                        )
                    with f_col2:
                        kaydet_basildi = st.form_submit_button(
                            "💾 Programı Kaydet",
                            type="primary",
                            use_container_width=True
                        )

                    if kaydet_basildi:
                        program_kaydet(
                            secili_id,
                            secili_hafta,
                            metin_tiklerini_temizle(gun_degerleri["pazartesi"]),
                            metin_tiklerini_temizle(gun_degerleri["sali"]),
                            metin_tiklerini_temizle(gun_degerleri["carsamba"]),
                            metin_tiklerini_temizle(gun_degerleri["persembe"]),
                            metin_tiklerini_temizle(gun_degerleri["cuma"]),
                            metin_tiklerini_temizle(gun_degerleri["cumartesi"]),
                            metin_tiklerini_temizle(gun_degerleri["pazar"]),
                            haftalik_not
                        )
                        for k in hafiza_keys:
                            st.session_state[f"depo_{k}_{secili_id}"] = ""
                        st.session_state[versiyon_key] = aktif_ver + 1
                        st.session_state[uyari_key] = ""
                        st.session_state[durum_mesaj_key] = ""
                        st.success("Program başarıyla kaydedildi!")
                        st.rerun()

                # --- CANLI PDF / YATAY A4 TASARIM ÖNİZLEMESİ ---
                st.markdown("#### 🖥️ Canlı PDF / Yatay A4 Görünüm Önizlemesi")
                st.caption("Yazıların kutulara sığışını ve boyut küçülmesini kaydetmeden önce buradan kontrol edebilirsin.")
                canli_gunler_html = [
                    ("Pazartesi", st.session_state.get(f"ta_pazartesi_{secili_id}_v{aktif_ver}", st.session_state.get(f"depo_pazartesi_{secili_id}", ""))),
                    ("Salı", st.session_state.get(f"ta_sali_{secili_id}_v{aktif_ver}", st.session_state.get(f"depo_sali_{secili_id}", ""))),
                    ("Çarşamba", st.session_state.get(f"ta_carsamba_{secili_id}_v{aktif_ver}", st.session_state.get(f"depo_carsamba_{secili_id}", ""))),
                    ("Perşembe", st.session_state.get(f"ta_persembe_{secili_id}_v{aktif_ver}", st.session_state.get(f"depo_persembe_{secili_id}", ""))),
                    ("Cuma", st.session_state.get(f"ta_cuma_{secili_id}_v{aktif_ver}", st.session_state.get(f"depo_cuma_{secili_id}", ""))),
                    ("Cumartesi", st.session_state.get(f"ta_cumartesi_{secili_id}_v{aktif_ver}", st.session_state.get(f"depo_cumartesi_{secili_id}", ""))),
                    ("Pazar", st.session_state.get(f"ta_pazar_{secili_id}_v{aktif_ver}", st.session_state.get(f"depo_pazar_{secili_id}", ""))),
                ]
                canli_not_html = st.session_state.get(f"ta_not_{secili_id}_v{aktif_ver}", st.session_state.get(f"depo_not_{secili_id}", ""))
                onizleme_html = pdf_html_olustur(
                    secili_ogrenci['ad_soyad'],
                    secili_hafta,
                    canli_gunler_html,
                    canli_not_html,
                    yazdir_otomatik=False,
                    onizleme_modu=True
                )
                components.html(onizleme_html, height=455, scrolling=True)

        # --- 2. SİSTEME KAYITLI PROGRAMLAR (HERKES GÖRÜR) ---
        st.markdown("---")
        st.markdown("### 🗂️ Güncel ve Geçmiş Haftalar")

        res_haftalar = supabase.table("calisma_programi").select("*").eq("ogrenci_id", secili_id).order("id", desc=True).execute()
        df_haftalar = pd.DataFrame(res_haftalar.data) if res_haftalar.data else pd.DataFrame()

        if not df_haftalar.empty:
            for idx, row in df_haftalar.iterrows():
                with st.expander(f"📂 {row['hafta_adi']} Programını İncele", expanded=(idx == 0)):
                    gunler_db = [
                        ("Pazartesi", row.get('pazartesi', ''), "pazartesi", "📌"),
                        ("Salı", row.get('sali', ''), "sali", "📌"),
                        ("Çarşamba", row.get('carsamba', ''), "carsamba", "📌"),
                        ("Perşembe", row.get('persembe', ''), "persembe", "📌"),
                        ("Cuma", row.get('cuma', ''), "cuma", "📌"),
                        ("Cumartesi", row.get('cumartesi', ''), "cumartesi", "🔥"),
                        ("Pazar", row.get('pazar', ''), "pazar", "🍀"),
                    ]

                    guncel_veriler = {}

                    with st.form(key=f"gorev_form_{row['id']}"):
                        st.markdown("#### 🎯 Günlük Görevler")
                        cols = st.columns(3)
                        col_idx = 0

                        for g_isim, g_icerik, g_key, g_ikon in gunler_db:
                            if g_icerik:
                                with cols[col_idx % 3]:
                                    st.markdown(f"**{g_ikon} {g_isim}**")
                                    satirlar = str(g_icerik).split('\n')
                                    yeni_satirlar = []

                                    for i, satir in enumerate(satirlar):
                                        if satir.strip() == "":
                                            continue

                                        is_checked = bool(re.match(r"^\s*\[[xX]\]\s*", satir))
                                        gorev_metni = satir_tik_temizle(satir)

                                        check = st.checkbox(gorev_metni, value=is_checked, key=f"chk_{row['id']}_{g_key}_{i}")
                                        yeni_satirlar.append(f"[X] {gorev_metni}" if check else f"[ ] {gorev_metni}")

                                    guncel_veriler[g_key] = "\n".join(yeni_satirlar)
                                    col_idx += 1
                            else:
                                guncel_veriler[g_key] = ""

                        if row.get('haftalik_not'):
                            st.info(f"💡 **Emir Hocanın Notu:** {row['haftalik_not']}")

                        if st.form_submit_button("✅ İlerlemeyi Kaydet (Tikleri Güncelle)", use_container_width=True):
                            guncel_prog_data = {
                                "pazartesi": guncel_veriler['pazartesi'],
                                "sali": guncel_veriler['sali'],
                                "carsamba": guncel_veriler['carsamba'],
                                "persembe": guncel_veriler['persembe'],
                                "cuma": guncel_veriler['cuma'],
                                "cumartesi": guncel_veriler['cumartesi'],
                                "pazar": guncel_veriler['pazar'],
                            }
                            supabase.table("calisma_programi").update(guncel_prog_data).eq("id", row['id']).execute()
                            st.success("Görev ilerlemeleri başarıyla kaydedildi!")
                            st.rerun()

                    st.divider()

                    # --- PROGRAMI GÜNCELLE VE SİL MENÜSÜ ---
                    if st.session_state['rol'] == "ADMIN":
                        with st.expander("✏️ Bu Programı Düzenle veya Sil", expanded=False):
                            st.markdown("##### Programı Düzenle")
                            with st.form(key=f"prog_duzenle_form_{row['id']}"):
                                d_hafta = st.text_input("Tarih Aralığı (Hafta Adı):", value=row.get('hafta_adi', ''))

                                col_p1, col_p2 = st.columns(2)
                                with col_p1:
                                    d_pazartesi = st.text_area("Pazartesi", value=metin_tiklerini_temizle(row.get('pazartesi')))
                                    d_carsamba = st.text_area("Çarşamba", value=metin_tiklerini_temizle(row.get('carsamba')))
                                    d_cuma = st.text_area("Cuma", value=metin_tiklerini_temizle(row.get('cuma')))
                                    d_pazar = st.text_area("Pazar", value=metin_tiklerini_temizle(row.get('pazar')))
                                with col_p2:
                                    d_sali = st.text_area("Salı", value=metin_tiklerini_temizle(row.get('sali')))
                                    d_persembe = st.text_area("Perşembe", value=metin_tiklerini_temizle(row.get('persembe')))
                                    d_cumartesi = st.text_area("Cumartesi", value=metin_tiklerini_temizle(row.get('cumartesi')))
                                    d_not = st.text_area("Koçluk Notu", value=row.get('haftalik_not', ''))

                                if st.form_submit_button("Değişiklikleri Kaydet", use_container_width=True):
                                    duzenli_prog_data = {
                                        "hafta_adi": d_hafta,
                                        "pazartesi": d_pazartesi,
                                        "sali": d_sali,
                                        "carsamba": d_carsamba,
                                        "persembe": d_persembe,
                                        "cuma": d_cuma,
                                        "cumartesi": d_cumartesi,
                                        "pazar": d_pazar,
                                        "haftalik_not": d_not,
                                    }
                                    supabase.table("calisma_programi").update(duzenli_prog_data).eq("id", row['id']).execute()
                                    st.success("Program başarıyla güncellendi!")
                                    st.rerun()

                            st.markdown("---")
                            st.markdown("##### 🗑️ Programı Sil")
                            silme_onay = st.checkbox("Bu programı tamamen silmek istediğime eminim.", key=f"sil_onay_{row['id']}")
                            if st.button("Sil", key=f"btn_sil_{row['id']}", type="primary"):
                                if silme_onay:
                                    supabase.table("calisma_programi").delete().eq("id", row['id']).execute()
                                    st.success("Program sistemden silindi.")
                                    st.rerun()
                                else:
                                    st.error("Lütfen silmeden önce onay kutusunu işaretleyin.")

                    st.divider()

                    # --- PDF VE WHATSAPP TASARIMI ---
                    wp_text = f"📒 *HAFTALIK ÇALIŞMA PROGRAMI* 📒\n👤 *Öğrenci:* {secili_ogrenci['ad_soyad']}\n📅 *Tarih:* _{row['hafta_adi']}_\n➖➖➖➖➖➖\n"
                    for g_isim, g_icerik, g_key, g_ikon in gunler_db:
                        if g_icerik:
                            wp_text += f"{g_ikon} *{g_isim[:3].upper()}:*\n{wp_formatla(g_icerik)}\n\n"
                    if row.get('haftalik_not'):
                        wp_text += f"💡 *NOT:* _{row['haftalik_not']}_"

                    tel_clean = str(secili_ogrenci['telefon']).replace(" ", "")
                    if tel_clean.startswith("0"):
                        tel_clean = "90" + tel_clean[1:]
                    wp_url = f"https://wa.me/{tel_clean}?text={urllib.parse.quote(wp_text)}"

                    gunler_html = [
                        ("Pazartesi", row.get('pazartesi', '')),
                        ("Salı", row.get('sali', '')),
                        ("Çarşamba", row.get('carsamba', '')),
                        ("Perşembe", row.get('persembe', '')),
                        ("Cuma", row.get('cuma', '')),
                        ("Cumartesi", row.get('cumartesi', '')),
                        ("Pazar", row.get('pazar', '')),
                    ]
                    html_icerik = pdf_html_olustur(
                        secili_ogrenci['ad_soyad'],
                        row['hafta_adi'],
                        gunler_html,
                        row.get("haftalik_not", ""),
                        yazdir_otomatik=True,
                        onizleme_modu=False
                    )

                    if st.session_state['rol'] == "ADMIN":
                        col_btn1, col_btn2 = st.columns(2)
                        col_btn1.link_button("📲 WhatsApp'tan Gönder", wp_url, use_container_width=True)
                        col_btn2.download_button("📄 PDF Olarak Yazdır (Tek Sayfa)", data=html_icerik, file_name=f"{row['hafta_adi']}_program.html", mime="text/html", use_container_width=True)
                    else:
                        st.download_button("📄 Programı PDF Olarak İndir", data=html_icerik, file_name=f"{row['hafta_adi']}_program.html", mime="text/html", use_container_width=True)
        else:
            st.info("Kayıtlı geçmiş hafta bulunmuyor.")
# --- 3. ÖDEV TAKİBİ ---
    with tab4: 
        # --- 1. YENİ ÖDEV VERME FORMU (SADECE ADMİN) ---
        if st.session_state['rol'] == "ADMIN":
            with st.expander("➕ Yeni Ödev Ver", expanded=False):
                # Supabase verileri çek
                res_ok = supabase.table("ogrenci_kaynaklari").select("ders, kaynak_adi, yayin_evi").eq("ogrenci_id", secili_id).execute()
                df_ogrenci_kaynaklar = pd.DataFrame(res_ok.data) if res_ok.data else pd.DataFrame()
                
                res_k = supabase.table("konu_takip").select("ders").eq("ogrenci_id", secili_id).execute()
                df_k = pd.DataFrame(res_k.data) if res_k.data else pd.DataFrame()

                dersler_listesi = list(df_k['ders'].unique()) if not df_k.empty else ["Matematik", "Türkçe", "Fizik", "Kimya", "Biyoloji"]
                odev_giris_turu = st.radio("Ödev Giriş Mantığı:", ["📚 Kayıtlı Kaynaktan Seç", "✍️ Manuel Giriş Yap"], horizontal=True)

                with st.form("odev_ver_form_yeni"):
                    if odev_giris_turu == "📚 Kayıtlı Kaynaktan Seç":
                        if not df_ogrenci_kaynaklar.empty:
                            kaynak_secenekleri = [f"{row['ders']} - {row['kaynak_adi']} ({row['yayin_evi']})" for idx, row in df_ogrenci_kaynaklar.iterrows()]
                            secilen_kaynak_str = st.selectbox("Kayıtlı Kitap Seçin:", kaynak_secenekleri)
                            ek_konu_sayfa = st.text_input("Konu / Test / Sayfa Aralığı:", placeholder="Örn: Test 3-6 / Sayfa 45-50")
                            
                            o_ders = secilen_kaynak_str.split(" - ")[0]
                            kaynak_adi_temiz = secilen_kaynak_str.split(" (")[0].split(" - ")[1]
                            o_kaynak = f"[{kaynak_adi_temiz}] {ek_konu_sayfa}" if ek_konu_sayfa else kaynak_adi_temiz
                        else:
                            st.info("Bu öğrenci için kayıtlı kaynak bulunamadı. Aşağıdan manuel girebilir veya 'Kaynak Yönetimi' sekmesinden kitap ekleyebilirsiniz.")
                            o_ders = st.selectbox("Ders Seçimi", dersler_listesi)
                            o_kaynak = st.text_input("Kaynak ve Konu", placeholder="Örn: Soru Bankası - Paragraf")
                    else:
                        o_ders = st.selectbox("Ders Seçimi", dersler_listesi)
                        o_kaynak = st.text_input("Kaynak ve Konu", placeholder="Örn: Yaprak Test / 2023 Çıkmış Sorular")

                    o_soru = st.number_input("Hedef Soru Sayısı", min_value=1, step=10, value=50)

                    if st.form_submit_button("Ödevi Ata", type="primary"):
                        if o_kaynak:
                            try:
                                odev_data = {
                                    "ogrenci_id": int(secili_id), 
                                    "ders": o_ders, 
                                    "kaynak_konu": o_kaynak, 
                                    "verilen_soru": int(o_soru), 
                                    "durum": "Bekleniyor", 
                                    "tarih": pd.Timestamp.now().strftime("%d.%m.%Y"),
                                    "dogru": 0, "yanlis": 0, "bos": 0, "net": 0.0
                                }
                                supabase.table("odev_takip").insert(odev_data).execute()
                                st.success("Ödev başarıyla atandı!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Kayıt Hatası: {str(e)}")
                                st.stop()
                        else:
                            st.error("Lütfen kaynak ve konu bilgisini doldurun.")
        
        st.markdown("---")
        
        # --- 2. ÖDEV KARTLARI (SEKMELİ YAPI) ---
        res_odev = supabase.table("odev_takip").select("*").eq("ogrenci_id", int(secili_id)).order("id", desc=True).execute()
        df_odev = pd.DataFrame(res_odev.data) if res_odev.data else pd.DataFrame()
        
        if not df_odev.empty:
            bekleyen_odevler = df_odev[df_odev['durum'] == 'Bekleniyor']
            tamamlanan_odevler = df_odev[df_odev['durum'] != 'Bekleniyor']
            
            tab_bekleyen, tab_tamamlanan = st.tabs([f"⏳ Bekleyen Ödevler ({len(bekleyen_odevler)})", f"✅ Tamamlananlar ({len(tamamlanan_odevler)})"])
            
            # --- BEKLEYEN ÖDEVLER ---
            with tab_bekleyen:
                if bekleyen_odevler.empty:
                    st.info("Öğrencinin bekleyen ödevi bulunmuyor. Harika!")
                else:
                    for idx, row in bekleyen_odevler.iterrows():
                        with st.container(border=True):
                            c1, c2 = st.columns([3, 1])
                            with c1:
                                st.markdown(f"**📅 {row['tarih']} | 🧮 {row['ders']}**")
                                st.markdown(f"<h5 style='color:#1e293b;'>{row['kaynak_konu']}</h5>", unsafe_allow_html=True)
                            with c2:
                                # BEKLEYEN ÖDEVLER İÇİN DÜZELTİLDİ: Sadece hedef soru sayısını gösterir
                                st.markdown(f"<div style='text-align:right;'><span style='background-color:#f1f5f9; padding:5px 10px; border-radius:15px; color:#475569; font-weight:bold;'>🎯 Hedef: {row['verilen_soru']} Soru</span></div>", unsafe_allow_html=True)
                            
                            st.divider()
                            
                            # Sonuç Giriş Paneli
                            st.markdown("###### Sonuç Girişi")
                            with st.form(key=f"odev_sonuc_form_{row['id']}"):
                                sc1, sc2, sc3, sc4 = st.columns(4)
                                with sc1: d = st.number_input("🟢 Doğru", min_value=0, max_value=int(row['verilen_soru']), value=0)
                                with sc2: y = st.number_input("🔴 Yanlış", min_value=0, max_value=int(row['verilen_soru']), value=0)
                                with sc3: b = st.number_input("⚪ Boş", min_value=0, max_value=int(row['verilen_soru']), value=0)
                                
                                with sc4:
                                    st.markdown("<br>", unsafe_allow_html=True) 
                                    if st.form_submit_button("Kaydet ve Tamamla", use_container_width=True, type="primary"):
                                        if (d + y + b) > int(row['verilen_soru']):
                                            st.error("Girdiğiniz değerlerin toplamı hedef soru sayısını geçemez!")
                                        else:
                                            net = d - (y / 4.0)
                                            yuzde = (net / int(row['verilen_soru'])) * 100 if int(row['verilen_soru']) > 0 else 0
                                            
                                            # YENİ DETAYLI YÜZDE HESAPLAMASI
                                            if yuzde >= 85:
                                                d_str = "🌟 Mükemmel"
                                            elif yuzde >= 70:
                                                d_str = "👏 Çok İyi"
                                            elif yuzde >= 55:
                                                d_str = "👍 İyi / İstikrarlı"
                                            elif yuzde >= 40:
                                                d_str = "📚 Gelişim Gösteriyor"
                                            else:
                                                d_str = "🚀 Daha Fazla Pratik Yapmalı"
                                            
                                            guncel_odev = {"dogru": d, "yanlis": y, "bos": b, "net": float(net), "durum": d_str}
                                            supabase.table("odev_takip").update(guncel_odev).eq("id", row['id']).execute()
                                            st.success("Ödev başarıyla tamamlandı!")
                                            st.rerun()
                            
                            # Düzenle / Sil Menüsü (Sadece Admin)
                            if st.session_state['rol'] == "ADMIN":
                                with st.expander("⚙️ Düzenle veya Sil", expanded=False):
                                    with st.form(key=f"odev_duzenle_form_{row['id']}"):
                                        d_konu = st.text_input("Kaynak/Konu:", value=row['kaynak_konu'])
                                        d_hedef = st.number_input("Hedef Soru:", value=int(row['verilen_soru']))
                                        if st.form_submit_button("Güncelle"):
                                            supabase.table("odev_takip").update({"kaynak_konu": d_konu, "verilen_soru": d_hedef}).eq("id", row['id']).execute()
                                            st.rerun()
                                            
                                    if st.button("🗑️ Ödevi Sil", key=f"odev_sil_bekleyen_{row['id']}", type="primary"):
                                        supabase.table("odev_takip").delete().eq("id", row['id']).execute()
                                        st.rerun()

            # --- TAMAMLANAN ÖDEVLER ---
            with tab_tamamlanan:
                if tamamlanan_odevler.empty:
                    st.info("Henüz tamamlanmış bir ödev bulunmuyor.")
                else:
                    for idx, row in tamamlanan_odevler.iterrows():
                        with st.container(border=True):
                            c1, c2 = st.columns([3, 1])
                            with c1:
                                st.markdown(f"**📅 {row['tarih']} | 🧮 {row['ders']}**")
                                st.markdown(f"<h5 style='color:#1e293b; text-decoration: line-through;'>{row['kaynak_konu']}</h5>", unsafe_allow_html=True)
                            with c2:
                                # TAMAMLANAN ÖDEVLER İÇİN DÜZELTİLDİ: Eski ödevler bile yeni metinlerle ekrana gelir
                                anlik_yuzde = (row['net'] / row['verilen_soru']) * 100 if row['verilen_soru'] > 0 else 0
                                
                                if anlik_yuzde >= 85:
                                    gosterilecek_durum = "🌟 Mükemmel"
                                elif anlik_yuzde >= 70:
                                    gosterilecek_durum = "👏 Çok İyi"
                                elif anlik_yuzde >= 55:
                                    gosterilecek_durum = "👍 İyi / İstikrarlı"
                                elif anlik_yuzde >= 40:
                                    gosterilecek_durum = "📚 Gelişim Gösteriyor"
                                else:
                                    gosterilecek_durum = "🚀 Daha Fazla Pratik Yapmalı"
                                    
                                st.markdown(f"<div style='text-align:right;'><span style='font-size:16px; font-weight:bold;'>{gosterilecek_durum}</span></div>", unsafe_allow_html=True)
                            
                            st.divider()
                            
                            # Analiz Ekranı
                            ac1, ac2, ac3, ac4, ac5 = st.columns(5)
                            ac1.metric("Hedef Soru", row['verilen_soru'])
                            ac2.metric("🟢 Doğru", row['dogru'])
                            ac3.metric("🔴 Yanlış", row['yanlis'])
                            ac4.metric("⚪ Boş", row['bos'])
                            ac5.metric("🎯 NET", f"{row['net']:.2f}")
                            
                            yuzde = (row['net'] / row['verilen_soru']) * 100 if row['verilen_soru'] > 0 else 0
                            
                            # Yeni Renk ve Mesaj Baremi
                            if yuzde >= 85:
                                bar_color = "#10b981" # Yeşil
                                alt_mesaj = "🌟 Harika iş! Konu tamamen kavranmış."
                            elif yuzde >= 70:
                                bar_color = "#3b82f6" # Mavi
                                alt_mesaj = "👏 Çok iyi bir performans! Böyle devam et."
                            elif yuzde >= 55:
                                bar_color = "#8b5cf6" # Mor
                                alt_mesaj = "👍 İyi ilerliyorsun. Yanlış yapılan soruların analiz edilmesi önerilir."
                            elif yuzde >= 40:
                                bar_color = "#f59e0b" # Turuncu
                                alt_mesaj = "📚 Gelişim gösteriyorsun! Biraz daha soru pratiği ile netler artacaktır."
                            else:
                                bar_color = "#ef4444" # Kırmızı
                                alt_mesaj = "🚀 Daha fazla pratik yapmalı ve konuyu öğretmenine tekrar danışmalısın."

                            st.markdown(f"**Başarı Oranı: %{int(yuzde)}**")
                            
                            # Custom Progress Bar (Stil eklendi)
                            st.markdown(f"""
                                <div style="width: 100%; background-color: #e2e8f0; border-radius: 5px;">
                                  <div style="width: {min(yuzde, 100)}%; height: 10px; background-color: {bar_color}; border-radius: 5px;"></div>
                                </div>
                            """, unsafe_allow_html=True)
                            
                            st.caption(alt_mesaj)
                                
                            # Düzenle / Sil Menüsü (Sadece Admin)
                            if st.session_state['rol'] == "ADMIN":
                                with st.expander("⚙️ Düzenle veya Sil", expanded=False):
                                    if st.button("🗑️ Ödevi Sil", key=f"odev_sil_tamamlanan_{row['id']}", type="primary"):
                                        supabase.table("odev_takip").delete().eq("id", row['id']).execute()
                                        st.rerun()
                                    if st.button("🔄 Durumu Bekleniyor'a Çek", key=f"odev_geri_{row['id']}"):
                                        supabase.table("odev_takip").update({"durum": "Bekleniyor", "dogru": 0, "yanlis": 0, "bos": 0, "net": 0}).eq("id", row['id']).execute()
                                        st.rerun()
        else:
            st.info("Henüz atanmış bir ödev bulunmuyor.")


# --- MATKOÇ AI (XELATEX ŞABLON + AI_LOGO.PNG + OPTİK + PDF + GÜNCELLE/SİL + 503 KORUMALI) ---
    with tab_ai:
        import uuid
        import json
        import io
        import re
        import os
        import time
        import shutil
        import base64
        import tempfile
        import subprocess
        from PIL import Image
        from fpdf import FPDF
        from google import genai
        from google.genai import types

        BUCKET_ADI = "yanlis-sorular"
        MODEL_ADI = "gemini-3.8-flash"
        MATKOC_MODELLER = [
            "gemini-3.8-flash",
            "gemini-3.5-flash-lite",
            "gemini-3.1-flash-lite-preview",
        ]
        AI_LOGO_DOSYASI = "ai_logo.png"
        KURUM_LOGO_DOSYASI = "logo.png"
        DERS_LISTESI = [
            "Matematik", "Geometri", "Türkçe", "Fizik",
            "Kimya", "Biyoloji", "Sosyal Bilimler"
        ]

        def dosya_yolu_bul(dosya_adi):
            aday_yollar = [
                dosya_adi,
                os.path.join(os.path.dirname(os.path.abspath(__file__)), dosya_adi)
            ]
            for yol in aday_yollar:
                if yol and os.path.exists(yol):
                    return yol
            return None

        def logo_base64_getir(dosya_adi):
            yol = dosya_yolu_bul(dosya_adi)
            if yol:
                try:
                    with open(yol, "rb") as f:
                        return base64.b64encode(f.read()).decode("utf-8")
                except Exception:
                    pass
            return None

        logo_b64 = logo_base64_getir(AI_LOGO_DOSYASI)
        logo_img_html = (
            f'<img src="data:image/png;base64,{logo_b64}" alt="MatKoç AI Logo" '
            f'style="width:92px;height:92px;border-radius:50%;object-fit:cover;'
            f'border:2px solid rgba(250,204,21,0.85);box-shadow:0 0 18px rgba(250,204,21,0.45);" />'
            if logo_b64 else
            '<div style="width:92px;height:92px;border-radius:50%;display:flex;align-items:center;'
            'justify-content:center;background:rgba(250,204,21,0.16);border:2px solid rgba(250,204,21,0.75);'
            'font-size:28px;font-weight:800;color:#FDE047;">MK</div>'
        )

        # Animasyonlu Karşılama Girişi + Sağda MatKoç AI Logosu
        st.markdown(
            f"""
            <style>
            @keyframes matkocGirisKayma {{
                0% {{ opacity: 0; transform: translateY(-12px); }}
                100% {{ opacity: 1; transform: translateY(0); }}
            }}
            @keyframes matkocGradyanAkis {{
                0% {{ background-position: 0% 50%; }}
                50% {{ background-position: 100% 50%; }}
                100% {{ background-position: 0% 50%; }}
            }}
            @keyframes matkocIsikAtimi {{
                0%, 100% {{ box-shadow: 0 0 0 0 rgba(250, 204, 21, 0.45); }}
                50% {{ box-shadow: 0 0 0 9px rgba(250, 204, 21, 0); }}
            }}
            .matkoc-hero-kutu {{
                animation: matkocGirisKayma 0.6s ease-out forwards, matkocGradyanAkis 8s ease infinite;
                background: linear-gradient(125deg, #0B192C, #1E3A8A, #78350F, #0F766E, #0B192C);
                background-size: 300% 300%;
                border-radius: 16px;
                padding: 20px 24px;
                margin-bottom: 16px;
                color: #FFFFFF;
                border: 1px solid rgba(250, 204, 21, 0.35);
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 18px;
            }}
            .matkoc-hero-metin {{
                flex: 1;
            }}
            .matkoc-hero-etiket {{
                display: inline-block;
                animation: matkocIsikAtimi 2.2s infinite;
                background: rgba(250, 204, 21, 0.16);
                border: 1px solid rgba(250, 204, 21, 0.7);
                color: #FDE047;
                font-size: 12px;
                font-weight: 700;
                letter-spacing: 0.7px;
                padding: 4px 12px;
                border-radius: 999px;
                margin-bottom: 10px;
            }}
            .matkoc-hero-baslik {{
                font-size: 22px;
                font-weight: 800;
                color: #FFFFFF;
                margin-bottom: 6px;
            }}
            .matkoc-hero-aciklama {{
                font-size: 14px;
                color: #F1F5F9;
                line-height: 1.5;
            }}
            .matkoc-hero-logo {{
                flex-shrink: 0;
            }}
            </style>

            <div class="matkoc-hero-kutu">
                <div class="matkoc-hero-metin">
                    <div class="matkoc-hero-etiket">✦ MATKOÇ AI • @EMİRHOCA_MATEMATİK</div>
                    <div class="matkoc-hero-baslik">MatKoç AI — Akıllı Analiz, PDF Deneme & Optik Okuyucu</div>
                    <div class="matkoc-hero-aciklama">
                        Soruları toplu yükle, eksik konuları analiz edelim, özel LaTeX şablonunda optik okuyuculu PDF denemeyi indir
                        ve kodladığın kağıdı yükleyip netini anında görelim.
                    </div>
                </div>
                <div class="matkoc-hero-logo">
                    {logo_img_html}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        # Pembe emoji yerine MatKoç AI logolu bölüm başlığı
        b_col1, b_col2 = st.columns([1, 11])
        with b_col1:
            if logo_b64:
                st.markdown(
                    f'<img src="data:image/png;base64,{logo_b64}" alt="MatKoç AI" '
                    f'style="width:44px;height:44px;border-radius:50%;object-fit:cover;border:1.5px solid #D4AF37;" />',
                    unsafe_allow_html=True
                )
            else:
                st.markdown("🤖")
        with b_col2:
            st.markdown("### MatKoç AI — Akıllı Soru & Deneme Merkezi")

        def gemini_istemci_getir():
            api_key = st.secrets.get("GEMINI_API_KEY", "")
            if not api_key:
                raise ValueError("Streamlit Secrets içinde GEMINI_API_KEY tanımlı değil.")
            return genai.Client(api_key=api_key)

        def matkoc_gemini_uret(contents, config):
            client = gemini_istemci_getir()
            adaylar = []
            for m in [MODEL_ADI] + MATKOC_MODELLER:
                if m and m not in adaylar:
                    adaylar.append(m)

            son_hata = None
            for model_ad in adaylar:
                for deneme in range(2):
                    try:
                        return client.models.generate_content(
                            model=model_ad,
                            contents=contents,
                            config=config
                        )
                    except Exception as exc:
                        son_hata = exc
                        hata_str = str(exc)
                        if any(k in hata_str for k in ["503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "500", "INTERNAL"]):
                            time.sleep(1.2 * (deneme + 1))
                            continue
                        if any(k in hata_str for k in ["404", "NOT_FOUND"]):
                            break
                        raise
            raise son_hata

        def guvenli_json_coz(ham_metin):
            temiz = (ham_metin or "").strip()
            if temiz.startswith("```"):
                satirlar = temiz.splitlines()
                if satirlar and satirlar[0].startswith("```"):
                    satirlar = satirlar[1:]
                if satirlar and satirlar[-1].strip().startswith("```"):
                    satirlar = satirlar[:-1]
                temiz = "\n".join(satirlar).strip()
            return json.loads(temiz)

        def matematik_metin_temizle(metin):
            """Ekranda ve FPDF yedeğinde temiz Unicode matematik sembolleri gösterir."""
            if not metin:
                return ""
            s = str(metin)
            s = s.replace("$$", "").replace("$", "")
            s = re.sub(r"\\text\{([^}]*)\}", r"\1", s)
            s = re.sub(r"\\mathrm\{([^}]*)\}", r"\1", s)
            s = re.sub(r"\\mathbf\{([^}]*)\}", r"\1", s)
            s = re.sub(r"\\frac\{([^}]*)\}\{([^}]*)\}", r"(\1)/(\2)", s)
            s = re.sub(r"\\sqrt\[([^\]]*)\]\{([^}]*)\}", r"\1√(\2)", s)
            s = re.sub(r"\\sqrt\{([^}]*)\}", r"√(\1)", s)
            s = s.replace("\\times", " · ").replace("\\cdot", " · ").replace("\\pm", " ± ")
            s = s.replace("\\leq", " ≤ ").replace("\\le", " ≤ ")
            s = s.replace("\\geq", " ≥ ").replace("\\ge", " ≥ ")
            s = s.replace("\\neq", " ≠ ").replace("\\in", " ∈ ").replace("\\mathbb{R}", "ℝ").replace("\\mathbb{Z}", "ℤ")
            s = s.replace("\\emptyset", "∅").replace("\\dots", "...")
            s = re.sub(r"(?<![<>!])<=(?!=)", " ≤ ", s)
            s = re.sub(r"(?<![<>!])>=(?!=)", " ≥ ", s)
            s = s.replace("!=", " ≠ ")
            s = s.replace("~", " ").replace("\\\\", " ")
            s = re.sub(r"\s{2,}", " ", s)
            s = re.sub(r"(\S{42})", r"\1 ", s)
            return s.strip()

        def latex_iceri_duzenle(metin):
            """LaTeX şablonu için matematik ifadelerini ve <= >= sembollerini temizler."""
            if not metin:
                return ""
            s = str(metin).strip()
            s = re.sub(r"(?<![<>!])<=(?!=)", r" \\le ", s)
            s = re.sub(r"(?<![<>!])>=(?!=)", r" \\ge ", s)
            s = s.replace("!=", r" \neq ")
            s = s.replace("≤", r" \le ").replace("≥", r" \ge ").replace("≠", r" \neq ")
            return s

        def harf_aralikli_ders(ders_adi):
            temiz = str(ders_adi or "MATEMATİK").upper().strip()
            return " ".join(list(temiz))

        def senin_sablonunla_latex_uret(deneme_kaydi, cevap_anahtari_ekle=True, logo_mevcut=True):
            ders_adi = deneme_kaydi.get("ders", "MATEMATİK")
            ders_aralikli = harf_aralikli_ders(ders_adi)
            sorular = deneme_kaydi.get("sorular_json") or []

            if logo_mevcut:
                logo_node = r"\node at ([xshift=2.2cm, yshift=-1.75cm]current page.north west) {\includegraphics[width=2.5cm,height=2.5cm,keepaspectratio]{logo.png}};"
            else:
                logo_node = (
                    r"\node[circle, fill=goldentone, minimum size=2.1cm, text=darkbg, font=\Huge\bfseries] "
                    r"at ([xshift=2.2cm, yshift=-1.75cm]current page.north west) {EH};"
                )

            soru_bloklari = []
            for s in sorular:
                s_metin = latex_iceri_duzenle(s.get("soru_latex") or s.get("soru") or "")
                sec = s.get("secenekler_latex") or s.get("secenekler") or {}

                sik_listesi = []
                for harf in ["A", "B", "C", "D", "E"]:
                    if harf in sec:
                        sik_listesi.append(f"{harf}) {latex_iceri_duzenle(sec[harf])}")

                uzunluk_toplam = sum(len(x) for x in sik_listesi)
                if uzunluk_toplam <= 68:
                    sik_satiri = r" \quad ".join(sik_listesi)
                elif uzunluk_toplam <= 115 and len(sik_listesi) >= 4:
                    ust = r" \quad ".join(sik_listesi[:3])
                    alt = r" \quad ".join(sik_listesi[3:])
                    sik_satiri = f"{ust} \\\\\n{alt}"
                else:
                    sik_satiri = " \\\\\n".join(sik_listesi)

                blok = (
                    f"\\item \\begin{{minipage}}[t]{{\\linewidth}}\n"
                    f"{s_metin}\n\n"
                    f"\\vspace{{0.25cm}}\n"
                    f"{sik_satiri}\n"
                    f"\\end{{minipage}}"
                )
                soru_bloklari.append(blok)

            optik_satirlari = []
            for idx, s in enumerate(sorular, start=1):
                s_no = s.get("soru_no", idx)
                optik_satirlari.append(
                    f"\\textbf{{Soru {s_no}}} & $\\bigcirc$ A & $\\bigcirc$ B & $\\bigcirc$ C & $\\bigcirc$ D & $\\bigcirc$ E & $[\\quad]$ Kodlandı \\quad $[\\quad]$ Boş \\\\ \\hline"
                )

            cevap_bolumu = ""
            if cevap_anahtari_ekle:
                cevap_satirlari = []
                for s in sorular:
                    s_no = s.get("soru_no", "")
                    d_c = s.get("dogru_cevap", "")
                    aciklama = latex_iceri_duzenle(s.get("aciklama_latex") or s.get("aciklama") or "")
                    cevap_satirlari.append(
                        f"\\item \\textbf{{Soru {s_no} $\\rightarrow$ {d_c}:}} {aciklama}"
                    )
                cevap_bolumu = (
                    "\\newpage\n"
                    "\\onecolumn\n"
                    "\\section*{\\textcolor{darkbg}{CEVAP ANAHTARI VE ÇÖZÜM ÖZETLERİ}}\n"
                    "\\begin{itemize}[leftmargin=*, itemsep=0.35cm]\n"
                    + "\n".join(cevap_satirlari)
                    + "\n\\end{itemize}\n"
                )

            tex_kodu = f"""\\documentclass[11pt, a4paper, twocolumn]{{article}}
\\usepackage[utf8]{{inputenc}}
\\usepackage[shorthands=off,turkish]{{babel}}
\\usepackage[left=1.5cm, right=1.5cm, top=4cm, bottom=3.5cm, columnsep=1.5cm]{{geometry}}
\\usepackage{{fontspec}}
\\IfFontExistsTF{{Noto Serif}}{{\\babelfont{{rm}}{{Noto Serif}}}}{{\\IfFontExistsTF{{DejaVu Serif}}{{\\babelfont{{rm}}{{DejaVu Serif}}}}{{}}}}
\\usepackage{{amsmath}}
\\usepackage{{amssymb}}
\\usepackage{{enumitem}}
\\usepackage{{tikz}}
\\usetikzlibrary{{calc, shadows, shapes.geometric}}
\\usepackage{{eso-pic}}
\\usepackage{{xcolor}}
\\usepackage{{graphicx}}

% --- RENK TANIMLAMALARI ---
\\definecolor{{darkbg}}{{RGB}}{{20, 28, 40}}
\\definecolor{{matharea}}{{RGB}}{{35, 45, 60}}
\\definecolor{{goldentone}}{{RGB}}{{218, 165, 32}}

\\AddToShipoutPictureBG{{
    \\begin{{tikzpicture}}[remember picture, overlay]

        % ==========================================
        % 1. ÜST BAŞLIK ALANI (HEADER)
        % ==========================================
        \\fill[darkbg] (current page.north west) rectangle ([yshift=-3.5cm]current page.north east);
        \\fill[matharea] ([xshift=10cm, yshift=0]current page.north west) -- (current page.north east) -- ([yshift=-3.5cm]current page.north east) -- ([xshift=6cm, yshift=-3.5cm]current page.north west) -- cycle;
        \\draw[goldentone, line width=4pt] ([xshift=10cm, yshift=0]current page.north west) -- ([xshift=6cm, yshift=-3.5cm]current page.north west);

        % Sol Taraf İçerikleri (Logo ve Başlık)
        {logo_node}
        \\node[anchor=west, align=left] at ([xshift=4.5cm, yshift=-1.4cm]current page.north west) {{
            \\textcolor{{white}}{{\\Huge\\bfseries MatKoç AI DENEMESİ}} \\\\[0.15cm]
            \\textcolor{{goldentone}}{{\\Large\\bfseries {ders_aralikli}}}
        }};

        % Sağ Taraf Matematiksel Çizimler
        \\begin{{scope}}[shift={{([xshift=-3.5cm, yshift=-1.8cm]current page.north east)}}, scale=0.8, text=white!40, draw=white!40]
            \\node at (-2, 0.8) {{\\Large $\\int_0^\\infty f(x)dx$}};
            \\node at (2.5, 1) {{\\large $x = \\frac{{-b \\pm \\sqrt{{b^2-4ac}}}}{{2a}}$}};
            \\draw[->, thick] (-2, -1.5) -- (0, -1.5);
            \\draw[->, thick] (-1, -2) -- (-1, 0);
            \\draw[thick] (-1.8, -0.5) parabola bend (-1,-1.5) (-0.2, 0.5);
            \\draw[thick] (1.5, -1.5) -- (4, -1.5) node[midway, below] {{\\footnotesize a}} -- (1.5, -0.2) node[midway, right] {{\\footnotesize c}} -- cycle;
            \\node at (1.3, -0.8) {{\\footnotesize b}};
        \\end{{scope}}

        % ==========================================
        % 2. ORTA AYRAÇ
        % ==========================================
        \\draw[goldentone, thick] ([yshift=-3.5cm]current page.north) -- ([yshift=1.5cm]current page.south);

        % ==========================================
        % 3. ALT DÜZ ALAN (FOOTER)
        % ==========================================
        \\fill[darkbg] (current page.south west) rectangle ([yshift=1.5cm]current page.south east);
        \\draw[goldentone, line width=2pt] ([yshift=1.5cm]current page.south west) -- ([yshift=1.5cm]current page.south east);

        % Sol Alt: Telefon Numarası
        \\node[anchor=west, text=white, font=\\bfseries\\small]
        at ([xshift=1.5cm, yshift=0.75cm]current page.south west) {{Tel: 0534 973 9537}};

        % Sağ Alt: Instagram Adresi
        \\node[anchor=east, text=white, font=\\bfseries\\small]
        at ([xshift=-1.5cm, yshift=0.75cm]current page.south east) {{IG: @emirhoca\\_matematik}};

        % Orta Alt: Sayfa Numarası Madalyonu
        \\node[circle, fill=white, minimum size=1.5cm, draw=goldentone, line width=1.5pt, drop shadow={{opacity=0.4, shadow xshift=0pt, shadow yshift=-2pt}}]
        at ([yshift=1.5cm]current page.south) {{\\textbf{{\\thepage}}}};

    \\end{{tikzpicture}}
}}

\\pagestyle{{empty}}
\\raggedbottom

\\begin{{document}}

\\begin{{enumerate}}[label=\\textbf{{\\arabic*.}}, leftmargin=*, itemsep=1.6cm]

{chr(10).join(soru_bloklari)}

\\end{{enumerate}}

% ==========================================
% OPTİK OKUYUCU KODLAMA SAYFASI
% ==========================================
\\newpage
\\onecolumn
\\section*{{\\textcolor{{darkbg}}{{OPTİK OKUYUCU KODLAMA FORMU (MatKoç AI)}}}}
\\noindent\\small Kodlama Kuralları: Her soruda seçtiğiniz şıkkın dairesini koyu kalemle tamamen doldurun. Boş bırakılan sorularda hiçbir daireyi işaretlemeyin. Sayfanın düz ve net fotoğrafını yükleyin.

\\vspace{{0.4cm}}
\\renewcommand{{\\arraystretch}}{{1.65}}
\\noindent\\begin{{tabular}}{{|c|c|c|c|c|c|l|}}
\\hline
\\textbf{{Soru}} & \\textbf{{A}} & \\textbf{{B}} & \\textbf{{C}} & \\textbf{{D}} & \\textbf{{E}} & \\textbf{{Durum}} \\\\ \\hline
{chr(10).join(optik_satirlari)}
\\end{{tabular}}

{cevap_bolumu}

\\end{{document}}
"""
            return tex_kodu

        def xelatex_ile_derle_dene(tex_kodu, kurum_logo_yolu):
            xelatex_bin = shutil.which("xelatex")
            if not xelatex_bin:
                return None

            try:
                with tempfile.TemporaryDirectory() as tmpdir:
                    if kurum_logo_yolu and os.path.exists(kurum_logo_yolu):
                        shutil.copy2(kurum_logo_yolu, os.path.join(tmpdir, "logo.png"))

                    tex_path = os.path.join(tmpdir, "deneme.tex")
                    with open(tex_path, "w", encoding="utf-8") as f:
                        f.write(tex_kodu)

                    for _ in range(2):
                        proc = subprocess.run(
                            [xelatex_bin, "-interaction=nonstopmode", "-halt-on-error", "deneme.tex"],
                            cwd=tmpdir,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                            timeout=45
                        )
                        if proc.returncode != 0:
                            return None

                    pdf_path = os.path.join(tmpdir, "deneme.pdf")
                    if os.path.exists(pdf_path):
                        with open(pdf_path, "rb") as pf:
                            return pf.read()
            except Exception:
                return None
            return None

        def pdf_unicode_font_yukle(pdf):
            font_adaylari = [
                "/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf",
                "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            ]
            bold_adaylari = [
                "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
                "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            ]

            for kok_dizin in ["/usr/share/fonts", "/usr/local/share/fonts"]:
                if os.path.isdir(kok_dizin):
                    for root, _, files in os.walk(kok_dizin):
                        for fn in files:
                            if fn.lower().endswith(".ttf"):
                                tam_yol = os.path.join(root, fn)
                                if "bold" in fn.lower() and tam_yol not in bold_adaylari:
                                    bold_adaylari.append(tam_yol)
                                elif tam_yol not in font_adaylari:
                                    font_adaylari.append(tam_yol)

            regular_path = next((p for p in font_adaylari if os.path.exists(p)), None)
            bold_path = next((p for p in bold_adaylari if os.path.exists(p)), regular_path)

            if regular_path:
                try:
                    pdf.add_font("EmirSerif", "", regular_path)
                    if bold_path:
                        pdf.add_font("EmirSerif", "B", bold_path)
                    return "EmirSerif", True
                except Exception:
                    pass
            return "Helvetica", False

        def pdf_metin_uyarla(metin, unicode_aktif):
            s = matematik_metin_temizle(metin)
            if unicode_aktif:
                return s
            donusum = {
                "ğ": "g", "Ğ": "G", "ü": "u", "Ü": "U",
                "ş": "s", "Ş": "S", "ı": "i", "İ": "I",
                "ö": "o", "Ö": "O", "ç": "c", "Ç": "C",
                "√": "kok", "·": ".", "±": "+/-", "≤": "<=", "≥": ">=", "≠": "!=",
                "∈": "in", "ℝ": "R", "ℤ": "Z", "∅": "{}", "∫": "int", "Δ": "Delta", "²": "^2"
            }
            for k, v in donusum.items():
                s = s.replace(k, v)
            return s.encode("latin-1", errors="replace").decode("latin-1")

        def sablon_sayfa_susle(pdf, font_adi, unicode_aktif, ders_aralikli, kurum_logo_yolu, orta_cizgi=True):
            # Üst Başlık Alanı (darkbg: 20,28,40 | matharea: 35,45,60 | goldentone: 218,165,32)
            pdf.set_fill_color(20, 28, 40)
            pdf.rect(0, 0, 210, 35, style="F")

            pdf.set_fill_color(35, 45, 60)
            pdf.polygon([(100, 0), (210, 0), (210, 35), (60, 35)], style="F")

            pdf.set_draw_color(218, 165, 32)
            pdf.set_line_width(1.3)
            pdf.line(100, 0, 60, 35)

            if kurum_logo_yolu and os.path.exists(kurum_logo_yolu):
                try:
                    pdf.image(kurum_logo_yolu, x=11, y=5, w=25, h=25)
                except Exception:
                    pass
            else:
                pdf.set_fill_color(218, 165, 32)
                pdf.ellipse(12, 6, 22, 22, style="F")
                pdf.set_xy(12, 13)
                pdf.set_text_color(20, 28, 40)
                pdf.set_font(font_adi, "B", 12)
                pdf.cell(22, 8, pdf_metin_uyarla("EH", unicode_aktif), align="C")

            pdf.set_xy(42, 8)
            pdf.set_text_color(255, 255, 255)
            pdf.set_font(font_adi, "B", 17)
            pdf.cell(105, 8, pdf_metin_uyarla("BRANŞ DENEMESİ", unicode_aktif))

            pdf.set_xy(42, 18.5)
            pdf.set_text_color(218, 165, 32)
            pdf.set_font(font_adi, "B", 11)
            pdf.cell(105, 6, pdf_metin_uyarla(ders_aralikli, unicode_aktif))

            # Sağ taraf matematik sembolleri
            pdf.set_text_color(180, 190, 205)
            pdf.set_font(font_adi, "", 8.5)
            pdf.set_xy(140, 7)
            pdf.cell(63, 5, pdf_metin_uyarla("∫ f(x)dx   x = (-b ± √Δ)/2a", unicode_aktif), align="R")
            pdf.set_xy(140, 16)
            pdf.cell(63, 5, pdf_metin_uyarla("a² + b² = c²   |x - a| ≤ r", unicode_aktif), align="R")

            # Orta Altın Ayraç (iki sütun sayfalarında)
            if orta_cizgi:
                pdf.set_draw_color(218, 165, 32)
                pdf.set_line_width(0.45)
                pdf.line(105, 35, 105, 282)

            # Alt Düz Alan (Footer)
            pdf.set_fill_color(20, 28, 40)
            pdf.rect(0, 282, 210, 15, style="F")
            pdf.set_draw_color(218, 165, 32)
            pdf.set_line_width(0.75)
            pdf.line(0, 282, 210, 282)

            pdf.set_xy(15, 286)
            pdf.set_text_color(255, 255, 255)
            pdf.set_font(font_adi, "B", 8.5)
            pdf.cell(75, 6, pdf_metin_uyarla("Tel: 0534 973 9537", unicode_aktif), align="L")

            pdf.set_xy(120, 286)
            pdf.cell(75, 6, pdf_metin_uyarla("IG: @emirhoca_matematik", unicode_aktif), align="R")

            # Orta Alt: Sayfa Numarası Madalyonu
            pdf.set_fill_color(255, 255, 255)
            pdf.set_draw_color(218, 165, 32)
            pdf.set_line_width(0.6)
            pdf.ellipse(98.5, 275.5, 13, 13, style="DF")
            pdf.set_xy(98.5, 279)
            pdf.set_text_color(20, 28, 40)
            pdf.set_font(font_adi, "B", 9.5)
            pdf.cell(13, 6, pdf_metin_uyarla(str(pdf.page_no()), unicode_aktif), align="C")

        def pdf_ussu_ve_metin_yaz(pdf, metin, font_adi, boyut, x_sol, genislik, satir_yukseklik, unicode_aktif):
            s = pdf_metin_uyarla(metin, unicode_aktif)
            parcalar = re.split(r"(\^\{[^}]+\}|\^[-+]?[0-9A-Za-z]+)", s)

            pdf.set_xy(x_sol, pdf.get_y())
            satir_baslangic_y = pdf.get_y()
            sag_sinir = x_sol + genislik

            for parca in parcalar:
                if not parca:
                    continue
                if parca.startswith("^"):
                    us_icerik = parca[2:-1] if parca.startswith("^{") and parca.endswith("}") else parca[1:]
                    us_boyut = max(6.5, boyut * 0.68)
                    pdf.set_font(font_adi, "B", us_boyut)
                    kelime_gen = pdf.get_string_width(us_icerik)
                    if pdf.get_x() + kelime_gen > sag_sinir:
                        pdf.ln(satir_yukseklik)
                        pdf.set_x(x_sol)
                    y_mevcut = pdf.get_y()
                    pdf.set_xy(pdf.get_x(), y_mevcut - (boyut * 0.14))
                    pdf.cell(kelime_gen + 0.4, satir_yukseklik * 0.75, us_icerik)
                    pdf.set_xy(pdf.get_x(), y_mevcut)
                    pdf.set_font(font_adi, "", boyut)
                else:
                    kelimeler = re.split(r"(\s+)", parca)
                    pdf.set_font(font_adi, "", boyut)
                    for kel in kelimeler:
                        if not kel:
                            continue
                        if kel == "\n":
                            pdf.ln(satir_yukseklik)
                            pdf.set_x(x_sol)
                            continue
                        k_gen = pdf.get_string_width(kel)
                        if pdf.get_x() + k_gen > sag_sinir and kel.strip():
                            pdf.ln(satir_yukseklik)
                            pdf.set_x(x_sol)
                        if kel.strip() or " " in kel:
                            if pdf.get_x() + k_gen > sag_sinir:
                                pdf.ln(satir_yukseklik)
                                pdf.set_x(x_sol)
                            pdf.cell(k_gen, satir_yukseklik, kel)

            pdf.set_xy(x_sol, max(pdf.get_y() + satir_yukseklik, satir_baslangic_y + satir_yukseklik))

        def deneme_pdf_ve_tex_olustur(deneme_kaydi, cevap_anahtari_ekle=True):
            kurum_logo_yolu = dosya_yolu_bul(KURUM_LOGO_DOSYASI)
            tex_kodu = senin_sablonunla_latex_uret(
                deneme_kaydi,
                cevap_anahtari_ekle=cevap_anahtari_ekle,
                logo_mevcut=bool(kurum_logo_yolu)
            )

            # 1) Sunucuda XeLaTeX varsa doğrudan senin şablonunu derle
            derlenmis_pdf = xelatex_ile_derle_dene(tex_kodu, kurum_logo_yolu)
            if derlenmis_pdf:
                return derlenmis_pdf, tex_kodu, True

            # 2) Sunucuda XeLaTeX yoksa şablonunu birebir yansıtan iki sütunlu FPDF motoru
            pdf = FPDF(orientation="P", unit="mm", format="A4")
            pdf.set_margins(15, 40, 15)
            pdf.set_auto_page_break(auto=False)

            font_adi, unicode_aktif = pdf_unicode_font_yukle(pdf)
            ders_adi = deneme_kaydi.get("ders", "MATEMATİK")
            ders_aralikli = harf_aralikli_ders(ders_adi)

            pdf.add_page()
            sablon_sayfa_susle(pdf, font_adi, unicode_aktif, ders_aralikli, kurum_logo_yolu, orta_cizgi=True)

            sutun_x = [15.0, 112.5]
            sutun_w = 82.5
            aktif_sutun = 0
            pdf.set_xy(sutun_x[aktif_sutun], 41.0)

            sorular = deneme_kaydi.get("sorular_json") or []
            for s in sorular:
                s_no = s.get("soru_no", "")
                s_metin = s.get("soru", "")
                secenekler = s.get("secenekler") or {}

                tahmini_yukseklik = 36 + (len(str(s_metin)) // 38) * 5
                if pdf.get_y() + tahmini_yukseklik > 270:
                    if aktif_sutun == 0:
                        aktif_sutun = 1
                        pdf.set_xy(sutun_x[1], 41.0)
                    else:
                        pdf.add_page()
                        sablon_sayfa_susle(pdf, font_adi, unicode_aktif, ders_aralikli, kurum_logo_yolu, orta_cizgi=True)
                        aktif_sutun = 0
                        pdf.set_xy(sutun_x[0], 41.0)

                x_aktif = sutun_x[aktif_sutun]
                pdf.set_xy(x_aktif, pdf.get_y())
                pdf.set_text_color(20, 28, 40)
                pdf.set_font(font_adi, "B", 10)
                pdf.cell(sutun_w, 5.2, pdf_metin_uyarla(f"{s_no}.", unicode_aktif), ln=1)

                pdf.set_text_color(15, 23, 42)
                pdf_ussu_ve_metin_yaz(pdf, s_metin, font_adi, 9.6, x_aktif, sutun_w, 5.0, unicode_aktif)
                pdf.ln(1.5)

                sik_listesi = [f"{h}) {secenekler[h]}" for h in ["A", "B", "C", "D", "E"] if h in secenekler]
                if sum(len(x) for x in sik_listesi) <= 46:
                    pdf_ussu_ve_metin_yaz(pdf, "   ".join(sik_listesi), font_adi, 9.2, x_aktif, sutun_w, 4.8, unicode_aktif)
                else:
                    for sik_txt in sik_listesi:
                        pdf_ussu_ve_metin_yaz(pdf, sik_txt, font_adi, 9.2, x_aktif, sutun_w, 4.8, unicode_aktif)

                pdf.ln(6.5)

            # Optik Okuyucu Kodlama Sayfası
            pdf.add_page()
            sablon_sayfa_susle(pdf, font_adi, unicode_aktif, ders_aralikli, kurum_logo_yolu, orta_cizgi=False)

            pdf.set_xy(15, 42)
            pdf.set_text_color(20, 28, 40)
            pdf.set_font(font_adi, "B", 12)
            pdf.cell(180, 7, pdf_metin_uyarla("OPTİK OKUYUCU KODLAMA FORMU (MatKoç AI)", unicode_aktif), ln=1)

            pdf.set_x(15)
            pdf.set_text_color(51, 65, 85)
            pdf.set_font(font_adi, "", 8.8)
            pdf.multi_cell(
                180, 4.6,
                pdf_metin_uyarla(
                    "Kodlama Kuralları: Her soruda seçtiğiniz şıkkın dairesini koyu kalemle tamamen doldurun. "
                    "Boş bırakılan sorularda hiçbir daireyi işaretlemeyin. Sayfanın düz ve net fotoğrafını yükleyin.",
                    unicode_aktif
                )
            )
            pdf.ln(3)

            pdf.set_x(15)
            pdf.set_font(font_adi, "B", 9.2)
            pdf.set_fill_color(226, 232, 240)
            pdf.cell(26, 8, pdf_metin_uyarla("Soru", unicode_aktif), border=1, align="C", fill=True)
            for sik in ["A", "B", "C", "D", "E"]:
                pdf.cell(21, 8, pdf_metin_uyarla(sik, unicode_aktif), border=1, align="C", fill=True)
            pdf.cell(49, 8, pdf_metin_uyarla("Durum", unicode_aktif), border=1, align="C", fill=True)
            pdf.ln(8)

            for idx, s in enumerate(sorular, start=1):
                s_no = s.get("soru_no", idx)
                if pdf.get_y() > 264:
                    pdf.add_page()
                    sablon_sayfa_susle(pdf, font_adi, unicode_aktif, ders_aralikli, kurum_logo_yolu, orta_cizgi=False)
                    pdf.set_y(42)

                pdf.set_x(15)
                pdf.set_font(font_adi, "B", 9.2)
                pdf.cell(26, 8.2, pdf_metin_uyarla(f"Soru {s_no}", unicode_aktif), border=1, align="C")

                for sik in ["A", "B", "C", "D", "E"]:
                    x_kutu = pdf.get_x()
                    y_kutu = pdf.get_y()
                    pdf.cell(21, 8.2, "", border=1, align="C")
                    pdf.set_draw_color(20, 28, 40)
                    pdf.ellipse(x_kutu + 3.8, y_kutu + 1.9, 4.4, 4.4)
                    pdf.set_xy(x_kutu + 9.2, y_kutu + 1.4)
                    pdf.set_font(font_adi, "", 8.5)
                    pdf.cell(9, 5.4, pdf_metin_uyarla(sik, unicode_aktif))
                    pdf.set_xy(x_kutu + 21, y_kutu)

                pdf.set_font(font_adi, "", 8.3)
                pdf.cell(49, 8.2, pdf_metin_uyarla("  [  ] Kodlandı   [  ] Boş", unicode_aktif), border=1, align="L")
                pdf.ln(8.2)

            if cevap_anahtari_ekle:
                pdf.add_page()
                sablon_sayfa_susle(pdf, font_adi, unicode_aktif, ders_aralikli, kurum_logo_yolu, orta_cizgi=False)
                pdf.set_xy(15, 42)
                pdf.set_font(font_adi, "B", 12)
                pdf.set_text_color(20, 28, 40)
                pdf.cell(180, 8, pdf_metin_uyarla("CEVAP ANAHTARI VE ÇÖZÜM ÖZETLERİ", unicode_aktif), ln=1)
                pdf.ln(2)

                for s in sorular:
                    if pdf.get_y() > 260:
                        pdf.add_page()
                        sablon_sayfa_susle(pdf, font_adi, unicode_aktif, ders_aralikli, kurum_logo_yolu, orta_cizgi=False)
                        pdf.set_y(42)
                    s_no = s.get("soru_no", "")
                    d_cevap = s.get("dogru_cevap", "")
                    aciklama = s.get("aciklama", "")
                    pdf.set_x(15)
                    pdf.set_font(font_adi, "B", 9.5)
                    pdf.set_text_color(20, 28, 40)
                    pdf.cell(180, 5.5, pdf_metin_uyarla(f"Soru {s_no} -> Doğru Cevap: {d_cevap}", unicode_aktif), ln=1)
                    if aciklama:
                        pdf_ussu_ve_metin_yaz(pdf, f"Çözüm: {aciklama}", font_adi, 9, 18, 177, 4.8, unicode_aktif)
                    pdf.ln(2)

            cikti = pdf.output()
            pdf_bayt = bytes(cikti) if isinstance(cikti, (bytes, bytearray)) else cikti.encode("latin-1", errors="replace")
            return pdf_bayt, tex_kodu, False

        def optik_okuyucu_ai_kontrol(deneme_kaydi, optik_dosya):
            sorular = deneme_kaydi.get("sorular_json") or []
            soru_sayisi = len(sorular)

            img_bytes = optik_dosya.getvalue()
            pil_img = Image.open(io.BytesIO(img_bytes))
            pil_img.thumbnail((1400, 1400))

            soru_numaralari = [str(s.get("soru_no", idx + 1)) for idx, s in enumerate(sorular)]

            prompt = f"""
            Sen optik form okuma ve sınav değerlendirme asistanısın.
            Görselde öğrencinin kodladığı optik okuyucu sayfası bulunuyor.
            Denemedeki soru numaraları: {', '.join(soru_numaralari)} (Toplam {soru_sayisi} soru).

            Görevin:
            Görseldeki her soru satırında karalanmış/işaretlenmiş şıkkı ("A", "B", "C", "D" veya "E") tespit et.
            Eğer bir soruda hiçbir şık karalanmamışsa veya okunamıyorsa "" (boş string) olarak yaz.

            Yanıtını SADECE geçerli bir JSON objesi olarak ver:
            {{
                "okunan_cevaplar": {{
                    "1": "A",
                    "2": "C",
                    "3": ""
                }},
                "okuma_notu": "Optik formun okunurluğu hakkında kısa not"
            }}
            """

            response = matkoc_gemini_uret(
                contents=[pil_img, prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1
                )
            )
            veri = guvenli_json_coz(response.text)
            okunan_map = veri.get("okunan_cevaplar") or {}

            dogru = 0
            yanlis = 0
            bos = 0
            detay_satirlari = []
            temiz_cevaplar = {}

            for idx, s in enumerate(sorular, start=1):
                s_no_str = str(s.get("soru_no", idx))
                dogru_sik = str(s.get("dogru_cevap", "")).strip().upper()
                ogr_sik = str(okunan_map.get(s_no_str, "") or "").strip().upper()
                if ogr_sik not in ["A", "B", "C", "D", "E"]:
                    ogr_sik = ""
                temiz_cevaplar[s_no_str] = ogr_sik

                if not ogr_sik:
                    bos += 1
                    durum = "BOS"
                elif ogr_sik == dogru_sik:
                    dogru += 1
                    durum = "DOGRU"
                else:
                    yanlis += 1
                    durum = "YANLIS"

                detay_satirlari.append({
                    "soru_no": s_no_str,
                    "konu": s.get("konu", ""),
                    "ogrenci_cevabi": ogr_sik or "Boş",
                    "dogru_cevap": dogru_sik,
                    "durum": durum,
                    "aciklama": matematik_metin_temizle(s.get("aciklama", ""))
                })

            net = round(dogru - (yanlis / 4.0), 2)

            supabase.table("ai_deneme_sonuclari").insert({
                "deneme_id": int(deneme_kaydi["id"]),
                "ogrenci_id": int(deneme_kaydi["ogrenci_id"]),
                "verilen_cevaplar_json": temiz_cevaplar,
                "dogru_sayisi": dogru,
                "yanlis_sayisi": yanlis,
                "bos_sayisi": bos,
                "net_sayisi": net
            }).execute()

            supabase.table("ai_denemeler").update({"durum": "kontrol_edildi"}).eq("id", deneme_kaydi["id"]).execute()

            return {
                "dogru": dogru,
                "yanlis": yanlis,
                "bos": bos,
                "net": net,
                "detaylar": detay_satirlari,
                "okuma_notu": veri.get("okuma_notu", "")
            }

        def toplu_yanlis_soru_yukle(ogr_id, ders_adi, manuel_konu, not_metni, yuklenen_dosyalar):
            temiz_konu = (manuel_konu or "").strip()
            if not temiz_konu:
                return False, "Lütfen soru konusunu elle yazın."
            if not yuklenen_dosyalar:
                return False, "Lütfen en az bir soru fotoğrafı seçin."

            eklenen_sayisi = 0
            hatalar = []
            zaman_damgasi = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")

            for idx, dosya in enumerate(yuklenen_dosyalar, start=1):
                uzanti = dosya.name.split(".")[-1].lower() if "." in dosya.name else "png"
                if uzanti not in ["jpg", "jpeg", "png", "webp"]:
                    uzanti = "png"

                dosya_adi = f"ogrenci_{ogr_id}/{zaman_damgasi}_{idx}_{uuid.uuid4().hex[:6]}.{uzanti}"
                icerik_bytes = dosya.getvalue()

                try:
                    supabase.storage.from_(BUCKET_ADI).upload(
                        path=dosya_adi,
                        file=icerik_bytes,
                        file_options={"content-type": dosya.type or f"image/{uzanti}"}
                    )
                    kayit = {
                        "ogrenci_id": int(ogr_id),
                        "ders": str(ders_adi),
                        "konu": str(temiz_konu),
                        "ogrenci_notu": str(not_metni or "").strip(),
                        "storage_yolu": dosya_adi,
                        "foto_silindi": False,
                        "durum": "bekliyor",
                    }
                    supabase.table("yanlis_sorular").insert(kayit).execute()
                    eklenen_sayisi += 1
                except Exception as e:
                    try:
                        supabase.storage.from_(BUCKET_ADI).remove([dosya_adi])
                    except Exception:
                        pass
                    hatalar.append(f"Görsel {idx} ({dosya.name}): {e}")

            if eklenen_sayisi == 0:
                return False, "Hiçbir fotoğraf yüklenemedi: " + " | ".join(hatalar)
            if hatalar:
                return True, f"{eklenen_sayisi} fotoğraf eklendi, ancak bazı dosyalarda hata oldu: " + " | ".join(hatalar)
            return True, f"{eklenen_sayisi} adet yanlış soru ({ders_adi} • {temiz_konu}) havuza eklendi."

        def yanlis_soru_guncelle(kayit_id, yeni_ders, yeni_konu, yeni_not):
            temiz_konu = (yeni_konu or "").strip()
            if not temiz_konu:
                return False, "Konu alanı boş bırakılamaz."
            supabase.table("yanlis_sorular").update({
                "ders": str(yeni_ders),
                "konu": temiz_konu,
                "ogrenci_notu": str(yeni_not or "").strip()
            }).eq("id", int(kayit_id)).execute()
            return True, "Yanlış soru kaydı güncellendi."

        def yanlis_soru_sil(kayit):
            if not kayit.get("foto_silindi") and kayit.get("storage_yolu"):
                try:
                    supabase.storage.from_(BUCKET_ADI).remove([kayit["storage_yolu"]])
                except Exception:
                    pass
            supabase.table("yanlis_sorular").delete().eq("id", int(kayit["id"])).execute()
            return True, "Yanlış soru kaydı silindi."

        def ai_deneme_guncelle(deneme_id, yeni_baslik, yeni_ders, yeni_konular):
            temiz_baslik = (yeni_baslik or "").strip()
            if not temiz_baslik:
                return False, "Deneme başlığı boş bırakılamaz."
            supabase.table("ai_denemeler").update({
                "baslik": temiz_baslik,
                "ders": str(yeni_ders),
                "tespit_edilen_konular": str(yeni_konular or "").strip()
            }).eq("id", int(deneme_id)).execute()
            return True, "Deneme bilgileri güncellendi."

        def ai_deneme_sil(deneme_id):
            supabase.table("ai_deneme_sonuclari").delete().eq("deneme_id", int(deneme_id)).execute()
            supabase.table("ai_denemeler").delete().eq("id", int(deneme_id)).execute()
            return True, "Deneme ve bağlı sonuçları silindi."

        def ai_yanlislari_analiz_et(ders_adi, bekleyen_kayitlar):
            icerikler = []
            konu_ozetleri = []

            for idx, k in enumerate(bekleyen_kayitlar, start=1):
                konu_bilgisi = f"Soru {idx}: Konu = {k.get('konu')}"
                if k.get("ogrenci_notu"):
                    konu_bilgisi += f" | Not = {k.get('ogrenci_notu')}"
                konu_ozetleri.append(konu_bilgisi)

                if not k.get("foto_silindi") and k.get("storage_yolu"):
                    try:
                        img_bytes = supabase.storage.from_(BUCKET_ADI).download(k["storage_yolu"])
                        pil_img = Image.open(io.BytesIO(img_bytes))
                        pil_img.thumbnail((1200, 1200))
                        icerikler.append(f"Görsel {idx} ({k.get('konu')}):")
                        icerikler.append(pil_img)
                    except Exception:
                        pass

            prompt = f"""
            Sen uzman bir YKS (TYT-AYT) koçu ve {ders_adi} öğretmenisin.
            Aşağıda öğrencinin {ders_adi} dersinden yanlış yaptığı soruların konu bilgileri ve fotoğrafları yer alıyor:
            {chr(10).join(konu_ozetleri)}

            Görevin:
1. Görsellerdeki soruları ve verilen konuları inceleyerek öğrencinin tam olarak hangi alt kazanımlarda/konularda eksik olduğunu tespit et.
2. Kısa, net ve koçluk diline uygun bir eksik analizi çıkar.
3. Yanıtını SADECE geçerli bir JSON objesi olarak döndür (Markdown kod bloğu veya ekstra açıklama ekleme):
            {{
                "tespit_edilen_konular": "Virgülle ayrılmış eksik konu/alt başlık listesi",
                "hata_ozeti": "Öğrencinin nerede takıldığını anlatan 2-3 cümlelik net koçluk özeti"
            }}
            """
            icerikler.append(prompt)

            response = matkoc_gemini_uret(
                contents=icerikler,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.3
                )
            )
            return guvenli_json_coz(response.text)

        def ai_brans_denemesi_uret(ogr_id, ders_adi, tespit_konular, hata_ozeti, soru_sayisi, zorluk, bekleyen_kayitlar):
            sinav_turu = secili_ogrenci.get("sinav_turu", "TYT") if isinstance(secili_ogrenci, dict) else "TYT"

            prompt = f"""
            Sen deneyimli bir YKS ({sinav_turu}) {ders_adi} soru yazarısın.
            Öğrencinin yanlış yaptığı sorulardan tespit edilen eksik konular: {tespit_konular}
            Hata analizi özeti: {hata_ozeti}
            İstenen zorluk seviyesi: {zorluk}
            İstenen soru sayısı: {soru_sayisi}

            Kurallar:
- Tam olarak {soru_sayisi} adet özgün, ÖSYM formatında 5 şıklı (A, B, C, D, E) çoktan seçmeli soru yaz.
- Sorular doğrudan tespit edilen eksik konulara ve öğrencinin hata yaptığı noktalara odaklansın.
- Matematiksel ifadeleri geçerli LaTeX sözdizimiyle ($...$ içinde, örneğin $\\frac{{3}}{{4}}$, $\\sqrt{{12}}$, $x \\le 5$, $2^{{-3}}$) yaz; asla düz <= veya >= kullanma.
- Her soru için tek bir doğru cevap şıkkı ("A", "B", "C", "D" veya "E") ve kısa çözüm açıklaması yaz.
- Yanıtını SADECE aşağıdaki şemaya uygun geçerli bir JSON objesi olarak ver:
            {{
                "baslik": "{ders_adi} - Eksik Kapatma Branş Denemesi",
                "sorular": [
                    {{
                        "soru_no": 1,
                        "konu": "İlgili alt konu",
                        "soru": "Soru metni ($...$ LaTeX ile)...",
                        "secenekler": {{
                            "A": "A şıkkı",
                            "B": "B şıkkı",
                            "C": "C şıkkı",
                            "D": "D şıkkı",
                            "E": "E şıkkı"
                        }},
                        "dogru_cevap": "A",
                        "aciklama": "Kısa çözüm açıklaması"
                    }}
                ]
            }}
            """

            response = matkoc_gemini_uret(
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.5
                )
            )
            veri = guvenli_json_coz(response.text)
            sorular_listesi = veri.get("sorular", [])
            if not sorular_listesi:
                raise ValueError("Yapay zeka soru listesi üretemedi, lütfen tekrar deneyin.")

            for s in sorular_listesi:
                ham_soru = latex_iceri_duzenle(s.get("soru", ""))
                ham_aciklama = latex_iceri_duzenle(s.get("aciklama", ""))
                s["soru_latex"] = ham_soru
                s["aciklama_latex"] = ham_aciklama
                s["soru"] = matematik_metin_temizle(ham_soru)
                s["aciklama"] = matematik_metin_temizle(ham_aciklama)
                if isinstance(s.get("secenekler"), dict):
                    s["secenekler_latex"] = {}
                    for k_sik, v_sik in s["secenekler"].items():
                        ham_sik = latex_iceri_duzenle(v_sik)
                        s["secenekler_latex"][k_sik] = ham_sik
                        s["secenekler"][k_sik] = matematik_metin_temizle(ham_sik)

            deneme_baslik = veri.get("baslik") or f"{ders_adi} MatKoç AI Branş Denemesi ({len(sorular_listesi)} Soru)"

            ekleme = supabase.table("ai_denemeler").insert({
                "ogrenci_id": int(ogr_id),
                "baslik": deneme_baslik,
                "ders": ders_adi,
                "tespit_edilen_konular": tespit_konular,
                "soru_sayisi": len(sorular_listesi),
                "sorular_json": sorular_listesi,
                "durum": "pdf_hazir"
            }).execute()

            if not ekleme.data:
                raise ValueError("Deneme 'ai_denemeler' tablosuna kaydedilemedi.")

            silinecek_yollar = [
                k["storage_yolu"] for k in bekleyen_kayitlar
                if not k.get("foto_silindi") and k.get("storage_yolu")
            ]
            if silinecek_yollar:
                try:
                    supabase.storage.from_(BUCKET_ADI).remove(silinecek_yollar)
                except Exception:
                    pass

            for k in bekleyen_kayitlar:
                supabase.table("yanlis_sorular").update({
                    "storage_yolu": None,
                    "foto_silindi": True,
                    "ai_tespit_konu": tespit_konular,
                    "ai_hata_analizi": hata_ozeti,
                    "durum": "deneme_uretildi"
                }).eq("id", k["id"]).execute()

            return deneme_baslik, len(sorular_listesi)

        # --- 1. YANLIŞ SORU YÜKLEME FORMU (DERS SEÇ + MANUEL KONU YAZ) ---
        with st.expander("📤 Yanlış Soru Fotoğraflarını Toplu Yükle", expanded=True):
            st.caption("Dersi seç, konuyu elle yaz ve galeriden birden fazla fotoğraf seçip tek seferde onayla.")

            c_u1, c_u2 = st.columns([1, 2])
            with c_u1:
                sec_ders = st.selectbox("Ders Seç:", DERS_LISTESI, key=f"ys_ders_{secili_id}")
            with c_u2:
                manuel_konu_giris = st.text_input(
                    "Konuyu Elle Yaz:",
                    placeholder="Örn: Üslü Sayılar, Fonksiyonlar, Paragraf...",
                    key=f"ys_manuel_konu_{secili_id}"
                )

            ogr_notu_giris = st.text_input(
                "Kısa Not / Kaynak (İsteğe Bağlı):",
                placeholder="Örn: İşlem hatası / 3D TYT Soru Bankası",
                key=f"ys_not_{secili_id}"
            )

            yuklenen_gorseller = st.file_uploader(
                "Soru Fotoğraflarını Seç (Tek veya Toplu — JPG, PNG, WEBP):",
                type=["jpg", "jpeg", "png", "webp"],
                accept_multiple_files=True,
                key=f"ys_dosya_{secili_id}"
            )

            if yuklenen_gorseller:
                st.caption(f"Seçilen fotoğraf: **{len(yuklenen_gorseller)}** • Ders: **{sec_ders}** • Konu: **{manuel_konu_giris or 'Henüz yazılmadı'}**")
                onizleme_sutunlari = st.columns(min(3, len(yuklenen_gorseller)))
                for idx, gorsel in enumerate(yuklenen_gorseller):
                    with onizleme_sutunlari[idx % len(onizleme_sutunlari)]:
                        st.image(gorsel, caption=f"{idx+1}. {gorsel.name}", use_container_width=True)

            if st.button(
                f"📥 Seçilen {len(yuklenen_gorseller or [])} Fotoğrafı Onayla ve Havuza Ekle",
                type="primary",
                use_container_width=True,
                key=f"btn_ys_ekle_{secili_id}"
            ):
                ok, mesaj = toplu_yanlis_soru_yukle(
                    secili_id,
                    sec_ders,
                    manuel_konu_giris,
                    ogr_notu_giris,
                    yuklenen_gorseller
                )
                if ok:
                    st.success(mesaj)
                    st.rerun()
                else:
                    st.error(mesaj)

        res_havuz = (
            supabase.table("yanlis_sorular")
            .select("*")
            .eq("ogrenci_id", secili_id)
            .order("id", desc=True)
            .execute()
        )
        havuz_kayitlari = res_havuz.data or []
        bekleyen_tum = [k for k in havuz_kayitlari if k.get("durum") == "bekliyor"]

        # --- 2. KOÇ / ADMIN PANELİ: MATKOÇ AI ANALİZİ VE BRANŞ DENEMESİ ÜRETİMİ ---
        if st.session_state.get("rol") == "ADMIN":
            st.divider()
            st.markdown("#### 🎯 MatKoç AI Asistanı — Eksik Tespiti & Optik Okuyuculu Branş Denemesi")

            if not bekleyen_tum:
                st.info("Şu an analiz bekleyen yeni yanlış soru bulunmuyor.")
            else:
                bekleyen_dersler = sorted(list({k.get("ders") for k in bekleyen_tum if k.get("ders")}))
                sec_ai_ders = st.selectbox(
                    "Analiz Edilecek Branşı Seç:",
                    bekleyen_dersler,
                    key=f"ai_sec_ders_{secili_id}"
                )
                secili_ders_bekleyenler = [k for k in bekleyen_tum if k.get("ders") == sec_ai_ders]
                st.caption(f"📌 **{sec_ai_ders}** branşında analiz bekleyen **{len(secili_ders_bekleyenler)}** yanlış soru var.")

                analiz_state_key = f"ai_analiz_sonuc_{secili_id}_{sec_ai_ders}"

                if st.button(f"🔍 {sec_ai_ders} Yanlışlarını MatKoç AI ile Analiz Et", use_container_width=True, key=f"btn_ai_analiz_{secili_id}"):
                    with st.spinner("MatKoç AI öğrencinin yanlış sorularını inceliyor..."):
                        try:
                            sonuc = ai_yanlislari_analiz_et(sec_ai_ders, secili_ders_bekleyenler)
                            st.session_state[analiz_state_key] = sonuc
                        except Exception as e:
                            st.error(f"AI analizi sırasında hata oluştu: {e}")

                if analiz_state_key in st.session_state:
                    analiz_veri = st.session_state[analiz_state_key]
                    tespit_konu_metni = analiz_veri.get("tespit_edilen_konular", "")
                    hata_ozeti_metni = analiz_veri.get("hata_ozeti", "")

                    with st.container(border=True):
                        st.success(f"🎯 **Şu Konularda Eksik Tespit Edildi:** {tespit_konu_metni}")
                        if hata_ozeti_metni:
                            st.write(f"🩺 **Hata Analizi:** {hata_ozeti_metni}")

                        st.markdown("**❓ Bu konudan kaç soruluk branş denemesi yazayım?**")
                        a_c1, a_c2 = st.columns(2)
                        with a_c1:
                            istenen_soru_sayisi = st.number_input(
                                "Soru Sayısı:",
                                min_value=1,
                                max_value=25,
                                value=5,
                                step=1,
                                key=f"ai_soru_sayi_{secili_id}_{sec_ai_ders}"
                            )
                        with a_c2:
                            istenen_zorluk = st.selectbox(
                                "Zorluk Seviyesi:",
                                ["Orta (Öğretici)", "ÖSYM Tarzı (Sınav Ayarı)", "Zorlayıcı (Yeni Nesil)"],
                                index=1,
                                key=f"ai_zorluk_{secili_id}_{sec_ai_ders}"
                            )

                        st.caption("ℹ️ Onayladığında senin LaTeX şablonunla optik okuyuculu PDF deneme oluşturulur ve kaynak fotoğraflar Storage'dan silinir.")

                        if st.button(
                            f"🚀 Onayla ve {istenen_soru_sayisi} Soruluk {sec_ai_ders} Denemesi Oluştur",
                            type="primary",
                            use_container_width=True,
                            key=f"btn_ai_uret_{secili_id}_{sec_ai_ders}"
                        ):
                            with st.spinner("MatKoç AI branş denemesini hazırlıyor ve fotoğrafları temizliyor..."):
                                try:
                                    d_baslik, uretilen_adet = ai_brans_denemesi_uret(
                                        secili_id,
                                        sec_ai_ders,
                                        tespit_konu_metni,
                                        hata_ozeti_metni,
                                        int(istenen_soru_sayisi),
                                        istenen_zorluk,
                                        secili_ders_bekleyenler
                                    )
                                    del st.session_state[analiz_state_key]
                                    st.success(f"✅ '{d_baslik}' ({uretilen_adet} soru) oluşturuldu ve kaynak fotoğraflar temizlendi!")
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Deneme üretilirken hata oluştu: {e}")

        st.divider()

        # --- 3. DERS KUTUCUKLARI (GÜNCELLE & SİL BUTONLARI İLE) ---
        st.markdown("#### 📂 Ders Kutucukları & Konu Bazlı Kayıtlar")

        if not havuz_kayitlari:
            st.info("Bu öğrenci için henüz yanlış soru kaydı bulunmuyor.")
        else:
            bekleyen_sayisi = len(bekleyen_tum)
            uretildi_sayisi = sum(1 for k in havuz_kayitlari if k.get("durum") == "deneme_uretildi")

            m1, m2, m3 = st.columns(3)
            m1.metric("Toplam Kayıt", len(havuz_kayitlari))
            m2.metric("Deneme Bekleyen", bekleyen_sayisi)
            m3.metric("Denemeye Dönüşen", uretildi_sayisi)

            ders_gruplari = {}
            for k in havuz_kayitlari:
                d_adi = k.get("ders") or "Diğer"
                ders_gruplari.setdefault(d_adi, []).append(k)

            for d_adi, ders_sorulari in ders_gruplari.items():
                d_bekleyen = sum(1 for s in ders_sorulari if s.get("durum") == "bekliyor")
                kutu_basligi = f"📁 {d_adi} Kutusu ({len(ders_sorulari)} Soru • {d_bekleyen} Bekleyen)"

                with st.expander(kutu_basligi, expanded=(d_adi == "Matematik")):
                    konu_gruplari = {}
                    for s in ders_sorulari:
                        k_adi = s.get("konu") or "Konu Belirtilmemiş"
                        konu_gruplari.setdefault(k_adi, []).append(s)

                    for k_adi, konu_sorulari in konu_gruplari.items():
                        st.markdown(f"**🏷️ {k_adi}** *({len(konu_sorulari)} soru)*")
                        for kayit in konu_sorulari:
                            k_id = kayit["id"]
                            durum_rozeti = "⏳ Bekliyor" if kayit.get("durum") == "bekliyor" else "✅ Deneme Üretildi (Foto Silindi)"
                            tarih_str = str(kayit.get("olusturulma_tarihi", ""))[:16]
                            satir = f"- {tarih_str} • **{k_adi}** — {durum_rozeti}"
                            if kayit.get("ogrenci_notu"):
                                satir += f" *(Not: {kayit.get('ogrenci_notu')})*"
                            st.markdown(satir)

                            if kayit.get("ai_tespit_konu"):
                                st.caption(f"🎯 MatKoç AI Tespit: {kayit.get('ai_tespit_konu')}")
                            if not kayit.get("foto_silindi") and kayit.get("storage_yolu"):
                                try:
                                    public_url = supabase.storage.from_(BUCKET_ADI).get_public_url(kayit["storage_yolu"])
                                    st.image(public_url, caption=f"{d_adi} • {k_adi}", use_container_width=True)
                                except Exception:
                                    st.caption("Görsel bağlantısı şu an görüntülenemedi.")
                            else:
                                st.caption("🗑️ Deneme üretildiği için fotoğraf Storage'dan silindi; ders ve konu kaydı korundu.")

                            c_gunc, c_sil = st.columns(2)
                            duzenle_key = f"duzenle_ys_{k_id}"
                            with c_gunc:
                                if st.button("✏️ Güncelle", key=f"btn_ys_gunc_ac_{k_id}", use_container_width=True):
                                    st.session_state[duzenle_key] = not st.session_state.get(duzenle_key, False)
                            with c_sil:
                                if st.button("🗑️ Sil", key=f"btn_ys_sil_{k_id}", use_container_width=True):
                                    _, s_mesaj = yanlis_soru_sil(kayit)
                                    st.success(s_mesaj)
                                    st.rerun()

                            if st.session_state.get(duzenle_key, False):
                                with st.container(border=True):
                                    y_ders_idx = DERS_LISTESI.index(kayit.get("ders")) if kayit.get("ders") in DERS_LISTESI else 0
                                    y_ders = st.selectbox("Ders:", DERS_LISTESI, index=y_ders_idx, key=f"ys_ed_ders_{k_id}")
                                    y_konu = st.text_input("Konu:", value=kayit.get("konu", ""), key=f"ys_ed_konu_{k_id}")
                                    y_not = st.text_input("Not:", value=kayit.get("ogrenci_notu", ""), key=f"ys_ed_not_{k_id}")
                                    if st.button("💾 Değişiklikleri Kaydet", type="primary", key=f"btn_ys_kaydet_{k_id}"):
                                        ok_g, m_g = yanlis_soru_guncelle(k_id, y_ders, y_konu, y_not)
                                        if ok_g:
                                            st.session_state[duzenle_key] = False
                                            st.success(m_g)
                                            st.rerun()
                                        else:
                                            st.error(m_g)

                        st.markdown("---")

        st.divider()

        # --- 4. HAZIRLANAN MATKOÇ AI DENEMELERİ (PDF + OPTİK OKUYUCU KONTROL + GÜNCELLE/SİL) ---
        st.markdown("#### 📄 Hazırlanan MatKoç AI Denemeleri (PDF İndir & Optik Okuyucu Kontrol)")

        res_denemeler = (
            supabase.table("ai_denemeler")
            .select("*")
            .eq("ogrenci_id", secili_id)
            .order("id", desc=True)
            .execute()
        )
        ai_deneme_listesi = res_denemeler.data or []

        if not ai_deneme_listesi:
            st.info("Bu öğrenci için henüz oluşturulmuş MatKoç AI denemesi yok.")
        else:
            for d in ai_deneme_listesi:
                d_id = d["id"]
                d_durum = "📊 Optik Kontrol Edildi" if d.get("durum") == "kontrol_edildi" else "📄 PDF Hazır"
                with st.expander(f"📘 {d.get('baslik')} ({d.get('soru_sayisi')} Soru) — {d_durum}", expanded=True):
                    st.write(f"**Branş:** {d.get('ders')} | **Odak Konular:** {d.get('tespit_edilen_konular')}")

                    d_c1, d_c2 = st.columns(2)
                    d_duzenle_key = f"duzenle_deneme_{d_id}"
                    with d_c1:
                        if st.button("✏️ Denemeyi Güncelle", key=f"btn_d_gunc_ac_{d_id}", use_container_width=True):
                            st.session_state[d_duzenle_key] = not st.session_state.get(d_duzenle_key, False)
                    with d_c2:
                        if st.button("🗑️ Denemeyi Sil", key=f"btn_d_sil_{d_id}", use_container_width=True):
                            _, dm_mesaj = ai_deneme_sil(d_id)
                            st.success(dm_mesaj)
                            st.rerun()

                    if st.session_state.get(d_duzenle_key, False):
                        with st.container(border=True):
                            d_y_baslik = st.text_input("Deneme Başlığı:", value=d.get("baslik", ""), key=f"d_ed_baslik_{d_id}")
                            d_y_ders_idx = DERS_LISTESI.index(d.get("ders")) if d.get("ders") in DERS_LISTESI else 0
                            d_y_ders = st.selectbox("Branş:", DERS_LISTESI, index=d_y_ders_idx, key=f"d_ed_ders_{d_id}")
                            d_y_konu = st.text_input("Odak Konular:", value=d.get("tespit_edilen_konular", ""), key=f"d_ed_konu_{d_id}")
                            if st.button("💾 Deneme Değişikliklerini Kaydet", type="primary", key=f"btn_d_kaydet_{d_id}"):
                                ok_dg, mg_d = ai_deneme_guncelle(d_id, d_y_baslik, d_y_ders, d_y_konu)
                                if ok_dg:
                                    st.session_state[d_duzenle_key] = False
                                    st.success(mg_d)
                                    st.rerun()
                                else:
                                    st.error(mg_d)

                    cevap_dahil = st.checkbox(
                        "Cevap anahtarı ve çözüm özetlerini en son sayfaya ekle",
                        value=False,
                        key=f"pdf_cevap_{d_id}"
                    )

                    pdf_baytlari, tex_kaynak, xelatex_aktif = deneme_pdf_ve_tex_olustur(d, cevap_anahtari_ekle=cevap_dahil)
                    temiz_dosya_adi = re.sub(r"[^A-Za-z0-9_-]+", "_", str(d.get("baslik", "matkoc_ai_deneme"))).strip("_")

                    if xelatex_aktif:
                        st.caption("✨ Bu PDF doğrudan senin **XeLaTeX** sayfa şablonunla derlendi.")

                    dl_c1, dl_c2 = st.columns([3, 1])
                    with dl_c1:
                        st.download_button(
                            label="⬇️ Denemeyi ve Optik Okuyucuyu PDF Olarak İndir",
                            data=pdf_baytlari,
                            file_name=f"{temiz_dosya_adi}.pdf",
                            mime="application/pdf",
                            type="primary",
                            use_container_width=True,
                            key=f"btn_pdf_indir_{d_id}"
                        )
                    with dl_c2:
                        st.download_button(
                            label="📄 .TEX İndir",
                            data=tex_kaynak.encode("utf-8"),
                            file_name=f"{temiz_dosya_adi}.tex",
                            mime="application/x-tex",
                            use_container_width=True,
                            key=f"btn_tex_indir_{d_id}"
                        )

                    st.markdown("##### 📷 Kodlanmış Optik Okuyucu Fotoğrafını Yükle & MatKoç AI ile Kontrol Et")
                    optik_gorsel = st.file_uploader(
                        "Kodladığın Optik Okuyucu Sayfasının Fotoğrafını Seç:",
                        type=["jpg", "jpeg", "png", "webp"],
                        key=f"optik_dosya_{d_id}"
                    )
                    if optik_gorsel is not None:
                        st.image(optik_gorsel, caption="Kontrol Edilecek Optik Okuyucu Görseli", use_container_width=True)
                        if st.button("🤖 Optik Okuyucuyu MatKoç AI ile Kontrol Et", type="primary", use_container_width=True, key=f"btn_optik_oku_{d_id}"):
                            with st.spinner("MatKoç AI optik formdaki işaretleri okuyup neti hesaplıyor..."):
                                try:
                                    optik_sonuc = optik_okuyucu_ai_kontrol(d, optik_gorsel)
                                    st.session_state[f"optik_sonuc_{d_id}"] = optik_sonuc
                                    st.success("Optik okuyucu kontrolü tamamlandı!")
                                except Exception as e:
                                    st.error(f"Optik okuyucu kontrolünde hata oluştu: {e}")

                    if f"optik_sonuc_{d_id}" in st.session_state:
                        o_res = st.session_state[f"optik_sonuc_{d_id}"]
                        k1, k2, k3, k4 = st.columns(4)
                        k1.metric("Doğru", o_res["dogru"])
                        k2.metric("Yanlış", o_res["yanlis"])
                        k3.metric("Boş", o_res["bos"])
                        k4.metric("Net", o_res["net"])
                        if o_res.get("okuma_notu"):
                            st.caption(f"📋 Optik Notu: {o_res['okuma_notu']}")
                        for satir_detay in o_res.get("detaylar", []):
                            ikon = "✅" if satir_detay["durum"] == "DOGRU" else ("⚪" if satir_detay["durum"] == "BOS" else "❌")
                            st.markdown(
                                f"{ikon} **Soru {satir_detay['soru_no']}:** Kodlanan: **{satir_detay['ogrenci_cevabi']}** | "
                                f"Doğru: **{satir_detay['dogru_cevap']}**"
                            )
                            if satir_detay.get("aciklama"):
                                st.caption(f"Çözüm: {satir_detay['aciklama']}")
                    else:
                        res_kayitli_sonuc = (
                            supabase.table("ai_deneme_sonuclari")
                            .select("*")
                            .eq("deneme_id", d_id)
                            .order("id", desc=True)
                            .limit(1)
                            .execute()
                        )
                        sonuc_satiri = (res_kayitli_sonuc.data or [None])[0]
                        if sonuc_satiri:
                            k1, k2, k3, k4 = st.columns(4)
                            k1.metric("Doğru", sonuc_satiri.get("dogru_sayisi", 0))
                            k2.metric("Yanlış", sonuc_satiri.get("yanlis_sayisi", 0))
                            k3.metric("Boş", sonuc_satiri.get("bos_sayisi", 0))
                            k4.metric("Net", sonuc_satiri.get("net_sayisi", 0))

                    sorular = d.get("sorular_json") or []
                    with st.expander("📋 Deneme Sorularını Ekranda Görüntüle", expanded=False):
                        for s in sorular:
                            s_no = s.get("soru_no")
                            st.markdown(f"**Soru {s_no}** *({s.get('konu', '')})*")
                            st.markdown(s.get("soru_latex") or matematik_metin_temizle(s.get("soru", "")))
                            secenekler_dict = s.get("secenekler_latex") or s.get("secenekler") or {}
                            for harf in ["A", "B", "C", "D", "E"]:
                                if harf in secenekler_dict:
                                    st.markdown(f"**{harf})** {secenekler_dict[harf]}")
                            st.markdown("---")    
# --- DENEME ANALİZİ VE NET TAKİBİ ---
    with tab5:
        col_veri_giris, col_grafik = st.columns([1, 2])
        
        with col_veri_giris:
            # --- 1. DENEME KAYDI EKLEME FORMU (SADECE ADMİN) ---
            if st.session_state['rol'] == "ADMIN":
                st.markdown("#### 📝 Deneme Kaydı Ekle")
                
                # ÖĞRENCİNİN SINAV TÜRLERİNE GÖRE DİNAMİK DENEME LİSTESİ OLUŞTURMA
                ogrenci_sinav_str = secili_ogrenci['sinav_turu'] if secili_ogrenci['sinav_turu'] else ""
                deneme_turleri = []
                
                if "TYT" in ogrenci_sinav_str:
                    deneme_turleri.append("TYT Denemesi")
                if "AYT" in ogrenci_sinav_str:
                    deneme_turleri.extend(["AYT Sayısal Denemesi", "AYT Eşit Ağırlık Denemesi", "AYT Sözel Denemesi"])
                if "YDT" in ogrenci_sinav_str:
                    deneme_turleri.append("YDT İngilizce Denemesi")
                if "LGS" in ogrenci_sinav_str:
                    deneme_turleri.append("LGS Denemesi")
                if "KPSS Lisans" in ogrenci_sinav_str:
                    deneme_turleri.append("KPSS Lisans (GK-GY) Denemesi")
                if "KPSS Ön Lisans" in ogrenci_sinav_str:
                    deneme_turleri.append("KPSS Ön Lisans (GK-GY) Denemesi")
                if "KPSS Ortaöğretim" in ogrenci_sinav_str:
                    deneme_turleri.append("KPSS Ortaöğretim (GK-GY) Denemesi")
                if "ÖABT" in ogrenci_sinav_str:
                    deneme_turleri.append("ÖABT Lise Matematik Denemesi")
                if "AGS" in ogrenci_sinav_str:
                    deneme_turleri.append("AGS Denemesi")
                    
                # Eğer öğrenciye özel bir tür bulunamadıysa varsayılan listeyi sunar
                if not deneme_turleri:
                    deneme_turleri = ["TYT Denemesi", "AYT Sayısal Denemesi", "LGS Denemesi", "YDT İngilizce Denemesi"]
                
                # Çift kayıtları engeller
                deneme_turleri = list(dict.fromkeys(deneme_turleri))

                secilen_deneme_turu = st.selectbox("Deneme Türü Seçin:", deneme_turleri)
                kapsam = st.radio("Kapsam:", ["Genel Deneme", "Branş Denemesi"], horizontal=True)
                
                with st.form(f"deneme_form_{secili_id}", clear_on_submit=True):
                    d_adi = st.text_input("Deneme Adı / Yayın Evi:", placeholder="Örn: Özdebir Türkiye Geneli 1")
                    c_soru = st.number_input("Bu Haftaki Toplam Çözülen Soru Sayısı", min_value=0, value=0, step=10)
                    
                    st.markdown("##### 📌 Net Girişi (Yapılan Netleri Giriniz)")
                    netler = {}
                    
                    if kapsam == "Genel Deneme":
                        if secilen_deneme_turu == "TYT Denemesi":
                            netler["Türkçe"] = st.number_input("Türkçe Netiniz:", min_value=-10.0, max_value=40.0, value=0.0, step=0.25)
                            netler["Matematik"] = st.number_input("Matematik Netiniz:", min_value=-10.0, max_value=40.0, value=0.0, step=0.25)
                            netler["Sosyal"] = st.number_input("Sosyal Netiniz:", min_value=-5.0, max_value=20.0, value=0.0, step=0.25)
                            netler["Fen"] = st.number_input("Fen Netiniz:", min_value=-5.0, max_value=20.0, value=0.0, step=0.25)
                        elif "AYT" in secilen_deneme_turu:
                            netler["AYT Matematik"] = st.number_input("AYT Matematik Netiniz:", min_value=-10.0, max_value=40.0, value=0.0, step=0.25)
                            netler["AYT Fizik"] = st.number_input("AYT Fizik Netiniz:", min_value=-5.0, max_value=14.0, value=0.0, step=0.25)
                            netler["AYT Kimya"] = st.number_input("AYT Kimya Netiniz:", min_value=-5.0, max_value=13.0, value=0.0, step=0.25)
                            netler["AYT Biyoloji"] = st.number_input("AYT Biyoloji Netiniz:", min_value=-5.0, max_value=13.0, value=0.0, step=0.25)
                        elif secilen_deneme_turu == "YDT İngilizce Denemesi":
                            netler["İngilizce"] = st.number_input("İngilizce Netiniz:", min_value=-20.0, max_value=80.0, value=0.0, step=0.25)
                        elif secilen_deneme_turu == "LGS Denemesi":
                            netler["Türkçe"] = st.number_input("Türkçe Netiniz:", min_value=-6.6, max_value=20.0, value=0.0, step=0.25)
                            netler["Matematik"] = st.number_input("Matematik Netiniz:", min_value=-6.6, max_value=20.0, value=0.0, step=0.25)
                            netler["Fen Bilimleri"] = st.number_input("Fen Bilimleri Netiniz:", min_value=-6.6, max_value=20.0, value=0.0, step=0.25)
                            netler["T.C. İnkılap"] = st.number_input("T.C. İnkılap Netiniz:", min_value=-3.3, max_value=10.0, value=0.0, step=0.25)
                            netler["Din Kültürü"] = st.number_input("Din Kültürü Netiniz:", min_value=-3.3, max_value=10.0, value=0.0, step=0.25)
                            netler["İngilizce"] = st.number_input("İngilizce Netiniz:", min_value=-3.3, max_value=10.0, value=0.0, step=0.25)
                        elif "KPSS" in secilen_deneme_turu:
                            netler["Türkçe"] = st.number_input("Türkçe Netiniz:", min_value=-10.0, max_value=30.0, value=0.0, step=0.25)
                            netler["Matematik"] = st.number_input("Matematik Netiniz:", min_value=-10.0, max_value=30.0, value=0.0, step=0.25)
                            netler["Tarih"] = st.number_input("Tarih Netiniz:", min_value=-10.0, max_value=27.0, value=0.0, step=0.25)
                            netler["Coğrafya"] = st.number_input("Coğrafya Netiniz:", min_value=-5.0, max_value=18.0, value=0.0, step=0.25)
                            netler["Vatandaşlık"] = st.number_input("Vatandaşlık Netiniz:", min_value=-5.0, max_value=15.0, value=0.0, step=0.25)
                        elif "ÖABT" in secilen_deneme_turu:
                            netler["Analiz"] = st.number_input("Analiz Netiniz:", min_value=-5.0, max_value=24.0, value=0.0, step=0.25)
                            netler["Cebir"] = st.number_input("Cebir Netiniz:", min_value=-5.0, max_value=16.0, value=0.0, step=0.25)
                            netler["Geometri"] = st.number_input("Geometri Netiniz:", min_value=-5.0, max_value=16.0, value=0.0, step=0.25)
                            netler["Uygulamalı Matematik"] = st.number_input("Uygulamalı Matematik Netiniz:", min_value=-5.0, max_value=24.0, value=0.0, step=0.25)
                            netler["Alan Eğitimi"] = st.number_input("Alan Eğitimi Netiniz:", min_value=-5.0, max_value=20.0, value=0.0, step=0.25)
                        elif secilen_deneme_turu == "AGS Denemesi":
                            netler["Sözel Yetenek"] = st.number_input("Sözel Yetenek Netiniz:", min_value=-3.75, max_value=15.0, value=0.0, step=0.25)
                            netler["Sayısal Yetenek"] = st.number_input("Sayısal Yetenek Netiniz:", min_value=-3.75, max_value=15.0, value=0.0, step=0.25)
                            netler["Tarih"] = st.number_input("Tarih Netiniz:", min_value=-1.5, max_value=6.0, value=0.0, step=0.25)
                            netler["Türkiye Coğrafyası"] = st.number_input("Türkiye Coğrafyası Netiniz:", min_value=-1.5, max_value=6.0, value=0.0, step=0.25)
                            netler["Eğitim Bilimleri"] = st.number_input("Eğitim Bilimleri Netiniz:", min_value=-7.5, max_value=30.0, value=0.0, step=0.25)
                            netler["Mevzuat"] = st.number_input("Mevzuat Netiniz:", min_value=-2.0, max_value=8.0, value=0.0, step=0.25)
                    else:
                        secilen_brans = st.selectbox("Branş Dersi Seçin:", ["Türkçe", "Matematik", "AYT Matematik", "Fizik", "Kimya", "Biyoloji", "Tarih", "Coğrafya", "Felsefe", "İngilizce", "Geometri"])
                        netler[secilen_brans] = st.number_input(f"{secilen_brans} Netinizi Giriniz:", min_value=-10.0, max_value=120.0, value=0.0, step=0.25)

                    if st.form_submit_button("Analizi Kaydet", type="primary"):
                        if d_adi:
                            deneme_ekle(secili_id, d_adi, secilen_deneme_turu, kapsam, netler, c_soru)
                            st.success("Deneme kaydı başarıyla eklendi!")
                            st.rerun()
                        else:
                            st.error("Lütfen deneme adını yazınız.")
            else:
                # Öğrenci için sol tarafta sadece bilgilendirme mesajı
                st.info("📊 **Deneme Takibi:** \n\nDeneme netlerin ve analizlerin Emir Hoca tarafından sisteme işlenmektedir. \n\n👉 Sağ taraftaki ekrandan gelişim grafiklerini ve geçmiş sınav sonuçlarını inceleyebilirsin.")

        with col_grafik:
            # --- 2. GRAFİKLER VE GEÇMİŞ DENEMELER (HERKES GÖREBİLİR) ---
            res_deneme = supabase.table("denemeler").select("*").eq("ogrenci_id", secili_id).execute()
            df_deneme = pd.DataFrame(res_deneme.data) if res_deneme.data else pd.DataFrame()
            
            if not df_deneme.empty:
                df_deneme['netler_dict'] = df_deneme['netler_json'].apply(json.loads)
                son_deneme = df_deneme.iloc[-1]
                
                st.markdown(f"#### 📈 Son Deneme: {son_deneme['deneme_adi']}")
                c1, c2 = st.columns(2)
                c1.metric("Son Toplam Net", f"{son_deneme['toplam_net']:g}")
                c2.metric("Tür / Kapsam", f"{son_deneme['deneme_turu']} ({son_deneme['kapsam']})")
                
                st.divider()
                
                grafik_kapsam = st.radio("Grafik Görünümü:", ["🏆 Genel Denemeler Net Grafiği", "🎯 Branş Denemeleri Net Grafiği"], horizontal=True)
                
                grafik_verisi = []
                sira = 1
                
                if "Genel Denemeler" in grafik_kapsam:
                    filtreli_df = df_deneme[df_deneme['kapsam'] == "Genel Deneme"].sort_values(by="id")
                    for index, row in filtreli_df.iterrows():
                        grafik_verisi.append({"Sıra": sira, "Deneme": row['deneme_adi'], "Net": row['toplam_net']})
                        sira += 1
                else:
                    filtreli_df = df_deneme[df_deneme['kapsam'] == "Branş Denemesi"].sort_values(by="id")
                    mevcut_branslar = set()
                    for index, row in filtreli_df.iterrows():
                        mevcut_branslar.update(row['netler_dict'].keys())
                    
                    if mevcut_branslar:
                        secili_brans_grafik = st.selectbox("Grafikte İncelenecek Branş Dersi:", list(mevcut_branslar))
                        for index, row in filtreli_df.iterrows():
                            if secili_brans_grafik in row['netler_dict']:
                                grafik_verisi.append({"Sıra": sira, "Deneme": row['deneme_adi'], "Net": row['netler_dict'][secili_brans_grafik]})
                                sira += 1
                    else:
                        st.info("Henüz kaydedilmiş bir branş denemesi bulunmuyor.")
                
                if grafik_verisi:
                    df_g = pd.DataFrame(grafik_verisi)
                    
                    grafik = alt.Chart(df_g).encode(
                        x=alt.X("Deneme", sort=alt.EncodingSortField(field="Sıra", order="ascending"), title="Denemeler", axis=alt.Axis(labelAngle=-45, grid=False)),
                        y=alt.Y("Net", title="Net Sayısı", scale=alt.Scale(zero=False, padding=20)),
                        tooltip=[alt.Tooltip("Deneme", title="Deneme Adı"), alt.Tooltip("Net", title="Yapılan Net")]
                    )
                    
                    cizgi = grafik.mark_line(interpolate='monotone', strokeWidth=4, color="#e67e22")
                    noktalar = grafik.mark_circle(size=100, color="#d35400")
                    alan = grafik.mark_area(
                        interpolate='monotone', opacity=0.3, 
                        color=alt.Gradient(gradient='linear', stops=[alt.GradientStop(color='#f39c12', offset=0), alt.GradientStop(color='rgba(255, 255, 255, 0)', offset=1)], x1=1, x2=1, y1=0, y2=1)
                    )
                    st.altair_chart((alan + cizgi + noktalar).properties(height=350).interactive(), use_container_width=True)
                
                # GEÇMİŞ DENEMELER DETAYLI İNCELEME TABLOSU
                st.markdown("#### 📋 Geçmiş Deneme Kayıtları Detayı")
                gecmis_liste = []
                for idx, row in df_deneme.sort_values(by="id", ascending=False).iterrows():
                    net_detay_str = " | ".join([f"{k}: {v}" for k, v in row['netler_dict'].items()])
                    gecmis_liste.append({
                        "Deneme Adı": row['deneme_adi'],
                        "Sınav Türü": row['deneme_turu'],
                        "Kapsam": row['kapsam'],
                        "Toplam Net": row['toplam_net'],
                        "Ders Netleri Detayı": net_detay_str
                    })
                st.dataframe(pd.DataFrame(gecmis_liste), hide_index=True, use_container_width=True)
                
            else:
                st.info("Henüz deneme verisi girilmemiş.")
                
    # --- 5. DERS KONULARI ---
    with tab6:
        st.markdown("### 📑 Ders Konuları İlerleme Durumu")
        res_konu = supabase.table("konu_takip").select("*").eq("ogrenci_id", secili_id).execute()
        df_konu = pd.DataFrame(res_konu.data) if res_konu.data else pd.DataFrame()
        
        if not df_konu.empty:
            benzersiz_dersler = df_konu['ders'].unique().tolist()
            secili_ders = st.selectbox("Ders Seç:", benzersiz_dersler, key="konu_ders_sec")
            
            df_secili = df_konu[df_konu['ders'] == secili_ders].copy()
            
            # --- ORİJİNAL MÜFREDAT SIRASINA GÖRE DİZME İŞLEMİ ---
            dogru_sira = []
            ogrenci_gruplari = secili_ogrenci['sinav_turu'].split(', ') if secili_ogrenci['sinav_turu'] else []
            for grup in ogrenci_gruplari:
                if grup in SINAV_MÜFREDATI and secili_ders in SINAV_MÜFREDATI[grup]:
                    for k in SINAV_MÜFREDATI[grup][secili_ders]:
                        if k not in dogru_sira:
                            dogru_sira.append(k)
            
            # Veritabanında olup da müfredattan sildiğin henüz güncellenmemiş konular varsa en alta ekle
            for k in df_secili['konu'].tolist():
                if k not in dogru_sira:
                    dogru_sira.append(k)
                    
            # Tabloyu bu doğru sıraya göre ayarla
            df_secili['konu'] = pd.Categorical(df_secili['konu'], categories=dogru_sira, ordered=True)
            df_secili = df_secili.sort_values('konu')
            # -----------------------------------------------------

            # --- SADECE ADMİN İÇİN GÜNCELLEME ALANI ---
            if st.session_state['rol'] == "ADMIN":
                st.markdown("---")
                st.markdown("#### ✏️ Konu Durumu Güncelle")
                secili_konu = st.selectbox("Konu Seç:", df_secili['konu'].tolist(), key="konu_secim_admin")
                mevcut_durum = df_secili[df_secili['konu'] == secili_konu].iloc[0]['durum']
                kayit_id = df_secili[df_secili['konu'] == secili_konu].iloc[0]['id']
                
                durum_secenekleri = ["Başlanmadı", "Çalışıyor", "Tekrar Edilmesi Gerekiyor", "Tamamlandı"]
                idx_durum = durum_secenekleri.index(mevcut_durum) if mevcut_durum in durum_secenekleri else 0
                yeni_durum = st.selectbox("Durum Belirle:", durum_secenekleri, index=idx_durum, key="yeni_durum_admin")
                
                if st.button("Durumu Kaydet", type="primary", key="btn_konu_kaydet"):
                    supabase.table("konu_takip").update({"durum": yeni_durum}).eq("id", int(kayit_id)).execute()
                    st.success("Durum başarıyla güncellendi!")
                    st.rerun()
                st.markdown("---")

            # --- TABLO (HERKES GÖRÜR) ---
            st.markdown("#### 📊 Mevcut İlerleme Tablosu")
            st.table(df_secili[['konu', 'durum']].rename(columns={'konu': 'Konu', 'durum': 'Durum'}).set_index('Konu'))
        else:
            st.warning("Bu öğrenci için müfredat bulunamadı.")

    # --- 6. HAFTALIK ANALİZ ---
    with tab7:
        if st.session_state['rol'] == "ADMIN":
            st.markdown("### 📝 Öğrenci Haftalık Analiz Notları")
            h_tarihi = st.text_input("Analiz Edilecek Hafta:", value="06.07.2026 - 13.07.2026", key="analiz_h_input")
            h_notu = st.text_area("Bu hafta öğrenci nasıldı? Hangi konularda eksiklik görüldü, ne tavsiye edersiniz?", height=150)
            
            if st.button("Analizi Sisteme Kaydet", type="primary"):
                supabase.table("haftalik_analiz").insert({"ogrenci_id": int(secili_id), "hafta_tarihi": h_tarihi, "analiz_notu": h_notu}).execute()
                st.success("Analiz notunuz başarıyla eklendi!")
                st.rerun()
                
            st.markdown("---")
            st.markdown("#### 🗂️ Geçmiş Analiz Raporları")
            res_analiz = supabase.table("haftalik_analiz").select("*").eq("ogrenci_id", secili_id).order("id", desc=True).execute()
            df_analiz = pd.DataFrame(res_analiz.data) if res_analiz.data else pd.DataFrame()
            
            if not df_analiz.empty:
                for idx, row in df_analiz.iterrows():
                    with st.expander(f"🔍 {row['hafta_tarihi']} Analizi"):
                        st.write(row['analiz_notu'])
        else:
            # Öğrenci girdiğinde sadece bu uyarıyı görecek
            st.error("🔒 **Giriş Yetkiniz Yok:** Bu alan sadece öğretmen kullanımı içindir. Analiz raporlarına erişim izniniz bulunmamaktadır.")

    # --- 7. VELİ BİLGİLENDİRME VE RAPOR ARŞİVİ ---
    with tab8:
        if st.session_state['rol'] == "ADMIN":
            st.markdown("### 👨‍👩‍👦 Veli Bilgilendirme ve Seçmeli Rapor Sistemi")
            st.info(f"**Veli:** {secili_ogrenci['veli_ad']} | **İletişim:** {secili_ogrenci['veli_telefon']}")
            
            # RAPOR İÇERİĞİ SEÇİMİ
            st.markdown("#### ⚙️ Raporda Neler Yer Alsın?")
            rapor_secenekleri = ["📚 Ödev Durumları", "📈 Genel Deneme Analizi", "🎯 Branş Denemeleri", "📖 Kayıtlı Kaynakların Durumu", "🎯 Haftanın Hedefi"]
            secilen_moduller = st.multiselect("Rapora eklenecek bölümleri işaretleyiniz:", rapor_secenekleri, default=rapor_secenekleri)
            
            haftanin_hedefi = ""
            if "🎯 Haftanın Hedefi" in secilen_moduller:
                haftanin_hedefi = st.text_input("Önümüzdeki Sürecin Hedefi (Örn: Logaritma fasikülü bitecek):")
                
            veli_ozel_not = st.text_area("Veliye İletilecek Özel Not (Emir Hocanın Notu):", height=80, placeholder="Örn: Bu hafta ödevlerini çok düzenli yaptı, gayretinden memnunum...")
            
            # STREAMLIT HAFIZA (SESSION STATE) ANAHTARLARI
            state_key_metin = f"rapor_metni_{secili_id}"
            state_key_html = f"rapor_html_{secili_id}"
            state_key_hazir = f"rapor_hazir_{secili_id}"

            if st.button("Raporu Hazırla", type="primary"):
                # Rapor Metni Başlangıcı (Tarih eklendi)
                su_an = pd.Timestamp.now()
                veli_metni = f"🎓 *ÖTS - VELİ BİLGİLENDİRME RAPORU* 🎓\n👤 *Öğrenci:* {secili_ogrenci['ad_soyad']}\n📅 *Tarih:* {su_an.strftime('%d.%m.%Y')}\n➖➖➖➖➖➖\n"
                rapor_html = ""
                
                # 1. ÖDEV DURUMLARI (Sadece raporlanmamış yeniler - "Bu Haftaki" ibaresi kaldırıldı)
                if "📚 Ödev Durumları" in secilen_moduller:
                    # DİKKAT: dogru, yanlis ve bos verilerini de çektik!
                    res_all_odev = supabase.table("odev_takip").select("id, ders, kaynak_konu, durum, raporlandi, net, verilen_soru, dogru, yanlis, bos").eq("ogrenci_id", int(secili_id)).order("id", desc=True).execute()
                    df_all_odev = pd.DataFrame(res_all_odev.data) if res_all_odev.data else pd.DataFrame()
                    yeni_odevler = df_all_odev[(df_all_odev['raporlandi'] == 0) | (df_all_odev['raporlandi'].isna())] if not df_all_odev.empty else pd.DataFrame()
                    
                    veli_metni += "📚 *GÜNCEL ÖDEV DURUMLARI (Son rapordan itibaren):*\n"
                    rapor_html += '<div class="kutu"><div class="kutu-baslik">📚 Güncel Ödev Durumları (Son rapordan itibaren)</div>'
                    if not yeni_odevler.empty:
                        for _, odev in yeni_odevler.iterrows():
                            
                            durum_metni = odev['durum']
                            
                            # Ödev henüz tamamlanmadıysa (Bekliyorsa)
                            if durum_metni == "Bekleniyor":
                                eklenecek_metin = f"Bekleniyor (Hedef: {odev.get('verilen_soru', '-')} Soru)"
                            else:
                                # Veritabanındaki eski yazıyı boşverip güncel yüzdeye göre yeni yazıyı belirliyoruz
                                if pd.notna(odev.get('net')) and pd.notna(odev.get('verilen_soru')):
                                    anlik_yuzde = (odev['net'] / odev['verilen_soru']) * 100 if odev['verilen_soru'] > 0 else 0
                                    if anlik_yuzde >= 85: durum_metni = "🌟 Mükemmel"
                                    elif anlik_yuzde >= 70: durum_metni = "👏 Çok İyi"
                                    elif anlik_yuzde >= 55: durum_metni = "👍 İyi / İstikrarlı"
                                    elif anlik_yuzde >= 40: durum_metni = "📚 Gelişim Gösteriyor"
                                    else: durum_metni = "🚀 Daha Fazla Pratik Yapmalı"
                                
                                # Doğru, Yanlış, Boş değişkenlerini temiz çekelim
                                d = int(odev.get('dogru', 0)) if pd.notna(odev.get('dogru')) else 0
                                y = int(odev.get('yanlis', 0)) if pd.notna(odev.get('yanlis')) else 0
                                b = int(odev.get('bos', 0)) if pd.notna(odev.get('bos')) else 0
                                
                                # Metni birleştiriyoruz (Örn: 18D 2Y 0B | 👏 Çok İyi)
                                eklenecek_metin = f"{d}D {y}Y {b}B  |  {durum_metni}"

                            veli_metni += f" └ {odev['ders']} ({odev['kaynak_konu']}): {eklenecek_metin}\n"
                            # HTML'de doğru/yanlış kısımlarını daha okunaklı yapmak için kalın(bold) yazdırıyoruz
                            rapor_html += f'<div class="satir">🔹 <b>{odev["ders"]}</b> ({odev["kaynak_konu"]}): <b>{d}D {y}Y {b}B</b> <i>({durum_metni})</i></div>' if durum_metni != "Bekleniyor" else f'<div class="satir">🔹 <b>{odev["ders"]}</b> ({odev["kaynak_konu"]}): <i>{eklenecek_metin}</i></div>'
                    else:
                        veli_metni += " └ Raporlanacak yeni ödev kaydı bulunmuyor.\n"
                        rapor_html += '<div class="satir">Raporlanacak yeni ödev kaydı bulunmuyor.</div>'
                    veli_metni += "\n"
                    rapor_html += '</div>'
                
                # 2. GENEL DENEME ANALİZİ
                if "📈 Genel Deneme Analizi" in secilen_moduller:
                    res_genel = supabase.table("denemeler").select("*").eq("ogrenci_id", secili_id).eq("kapsam", "Genel Deneme").order("id", desc=True).execute()
                    genel_denemeler = pd.DataFrame(res_genel.data) if res_genel.data else pd.DataFrame()
                    
                    veli_metni += "📈 *GENEL DENEME ANALİZİ:*\n"
                    rapor_html += '<div class="kutu"><div class="kutu-baslik">📈 Genel Deneme Analizi</div>'
                    
                    raporlanmamis_genel = genel_denemeler[(genel_denemeler['raporlandi'] == 0) | (genel_denemeler['raporlandi'].isna())] if not genel_denemeler.empty else pd.DataFrame()
                    
                    if not raporlanmamis_genel.empty:
                        son_deneme = raporlanmamis_genel.iloc[0]
                        veli_metni += f" 🎯 *Son Deneme:* {son_deneme['deneme_adi']}\n"
                        veli_metni += f" 📊 *Toplam Net:* {son_deneme['toplam_net']}\n\n"
                        
                        rapor_html += f'<div class="satir" style="font-size:18px;">🎯 <b>Son Deneme:</b> {son_deneme["deneme_adi"]}</div>'
                        rapor_html += f'<div class="satir" style="font-size:18px; margin-bottom: 12px;">📊 <b>Toplam Net:</b> {son_deneme["toplam_net"]}</div>'
                        
                        net_dict = json.loads(son_deneme['netler_json'])
                        onceki_deneme = genel_denemeler.iloc[1] if len(genel_denemeler) > 1 else None
                        onceki_net_dict = json.loads(onceki_deneme['netler_json']) if onceki_deneme is not None else {}
                        
                        for ders, net in net_dict.items():
                            fark_metni = ""
                            fark_html = ""
                            if onceki_deneme is not None and ders in onceki_net_dict:
                                fark = net - onceki_net_dict[ders]
                                if fark > 0: 
                                    fark_metni = f" (+{fark:g} net artış 📈)"
                                    fark_html = f' <span style="color:#27ae60; font-size:14px; font-weight:bold;">(+{fark:g} net artış 📈)</span>'
                                elif fark < 0: 
                                    fark_metni = f" ({fark:g} net düşüş 📉)"
                                    fark_html = f' <span style="color:#c0392b; font-size:14px; font-weight:bold;">({fark:g} net düşüş 📉)</span>'
                                else:
                                    fark_metni = " (Net değişmedi ➖)"
                                    fark_html = ' <span style="color:#7f8c8d; font-size:14px;">(Net değişmedi ➖)</span>'
                                    
                            veli_metni += f"  - {ders}: {net} Net{fark_metni}\n"
                            rapor_html += f'<div class="satir" style="margin-left: 15px;">🔸 <b>{ders}:</b> {net} Net{fark_html}</div>'
                    else:
                        veli_metni += " └ Yeni girilmiş genel deneme bulunmuyor.\n"
                        rapor_html += '<div class="satir">Yeni girilmiş genel deneme bulunmuyor.</div>'
                    veli_metni += "\n"
                    rapor_html += '</div>'

                # 3. BRANŞ DENEMELERİ
                if "🎯 Branş Denemeleri" in secilen_moduller:
                    res_brans = supabase.table("denemeler").select("id, deneme_adi, deneme_turu, netler_json, raporlandi").eq("ogrenci_id", secili_id).eq("kapsam", "Branş Denemesi").order("id", desc=True).execute()
                    df_brans = pd.DataFrame(res_brans.data) if res_brans.data else pd.DataFrame()
                    brans_denemeler = df_brans[(df_brans['raporlandi'] == 0) | (df_brans['raporlandi'].isna())] if not df_brans.empty else pd.DataFrame()
                    
                    veli_metni += "🎯 *BRANŞ DENEMELERİ (DERS BAZLI):*\n"
                    rapor_html += '<div class="kutu"><div class="kutu-baslik">🎯 Branş Denemeleri Analizi</div>'
                    if not brans_denemeler.empty:
                        for _, brans in brans_denemeler.iterrows():
                            brans_net = list(json.loads(brans['netler_json']).values())[0] if json.loads(brans['netler_json']) else 0
                            veli_metni += f" └ {brans['deneme_adi']} ({brans['deneme_turu']}): {brans_net} Net\n"
                            rapor_html += f'<div class="satir">🔹 <b>{brans["deneme_adi"]}</b>: {brans_net} Net</div>'
                    else:
                        veli_metni += " └ Yeni branş denemesi bulunmuyor.\n"
                        rapor_html += '<div class="satir">Yeni branş denemesi bulunmuyor.</div>'
                    veli_metni += "\n"
                    rapor_html += '</div>'

                # 4. KAYNAK İLERLEMESİ (YÜZDELİK SİSTEME GÖRE GÜNCELLENDİ)
                if "📖 Kayıtlı Kaynakların Durumu" in secilen_moduller:
                    res_kay = supabase.table("ogrenci_kaynaklari").select("ders, kaynak_adi, toplam_sayfa, mevcut_sayfa").eq("ogrenci_id", secili_id).execute()
                    kaynaklar = pd.DataFrame(res_kay.data) if res_kay.data else pd.DataFrame()
                        
                    veli_metni += "📖 *KİTAP/KAYNAK DURUMLARI:*\n"
                    rapor_html += '<div class="kutu"><div class="kutu-baslik">📖 Kitap & Kaynak İlerlemesi</div>'
                    if not kaynaklar.empty:
                        for _, kaynak in kaynaklar.iterrows():
                            t_sayfa = kaynak.get('toplam_sayfa', 1) or 1
                            m_sayfa = kaynak.get('mevcut_sayfa', 0) or 0
                            yuzde = min((m_sayfa / t_sayfa) * 100, 100.0)
                            
                            if yuzde == 100:
                                durum_metni = "Tüm sorular çözüldü, kitap bitti. 🎉"
                            else:
                                durum_metni = f"%{int(yuzde)} oranında tamamlandı ({m_sayfa}/{t_sayfa} Sayfa)."
                                
                            veli_metni += f" └ {kaynak['ders']} - {kaynak['kaynak_adi']}: {durum_metni}\n"
                            rapor_html += f'<div class="satir">📘 <b>{kaynak["ders"]}</b> - {kaynak["kaynak_adi"]}: <i>{durum_metni}</i></div>'
                    else:
                        veli_metni += " └ Kayıtlı ilerleme bulunmuyor.\n"
                        rapor_html += '<div class="satir">Kayıtlı ilerleme bulunmuyor.</div>'
                    veli_metni += "\n"
                    rapor_html += '</div>'

                # 5. HAFTANIN HEDEFİ
                if "🎯 Haftanın Hedefi" in secilen_moduller and haftanin_hedefi:
                    veli_metni += f"🎯 *ÖNÜMÜZDEKİ SÜRECİN HEDEFİ:*\n └ {haftanin_hedefi}\n\n"
                    rapor_html += f'<div class="not-kutu" style="border-color:#2980b9; background-color:#ebf5fb; margin-top: 20px;"><div class="not-baslik" style="color:#2980b9;">🎯 Önümüzdeki Sürecin Hedefi</div><div style="font-size: 16px;">{haftanin_hedefi}</div></div>'

                # ÖZEL NOT EKLENTİSİ
                veli_metni += f"➖➖➖➖➖➖\n💡 *EMİR HOCANIN NOTU:*\n_{veli_ozel_not if veli_ozel_not else 'Öğrencimizin planlı takibi devam etmektedir.'}_"
                rapor_html += f'<div class="not-kutu"><div class="not-baslik">💡 Emir Hocanın Notu</div><div style="font-size: 16px; white-space: pre-wrap;">{veli_ozel_not if veli_ozel_not else "Öğrencimizin planlı takibi devam etmektedir."}</div></div>'

                # HTML KODU
                v_html = f"""
                <!DOCTYPE html>
                <html lang="tr">
                <head>
                    <meta charset="UTF-8">
                    <title>{secili_ogrenci['ad_soyad']} - Veli Bilgilendirme Raporu</title>
                    <style>
                        @media print {{ body {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }} }}
                        body {{ background-color: #f8fafc; line-height: 28px; font-family: 'Segoe UI', Arial, sans-serif; padding: 40px; color: #1e293b; }}
                        .header {{ text-align: center; border-bottom: 4px solid #c5a059; padding-bottom: 15px; margin-bottom: 30px; background-color: #101725; border-radius: 12px; padding: 25px; color:white; box-shadow: 0 5px 15px rgba(0,0,0,0.1);}}
                        .header h1 {{ margin: 0; color: #ebd197; font-size: 28px; letter-spacing: 1px; }}
                        .header p {{ margin: 8px 0 0 0; font-size: 17px; font-weight: 500; color: #cbd5e1; }}
                        .kutu {{ border: 1px solid #e2e8f0; border-radius: 12px; padding: 22px; margin-bottom: 25px; background-color: #ffffff; box-shadow: 0 4px 10px rgba(0,0,0,0.03); page-break-inside: avoid; }}
                        .kutu-baslik {{ font-size: 19px; font-weight: 800; color: #101725; margin-bottom: 18px; border-bottom: 2px solid #f1f5f9; padding-bottom: 10px; }}
                        .satir {{ font-size: 15px; margin-bottom: 10px; color:#334155; }}
                        .not-kutu {{ border: 2px dashed #c5a059; border-radius: 12px; padding: 22px; margin-top: 30px; background-color: #fdfbf7; page-break-inside: avoid; }}
                        .not-baslik {{ font-size: 19px; font-weight: bold; color: #b48630; margin-bottom: 12px; }}
                    </style>
                </head>
                <body onload="setTimeout(function() {{ window.print(); }}, 500);">
                    <div class="header">
                        <h1>🎓 ÖTS VELİ BİLGİLENDİRME RAPORU</h1>
                        <p>👤 Öğrenci: <b>{secili_ogrenci['ad_soyad']}</b> | 📅 Tarih: {su_an.strftime('%d.%m.%Y')}</p>
                    </div>
                    {rapor_html}
                </body>
                </html>
                """

                # Verileri sisteme kaydetme
                st.session_state[state_key_metin] = veli_metni
                st.session_state[state_key_html] = v_html
                st.session_state[state_key_hazir] = True

            # HAZIRLANAN RAPORUN EKRANA BASILMASI VE ARŞİVLENMESİ
            if st.session_state.get(state_key_hazir, False):
                st.divider()
                st.markdown("#### 📱 Rapor Önizlemesi:")
                st.info(st.session_state[state_key_metin].replace('*', '').replace('_', ''))
                
                v_tel_clean = str(secili_ogrenci['veli_telefon']).replace(" ", "")
                if v_tel_clean.startswith("0"): v_tel_clean = "90" + v_tel_clean[1:]
                veli_wp_url = f"https://wa.me/{v_tel_clean}?text={urllib.parse.quote(st.session_state[state_key_metin])}"
                
                c_v1, c_v2 = st.columns(2)
                c_v1.link_button("📲 Veliye WhatsApp'tan Gönder", veli_wp_url, use_container_width=True)
                c_v2.download_button("📄 PDF Olarak Kaydet (Çıktı Al)", data=st.session_state[state_key_html], file_name=f"{secili_ogrenci['ad_soyad']}_Veli_Raporu.html", mime="text/html", use_container_width=True)

                st.markdown("---")
                st.warning("⚠️ **ÖNEMLİ:** Raporu veliye ilettikten sonra, aşağıdan **Mühürle ve Arşive Kaydet** tuşuna basarak hem bu raporu sisteme kaydedin hem de raporlanan kayıtları sistemden düşürün.")
                
                if st.button("✅ Raporu Gönderdim Olarak Mühürle ve Arşive Kaydet", type="primary"):
                    kaydedilecek_metin = st.session_state[state_key_metin].replace('*', '').replace('_', '')
                    kayit_tarihi = pd.Timestamp.now().strftime('%d.%m.%Y - %H:%M')
                    
                    # Raporu arşiv tablosuna ekle
                    supabase.table("veli_raporlari").insert({
                        "ogrenci_id": int(secili_id), "tarih": kayit_tarihi, "rapor_metni": kaydedilecek_metin
                    }).execute()
                    
                    # Odev_takip mühürle
                    res_all_odev = supabase.table("odev_takip").select("id, raporlandi").eq("ogrenci_id", secili_id).execute()
                    for o in res_all_odev.data:
                        if o.get("raporlandi") == 0 or o.get("raporlandi") is None:
                            supabase.table("odev_takip").update({"raporlandi": 1}).eq("id", o["id"]).execute()
                            
                    # Denemeler mühürle
                    res_all_deneme = supabase.table("denemeler").select("id, raporlandi").eq("ogrenci_id", secili_id).execute()
                    for d in res_all_deneme.data:
                        if d.get("raporlandi") == 0 or d.get("raporlandi") is None:
                            supabase.table("denemeler").update({"raporlandi": 1}).eq("id", d["id"]).execute()
                    
                    st.session_state[state_key_hazir] = False
                    st.success("✅ Rapor başarıyla arşive eklendi ve sistem sıfırlandı!")
                    st.rerun()

            # GEÇMİŞ RAPORLAR LİSTESİ BÖLÜMÜ (DÜZENLEME VE SİLME BUTONLARI EKLENDİ)
            st.divider()
            st.markdown("#### 🗂️ Geçmiş Veli Raporları Arşivi")
            res_gecmis = supabase.table("veli_raporlari").select("*").eq("ogrenci_id", secili_id).order("id", desc=True).execute()
            df_gecmis = pd.DataFrame(res_gecmis.data) if res_gecmis.data else pd.DataFrame()
            
            if not df_gecmis.empty:
                for idx, rapor in df_gecmis.iterrows():
                    with st.expander(f"📄 Rapor Tarihi: {rapor['tarih']}"):
                        
                        # Rapor Düzenleme Formu
                        with st.form(key=f"rapor_duzenle_form_{rapor['id']}"):
                            yeni_rapor_metni = st.text_area("Rapor İçeriği (İstediğiniz gibi düzenleyebilirsiniz):", value=rapor['rapor_metni'], height=250)
                            if st.form_submit_button("💾 Değişiklikleri Kaydet", type="primary"):
                                supabase.table("veli_raporlari").update({"rapor_metni": yeni_rapor_metni}).eq("id", rapor['id']).execute()
                                st.rerun()
                        
                        # Geçmiş Raporu PDF/HTML olarak indirebilmek için tasarım şablonu (Güncel metinle)
                        arsiv_html = f"""
                        <!DOCTYPE html>
                        <html lang="tr">
                        <head>
                            <meta charset="UTF-8">
                            <title>{secili_ogrenci['ad_soyad']} - Arşiv Raporu</title>
                            <style>
                                @media print {{ body {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }} }}
                                body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; padding: 40px; color: #1e293b; line-height: 1.6; background-color: #f8fafc; }}
                                .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); border: 1px solid #e2e8f0; }}
                                h2 {{ color: #0f172a; border-bottom: 3px solid #c5a059; padding-bottom: 10px; text-align: center; }}
                                pre {{ font-family: inherit; font-size: 16px; white-space: pre-wrap; padding: 15px; }}
                            </style>
                        </head>
                        <body onload="setTimeout(function() {{ window.print(); }}, 500);">
                            <div class="container">
                                <h2>📂 {secili_ogrenci['ad_soyad']} - Arşiv Raporu<br><span style="font-size: 16px; color: #64748b; font-weight: normal;">Tarih: {rapor['tarih']}</span></h2>
                                <pre>{rapor['rapor_metni']}</pre>
                            </div>
                        </body>
                        </html>
                        """
                        
                        rc1, rc2 = st.columns(2)
                        with rc1:
                            st.download_button("🖨️ Bu Raporun Çıktısını Al (PDF)", data=arsiv_html, file_name=f"{secili_ogrenci['ad_soyad']}_Gecmis_Rapor_{rapor['id']}.html", mime="text/html", key=f"dl_arsiv_{rapor['id']}", use_container_width=True)
                        with rc2:
                            # Silme İşlemi (Form dışında)
                            if st.button("🗑️ Raporu Arşivden Sil", key=f"rapor_sil_{rapor['id']}"):
                                supabase.table("veli_raporlari").delete().eq("id", rapor['id']).execute()
                                st.rerun()
            else:
                st.info("Bu öğrenci için henüz kaydedilmiş bir geçmiş rapor arşivi bulunmuyor. Gönderdiğiniz ve mühürlediğiniz raporlar burada listelenecektir.")
        else:
            st.error("🔒 **Giriş Yetkiniz Yok:** Bu alan sadece öğretmen kullanımı içindir. Veli bilgilendirme raporlarına erişim izniniz bulunmamaktadır.")

    # --- 8. YENİ EKLENEN AJANDA SEKMESİ ---
    with tab_ajanda:
        st.markdown("### 📆 Öğrenci Ajandası")
        
        # --- GİZLİLİK ŞALTERİ (SADECE ADMİN) ---
        muhasebe_modu = False
        if st.session_state['rol'] == "ADMIN":
            muhasebe_modu = st.toggle("💼 Gizli Muhasebe Panelini Aç (Sadece Öğretmen Görür)")
            if muhasebe_modu:
                st.info("👁️‍🗨️ **Gizli Mod Aktif:** Bakiye, tahsilat butonları ve finansal veriler şu an görünür durumda. Veli veya öğrenci giriş yaptığında bu alanı ASLA göremez.")
        
        # Verileri önceden çekelim (Sıralama: En son eklenen en üstte çıksın diye "id" desc=True yapıldı)
        res_ajanda = supabase.table("ajanda").select("*").eq("ogrenci_id", secili_id).order("id", desc=True).execute()
        df_ajanda = pd.DataFrame(res_ajanda.data) if res_ajanda.data else pd.DataFrame()
        
        # --- MİNİ MUHASEBE GÖSTERGE PANELİ (ŞALTER AÇIKSA GÖRÜNÜR) ---
        if st.session_state['rol'] == "ADMIN" and muhasebe_modu:
            st.markdown("#### 💰 Finansal Özet")
            
            toplam_ders = 0
            toplam_ucret = 0
            toplam_alinan = 0
            
            if not df_ajanda.empty:
                if 'ders_ucreti' in df_ajanda.columns:
                    df_ajanda['ders_ucreti'] = pd.to_numeric(df_ajanda['ders_ucreti'], errors='coerce').fillna(0)
                    df_ajanda['alinan_miktar'] = pd.to_numeric(df_ajanda['alinan_miktar'], errors='coerce').fillna(0)
                    
                    toplam_ders = len(df_ajanda[df_ajanda['ders_ucreti'] > 0])
                    toplam_ucret = df_ajanda['ders_ucreti'].sum()
                    toplam_alinan = df_ajanda['alinan_miktar'].sum()
            
            kalan_alacak = float(toplam_ucret) - float(toplam_alinan)
            
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("📚 Ücretli Ders", f"{toplam_ders}")
            m2.metric("💵 Toplam Hakediş", f"{toplam_ucret:g} ₺")
            m3.metric("✅ Tahsil Edilen", f"{toplam_alinan:g} ₺")
            m4.metric("⏳ Bekleyen Bakiye", f"{kalan_alacak:g} ₺", delta=f"{-kalan_alacak:g} ₺" if kalan_alacak > 0 else None, delta_color="inverse")
            st.divider()

        # --- YENİ AJANDA / DERS KAYDI EKLEME FORMU ---
        if st.session_state['rol'] == "ADMIN":
            with st.expander("➕ Yeni Ajanda Notu / Ders Kaydı Ekle", expanded=False):
                with st.form("ajanda_ekle_form", clear_on_submit=True):
                    col_t1, col_t2 = st.columns(2)
                    with col_t1:
                        a_tarih = st.date_input("Tarih:")
                    with col_t2:
                        ucret = st.number_input("Ders Ücreti (TL):", min_value=0, value=0, step=50, help="Eğer ücretsiz bir işlemse 0 bırakabilirsiniz.")
                    
                    baslik_secenekleri = [
                        "Koçluk Dersi", "Online Ders", "Matematik Özel Ders", "Geometri Özel Ders", 
                        "Fizik Özel Ders", "Kimya Özel Ders", "Biyoloji Özel Ders", "Türkçe Özel Ders", 
                        "Tarih Özel Ders", "Coğrafya Özel Ders", "Felsefe Özel Ders", "İngilizce Özel Ders", 
                        "Veli Toplantısı", "Ödev Kontrolü", "Genel Değerlendirme", "Diğer"
                    ]
                    a_baslik = st.selectbox("Başlık Seçin:", baslik_secenekleri)
                    a_icerik = st.text_area("Detay / Notlar:", placeholder="Ders işleyişi hakkında notlar (Örn: Logaritma soru çözümü yapıldı)...")
                            
                    if st.form_submit_button("Ajandaya Ekle", type="primary", use_container_width=True):
                        if a_baslik:
                            try:
                                ajanda_data = {
                                    "ogrenci_id": int(secili_id),
                                    "tarih": str(a_tarih),
                                    "baslik": a_baslik,
                                    "icerik": a_icerik,
                                    "ders_ucreti": float(ucret),
                                    "alinan_miktar": 0.0
                                }
                                supabase.table("ajanda").insert(ajanda_data).execute()
                                st.success("Kayıt başarıyla eklendi!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Kayıt Hatası: {str(e)}")
                        else:
                            st.error("Lütfen başlık seçiniz.")
        else:
            st.info("Aşağıda Emir Hoca tarafından sana özel planlanan ders ve ajanda kayıtlarını görebilirsin.")

        # --- KAYITLI AJANDA VE DERS LİSTESİ ---
        st.markdown("#### 📌 Ajanda Kayıtları")
        
        if not df_ajanda.empty:
            for idx, row in df_ajanda.iterrows():
                with st.container(border=True):
                    
                    if st.session_state['rol'] == "ADMIN" and muhasebe_modu:
                        col_a1, col_a2 = st.columns([3, 2])
                    else:
                        col_a1, col_a2 = st.columns([4, 1])
                        
                    with col_a1:
                        # Tarih formatını Türkçeye çevirme (YYYY-MM-DD -> DD.MM.YYYY)
                        ham_tarih = str(row.get('tarih', ''))
                        if "-" in ham_tarih and len(ham_tarih) >= 10:
                            parcalar = ham_tarih.split("-")
                            gosterilecek_tarih = f"{parcalar[2]}.{parcalar[1]}.{parcalar[0]}"
                        else:
                            gosterilecek_tarih = ham_tarih

                        st.markdown(f"**📅 {gosterilecek_tarih} | 📌 {row.get('baslik', '')}**")
                        if row.get('icerik'):
                            st.write(row.get('icerik'))
                            
                    with col_a2:
                        if st.session_state['rol'] == "ADMIN":
                            # GİZLİ MUHASEBE AÇIKSA
                            if muhasebe_modu:
                                d_ucret = float(row.get('ders_ucreti', 0) or 0)
                                d_alinan = float(row.get('alinan_miktar', 0) or 0)
                                kalan = d_ucret - d_alinan
                                
                                st.markdown(f"**Ücret:** {d_ucret:g} ₺ | **Alınan:** {d_alinan:g} ₺")
                                
                                if d_ucret > 0 and kalan > 0:
                                    if st.button(f"✅ Tamamını Tahsil Et", key=f"tahsil_{row.get('id')}", type="primary", use_container_width=True):
                                        supabase.table("ajanda").update({"alinan_miktar": d_ucret}).eq("id", row.get('id')).execute()
                                        st.rerun()
                                elif d_ucret > 0 and kalan <= 0:
                                    st.success("✅ Ödendi", icon="✔️")
                                    
                                with st.popover("⚙️ Düzenle / Sil", use_container_width=True):
                                    with st.form(key=f"odeme_form_{row.get('id')}"):
                                        g_ucret = st.number_input("Ders Ücreti:", value=int(d_ucret), key=f"u_{row.get('id')}")
                                        g_alinan = st.number_input("Alınan Miktar:", value=int(d_alinan), key=f"a_{row.get('id')}")
                                        if st.form_submit_button("💾 Güncelle", use_container_width=True):
                                            supabase.table("ajanda").update({"ders_ucreti": g_ucret, "alinan_miktar": g_alinan}).eq("id", row.get('id')).execute()
                                            st.rerun()
                                    st.divider()
                                    if st.button("🗑️ Kaydı Sil", key=f"ajanda_sil_gizli_{row.get('id')}", type="secondary", use_container_width=True):
                                        supabase.table("ajanda").delete().eq("id", row.get('id')).execute()
                                        st.rerun()
                            # GİZLİ MUHASEBE KAPALIYKEN (SADECE NORMAL AJANDA GÖRÜNÜMÜ)
                            else:
                                if st.button("🗑️ Sil", key=f"ajanda_sil_normal_{row.get('id')}", use_container_width=True):
                                    supabase.table("ajanda").delete().eq("id", row.get('id')).execute()
                                    st.rerun()
        else:
            st.info("Kayıtlı ajanda notu bulunmuyor.")

    # --- 9. GÜNCELLE ---
    with tab9:
        if st.session_state['rol'] == "ADMIN":
            st.markdown("### ✏️ Öğrenci Bilgilerini Güncelle")
            with st.form("guncelle_form"):
                mevcut_turler = secili_ogrenci['sinav_turu'].split(", ") if secili_ogrenci['sinav_turu'] else []
                gecerli_mevcut_turler = [t for t in mevcut_turler if t in secenekler]
                
                y_no = st.text_input("No", value=secili_ogrenci.get('ogrenci_no', ''))
                y_ad = st.text_input("Ad Soyad", value=secili_ogrenci.get('ad_soyad', ''))
                y_turler = st.multiselect("Sınav Grupları (Müfredat)", secenekler, default=gecerli_mevcut_turler)
                y_tel = st.text_input("Öğrenci Tel", value=secili_ogrenci.get('telefon', ''))
                y_vad = st.text_input("Veli Ad", value=secili_ogrenci.get('veli_ad', ''))
                y_vtel = st.text_input("Veli Tel", value=secili_ogrenci.get('veli_telefon', ''))
                y_hedef = st.number_input("Hedef Toplam Net", min_value=0, max_value=120, value=int(secili_ogrenci.get('hedef_net', 80) or 80))
                
                if st.form_submit_button("Bilgileri Güncelle"):
                    if y_ad:
                        yeni_tur_str = ", ".join(y_turler)
                        
                        guncel_data = {
                            "ogrenci_no": y_no,
                            "ad_soyad": y_ad,
                            "sinav_turu": yeni_tur_str,
                            "telefon": y_tel,
                            "veli_ad": y_vad,
                            "veli_telefon": y_vtel,
                            "hedef_net": int(y_hedef)
                        }
                        
                        supabase.table("ogrenciler").update(guncel_data).eq("id", int(secili_id)).execute()
                        
                        # Güncelleme tuşuna basınca yeni sınav grubunun eksik konularını anında atar
                        konulari_ata(secili_id, yeni_tur_str)
                        
                        st.success("Öğrenci bilgileri başarıyla güncellendi!")
                        st.rerun()
                    else:
                        st.error("Öğrenci adı boş olamaz!")
        else:
            # Öğrenci girdiğinde sadece bu uyarıyı görecek
            st.error("🔒 **Giriş Yetkiniz Yok:** Bu alan sadece öğretmen kullanımı içindir. Bilgi güncelleme yetkiniz bulunmamaktadır.")


    # --- 10. SİL ---
    with tab10:
        if st.session_state['rol'] == "ADMIN":
            st.markdown("### 🗑️ Öğrenciyi Sistemden Sil")
            st.error("⚠️ **DİKKAT:** Öğrenciye ait tüm veriler (denemeler, ödevler, çalışma programları) kalıcı olarak silinecektir!")
            if st.button("Kalıcı Olarak Sil", type="primary"):
                ogrenci_sil(int(secili_id))
                st.rerun()
        else:
            # Öğrenci girdiğinde sadece bu uyarıyı görecek
            st.error("🔒 **Giriş Yetkiniz Yok:** Bu alan sadece öğretmen kullanımı içindir. Silme yetkiniz bulunmamaktadır.")
