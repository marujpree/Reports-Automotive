import styles from "./ResultsDashboard.module.css";

const TIER_COLORS = {
  Low: "#16a34a",
  Medium: "#eab308",
  High: "#f97316",
  Critical: "#dc2626",
};

function SeverityBar({ dist }) {
  const total = ["Low", "Medium", "High", "Critical"].reduce(
    (sum, k) => sum + (dist[k] || 0),
    0,
  );
  if (total === 0) {
    return <div className={styles.severityBar} aria-hidden />;
  }
  return (
    <div className={styles.severityBar} title={`L${dist.Low} M${dist.Medium} H${dist.High} C${dist.Critical}`}>
      {["Low", "Medium", "High", "Critical"].map((tier) => {
        const v = dist[tier] || 0;
        if (v === 0) return null;
        const pct = (v / total) * 100;
        return (
          <span
            key={tier}
            style={{ width: `${pct}%`, background: TIER_COLORS[tier] }}
          />
        );
      })}
    </div>
  );
}

export default function FaultAlerts({ faultRateByClass }) {
  if (!faultRateByClass) return null;
  const entries = Object.entries(faultRateByClass);
  return (
    <div>
      <div className={styles.sectionTitle}>Software Fault Detection</div>
      <div className={styles.panel}>
        {entries.map(([name, data]) => (
          <div key={name} className={styles.faultRow}>
            <div>
              <div className={styles.faultName}>{name}</div>
              <div className={styles.kpiSub}>
                {data.count} record{data.count === 1 ? "" : "s"} · {data.pct}%
              </div>
            </div>
            <SeverityBar dist={data.severity_distribution} />
            <div className={styles.kpiSub}>
              {(["Critical", "High", "Medium", "Low"])
                .filter((tier) => (data.severity_distribution[tier] || 0) > 0)
                .map((tier) => `${tier[0]}:${data.severity_distribution[tier]}`)
                .join("  ")}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
