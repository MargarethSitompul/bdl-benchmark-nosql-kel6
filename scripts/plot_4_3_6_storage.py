import os
import matplotlib.pyplot as plt
import numpy as np

# Data aktual hasil perintah `du -sh` pada masing-masing container Docker
databases = [
    "ScyllaDB\n(/var/lib/scylla/data)",
    "DynamoDB Local\n(/home/dynamodblocal/data)",
]
storage_mb = [34, 56]

os.makedirs("results/charts", exist_ok=True)
x = np.arange(len(databases))
width = 0.5

fig, ax = plt.subplots(figsize=(8, 5.5), dpi=300)
colors = ["#2E86AB", "#E07A5F"]
bars = ax.bar(x, storage_mb, width, color=colors, edgecolor="black", linewidth=0.8)

ax.set_ylabel("Ukuran Penyimpanan Data (MB)", fontsize=11, fontweight="bold")
ax.set_title(
    "Perbandingan Ukuran Penyimpanan Data (100.000 Record)\nScyllaDB vs. Amazon DynamoDB Local",
    fontsize=13,
    fontweight="bold",
    pad=12,
)
ax.set_xticks(x)
ax.set_xticklabels(databases, fontsize=10.5, fontweight="bold")
ax.grid(axis="y", linestyle="--", alpha=0.5)
ax.set_ylim(0, 72)

for bar in bars:
    h = bar.get_height()
    ax.annotate(
        f"{h} MB",
        xy=(bar.get_x() + bar.get_width() / 2, h),
        xytext=(0, 6),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=10.5,
        fontweight="bold",
    )

plt.tight_layout()
output_path = "results/charts/4_3_6_perbandingan_storage.png"
plt.savefig(output_path, dpi=300)
print(f"Grafik berhasil disimpan ke: {output_path}")
