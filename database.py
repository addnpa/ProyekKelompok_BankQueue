import sqlite3

def init_db():
    conn = sqlite3.connect("bank_queue.db")
    cursor = conn.cursor()
    # Tabel untuk melacak status circular queue
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS queue_state (
            id INTEGER PRIMARY KEY,
            front INTEGER,
            rear INTEGER,
            size INTEGER,
            capacity INTEGER
        )
    """)
    # Tabel untuk menyimpan data nasabah pada setiap slot/indeks
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS queue_slots (
            slot_index INTEGER PRIMARY KEY,
            nomor_antrian TEXT,
            nama TEXT,
            jenis_layanan TEXT
        )
    """)
    
    # Inisialisasi kapasitas antrian (misal dibatasi 5 slot memori untuk Circular Queue)
    cursor.execute("SELECT COUNT(*) FROM queue_state")
    if cursor.fetchone()[0] == 0:
        capacity = 5
        cursor.execute("INSERT INTO queue_state (id, front, rear, size, capacity) VALUES (1, 0, -1, 0, ?)", (capacity,))
        for i in range(capacity):
            cursor.execute("INSERT INTO queue_slots (slot_index, nomor_antrian, nama, jenis_layanan) VALUES (?, NULL, NULL, NULL)", (i,))
        conn.commit()
    conn.close()

def get_connection():
    return sqlite3.connect("bank_queue.db")