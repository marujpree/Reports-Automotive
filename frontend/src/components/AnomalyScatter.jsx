import {
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import styles from "./ResultsDashboard.module.css";

const TIERS = ["Low", "Medium", "High", "Critical"];
const TIER_COLORS = {
  Low: "#16a34a",
  Medium: "#eab308",
  High: "#f97316",
  Critical: "#dc2626",
};

function TooltipBox({ active, payload }) {
  if (!active || !payload?.length) return null;
  const p = payload[0].payload;
  return (
    <div
      style={{
        background: "#fff",
        border: "1px solid #d1d5db",
        borderRadius: 8,
        padding: "8px 12px",
        fontSize: "0.78rem",
        color: "#111827",
        boxShadow: "0 2px 8px rgba(0,0,0,0.08)",
      }}
    >
      <div><strong>{p.MakeName} {p.ModelName}</strong></div>
      <div>VIN: {p.VIN || p.StockNo || "—"}</div>
      <div>Age: {p.Age} days · MSRP: ${Number(p.MSRP).toLocaleString()}</div>
      <div>Risk: {p.RiskScore} ({p.RiskTier})</div>
    </div>
  );
}

export default function AnomalyScatter({ points }) {
  if (!points || points.length === 0) return null;
  const grouped = TIERS.map((tier) => ({
    tier,
    data: points.filter((p) => p.RiskTier === tier),
  }));

  return (
    <div>
      <div className={styles.sectionTitle}>Risk Distribution: MSRP vs Days on Lot</div>
      <div className={styles.panel}>
        <div className={styles.scatterWrap}>
          <ResponsiveContainer width="100%" height="100%">
            <ScatterChart margin={{ top: 12, right: 24, bottom: 32, left: 32 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis
                type="number"
                dataKey="Age"
                name="Days on Lot"
                label={{ value: "Days on Lot", position: "bottom", offset: 12, fill: "#6b7280", fontSize: 12 }}
                tick={{ fontSize: 11, fill: "#6b7280" }}
              />
              <YAxis
                type="number"
                dataKey="MSRP"
                name="MSRP"
                tickFormatter={(v) => `$${Math.round(v / 1000)}k`}
                label={{ value: "MSRP", angle: -90, position: "left", offset: 16, fill: "#6b7280", fontSize: 12 }}
                tick={{ fontSize: 11, fill: "#6b7280" }}
              />
              <Tooltip content={<TooltipBox />} />
              <Legend verticalAlign="top" height={28} />
              {grouped.map(({ tier, data }) =>
                data.length > 0 ? (
                  <Scatter
                    key={tier}
                    name={tier}
                    data={data}
                    fill={TIER_COLORS[tier]}
                    fillOpacity={0.7}
                  />
                ) : null,
              )}
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
