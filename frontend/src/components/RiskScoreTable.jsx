import styles from "./ResultsDashboard.module.css";

const TIER_COLORS = {
  Low: "#16a34a",
  Medium: "#eab308",
  High: "#f97316",
  Critical: "#dc2626",
};

function TierBadge({ tier }) {
  if (!tier) return null;
  return (
    <span
      className={styles.tierBadge}
      style={{ background: TIER_COLORS[tier] || "#6b7280" }}
    >
      {tier}
    </span>
  );
}

export default function RiskScoreTable({ rows }) {
  if (!rows || rows.length === 0) return null;
  return (
    <div>
      <div className={styles.sectionTitle}>Top 10 Highest-Risk Vehicles</div>
      <div className={styles.panel}>
        <table className={styles.riskTable}>
          <thead>
            <tr>
              <th>#</th>
              <th>Stock</th>
              <th>Vehicle</th>
              <th>Age</th>
              <th>MSRP</th>
              <th>Risk</th>
              <th>Tier</th>
              <th>Faults</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={r.VIN || r.StockNo || i}>
                <td>{i + 1}</td>
                <td>{r.StockNo ?? "—"}</td>
                <td>
                  {r.Year ? `${r.Year} ` : ""}
                  {r.MakeName} {r.ModelName}
                </td>
                <td>{r.Age != null ? `${r.Age} d` : "—"}</td>
                <td>{r.MSRP != null ? `$${Math.round(r.MSRP).toLocaleString()}` : "—"}</td>
                <td><strong>{r.RiskScore}</strong></td>
                <td><TierBadge tier={r.RiskTier} /></td>
                <td style={{ color: "#4b5563", fontSize: "0.78rem" }}>
                  {r.FaultReasons || "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
