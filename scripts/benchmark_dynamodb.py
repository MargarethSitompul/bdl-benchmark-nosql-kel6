import csv
import json
import random
import time
from decimal import Decimal
from pathlib import Path
import numpy as np
import boto3
from boto3.dynamodb.conditions import Attr
from botocore.exceptions import ClientError

DATA_FILE = Path(__file__).resolve().parent.parent / "dataset" / "ai_logs_100k.jsonl"
RESULT_FILE = Path(__file__).resolve().parent.parent / "results" / "dynamodb_results.csv"

ENDPOINT_URL = "http://127.0.0.1:8000"
TABLE_NAME = "ai_logs"
RUNS = 3
READ_SAMPLE = 1000
UPDATE_SAMPLE = 1000
FILTER_LIMIT = 1000

def load_dataset():
    records = []
    with DATA_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            r["latency_ms"] = Decimal(str(r["latency_ms"]))
            r["token_count"] = int(r["token_count"])
            records.append(r)
    return records

def percentiles(latencies_ms):
    arr = np.array(latencies_ms)
    return float(np.mean(arr)), float(np.percentile(arr, 95)), float(np.percentile(arr, 99))

def get_client_and_resource():
    kwargs = dict(
        endpoint_url=ENDPOINT_URL,
        region_name="ap-southeast-1",
        aws_access_key_id="dummy",
        aws_secret_access_key="dummy",
    )
    return boto3.client("dynamodb", **kwargs), boto3.resource("dynamodb", **kwargs)

def setup_table(client, dynamodb):
    try:
        client.delete_table(TableName=TABLE_NAME)
        waiter = client.get_waiter("table_not_exists")
        waiter.wait(TableName=TABLE_NAME)
    except ClientError:
        pass

    table = dynamodb.create_table(
        TableName=TABLE_NAME,
        KeySchema=[{"AttributeName": "log_id", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "log_id", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    table.wait_until_exists()
    return table

def run_benchmark():
    print("Memuat dataset 100.000 record...", flush=True)
    records = load_dataset()
    all_keys = [r["log_id"] for r in records]

    print(f"Menghubungkan ke DynamoDB Local ({ENDPOINT_URL})...", flush=True)
    client, dynamodb = get_client_and_resource()
    raw_rows = []

    for run in range(1, RUNS + 1):
        print(f"\n=== DynamoDB Local Run {run}/{RUNS} ===", flush=True)
        table = setup_table(client, dynamodb)

        # 1. Bulk Insert 100.000 record
        t0 = time.perf_counter()
        with table.batch_writer() as batch:
            for idx, r in enumerate(records, 1):
                batch.put_item(Item=r)
                if idx % 5000 == 0:
                    print(f"  ... Insert {idx:,}/{len(records):,} ({time.perf_counter() - t0:.1f} dtk)", flush=True)
        insert_time = time.perf_counter() - t0
        insert_tps = len(records) / insert_time
        print(f"[Insert 100k] Waktu: {insert_time:.2f} dtk | Throughput: {insert_tps:.2f} ops/dtk", flush=True)
        raw_rows.append(["DynamoDB Local", run, "bulk_insert", len(records), round(insert_time, 4), round(insert_tps, 2), "", "", ""])

        # 2. Read by Key (1.000 sampel acak)
        rng = random.Random(100 + run)
        read_keys = rng.sample(all_keys, READ_SAMPLE)
        latencies = []
        t0 = time.perf_counter()
        for k in read_keys:
            ts = time.perf_counter()
            table.get_item(Key={"log_id": k})
            latencies.append((time.perf_counter() - ts) * 1000)
        read_time = time.perf_counter() - t0
        read_tps = READ_SAMPLE / read_time
        avg_ms, p95_ms, p99_ms = percentiles(latencies)
        print(f"[Read by Key] Waktu: {read_time:.2f} dtk | TPS: {read_tps:.2f} | Avg: {avg_ms:.2f} ms | p95: {p95_ms:.2f} ms | p99: {p99_ms:.2f} ms", flush=True)
        raw_rows.append(["DynamoDB Local", run, "read_by_key", READ_SAMPLE, round(read_time, 4), round(read_tps, 2), round(avg_ms, 3), round(p95_ms, 3), round(p99_ms, 3)])

        # 3. Query dengan Filter (Scan + FilterExpression, ambil 1.000 baris pertama)
        matched = []
        scan_kwargs = {
            "FilterExpression": Attr("model_name").eq("gemini-2.5-flash"),
            "ProjectionExpression": "log_id, model_name, latency_ms",
        }
        t0 = time.perf_counter()
        while len(matched) < FILTER_LIMIT:
            resp = table.scan(**scan_kwargs)
            matched.extend(resp.get("Items", []))
            if "LastEvaluatedKey" not in resp:
                break
            scan_kwargs["ExclusiveStartKey"] = resp["LastEvaluatedKey"]
        matched = matched[:FILTER_LIMIT]
        filter_time = time.perf_counter() - t0
        filter_tps = len(matched) / filter_time if filter_time > 0 else 0
        print(f"[Filter Query] Baris: {len(matched)} | Waktu: {filter_time:.2f} dtk | TPS: {filter_tps:.2f} ops/dtk", flush=True)
        raw_rows.append(["DynamoDB Local", run, "filter_query", len(matched), round(filter_time, 4), round(filter_tps, 2), round(filter_time * 1000, 3), "", ""])

        # 4. Update (1.000 sampel acak)
        update_keys = rng.sample(all_keys, UPDATE_SAMPLE)
        latencies = []
        t0 = time.perf_counter()
        for k in update_keys:
            ts = time.perf_counter()
            table.update_item(
                Key={"log_id": k},
                UpdateExpression="SET #st = :s, latency_ms = :l",
                ExpressionAttributeNames={"#st": "status"},
                ExpressionAttributeValues={":s": "updated", ":l": Decimal("123.45")},
            )
            latencies.append((time.perf_counter() - ts) * 1000)
        update_time = time.perf_counter() - t0
        update_tps = UPDATE_SAMPLE / update_time
        avg_ms, p95_ms, p99_ms = percentiles(latencies)
        print(f"[Update] Waktu: {update_time:.2f} dtk | TPS: {update_tps:.2f} | Avg: {avg_ms:.2f} ms | p95: {p95_ms:.2f} ms | p99: {p99_ms:.2f} ms", flush=True)
        raw_rows.append(["DynamoDB Local", run, "update", UPDATE_SAMPLE, round(update_time, 4), round(update_tps, 2), round(avg_ms, 3), round(p95_ms, 3), round(p99_ms, 3)])

    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with RESULT_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["database", "run", "operation", "count", "total_time_s", "throughput_ops_s", "avg_latency_ms", "p95_ms", "p99_ms"])
        writer.writerows(raw_rows)

    print(f"\nSelesai! Hasil mentah disimpan ke {RESULT_FILE}", flush=True)

if __name__ == "__main__":
    run_benchmark()
