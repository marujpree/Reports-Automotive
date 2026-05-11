import styles from "./ResultsDashboard.module.css";

function fmtMoney(n) {
  if (n == null) return "—";
  return `$${Math.round(n).toLocaleString()}`;
}

function fmtPct(n) {
  if (n == null) return "—";
  return `${n}%`;
}

export default function KPICards({ stats }) {
  const tiles = [
    { label: "Records analyzed", value: stats.total?.toLocaleString() ?? "—" },
    { label: "Flagged rate", value: fmtPct(stats.pct_flagged), sub: `${stats.flagged_count ?? 0} vehicles` },
    { label: "Total inventory value", value: fmtMoney(stats.total_value) },
    { label: "Avg days on lot", value: stats.avg_age != null ? `${stats.avg_age} d` : "—", sub: `median ${stats.median_age ?? "—"} d` },
    { label: "Make diversity (HHI)", value: stats.hhi != null ? stats.hhi.toFixed(2) : "—", sub: stats.hhi != null && stats.hhi < 0.15 ? "diversified" : "concentrated" },
    { label: "Critical-tier records", value: stats.risk_tier_distribution?.Critical ?? 0 },
    { label: "ML-flagged anomalies", value: stats.ml_anomaly_count ?? 0, sub: stats.ml_used ? "active" : "skipped (n<100)" },
    { label: "Carrying cost", value: fmtMoney(stats.carrying_cost_total), sub: `flagged: ${fmtMoney(stats.carrying_cost_flagged)}` },
  ];

  return (
    <div className={styles.kpiGrid}>
      {tiles.map((t) => (
        <div key={t.label} className={styles.kpiTile}>
          <div className={styles.kpiLabel}>{t.label}</div>
          <div className={styles.kpiValue}>{t.value}</div>
          {t.sub && <div className={styles.kpiSub}>{t.sub}</div>}
        </div>
      ))}
    </div>
  );
}
