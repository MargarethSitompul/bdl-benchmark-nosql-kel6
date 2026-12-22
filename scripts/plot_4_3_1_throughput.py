import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# 1. Baca data hasil eksperimen aktual
scylla_df = pd.read_csv("results/scylla_results.csv")
dynamo_df = pd.read_csv("results/dynamodb_results.csv")

df = pd.concat([scylla_df, dynamo_df], ignore_index=True)

# 2. Hitung rata-rata dan standar deviasi sampel (ddof=1) untuk throughput
ops_order = ["bulk_insert", "read_by_key", "filter_query", "update"]
ops_labels = [
    "Insert / Bulk Load\n(100.000 record)",
    "Read by Key\n(1.000 sampel)",
    "Filter / Agregasi\n(LIMIT 1000)",
    "Update\n(1.000 sampel)",
]

summary = (
    df.groupby(["database", "operation"])["throughput_ops_s"]
    .agg(["mean", "std"])
    .reset_index()
)

scylla_means = [
    summary[(summary.database == "ScyllaDB") & (summary.operation == op)][
        "mean"
    ].values[0]
    for op in ops_order
]
scylla_stds = [
    summary[(summary.database == "ScyllaDB") & (summary.operation == op)]["std"].values[
        0
    ]
    for op in ops_order
]

dynamo_means = [
    summary[(summary.database == "DynamoDB Local") & (summary.operation == op)][
        "mean"
    ].values[0]
    for op in ops_order
]
dynamo_stds = [
    summary[(summary.database == "DynamoDB Local") & (summary.operation == op)][
        "std"
    ].values[0]
    for op in ops_order
]

# 3. Buat grafik batang (skala logaritmik agar rentang 14 - 7726 ops/s terbaca jelas)
os.makedirs("results/charts", exist_ok=True)
x = np.arange(len(ops_order))
width = 0.36

fig, ax = plt.subplots(figsize=(10, 6), dpi=300)

bars1 = ax.bar(
    x - width / 2,
    scylla_means,
    width,
    yerr=scylla_stds,
    capsize=5,
    label="ScyllaDB",
    color="#2E86AB",
    edgecolor="black",
    linewidth=0.7,
)
bars2 = ax.bar(
    x + width / 2,
    dynamo_means,
    width,
    yerr=dynamo_stds,
    capsize=5,
    label="DynamoDB Local",
    color="#E07A5F",
    edgecolor="black",
    linewidth=0.7,
)

ax.set_yscale("log")
ax.set_ylabel(
    "Throughput (ops/dtk atau TPS) — Skala Logaritmik", fontsize=11, fontweight="bold"
)
ax.set_title(
    "Perbandingan Throughput: ScyllaDB vs. Amazon DynamoDB Local\n(Rata-rata dan Standar Deviasi dari 3 Putaran)",
    fontsize=13,
    fontweight="bold",
    pad=12,
)
ax.set_xticks(x)
ax.set_xticklabels(ops_labels, fontsize=10)
ax.grid(axis="y", linestyle="--", alpha=0.5, which="both")
ax.legend(fontsize=10)

# Tambahkan label angka tepat di atas setiap batang
for bar, std in zip(bars1, scylla_stds):
    h = bar.get_height()
    ax.annotate(
        f"{h:,.2f}",
        xy=(bar.get_x() + bar.get_width() / 2, h + std),
        xytext=(0, 5),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=8.5,
        fontweight="bold",
    )

for bar, std in zip(bars2, dynamo_stds):
    h = bar.get_height()
    ax.annotate(
        f"{h:,.2f}",
        xy=(bar.get_x() + bar.get_width() / 2, h + std),
        xytext=(0, 5),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=8.5,
        fontweight="bold",
    )

plt.tight_layout()
output_path = "results/charts/4_3_1_perbandingan_throughput.png"
plt.savefig(output_path, dpi=300)
print(f"Grafik berhasil disimpan ke: {output_path}")
