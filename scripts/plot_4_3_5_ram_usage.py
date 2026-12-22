import os
import matplotlib.pyplot as plt
import numpy as np

# Data aktual hasil perintah `docker stats --no-stream`
databases = ["ScyllaDB\n(scylla-db)", "DynamoDB Local\n(dynamodb-local)"]
ram_mib = [346.7, 126.2]
mem_pct = [9.21, 3.35]

os.makedirs("results/charts", exist_ok=True)
x = np.arange(len(databases))
width = 0.5

fig, ax = plt.subplots(figsize=(8, 5.5), dpi=300)
colors = ["#2E86AB", "#E07A5F"]
bars = ax.bar(x, ram_mib, width, color=colors, edgecolor="black", linewidth=0.8)

ax.set_ylabel("Penggunaan Memori / RAM (MiB)", fontsize=11, fontweight="bold")
ax.set_title(
    "Perbandingan Penggunaan Memori (RAM)\nScyllaDB vs. Amazon DynamoDB Local (Batas: 3,677 GiB)",
    fontsize=13,
    fontweight="bold",
    pad=12,
)
ax.set_xticks(x)
ax.set_xticklabels(databases, fontsize=11, fontweight="bold")
ax.grid(axis="y", linestyle="--", alpha=0.5)
ax.set_ylim(0, 440)

for bar, pct in zip(bars, mem_pct):
    h = bar.get_height()
    ax.annotate(
        f"{h:.1f} MiB\n({pct:.2f}%)",
        xy=(bar.get_x() + bar.get_width() / 2, h),
        xytext=(0, 6),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=10,
        fontweight="bold",
    )

plt.tight_layout()
output_path = "results/charts/4_3_5_perbandingan_ram.png"
plt.savefig(output_path, dpi=300)
print(f"Grafik berhasil disimpan ke: {output_path}")
