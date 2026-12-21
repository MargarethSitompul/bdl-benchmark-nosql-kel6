import json
import random
import time
from datetime import datetime, timedelta
from pathlib import Path

TOTAL_RECORDS = 100_000
OUTPUT_FILE = Path(__file__).parent / "ai_logs_100k.jsonl"

random.seed(42)

MODELS = ["llama-3.3-70b", "gemini-2.5-flash", "gpt-4o-mini", "qwen-2.5-7b"]
INTENTS = ["faq_akademik", "rekomendasi", "troubleshooting", "ringkasan", "small_talk"]
STATUSES = ["success", "success", "success", "success", "timeout", "error"]
PROMPTS = [
    "Bagaimana jadwal KRS semester genap tahun ini?",
    "Tolong ringkas dokumen panduan praktikum basis data lanjut.",
    "Apa perbedaan ScyllaDB dan Amazon DynamoDB untuk beban kerja AI?",
    "Rekomendasikan langkah optimasi query untuk dataset besar.",
    "Kenapa container Docker saya mengalami connection refused?",
    "Jelaskan arsitektur RAG untuk chatbot layanan kampus."
]

base_time = datetime(2026, 12, 1, 0, 0, 0)

def main():
    start = time.time()
    print(f"Membuat {TOTAL_RECORDS:,} record ke {OUTPUT_FILE} ...")

    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        for i in range(1, TOTAL_RECORDS + 1):
            ts = base_time + timedelta(seconds=i * 15)
            record = {
                "log_id": f"log-{i:06d}",
                "user_id": f"user-{random.randint(1, 1000):04d}",
                "model_name": random.choice(MODELS),
                "intent": random.choice(INTENTS),
                "latency_ms": round(random.uniform(45.0, 1200.0), 2),
                "token_count": random.randint(20, 1500),
                "prompt_text": random.choice(PROMPTS),
                "status": random.choice(STATUSES),
                "created_at": ts.isoformat() + "Z"
            }
            f.write(json.dumps(record) + "\n")

    elapsed = time.time() - start
    size_mb = OUTPUT_FILE.stat().st_size / (1024 * 1024)
    print(f"Selesai dalam {elapsed:.2f} detik! Ukuran file: {size_mb:.2f} MB")

if __name__ == "__main__":
    main()
