import csv
import os
from datetime import datetime
from pathlib import Path

# Nama file CSV
FILE_CSV = "hasil_panen.csv"

def bersihkan_layar():
    os.system('cls' if os.name == 'nt' else 'clear')

# -------------------------------------------------
# 1. Kelas data sederhana 
# -------------------------------------------------
class Batch:
    def __init__(self, tanggal, grade, berat_awal, kode_batch,
                 berat_sisa=None, status="ADA", alasan="", tgl_keluar=None):
        self.tanggal        = tanggal              # datetime.date
        self.grade          = grade
        self.berat_awal     = float(berat_awal)
        self.berat_sisa     = float(berat_sisa) if berat_sisa is not None else float(berat_awal)
        self.kode_batch     = kode_batch
        self.status         = status               # "ADA" atau "KELUAR"
        self.alasan_keluar  = alasan
        self.tanggal_keluar = tgl_keluar

# Node untuk AVL Tree
class Node:
    def __init__(self, batch):
        self.batch  = batch
        self.left   = None
        self.right  = None
        self.height = 1

# -------------------------------------------------
# 2. AVL Tree + dictionary kode
# -------------------------------------------------
class Gudang:
    def __init__(self):
        self.root         = None              # root AVL
        self.daftar_kode  = {}               # kode_batch -> Batch
        self.nomor_harian = {}               # "YYYYMMDD" -> nomor terakhir

    # ---------- util tinggi / balance ----------
    def _tinggi(self, node):
        return node.height if node else 0

    def _balance(self, node):
        return self._tinggi(node.left) - self._tinggi(node.right)

    def _rotasi_kanan(self, y):
        x  = y.left
        T2 = x.right
        x.right = y
        y.left  = T2
        y.height = 1 + max(self._tinggi(y.left), self._tinggi(y.right))
        x.height = 1 + max(self._tinggi(x.left), self._tinggi(x.right))
        return x

    def _rotasi_kiri(self, x):
        y  = x.right
        T2 = y.left
        y.left  = x
        x.right = T2
        x.height = 1 + max(self._tinggi(x.left), self._tinggi(x.right))
        y.height = 1 + max(self._tinggi(y.left), self._tinggi(y.right))
        return y

    # urutan di AVL: tanggal lalu kode
    def _kunci(self, batch):
        return (batch.tanggal, batch.kode_batch)

    # ---------- buat kode otomatis ----------
    def buat_kode(self, tanggal):
        key = tanggal.strftime("%Y%m%d")
        if key not in self.nomor_harian:
            self.nomor_harian[key] = 0
        self.nomor_harian[key] += 1
        nomor = str(self.nomor_harian[key]).zfill(2)
        return f"{key}-{nomor}"

    # ---------- insert ----------
    def tambah(self, batch):
        # simpan ke dict untuk pencarian cepat
        self.daftar_kode[batch.kode_batch] = batch
        # simpan ke AVL
        self.root = self._tambah_rekursif(self.root, batch)

    def _tambah_rekursif(self, node, batch):
        if not node:
            return Node(batch)

        if self._kunci(batch) < self._kunci(node.batch):
            node.left = self._tambah_rekursif(node.left, batch)
        else:
            node.right = self._tambah_rekursif(node.right, batch)

        node.height = 1 + max(self._tinggi(node.left), self._tinggi(node.right))
        balance = self._balance(node)

        # 4 kasus rotasi
        if balance > 1 and self._kunci(batch) < self._kunci(node.left.batch):
            return self._rotasi_kanan(node)
        if balance < -1 and self._kunci(batch) > self._kunci(node.right.batch):
            return self._rotasi_kiri(node)
        if balance > 1 and self._kunci(batch) > self._kunci(node.left.batch):
            node.left = self._rotasi_kiri(node.left)
            return self._rotasi_kanan(node)
        if balance < -1 and self._kunci(batch) < self._kunci(node.right.batch):
            node.right = self._rotasi_kanan(node.right)
            return self._rotasi_kiri(node)

        return node

    # ---------- cari berdasarkan kode ----------
    def cari_kode(self, kode):
        return self.daftar_kode.get(kode)

    # ---------- inorder: semua batch urut tanggal ----------
    def semua(self):
        hasil = []
        self._inorder(self.root, hasil)
        return hasil

    def _inorder(self, node, hasil):
        if node:
            self._inorder(node.left, hasil)
            hasil.append(node.batch)
            self._inorder(node.right, hasil)

    # ---------- cari berdasarkan tanggal ----------
    def cari_tanggal(self, tgl):
        hasil = []
        self._cari_tanggal_rekursif(self.root, tgl, hasil)
        hasil.sort(key=lambda b: b.kode_batch)
        return hasil

    def _cari_tanggal_rekursif(self, node, tgl, hasil):
        if not node:
            return
        if node.batch.tanggal == tgl:
            hasil.append(node.batch)
        if tgl < node.batch.tanggal:
            self._cari_tanggal_rekursif(node.left, tgl, hasil)
        else:
            self._cari_tanggal_rekursif(node.right, tgl, hasil)

    # ---------- cari rentang tanggal ----------
    def rentang(self, awal, akhir):
        hasil = []
        self._rentang_rekursif(self.root, awal, akhir, hasil)
        hasil.sort(key=lambda b: (b.tanggal, b.kode_batch))
        return hasil

    def _rentang_rekursif(self, node, awal, akhir, hasil):
        if not node:
            return
        if node.batch.tanggal >= awal:
            self._rentang_rekursif(node.left, awal, akhir, hasil)
        if awal <= node.batch.tanggal <= akhir:
            hasil.append(node.batch)
        if node.batch.tanggal <= akhir:
            self._rentang_rekursif(node.right, awal, akhir, hasil)

