import AnomalyScatter from "./AnomalyScatter.jsx";
import FaultAlerts from "./FaultAlerts.jsx";
import KPICards from "./KPICards.jsx";
import RiskScoreTable from "./RiskScoreTable.jsx";
import styles from "./ResultsDashboard.module.css";

function healthColor(score) {
  if (score >= 80) return "#16a34a";
  if (score >= 60) return "#eab308";
  if (score >= 40) return "#f97316";
  return "#dc2626";
}

export default function ResultsDashboard({ stats, children }) {
  if (!stats) return null;
  const health = stats.health || { score: 0, label: "Unknown" };

  return (
    <div className={styles.dashboard}>
      <div
        className={styles.healthBanner}
        style={{ background: healthColor(health.score) }}
      >
        <div className={styles.healthScore}>{health.score}</div>
        <div>
          <div className={styles.healthLabel}>
            Inventory Health: {health.label}
          </div>
          <div className={styles.healthCaption}>
            Composite 0–100 score across flagged rate, aging, risk tiers,
            ML anomalies, and pricing dispersion.
          </div>
          <div style={{ marginTop: 8 }}>
            <span
              className={`${styles.mlBadge} ${stats.ml_used ? styles.mlBadgeActive : ""}`}
            >
              {stats.ml_used
                ? `ML active · ${stats.ml_anomaly_count} anomalies`
                : `ML skipped (${stats.ml_skip_reason || "n<100"})`}
            </span>
          </div>
        </div>
      </div>

      <KPICards stats={stats} />

      <FaultAlerts faultRateByClass={stats.fault_rate_by_class} />

      <AnomalyScatter points={stats.scatter_points} />

      <RiskScoreTable rows={stats.top_risk} />

      {children && <div className={styles.actions}>{children}</div>}
    </div>
  );
}
