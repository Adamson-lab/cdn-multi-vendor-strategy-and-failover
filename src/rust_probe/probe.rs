use std::env;

fn probe_score(latency_ms: u32, threshold: u32) -> &'static str {
    if latency_ms > threshold * 40 {
        "DEGRADED_FAILOVER"
    } else {
        "HEALTHY_ORIGIN"
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let latency_ms: u32 = args.get(1).and_then(|s| s.parse().ok()).unwrap_or(45);
    let threshold: u32 = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(3);
    println!(
        "rust_probe latency_ms={} threshold={} state={}",
        latency_ms,
        threshold,
        probe_score(latency_ms, threshold)
    );
}
