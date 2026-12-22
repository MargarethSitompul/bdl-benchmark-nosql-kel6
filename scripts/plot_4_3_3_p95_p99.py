import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# 1. Baca data hasil eksperimen aktual
scylla_df = pd.read_csv("results/scylla_results.csv")
dynamo_df = pd.read_csv("results/dynamodb_results.csv")
df = pd.concat([scylla_df, dynamo_df], ignore_index=True)

# 2. Filter hanya skenario yang memiliki metrik P95 dan P99 (read_by_key dan update)
ops_order = ["read_by_key", "update"]
ops_labels = ["Read by Key\n(1.000 sampel)", "Update\n(1.000 sampel)"]

summary = (
    df[df["operation"].isin(ops_order)]
    .groupby(["database", "operation"])[["p95_ms", "p99_ms"]]
    .agg(["mean", "std"])
    .reset_index()
)

def get_val(db, op, metric, stat):
    return summary[(summary["database"] == db) & (summary["operation"] == op)][(metric, stat)].values[0]

# Ambil nilai rata-rata dan standar deviasi untuk 4 seri batang
s_p95_m = [get_val("ScyllaDB", op, "p95_ms", "mean") for op in ops_order]
s_p95_s = [get_val("ScyllaDB", op, "p95_ms", "std") for op in ops_order]
d_p95_m = [get_val("DynamoDB Local", op, "p95_ms", "mean") for op in ops_order]
d_p95_s = [get_val("DynamoDB Local", op, "p95_ms", "std") for op in ops_order]

s_p99_m = [get_val("ScyllaDB", op, "p99_ms", "mean") for op in ops_order]
s_p99_s = [get_val("ScyllaDB", op, "p99_ms", "std") for op in ops_order]
d_p99_m = [get_val("DynamoDB Local", op, "p99_ms", "mean") for op in ops_order]
d_p99_s = [get_val("DynamoDB Local", op, "p99_ms", "std") for op in ops_order]

# 3. Buat grafik batang berdampingan (2 subplot: P95 dan P99)
os.makedirs("results/charts", exist_ok=True)
x = np.arange(len(ops_order))
width = 0.35

fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), dpi=300, sharey=True)

# Subplot 1: P95
b1 = axes[0].bar(x - width/2, s_p95_m, width, yerr=s_p95_s, capsize=5,
                 label="ScyllaDB", color="#2E86AB", edgecolor="black", linewidth=0.7)
b2 = axes[0].bar(x + width/2, d_p95_m, width, yerr=d_p95_s, capsize=5,
                 label="DynamoDB Local", color="#E07A5F", edgecolor="black", linewidth=0.7)
axes[0].set_title("Latensi Persentil P95", fontsize=12, fontweight="bold")
axes[0].set_xticks(x)
axes[0].set_xticklabels(ops_labels, fontsize=10)
axes[0].set_ylabel("Latensi (ms)", fontsize=11, fontweight="bold")
axes[0].grid(axis="y", linestyle="--", alpha=0.5)
axes[0].legend(fontsize=9.5)

# Subplot 2: P99
b3 = axes[1].bar(x - width/2, s_p99_m, width, yerr=s_p99_s, capsize=5,
                 label="ScyllaDB", color="#2E86AB", edgecolor="black", linewidth=0.7)
b4 = axes[1].bar(x + width/2, d_p99_m, width, yerr=d_p99_s, capsize=5,
                 label="DynamoDB Local", color="#E07A5F", edgecolor="black", linewidth=0.7)
axes[1].set_title("Latensi Persentil P99", fontsize=12, fontweight="bold")
axes[1].set_xticks(x)
axes[1].set_xticklabels(ops_labels, fontsize=10)
axes[1].grid(axis="y", linestyle="--", alpha=0.5)
axes[1].legend(fontsize=9.5)

# Tambahkan label angka di atas setiap batang
def add_labels(ax, bars, stds):
    for bar, std in zip(bars, stds):
        h = bar.get_height()
        ax.annotate(f"{h:.2f} ms", xy=(bar.get_x() + bar.get_width()/2, h + std),
                    xytext=(0, 5), textcoords="offset points", ha="center", va="bottom",
                    fontsize=8.5, fontweight="bold")

add_labels(axes[0], b1, s_p95_s)
add_labels(axes[0], b2, d_p95_s)
add_labels(axes[1], b3, s_p99_s)
add_labels(axes[1], b4, d_p99_s)

fig.suptitle("Perbandingan Latensi Persentil P95 dan P99: ScyllaDB vs. DynamoDB Local\n(Rata-rata dan Standar Deviasi dari 3 Putaran)",
             fontsize=13, fontweight="bold", y=0.98)

plt.tight_layout(rect=[0, 0, 1, 0.92])
output_path = "results/charts/4_3_3_perbandingan_p95_p99.png"
plt.savefig(output_path, dpi=300)
print(f"Grafik berhasil disimpan ke: {output_path}")