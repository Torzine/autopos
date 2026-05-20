# 🤖 Autopos Discord Bot (v3 / new3 branch)

[![Discord](https://img.shields.io/badge/Discord-Bot-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.com/)
[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)

**Autopos** adalah bot Discord berbasis Python tingkat lanjut yang dirancang menggunakan sistem modular (Cogs). Bot ini berfokus pada fitur otomatisasi posting (*autopost*), manajemen pengguna, integrasi sistem ekonomi, dan manajemen langganan (*subscription key*). 

Project ini memanfaatkan fitur interaktif UI modern Discord seperti **Modals** (pop-up form) dan **Views** (button/dropdown) untuk memberikan pengalaman pengguna (*user experience*) yang maksimal.

---

## 🚀 Fitur & Komponen Utama

### 1. Core Modules (`cogs/`)
Seluruh fitur utama bot dipisahkan ke dalam modul mandiri (Cogs) di dalam folder root `cogs/`:
* **`autopost.py` & `autopost_manager.py`:** Inti dari sistem otomatisasi postingan sesuai jadwal atau kriteria tertentu.
* **`admin.py` & `admin_panel.py`:** Panel kontrol eksekutif dan utilitas perintah khusus bagi administrator server.
* **`economy.py`:** Mengatur sistem keuangan/ekonomi bot (saldo, transaksi, atau poin).
* **`user.py`:** Manajemen profil data pengguna dan preferensi personal mereka.
* **`purger.py`:** Utilitas pembersih pesan massal untuk menjaga kerapian channel.
* **`setup.py`:** Perintah inisialisasi awal konfigurasi bot di server baru.

### 2. Advanced UI Sub-folders (Modals, Views, Managers)
Di dalam folder `cogs/` terdapat sub-arsitektur untuk menangani komponen UI interaktif:
* **📁 `managers/` (`subscription_manager.py`):** Logika pengontrol hak akses dan masa aktif langganan pengguna.
* **📁 `modals/` (`edit_modals.py`, `setup_modals.py`):** Menangani pop-up formulir input teks langsung di dalam aplikasi Discord.
* **📁 `views/` (`config_views.py`, `manager_views.py`, `stop_views.py`):** Komponen tombol (*buttons*) dan menu pilihan (*select menus*) untuk interaksi pesan yang dinamis.

### 3. Data & Utilities (`data/` & `utils/`)
* **📁 `data/` (`bot.db`):** Database relasional SQLite (bersama file *write-ahead logging* `-shm` dan `-wal`) sebagai ruang penyimpanan data persisten yang aman.
* **📁 `utils/` (`subscription_logic.py`):** Berisi fungsi-fungsi pembantu (*helper functions*) untuk validasi durasi dan logika lisensi langganan.
* **`generate_key.py`:** Skrip backend mandiri yang berfungsi untuk memproduksi *subscription key* baru.

---

## 📁 Struktur Pohon Direktori

Berikut adalah visualisasi struktur file lengkap dari repositori branch `new3`:

```text
autopos/
├── cogs/
│   ├── managers/
│   │   └── subscription_manager.py
│   ├── modals/
│   │   ├── edit_modals.py
│   │   └── setup_modals.py
│   ├── views/
│   │   ├── config_views.py
│   │   ├── manager_views.py
│   │   └── stop_views.py
│   ├── admin.py
│   ├── admin_panel.py
│   ├── autopost.py
│   ├── autopost_manager.py
│   ├── economy.py
│   ├── purger.py
│   ├── setup.py
│   └── user.py
├── data/
│   ├── bot.db
│   ├── bot.db-shm
│   └── bot.db-wal
├── utils/
│   └── subscription_logic.py
├── config.py
├── database.py
├── generate_key.py
├── main.py
├── requirements.txt
├── struktur.txt
└── README.md
