# BankQueue Pro
# Simulasi Sistem Antrean Nasabah Bank Menggunakan Circular Queue dengan Estimasi Waktu Tunggu Real-Time

from nicegui import ui
from database import init_db
from circular_queue import DBCircularQueue
from pyngrok import ngrok
import time
import re

# 1. Inisialisasi Database & Queue saat server menyala
init_db()
queue = DBCircularQueue()

WAKTU_LAYANAN = {
    "Teller / Setoran": 5,
    "Customer Service": 10,
    "Pembukaan Rekening": 15
}

def hitung_data_antrian():
    """Mengambil data antrian terbaru dari DB dan memetakan kolom dengan aman"""
    data_asli = queue.get_all_queue()
    data_siap_tabel = []
    
    for nasabah in data_asli:
        posisi = nasabah["posisi"]
        waktu_tunggu = (posisi - 1) * WAKTU_LAYANAN[nasabah["layanan"]]
        
        data_siap_tabel.append({
            "posisi": posisi,
            "nomor": nasabah["nomor"],
            "nama": nasabah["nama"],
            "layanan": nasabah["layanan"],
            "estimasi": f"± {waktu_tunggu} Menit"
        })
    return data_siap_tabel

# 2. Fungsi Reset Database jika ingin membersihkan data lama/sampah uji coba
def reset_antrian_bank():
    import sqlite3
    conn = sqlite3.connect("bank_queue.db")
    cursor = conn.cursor()
    # Kembalikan state awal circular queue
    cursor.execute("UPDATE queue_state SET front = 0, rear = -1, size = 0 WHERE id = 1")
    # Kosongkan semua data slot nasabah
    cursor.execute("UPDATE queue_slots SET nomor_antrian = NULL, nama = NULL, jenis_layanan = NULL")
    conn.commit()
    conn.close()
    ui.notify("Database antrian berhasil dikosongkan!", type="positive")
    # Paksa semua device yang terhubung untuk refresh halaman secara real-time
    ui.run_javascript('window.location.reload()')

# 3. Fungsi Aksi Utama (Menggunakan ui.run_javascript untuk Sinkronisasi Sempurna antar-device)
def tambah_nasabah(nama_input, layanan_select, error_label):
    nama = nama_input.value.strip().upper()
    layanan = layanan_select.value
    
    # Reset status label error setiap tombol diklik
    error_label.set_visibility(False)
    error_label.set_text("")
    
    # VALIDASI 1: Kosong
    if not nama:
        error_label.set_text("* Nama tidak boleh kosong!")
        error_label.set_visibility(True)
        return
        
    # VALIDASI 2: Karakter selain huruf & spasi
    if not re.match(r"^[A-Z\s]+$", nama):
        error_label.set_text("* Nama hanya boleh berisi huruf dan spasi")
        error_label.set_visibility(True)
        return
        
    nomor_antrian = f"B-{int(time.time()) % 1000:03d}"
    sukses, pesan = queue.enqueue(nomor_antrian, nama, layanan)
    
    if sukses:
        ui.notify(f"Sukses! Nomor Antrian Anda: {nomor_antrian}", type="positive")
        nama_input.set_value("")
        ui.run_javascript('window.location.reload()')
    else:
        ui.notify(pesan, type="negative")

def panggil_antrian():
    sukses, hasil = queue.dequeue()
    if sukses:
        ui.notify(f"Memanggil {hasil[0]} - {hasil[1]} ({hasil[2]}) ke Loket!", type="info", duration=5)
        # Memerintahkan semua browser di HP/Laptop untuk refresh data secara instan
        ui.run_javascript('window.location.reload()')
    else:
        ui.notify(hasil, type="warning")


