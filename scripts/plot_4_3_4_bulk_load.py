import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# 1. Baca data hasil eksperimen aktual
scylla_df = pd.read_csv("results/scylla_results.csv")
dynamo_df = pd.read_csv("results/dynamodb_results.csv")
df = pd.concat([scylla_df, dynamo_df], ignore_index=True)

# 2. Filter hanya operasi bulk_insert
bulk_df = df[df["operation"] == "bulk_insert"].copy()

# Deteksi otomatis nama kolom waktu eksekusi total di CSV
time_col = None
for col in ["total_time_s", "duration_s", "elapsed_s", "total_time_sec", "execution_time_s", "time_s"]:
    if col in bulk_df.columns:
        time_col = col
        break

# Jika tidak ada kolom waktu langsung, hitung dari jumlah record / throughput
if time_col is None:
    bulk_df["total_time_s"] = 100000.0 / bulk_df["throughput_ops_s"]
    time_col = "total_time_s"

# 3. Hitung rata-rata dan standar deviasi sampel (ddof=1)
summary = (
    bulk_df.groupby("database")[time_col]
    .agg(["mean", "std"])
    .reindex(["ScyllaDB", "DynamoDB Local"])
)

databases = summary.index.tolist()
means = summary["mean"].values
stds = summary["std"].values

print("\n=== Ringkasan Waktu Bulk Load (detik) ===")
print(summary.round(2))

# 4. Buat grafik batang (skala logaritmik agar 34 detik & 3.700+ detik terbaca jelas)
os.makedirs("results/charts", exist_ok=True)
x = np.arange(len(databases))
width = 0.5

fig, ax = plt.subplots(figsize=(8, 5.5), dpi=300)
colors = ["#2E86AB", "#E07A5F"]
bars = ax.bar(x, means, width, yerr=stds, capsize=6,
              color=colors, edgecolor="black", linewidth=0.8)

ax.set_yscale("log")
ax.set_ylabel("Total Waktu Bulk Load (detik) — Skala Logaritmik", fontsize=11, fontweight="bold")
ax.set_title("Perbandingan Total Waktu Bulk Load 100.000 Record\nScyllaDB vs. Amazon DynamoDB Local (3 Putaran)",
             fontsize=13, fontweight="bold", pad=12)
ax.set_xticks(x)
ax.set_xticklabels(databases, fontsize=11, fontweight="bold")
ax.grid(axis="y", linestyle="--", alpha=0.5, which="both")

# Tambahkan label angka dalam detik & menit di atas masing-masing batang
for bar, std in zip(bars, stds):
    h = bar.get_height()
    menit = h / 60.0
    label = f"{h:,.2f} dtk\n({menit:.2f} mnt)"
    ax.annotate(label, xy=(bar.get_x() + bar.get_width()/2, h + std),
                xytext=(0, 6), textcoords="offset points", ha="center", va="bottom",
                fontsize=9.5, fontweight="bold")

plt.tight_layout()
output_path = "results/charts/4_3_4_perbandingan_bulk_load.png"
plt.savefig(output_path, dpi=300)
print(f"\nGrafik berhasil disimpan ke: {output_path}")