# -------------------------------------------------
# 3. Baca & Simpan ke CSV 
# -------------------------------------------------
def muat_dari_csv(gudang):
    if not Path(FILE_CSV).exists():
        print("File CSV belum ada, mulai kosong.")
        return

    with open(FILE_CSV, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                tgl        = datetime.strptime((row.get("tanggal") or "").strip(), "%Y-%m-%d").date()
                grade      = (row.get("grade") or "").strip() or "N/A"
                berat_awal = float(row.get("berat_awal") or 0)
                bs         = (row.get("berat_sisa") or "").strip()
                berat_sisa = float(bs) if bs else berat_awal
                kode       = (row.get("kode_batch") or "").strip()
                status     = (row.get("status") or "").strip() or "ADA"
                alasan     = (row.get("alasan_keluar") or "").strip()
                tkel       = (row.get("tanggal_keluar") or "").strip()
                tgl_keluar = datetime.strptime(tkel, "%Y-%m-%d").date() if tkel else None

                # kalau CSV lama belum punya kode, generate
                if not kode:
                    kode = gudang.buat_kode(tgl)

                batch = Batch(
                    tgl, grade, berat_awal, kode,
                    berat_sisa=berat_sisa,
                    status=status,
                    alasan=alasan,
                    tgl_keluar=tgl_keluar
                )
                gudang.tambah(batch)

                # daftarkan nomor harian agar kode baru tidak bentrok
                if kode and len(kode) >= 11:
                    tanggal_key = kode[:8]   # "YYYYMMDD"
                    try:
                        nomor = int(kode[9:])
                        if tanggal_key not in gudang.nomor_harian or gudang.nomor_harian[tanggal_key] < nomor:
                            gudang.nomor_harian[tanggal_key] = nomor
                    except:
                        pass
            except Exception as e:
                print("Baris error, dilewati:", row)

    print(f"Berhasil muat data dari {FILE_CSV}")

def simpan_ke_csv(gudang):
    with open(FILE_CSV, "w", newline='', encoding='utf-8') as f:
        fieldnames = ["tanggal","grade","berat_awal",
                      "berat_sisa","kode_batch","status","alasan_keluar","tanggal_keluar"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for b in gudang.semua():
            writer.writerow({
                "tanggal"        : b.tanggal.strftime("%Y-%m-%d"),
                "grade"          : b.grade,
                "berat_awal"     : f"{b.berat_awal:.3f}",
                "berat_sisa"     : f"{b.berat_sisa:.3f}",
                "kode_batch"     : b.kode_batch,
                "status"         : b.status,
                "alasan_keluar"  : b.alasan_keluar,
                "tanggal_keluar" : b.tanggal_keluar.strftime("%Y-%m-%d") if b.tanggal_keluar else ""
            })
    print("Data sudah disimpan ke CSV")

# -------------------------------------------------
# 4. Helper input
# -------------------------------------------------
def input_tanggal(pesan):
    while True:
        s = input(pesan).strip()
        if s == "":
            return None
        try:
            return datetime.strptime(s, "%Y-%m-%d").date()
        except:
            print("Format salah! Harus YYYY-MM-DD")

def input_angka(pesan):
    while True:
        s = input(pesan).strip()
        if s == "":
            return None
        try:
            v = float(s)
            if v < 0:
                print("Tidak boleh negatif!")
            else:
                return v
        except:
            print("Harus angka!")

# -------------------------------------------------
# 5. Tampilkan tabel 
# -------------------------------------------------
def tampilkan_tabel(data):
    if not data:
        print(">>> Tidak ada data <<<")
        return
    print("-" * 110)
    print(f"{'Tanggal':<12} {'Kode':<14} {'Status':<7} {'Berat Awal':>12} {'Sisa':>12} {'Grade':<5} {'Keluar':<11} Alasan")
    print("-" * 110)
    for b in data:
        keluar = b.tanggal_keluar.strftime("%Y-%m-%d") if b.tanggal_keluar else "-"
        print(f"{b.tanggal} {b.kode_batch:<14} {b.status:<7} {b.berat_awal:12.1f} {b.berat_sisa:12.1f} "
              f"{b.grade:<5} {keluar:<11} {b.alasan_keluar}")
    print("-" * 110)

# -------------------------------------------------
# 6. Menu utama (+ katalog)
# -------------------------------------------------
def main():
    gudang = Gudang()
    muat_dari_csv(gudang)

    while True:
        bersihkan_layar()
        print("=== GUDANG BERAS - SISTEM SEDERHANA ===")
        print("1. Tambah Batch Baru")
        print("2. Keluarkan Stok (sebagian / semua)")
        print("3. Cari berdasarkan Tanggal")
        print("4. Cari berdasarkan Kode Batch")
        print("5. Lihat Katalog")
        print("6. Stok Saat Ini (yang masih ADA)")
        print("7. Data yang Sudah Keluar")
        print("8. Lihat Rentang Tanggal")
        print("0. Keluar")
        pilihan = input("\nPilih menu: ").strip()

        if pilihan == "1":
            bersihkan_layar()
            tgl = input_tanggal("Tanggal panen (YYYY-MM-DD): ")
            if tgl is None:
                continue
            grade = input("Grade (A/B/C/D/kosong): ").strip().upper() or "N/A"
            berat = input_angka("Berat awal (kg): ")
            if berat is None:
                continue

            kode = gudang.buat_kode(tgl)
            batch = Batch(tgl, grade, berat, kode)
            gudang.tambah(batch)
            simpan_ke_csv(gudang)
            print(f"\nBerhasil ditambah! Kode batch: {kode}")

        elif pilihan == "2":
            bersihkan_layar()
            print("=== Katalog Stok ADA (sebelum memilih kode) ===")
            stok = [b for b in gudang.semua() if b.status == "ADA" and b.berat_sisa > 0]
            tampilkan_tabel(stok)
            print()
            kode = input("Kode batch yang mau dikeluarkan: ").strip()
            batch = gudang.cari_kode(kode)
            if not batch:
                print("Kode tidak ditemukan!")
                input("Enter untuk lanjut...")
                continue
            if batch.status == "KELUAR":
                print("Batch ini sudah keluar semua.")
                input("Enter...")
                continue

            tampilkan_tabel([batch])
            keluar_kg = input_angka(f"Berapa kg yang mau dikeluarkan (sisa {batch.berat_sisa} kg): ")
            if keluar_kg is None or keluar_kg <= 0:
                continue

            alasan = input("Alasan keluar (Dijual/Digiling/Rusak dll): ").strip() or "Dijual"

            if keluar_kg >= batch.berat_sisa:        # keluar semua
                batch.berat_sisa     = 0
                batch.status         = "KELUAR"
                batch.alasan_keluar  = alasan
                batch.tanggal_keluar = datetime.today().date()
                print("Batch habis total -> status KELUAR")
            else:                                     # keluar sebagian
                batch.berat_sisa -= keluar_kg
                catatan = f"{keluar_kg}kg {alasan} ({datetime.today().date()})"
                batch.alasan_keluar = (batch.alasan_keluar + " | " + catatan) if batch.alasan_keluar else catatan
                print(f"Sisa sekarang: {batch.berat_sisa:.1f} kg")

            simpan_ke_csv(gudang)

        elif pilihan == "3":
            bersihkan_layar()
            print("=== Katalog Semua Batch (referensi tanggal) ===")
            tampilkan_tabel(gudang.semua())
            print()
            tgl = input_tanggal("Tanggal yang dicari (YYYY-MM-DD): ")
            if tgl is None:
                continue
            hasil = gudang.cari_tanggal(tgl)
            tampilkan_tabel(hasil)

        elif pilihan == "4":
            bersihkan_layar()
            print("=== Katalog Semua Batch (referensi kode) ===")
            tampilkan_tabel(gudang.semua())
            print()
            kode = input("Kode batch: ").strip()
            batch = gudang.cari_kode(kode)
            if batch:
                tampilkan_tabel([batch])
            else:
                print("Tidak ditemukan")

        elif pilihan == "5":
            bersihkan_layar()
            tampilkan_tabel(gudang.semua())

        elif pilihan == "6":
            bersihkan_layar()
            stok = [b for b in gudang.semua() if b.status == "ADA" and b.berat_sisa > 0]
            tampilkan_tabel(stok)
            total = sum(b.berat_sisa for b in stok)
            print(f"\n>>> TOTAL STOK GUDANG: {total:,.1f} kg  ({len(stok)} batch) <<<")

        elif pilihan == "7":
            bersihkan_layar()
            keluar = [b for b in gudang.semua() if b.status == "KELUAR"]
            tampilkan_tabel(keluar)

        elif pilihan == "8":
            bersihkan_layar()
            print("=== Katalog Semua Batch (referensi rentang tanggal) ===")
            tampilkan_tabel(gudang.semua())
            print()
            awal = input_tanggal("Tanggal awal (YYYY-MM-DD): ")
            if awal is None:
                continue
            akhir = input_tanggal("Tanggal akhir (YYYY-MM-DD): ")
            if akhir is None:
                continue
            if awal > akhir:
                print("Tanggal awal harus lebih kecil atau sama dengan tanggal akhir!")
            else:
                hasil = gudang.rentang(awal, akhir)
                tampilkan_tabel(hasil)

        elif pilihan == "0":
            print("Terima kasih! Program selesai.")
            break

        else:
            print("Pilihan salah!")

        input("\nTekan Enter untuk kembali ke menu...")

# Jalankan program
main()
