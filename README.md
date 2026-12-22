# Benchmark NoSQL untuk Log Interaksi AI

> **Perbandingan ScyllaDB dan Amazon DynamoDB Local**

Repositori ini berisi eksperimen untuk membandingkan performa dua basis data NoSQL saat menyimpan dan mengakses log interaksi aplikasi AI. Pengujian memakai ScyllaDB dan Amazon DynamoDB Local, dengan dataset sintetis berisi 100.000 record. Skrip, hasil mentah CSV, dan grafik ada di repositori ini supaya alur eksperimen dapat dipahami dan dijalankan kembali.

> **Mata kuliah:** Basis Data Lanjut (BDL)  
> **Kelompok:** 6

| No. | Nama | NIM | Program Studi |
|---:|---|---|---|
| 1 | Margaretha Bungaran Sitompul | 12S24006 | S1 Sistem Informasi, IT Del |
| 2 | Desnita Pardosi | 12S24043 | S1 Sistem Informasi, IT Del |

## Tujuan

Eksperimen ini mengukur waktu dan throughput pada empat jenis operasi, mengamati latensi rata-rata serta P95/P99 untuk operasi yang sesuai, dan melihat penggunaan RAM serta ukuran data pada container. Hasil tersebut dipakai untuk membahas kecocokan masing-masing database bagi beban kerja log AI.

## Lingkup dan cara membaca hasil

Benchmark menjalankan tiga putaran. Pada setiap putaran, tabel/keyspace dibuat ulang sebelum data dimasukkan. Dataset yang sama dipakai di kedua database. Hasil CSV mencatat metrik per putaran; grafik merangkum data dengan rata-rata dan, untuk sebagian grafik, standar deviasi.

| Operasi | Beban yang diuji | Cara ukur |
|---|---|---|
| Bulk insert | Memasukkan 100.000 record | Durasi total dan throughput (record/detik) |
| Read by key | Mengambil 1.000 `log_id` yang dipilih acak | Durasi keseluruhan, throughput, rata-rata, P95, dan P99 latensi |
| Filter query | Meminta sampai 1.000 record dengan `model_name = 'gemini-2.5-flash'` | Durasi query, jumlah hasil, throughput, dan durasi dalam kolom `avg_latency_ms` |
| Update | Memperbarui 1.000 key yang dipilih acak | Durasi keseluruhan, throughput, rata-rata, P95, dan P99 latensi |

Filter di DynamoDB Local menggunakan `scan` dengan `FilterExpression` dan proyeksi kolom. Filter ScyllaDB menggunakan `ALLOW FILTERING`. Karena cara kerja dan biaya query keduanya berbeda, hasil filter perlu dibaca dalam konteks implementasi ini. Kolom `avg_latency_ms` untuk filter menyimpan total waktu query dalam milidetik, bukan rata-rata latensi per item.

## Dataset

`dataset/generate_data.py` membuat `dataset/ai_logs_100k.jsonl`, satu objek JSON pada setiap baris. Generator menetapkan seed acak 42, sehingga isi pilihan acaknya dapat direproduksi. Field setiap record:

| Field | Isi |
|---|---|
| `log_id` | ID log unik, misalnya `log-000001`; dipakai sebagai primary key |
| `user_id` | ID pengguna sintetis |
| `model_name` | Salah satu nama model AI dalam daftar generator |
| `intent` | Kategori maksud interaksi |
| `latency_ms` | Latensi sintetis dalam milidetik |
| `token_count` | Jumlah token sintetis |
| `prompt_text` | Contoh prompt berbahasa Indonesia |
| `status` | Status sintetis, misalnya `success`, `timeout`, atau `error` |
| `created_at` | Waktu ISO dengan akhiran `Z` |

File JSONL diabaikan oleh Git sesuai `.gitignore`; jalankan generator sebelum benchmark jika dataset belum ada. Dataset ini sintetis, bukan log pengguna sungguhan.

## Struktur repositori

```text
.
├── dataset/
│   └── generate_data.py
├── results/
│   ├── dynamodb_results.csv
│   ├── scylla_results.csv
│   └── charts/
├── scripts/
│   ├── benchmark_dynamodb.py
│   ├── benchmark_scylla.py
│   └── plot_4_3_*.py
├── docker-compose.yml
└── README.md
```

## Prasyarat

- Docker Desktop dengan Docker Engine berjalan.
- Python 3.10 atau lebih baru.
- Paket Python: `numpy`, `boto3`, `cassandra-driver`, `pandas`, dan `matplotlib`.

Pasang paket:

```powershell
python -m pip install numpy boto3 cassandra-driver pandas matplotlib
```

## Menjalankan eksperimen

Jalankan perintah dari direktori utama repositori.

### 1. Buat dataset

```powershell
python dataset/generate_data.py
```

Perintah ini membuat `dataset/ai_logs_100k.jsonl`. Benchmark akan gagal membaca data jika file tersebut belum dibuat.

### 2. Jalankan layanan database

```powershell
docker compose up -d
```

Compose memakai image ScyllaDB dan DynamoDB Local. ScyllaDB dipetakan ke port `9042`, DynamoDB Local ke port `8000`; data masing-masing disimpan pada named volume eksternal `scylla-data` dan `dynamodb-data`. Buat volume tersebut lebih dulu bila belum tersedia:

```powershell
docker volume create scylla-data
docker volume create dynamodb-data
```

Tunggu sampai layanan siap menerima koneksi. Benchmark ScyllaDB terhubung ke `127.0.0.1:9042`, sementara benchmark DynamoDB Local memakai endpoint `http://127.0.0.1:8000` dengan kredensial dummy yang sesuai untuk layanan lokal.

### 3. Jalankan benchmark

Skrip dapat dijalankan satu per satu:

```powershell
python scripts/benchmark_scylla.py
python scripts/benchmark_dynamodb.py
```

Setiap benchmark menjalankan tiga putaran dan menulis hasil ke CSV terkait di `results/`. Skrip menghapus/membuat ulang tabel benchmark pada setiap putaran. Jadi, jangan arahkan konfigurasi ke database yang berisi data penting.

### 4. Buat grafik

Setelah kedua CSV tersedia, jalankan:

```powershell
python scripts/plot_4_3_1_throughput.py
python scripts/plot_4_3_2_avg_latency.py
python scripts/plot_4_3_3_p95_p99.py
python scripts/plot_4_3_4_bulk_load.py
python scripts/plot_4_3_5_ram_usage.py
python scripts/plot_4_3_6_storage.py
```

Grafik disimpan pada `results/charts/`. Grafik throughput, rata-rata latensi, P95/P99, dan bulk load dihitung dari CSV. Grafik RAM dan storage memakai angka yang ditulis langsung di skrip visualisasi, berdasarkan pengamatan lingkungan eksperimen sebelumnya; angka tersebut tidak diambil otomatis dari Docker saat skrip dijalankan.

## Hasil yang tersedia

CSV yang disertakan memuat tiga putaran untuk masing-masing database. Ringkasan berikut dihitung dari CSV di repositori dengan merata-ratakan nilai per putaran (angka dibulatkan):

| Metrik | ScyllaDB | DynamoDB Local |
|---|---:|---:|
| Bulk insert 100.000 record | 34,60 detik | 4.300,25 detik |
| Read by key, rata-rata latensi | 16,24 ms | 56,68 ms |
| Read by key, P95 rata-rata antar-run | 16,74 ms | 65,62 ms |
| Read by key, P99 rata-rata antar-run | 22,52 ms | 283,00 ms |
| Filter, waktu query rata-rata | 135,30 ms | 7.353,14 ms |
| Update, rata-rata latensi | 15,86 ms | 71,90 ms |

Pada data yang disertakan, ScyllaDB menyelesaikan bulk insert sekitar 124 kali lebih cepat dan waktu filter rata-ratanya sekitar 54 kali lebih rendah. Rata-rata latensi read dan update juga lebih rendah. Angka ini adalah hasil pada satu konfigurasi lokal dan tidak mewakili jaminan performa di lingkungan lain.

Pengamatan resource yang dicatat dalam skrip grafik adalah RAM ScyllaDB 346,7 MiB (9,21%) dan DynamoDB Local 126,2 MiB (3,35%), dengan batas yang dicantumkan 3,677 GiB. Ukuran data yang dicatat adalah 34 MB untuk ScyllaDB dan 56 MB untuk DynamoDB Local. Kedua pengukuran ini merupakan snapshot eksperimen, bukan pengukuran otomatis yang ikut berubah ketika benchmark dijalankan ulang.

## Berkas hasil

CSV memakai kolom `database`, `run`, `operation`, `count`, `total_time_s`, `throughput_ops_s`, `avg_latency_ms`, `p95_ms`, dan `p99_ms`. Nilai kosong berarti metrik tersebut tidak dihitung untuk operasi itu. Grafik yang dihasilkan:

1. `4_3_1_perbandingan_throughput.png`
2. `4_3_2_perbandingan_avg_latency.png`
3. `4_3_3_perbandingan_p95_p99.png`
4. `4_3_4_perbandingan_bulk_load.png`
5. `4_3_5_perbandingan_ram.png`
6. `4_3_6_perbandingan_storage.png`

## Kesimpulan singkat

Dalam pengujian lokal ini, ScyllaDB lebih cepat pada operasi yang dicatat, sedangkan DynamoDB Local menggunakan RAM lebih sedikit pada snapshot yang dicantumkan. Pemilihan database tetap perlu mempertimbangkan lingkungan target, pola akses, kebutuhan operasional, serta konfigurasi produksi. Pengujian ini membandingkan ScyllaDB dengan **DynamoDB Local**, bukan layanan DynamoDB terkelola di AWS, sehingga hasilnya tidak bisa langsung dipakai untuk menyimpulkan performa DynamoDB di cloud.

## Catatan batasan eksperimen

- Semua record dibuat secara sintetis dan bentuk beban kerja hanya mewakili skenario sederhana.
- Hanya ada tiga putaran; kondisi host, Docker, dan beban sistem dapat memengaruhi hasil.
- Filter memakai mekanisme berbeda pada kedua sistem (`scan` dan `ALLOW FILTERING`).
- Angka RAM dan storage yang dipakai grafik dicatat manual dan dapat berubah pada mesin atau waktu lain.
- Hasil DynamoDB Local tidak mewakili karakteristik layanan DynamoDB terkelola.
- Eksperimen ini tidak menguji pencarian vektor atau graph untuk fitur AI.
