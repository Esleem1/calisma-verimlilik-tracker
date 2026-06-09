import streamlit as st
import sqlite3
import pandas as pd
import numpy as np
import math
from datetime import datetime

# 1. VERİTABANI BAĞLANTISI VE TABLO OLUŞTURMA
def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS CalismaBilgileri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ders_id TEXT NOT NULL,
            sure_dakika INTEGER,
            odaklanma_puani INTEGER,
            calisma_tarihi TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# 2. VERİTABANI YARDIMCI FONKSİYONLARI
def veri_kaydet(ders, sure, odak, tarih):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO CalismaBilgileri (ders_id, sure_dakika, odaklanma_puani, calisma_tarihi)
        VALUES (?, ?, ?, ?)
    ''', (ders, sure, odak, tarih))
    conn.commit()
    conn.close()

def veri_getir():
    conn = sqlite3.connect('database.db')
    df = pd.read_sql_query("SELECT * FROM CalismaBilgileri ORDER BY id DESC", conn)
    conn.close()
    return df

def veri_sil(record_id):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM CalismaBilgileri WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()

# 3. STREAMLIT ARAYÜZ AYARLARI
st.set_page_config(page_title="Study Efficiency Tracker", layout="wide")

st.title("📊 Study Efficiency Dashboard")
st.caption("İstatistiksel Analiz ve Verimlilik Takip Sistemi (%100 Python / Streamlit)")

# Öğrenci Profil Kartı
st.markdown("""
<div style="background-color:#1e2335; padding:15px; border-radius:10px; border:1px solid #25293a; margin-bottom:20px;">
    <span style="color:#2ecc71; font-weight:bold;">👤 Öğrenci:</span> Eslem | 
    <span style="color:#2ecc71; font-weight:bold;">🎓 Bölüm:</span> İstatistik | 
    <span style="color:#2ecc71; font-weight:bold;">🎯 Hedef Ortalaması:</span> 2.00 / 4.00
</div>
""", unsafe_allow_html=True)

# Verileri Yükle
df = veri_getir()

# 4. İSTATİSTİKSEL HESAPLAMALAR
total_sure = int(df['sure_dakika'].sum()) if not df.empty else 0
avg_odak = round(df['odaklanma_puani'].mean(), 2) if not df.empty else 0
en_cok_ders = df['ders_id'].mode()[0] if not df.empty and not df['ders_id'].mode().empty else "Veri Yok"

# Özet Kartlarını Ekrana Basma
col1, col2, col3 = st.columns(3)
col1.metric("Toplam Çalışma Süresi", f"{total_sure} dk", "⏱️ Aktif Odaklanma")
col2.metric("Ortalama Odaklanma Puanı", f"⭐ {avg_odak}/10", "🧠 Yüksek Verim")
col3.metric("En Yoğun Çalışılan Ders", en_cok_ders, "📚 En Çok Zaman Ayrılan")

st.write("---")

# Z-Skoru Hesaplama (Saf Matematiksel Algoritma)
z_skorlari = []
tavsiye_mesaji = "Analiz yapabilmek için lütfen daha fazla çalışma seansı ekleyin."

if not df.empty and len(df) > 1:
    sureler = df['sure_dakika'].tolist()
    n = len(sureler)
    # Aritmetik Ortalama
    mu = sum(sureler) / n
    # Varyans ve Standart Sapma
    varyans = sum((x - mu) ** 2 for x in sureler) / n
    std_sapma = math.sqrt(varyans)
    
    if std_sapma > 0:
        z_skorlari = [(x - mu) / std_sapma for x in sureler]
        df['Z-Skoru'] = z_skorlari
    else:
        df['Z-Skoru'] = 0.0

    # Gece / Gündüz Zaman Serisi Analizi
    df['saat'] = pd.to_datetime(df['calisma_tarihi']).dt.hour
    sabah_grubu = df[(df['saat'] >= 6) & (df['saat'] < 18)]
    gece_grubu = df[(df['saat'] < 6) | (df['saat'] >= 18)]
    
    mu_sabah = sabah_grubu['odaklanma_puani'].mean() if not sabah_grubu.empty else 0
    mu_gece = gece_grubu['odaklanma_puani'].mean() if not gece_grubu.empty else 0
    
    if mu_gece > mu_sabah:
        tavsiye_mesaji = f"Gece odağınız (⭐ {round(mu_gece,2)}) sabah odağınızdan (⭐ {round(mu_sabah,2)}) daha yüksek çıktı. Önemli dersleri gece saatlerine planlayın!"
    elif mu_sabah > mu_gece:
        tavsiye_mesaji = f"Sabah odağınız (⭐ {round(mu_sabah,2)}) gece odağınızdan (⭐ {round(mu_gece,2)}) daha yüksek çıktı. Önemli dersleri sabah saatlerine planlayın!"
    else:
        tavsiye_mesaji = "Sabah ve gece odaklanma dengeniz eşit. Çalışma temponuz gayet kararlı."

# Akıllı Öneri Paneli
st.info(f"🤖 **İstatistiksel Analiz & Öneri:** {tavsiye_mesaji}")

# SOL SÜTUN (Veri Girişi) ve SAĞ SÜTUN (Grafikler) Düzeni
main_col1, main_col2 = st.columns([1, 1.2])

with main_col1:
    st.subheader("➕ Yeni Çalışma Ekle")
    with st.form("veri_formu", clear_on_submit=True):
        ders = st.selectbox("Ders Seçin", ["İstatistik", "Python", "SPSS", "Matematik"])
        sure = st.number_input("Süre (Dakika)", min_value=1, step=1, value=60)
        odak = st.slider("Odaklanma Seviyesi (1-10)", min_value=1, max_value=10, value=8)
        tarih_input = st.date_input("Çalışma Günü", datetime.now())
        saat_input = st.time_input("Çalışma Saati", datetime.now().time())
        
        tarih_str = f"{tarih_input} {saat_input.strftime('%H:%M')}"
        
        submit = st.form_submit_button("Verileri Analize Gönder")
        if submit:
            veri_kaydet(ders, sure, odak, tarih_str)
            st.success("Veri başarıyla kaydedildi! Sayfa yenileniyor...")
            st.rerun()

    st.write("---")
    st.subheader("📝 Çalışma Günlüğü")
    if not df.empty:
        # Tabloyu şık göster
        display_df = df[['id', 'calisma_tarihi', 'ders_id', 'sure_dakika', 'odaklanma_puani']].copy()
        display_df.columns = ['ID', 'Tarih/Saat', 'Ders', 'Süre (dk)', 'Odak Puanı']
        st.dataframe(display_df, width='stretch', hide_index=True)
        
        # Veri Silme Paneli
        silinecek_id = st.number_input("Silmek istediğiniz seansın ID numarasını girin:", min_value=1, step=1)
        if st.button("Seansı Veritabanından Sil ❌"):
            veri_sil(silinecek_id)
            st.warning(f"ID {silinecek_id} olan veri silindi.")
            st.rerun()
    else:
        st.write("Henüz veri girilmemiş.")

    # --- 💡 ASLA HATA VERMEYECEK SOL TARAF BİLGİ ALANI ---
    st.write("---")
    st.markdown("""
    <div style="background-color:#1e2335; padding:15px; border-radius:10px; border:1px solid #25293a;">
        <h4 style="margin-top:0; color:#2ecc71;">💡 Veri Analisti Notları</h4>
        <p style="font-size:14px; color:#b0b5c6; margin-bottom:8px;">
            <b>🧠 Z-Skoru Modülü:</b> Çalışma sürelerinizin kitle ortalamasından ve standart sapmasından ne kadar uzaklaştığını analiz ederek uç değerleri (outliers) yakalar.
        </p>
        <p style="font-size:14px; color:#b0b5c6; margin-bottom:0;">
            <b>🍅 Zaman Serisi Yaklaşımı:</b> Sisteme girdiğiniz çalışma saatleri üzerinden uyku ve odaklanma döngüleriniz istatistiksel frekans analiziyle incelenir.
        </p>
    </div>
    """, unsafe_allow_html=True)

with main_col2:
    st.subheader("📊 Grafik Analizleri")
    
    if not df.empty:
        # --- 1. PERFORMANS VE İSTATİSTİK ÖZETİ ---
        st.write("**🎯 Haftalık Performans ve İstatistik Özeti**")
        toplam_sure = df['sure_dakika'].sum()
        hedef_sure = 300 
        ilerleme_orani = min(float(toplam_sure / hedef_sure), 1.0)
        st.progress(ilerleme_orani)
        st.caption(f"Haftalık 300 dakikalık hedefin **%{int(ilerleme_orani * 100)}** tamamlandı!")
        
        ist_col1, ist_col2 = st.columns(2)
        with ist_col1:
            st.metric(label="🔢 Toplam Seans Sayısı", value=f"{len(df)} Seans")
        with ist_col2:
            std_sapma = df['sure_dakika'].std() if len(df) > 1 else 0.0
            st.metric(label="📉 Süre Standart Sapması", value=f"{std_sapma:.1f} dk")
        
        st.divider()
        
        # --- 2. MEVCUT GRAFİKLER ---
        st.write("**📊 Haftalık Günlük Yoğunluk (Bar Chart)**")
        df['calisma_tarihi'] = pd.to_datetime(df['calisma_tarihi']).dt.date
        bar_data = df.groupby('calisma_tarihi')['sure_dakika'].sum()
        st.bar_chart(bar_data)
        
        if 'Z-Skoru' in df.columns:
            st.write("**📈 Z-Skoru Performans Sapma Grafiği (Line Chart)**")
            line_data = df.iloc[::-1].reset_index()
            st.line_chart(line_data['Z-Skoru'])
            st.caption("Sıfır çizgisi ortalamanızdır. Üstü yüksek performans, altı düşük performans seanslarıdır.")
        
        st.write("**📚 Derslere Göre Toplam Süre Dağılımı**")
        pie_data = df.groupby('ders_id')['sure_dakika'].sum()
        st.bar_chart(pie_data)
        
        st.divider()
        
        # --- 3. YENİ: VİZE / FİNAL NOT TAHMİNLEYİCİ 🎓 ---
        st.write("**🎓 Yapay Hedef Not Tahminleyicisi**")
        st.caption("Vize notunuzu ve geçmek istediğiniz hedef harf notunu girin, finalde ne almanız gerektiğini hesaplayalım!")
        
        not_col1, not_col2, not_col3 = st.columns(3)
        with not_col1:
            vize_notu = st.number_input("✍️ Vize Notunuz", min_value=0, max_value=100, value=50, step=5)
        with not_col2:
            vize_orani = st.slider("📐 Vize Etki Oranı (%)", min_value=10, max_value=90, value=40, step=5)
        with not_col3:
            hedef_ortalama = st.selectbox("🎯 Hedef Geçme Notu", 
                                          options=[50, 60, 70, 80, 90], 
                                          format_func=lambda x: f"DC/CC ({x})" if x==50 else f"CC/CB ({x})" if x==60 else f"BB ({x})" if x==70 else f"BA ({x})" if x==80 else f"AA ({x})")
        
        # Hesaplama Mantığı
        vize_katkisi = vize_notu * (vize_orani / 100)
        final_orani = 100 - vize_orani
        gereken_final = (hedef_ortalama - vize_katkisi) / (final_orani / 100)
        
        if gereken_final <= 0:
            st.success(f"🎉 Harika! Vize notunuz o kadar yüksek ki, finalde **0 alsanız bile** hedefinize ulaşıyorsunuz!")
        elif gereken_final > 100:
            st.error(f"⚠️ Hedef çok yüksek! Finalde 100 alsanız bile bu ortalamaya yetişilemiyor. Hedefi biraz düşürebilirsiniz.")
        else:
            st.info(f"💡 Belirlediğiniz **{hedef_ortalama}** ortalamasına ulaşmak için Final sınavından en az **{int(gereken_final)}** almanız gerekmektedir.")
        
        st.divider()
        
        # --- 4. İNTERAKTİF MOTİVASYON ÇARKI ---
        st.write("**🎡 Günün Motivasyon Çarkı**")
        
        import random
        cark_tavsiyeleri = [
            "🧠 'Veri her şeydir!' - Şimdi 5 dakika mola ver ve zihnini ödüllendir.",
            "📊 Standart sapman yüksek bile olsa sürekliliğin harika, aynen devam!",
            "🎯 Bugün Z-Skorun zirvede! Zorlandığın o konuya şimdi odaklanma vakti.",
            "☕ Kahveni tazele, bir sonraki seans için hipotezlerini hazırla!",
            "📈 Büyük Veri küçük adımlarla başlar. Bugün harika bir iş çıkardın."
        ]
        
        if st.button("🎡 Çarkı Döndür!"):
            secilen = random.choice(cark_tavsiyeleri)
            st.balloons()
            st.success(secilen)

















