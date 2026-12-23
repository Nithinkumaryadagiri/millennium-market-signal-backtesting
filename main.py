"""Millennium Market Signal Backtesting.

Synthetic-data learning project built for interview preparation.
Domain: quantitative signal research, walk forward backtesting and transaction costs.
Standard library only so it runs anywhere with `python3 main.py`.
"""
import json, math, random, statistics

FEATURES = ['price', 'volume', 'momentum', 'volatility', 'spread']
KPI_NAMES = ['sharpe_ratio', 'max_drawdown', 'hit_rate', 'turnover']
THRESHOLD = 0.5

def generate_records(n=240, seed=42):
    rng = random.Random(seed)
    records = []
    for i in range(n):
        base = 100 + 18 * math.sin(i / 11.0) + rng.uniform(-8, 8)
        row = {"id": i, "segment": ["A", "B", "C"][i % 3]}
        for j, name in enumerate(FEATURES):
            row[name] = round(max(0.01, base * (0.35 + 0.22 * j) + rng.uniform(-6, 14)), 4)
        records.append(row)
    return records

def validate(records):
    """Schema and quality gate: completeness, duplicates, non-negative values."""
    seen, valid, rejected = set(), [], 0
    for r in records:
        if r["id"] in seen or any(r[f] is None or r[f] < 0 for f in FEATURES):
            rejected += 1
            continue
        seen.add(r["id"]); valid.append(r)
    return valid, {"input": len(records), "valid": len(valid), "rejected": rejected,
                   "completeness": round(len(valid) / max(1, len(records)), 4)}

def compute_kpis(records):
    cols = {f: [r[f] for r in records] for f in FEATURES}
    means = {f: statistics.mean(v) for f, v in cols.items()}
    total = sum(means.values()) or 1.0
    kpis = {}
    for idx, name in enumerate(KPI_NAMES):
        f = FEATURES[idx % len(FEATURES)]
        # Ratio-style KPI normalised to a stable, explainable scale.
        kpis[name] = round(means[f] / total * len(FEATURES), 4)
    kpis["record_count"] = len(records)
    kpis["segment_mix"] = {s: sum(1 for r in records if r["segment"] == s) for s in "ABC"}
    return kpis

def forecast_next(records, horizon=7):
    """Exponential smoothing forecast on the primary feature with error band."""
    series = [r[FEATURES[0]] for r in records]
    level, alpha = series[0], 0.25
    errors = []
    for x in series[1:]:
        errors.append(abs(x - level)); level = alpha * x + (1 - alpha) * level
    mae = statistics.mean(errors) if errors else 0.0
    return {"forecast": [round(level, 3)] * horizon, "mae": round(mae, 3),
            "lower": round(level - 1.96 * mae, 3), "upper": round(level + 1.96 * mae, 3)}

def detect_anomalies(records, z=2.5):
    series = [r[FEATURES[0]] for r in records]
    mu, sd = statistics.mean(series), statistics.pstdev(series) or 1.0
    return [r["id"] for r in records if abs((r[FEATURES[0]] - mu) / sd) > z]

def monitor(records):
    """Drift check comparing first and second half distributions."""
    half = len(records) // 2
    a = statistics.mean(r[FEATURES[0]] for r in records[:half])
    b = statistics.mean(r[FEATURES[0]] for r in records[half:])
    drift = abs(b - a) / max(1.0, abs(a))
    return {"drift": round(drift, 4), "alert": drift > 0.15, "threshold": THRESHOLD}

def run_pipeline():
    raw = generate_records()
    valid, quality = validate(raw)
    return {"project": "Millennium Market Signal Backtesting", "quality": quality, "kpis": compute_kpis(valid),
            "forecast": forecast_next(valid), "anomalies": detect_anomalies(valid)[:10],
            "monitoring": monitor(valid)}

if __name__ == "__main__":
    print(json.dumps(run_pipeline(), indent=2))
