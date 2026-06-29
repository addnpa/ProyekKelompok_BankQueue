from database import get_connection
from collections import deque

antrean_deque_bawaan = deque(maxlen=5)

class DBCircularQueue:
    def __init__(self):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT capacity FROM queue_state WHERE id = 1")
        self.capacity = cursor.fetchone()[0]
        conn.close()

    def get_state(self):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT front, rear, size, capacity FROM queue_state WHERE id = 1")
        state = cursor.fetchone()
        conn.close()
        return {"front": state[0], "rear": state[1], "size": state[2], "capacity": state[3]}

    def is_full(self):
        return self.get_state()["size"] == self.capacity

    def is_empty(self):
        return self.get_state()["size"] == 0

    def enqueue(self, nomor_antrian, nama, jenis_layanan):
        if self.is_full():
            return False, "Antrian sudah penuh (Memori Circular Queue Penuh)!"
        
        state = self.get_state()
        conn = get_connection()
        cursor = conn.cursor()
        
        # Konsep Circular Queue: Posisi rear berputar (wrap-around)
        new_rear = (state["rear"] + 1) % self.capacity
        new_size = state["size"] + 1
        
        cursor.execute("""
            UPDATE queue_slots 
            SET nomor_antrian = ?, nama = ?, jenis_layanan = ? 
            WHERE slot_index = ?
        """, (nomor_antrian, nama, jenis_layanan, new_rear))
        
        cursor.execute("UPDATE queue_state SET rear = ?, size = ? WHERE id = 1", (new_rear, new_size))
        conn.commit()
        conn.close()
    
        try:
            antrean_deque_bawaan.append({
                "nomor": nomor_antrian,
                "nama": nama,
                "layanan": jenis_layanan
            })
            print(f"🔹 [Log Artefak] '{nama}' sukses dicatat ke collections.deque (Kapasitas: {len(antrean_deque_bawaan)}/5)")
            print(f"🔹 Isi Deque aktif: {list(antrean_deque_bawaan)}\n")
        except Exception as e:
            print(f"Gagal mencatat ke deque: {e}")

        return True, "Berhasil masuk antrian."

    def dequeue(self):
        if self.is_empty():
            return False, "Antrian kosong!"
        
        state = self.get_state()
        conn = get_connection()
        cursor = conn.cursor()
        
        front_index = state["front"]
        cursor.execute("SELECT nomor_antrian, nama, jenis_layanan FROM queue_slots WHERE slot_index = ?", (front_index,))
        nasabah = cursor.fetchone()
        
        # Kosongkan slot memori
        cursor.execute("UPDATE queue_slots SET nomor_antrian = NULL, nama = NULL, jenis_layanan = NULL WHERE slot_index = ?", (front_index,))
        
        # Konsep Circular Queue: Posisi front berputar (wrap-around)
        new_front = (front_index + 1) % self.capacity
        new_size = state["size"] - 1
        
        cursor.execute("UPDATE queue_state SET front = ?, size = ? WHERE id = 1", (new_front, new_size))
        conn.commit()
        conn.close()
    
        try:
            if len(antrean_deque_bawaan) > 0:
                nasabah_deque = antrean_deque_bawaan.popleft()
                print(f"🔸 [Log Artefak] '{nasabah_deque['nama']}' dikeluarkan dari collections.deque")
                print(f"🔸 Sisa isi Deque: {list(antrean_deque_bawaan)}\n")
        except Exception as e:
            print(f"Gagal menghapus di deque: {e}")

        return True, nasabah

    def get_all_queue(self):
        state = self.get_state()
        if state["size"] == 0:
            return []
        
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT slot_index, nomor_antrian, nama, jenis_layanan FROM queue_slots")
        slots = {row[0]: (row[1], row[2], row[3]) for row in cursor.fetchall()}
        conn.close()
        
        ordered_queue = []
        current = state["front"]
        for _ in range(state["size"]):
            if slots[current][0] is not None:
                ordered_queue.append({
                    "posisi": len(ordered_queue) + 1,
                    "nomor": slots[current][0],
                    "nama": slots[current][1],
                    "layanan": slots[current][2]
                })
            current = (current + 1) % self.capacity
        return ordered_queue