# --- LAYOUT GUI (SHARED MODE - VERSI TEMA CERAH & EMAS PREMIUM) ---
def build_ui():
    # Konfigurasi Tema Warna Utama NiceGUI 
    # primary: Emas Tua/Gelap untuk teks utama, secondary: Emas Cerah/Mewah, accent: Orange/Amber untuk penanda waktu
    ui.colors(primary='#b45309', secondary='#d97706', accent='#c2410c')
    
    # Warna base/background: krem/emas pastel sangat cerah (bg-amber-50)
    # Teks utama menggunakan warna abu-abu batu gelap (text-stone-800) agar terlihat premium
    ui.query('body').classes('bg-amber-50 text-stone-800') 
    
    # Header dengan gradasi warna Emas Mewah (Gold Gradient) dan teks putih
    with ui.header().classes('items-center justify-between bg-gradient-to-r from-amber-700 via-yellow-600 to-amber-700 text-white p-4 shadow-lg'):
        ui.label('🏦 BankQueue Pro - Sistem Antrian Terpusat').classes('text-2xl font-bold tracking-wide')
        ui.label('Real-Time Cross-Platform').classes('text-sm italic text-amber-100')

    # Container utama dengan latar belakang emas pastel yang lembut
    with ui.row().classes('w-full p-6 justify-center gap-8 bg-amber-50'):
        
        # KOLOM KIRI: INPUT & TOMBOL PETUGAS
        # Menggunakan background putih bersih dengan border/pinggiran berwarna emas elegan
        with ui.card().classes('w-full md:w-96 p-5 bg-white border border-amber-200 shadow-xl rounded-2xl text-stone-700'):
            ui.label('📌 Ambil Nomor Antrian').classes('text-xl font-bold text-amber-700')
            
            # 1. Input Nama
            nama_input = ui.input(label='Nama Nasabah').classes('w-full').props('label-color=amber oninput="this.value = this.value.toUpperCase()"')
            
            # 2. PEMBERITAHUAN ERROR
            error_label = ui.label("").classes('text-xs text-red-600 font-medium mt-1 ml-1')
            error_label.set_visibility(False)
            
            # 3. Select Layanan
            layanan_select = ui.select(options=list(WAKTU_LAYANAN.keys()), value="Teller / Setoran", label='Jenis Layanan').classes('w-full mt-2').props('label-color=amber')
            
            # 4. Tombol Daftar
            ui.button('Daftar Antrian', on_click=lambda: tambah_nasabah(nama_input, layanan_select, error_label)).classes('w-full mt-4 bg-amber-600 hover:bg-amber-700 text-white font-semibold rounded-xl shadow-md')
            
            ui.separator().classes('my-5 bg-amber-100')
            
            ui.label('⚙️ Panel Petugas Bank').classes('text-xl font-bold text-stone-700')
            ui.button('Panggil Antrian Berikutnya', on_click=panggil_antrian).classes('w-full bg-gradient-to-r from-stone-700 to-stone-800 hover:from-stone-800 hover:to-stone-900 text-white font-bold rounded-xl mt-2 shadow-md')
            
            # Tombol reset dengan warna soft amber/gold pudar agar tetap menyatu dengan tema
            ui.button('Tutup Operasional Harian (Reset Antrian)', on_click=reset_antrian_bank).classes('w-full bg-amber-100 hover:bg-amber-200 text-amber-800 font-medium rounded-xl mt-4 text-xs border border-amber-200')

        # KOLOM KANAN: MONITORING TABEL
        with ui.card().classes('flex-1 p-5 bg-white border border-amber-200 shadow-xl rounded-2xl min-w-[350px] text-stone-700'):
            ui.label('📊 Monitoring Antrian Nasabah').classes('text-xl font-bold text-amber-700')
            
            # Info memori Circular Queue menggunakan background abu-abu/krem hangat yang kontras
            state_awal = queue.get_state()
            ui.label(
                f"Status Memori: Terisi {state_awal['size']}/{state_awal['capacity']} slot | Front Index: {state_awal['front']} | Rear Index: {state_awal['rear']}"
            ).classes('text-xs text-amber-900 mt-2 font-mono bg-amber-100/50 p-3 rounded-xl w-full border border-amber-200')
            
            columns = [
                {'name': 'posisi', 'label': 'Posisi', 'field': 'posisi', 'align': 'left'},
                {'name': 'nomor', 'label': 'No. Antrian', 'field': 'nomor', 'align': 'center'},
                {'name': 'nama', 'label': 'Nama Nasabah', 'field': 'nama', 'align': 'left'},
                {'name': 'layanan', 'label': 'Layanan', 'field': 'layanan', 'align': 'left'},
                {'name': 'estimasi', 'label': 'Estimasi Tunggu', 'field': 'estimasi', 'align': 'center', 'classes': 'text-bold text-amber-600'},
            ]
            
            # Tabel putih bersih, teks stone-800 yang sangat tajam dan mudah dibaca
            ui.table(columns=columns, rows=hitung_data_antrian(), row_key='nomor').classes('w-full mt-4 bg-white text-stone-800').props('flat sorted')

# Inisialisasi layout universal NiceGUI
build_ui()

# 1. Token Web Ngrok
ngrok.set_auth_token("3FO5YUEi9OrRA2Jfugk7tc0eAo3_6u1GRJtQVFPKM2wkEY5Tt")

try:
    tunnels = ngrok.get_tunnels()
    for t in tunnels:
        ngrok.disconnect(t.public_url)
    print("Berhasil membersihkan link lama yang menggantung di server...")
except Exception:
    pass

# 2. Nyalakan terowongan publik ke port 8080 setelah panggung bersih
public_url = ngrok.connect(8080)
print("\n" + "="*60)
print(f"LINK SHARING BERHASIL DIAKTIFKAN!")
print(f"LINK SHARING: {public_url.public_url}")
print("="*60 + "\n")

ui.run(host='0.0.0.0', port=8080, title="BankQueue Pro", reload=False)