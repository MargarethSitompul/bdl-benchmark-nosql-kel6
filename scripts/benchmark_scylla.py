import csv
import json
import random
import time
from pathlib import Path
import numpy as np
from cassandra.cluster import Cluster
from cassandra.concurrent import execute_concurrent_with_args

DATA_FILE = Path(__file__).resolve().parent.parent / "dataset" / "ai_logs_100k.jsonl"
RESULT_FILE = Path(__file__).resolve().parent.parent / "results" / "scylla_results.csv"

RUNS = 3
READ_SAMPLE = 1000
UPDATE_SAMPLE = 1000
FILTER_LIMIT = 1000

def load_dataset():
    records = []
    with DATA_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            records.append(json.loads(line))
    return records

def percentiles(latencies_ms):
    arr = np.array(latencies_ms)
    return float(np.mean(arr)), float(np.percentile(arr, 95)), float(np.percentile(arr, 99))

def setup_schema(session):
    session.execute("""
        CREATE KEYSPACE IF NOT EXISTS benchmark_db
        WITH replication = {'class': 'NetworkTopologyStrategy', 'datacenter1': 1}
    """)
    session.set_keyspace("benchmark_db")
    session.execute("DROP TABLE IF EXISTS ai_logs")
    session.execute("""
        CREATE TABLE ai_logs (
            log_id text PRIMARY KEY,
            user_id text,
            model_name text,
            intent text,
            latency_ms float,
            token_count int,
            prompt_text text,
            status text,
            created_at text
        )
    """)

def run_benchmark():
    print("Memuat dataset 100.000 record...")
    records = load_dataset()
    all_keys = [r["log_id"] for r in records]

    print("Menghubungkan ke ScyllaDB (localhost:9042)...")
    cluster = Cluster(["127.0.0.1"], port=9042)
    session = cluster.connect()
    session.default_timeout = 30
    raw_rows = []

    for run in range(1, RUNS + 1):
        print(f"\n=== ScyllaDB Run {run}/{RUNS} ===")
        setup_schema(session)

        # 1. Bulk Insert 100.000 record
        insert_stmt = session.prepare("""
            INSERT INTO ai_logs (log_id, user_id, model_name, intent, latency_ms, token_count, prompt_text, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """)
        params = [
            (r["log_id"], r["user_id"], r["model_name"], r["intent"],
             float(r["latency_ms"]), int(r["token_count"]), r["prompt_text"],
             r["status"], r["created_at"])
            for r in records
        ]
        t0 = time.perf_counter()
        execute_concurrent_with_args(session, insert_stmt, params, concurrency=16)
        insert_time = time.perf_counter() - t0
        insert_tps = len(records) / insert_time
        print(f"[Insert 100k] Waktu: {insert_time:.2f} dtk | Throughput: {insert_tps:.2f} ops/dtk")
        raw_rows.append(["ScyllaDB", run, "bulk_insert", len(records), round(insert_time, 4), round(insert_tps, 2), "", "", ""])

        # 2. Read by Key (1.000 sampel acak)
        rng = random.Random(100 + run)
        read_keys = rng.sample(all_keys, READ_SAMPLE)
        read_stmt = session.prepare("SELECT * FROM ai_logs WHERE log_id = ?")
        latencies = []
        t0 = time.perf_counter()
        for k in read_keys:
            ts = time.perf_counter()
            session.execute(read_stmt, (k,))
            latencies.append((time.perf_counter() - ts) * 1000)
        read_time = time.perf_counter() - t0
        read_tps = READ_SAMPLE / read_time
        avg_ms, p95_ms, p99_ms = percentiles(latencies)
        print(f"[Read by Key] Waktu: {read_time:.2f} dtk | TPS: {read_tps:.2f} | Avg: {avg_ms:.2f} ms | p95: {p95_ms:.2f} ms | p99: {p99_ms:.2f} ms")
        raw_rows.append(["ScyllaDB", run, "read_by_key", READ_SAMPLE, round(read_time, 4), round(read_tps, 2), round(avg_ms, 3), round(p95_ms, 3), round(p99_ms, 3)])

        # 3. Query dengan Filter (ALLOW FILTERING, limit 1000)
        t0 = time.perf_counter()
        rows = list(session.execute(f"SELECT log_id, model_name, latency_ms FROM ai_logs WHERE model_name = 'gemini-2.5-flash' LIMIT {FILTER_LIMIT} ALLOW FILTERING"))
        filter_time = time.perf_counter() - t0
        filter_tps = len(rows) / filter_time if filter_time > 0 else 0
        print(f"[Filter Query] Baris: {len(rows)} | Waktu: {filter_time:.2f} dtk | TPS: {filter_tps:.2f} ops/dtk")
        raw_rows.append(["ScyllaDB", run, "filter_query", len(rows), round(filter_time, 4), round(filter_tps, 2), round(filter_time * 1000, 3), "", ""])

        # 4. Update (1.000 sampel acak)
        update_keys = rng.sample(all_keys, UPDATE_SAMPLE)
        update_stmt = session.prepare("UPDATE ai_logs SET status = ?, latency_ms = ? WHERE log_id = ?")
        latencies = []
        t0 = time.perf_counter()
        for k in update_keys:
            ts = time.perf_counter()
            session.execute(update_stmt, ("updated", 123.45, k))
            latencies.append((time.perf_counter() - ts) * 1000)
        update_time = time.perf_counter() - t0
        update_tps = UPDATE_SAMPLE / update_time
        avg_ms, p95_ms, p99_ms = percentiles(latencies)
        print(f"[Update] Waktu: {update_time:.2f} dtk | TPS: {update_tps:.2f} | Avg: {avg_ms:.2f} ms | p95: {p95_ms:.2f} ms | p99: {p99_ms:.2f} ms")
        raw_rows.append(["ScyllaDB", run, "update", UPDATE_SAMPLE, round(update_time, 4), round(update_tps, 2), round(avg_ms, 3), round(p95_ms, 3), round(p99_ms, 3)])

    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with RESULT_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["database", "run", "operation", "count", "total_time_s", "throughput_ops_s", "avg_latency_ms", "p95_ms", "p99_ms"])
        writer.writerows(raw_rows)

    print(f"\nSelesai! Hasil mentah disimpan ke {RESULT_FILE}")
    cluster.shutdown()

if __name__ == "__main__":
    run_benchmark()
