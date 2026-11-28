export interface FailoverSnapshot {
  routeId: string;
  provider: string;
  weight: number;
  autoFailover: boolean;
}

export function formatSnapshot(snap: FailoverSnapshot): string {
  const mode = snap.autoFailover ? "AUTO" : "MANUAL";
  return `ts_telemetry route=${snap.routeId} provider=${snap.provider} weight=${snap.weight}% failover=${mode}`;
}

const args = typeof process !== "undefined" && process.argv ? process.argv.slice(2) : [];
const routeId = args[0] || "cdn-rt-001";
const provider = args[1] || "cdn-primary";
const weight = Number(args[2] || "70");
console.log(formatSnapshot({ routeId, provider, weight, autoFailover: true }));
