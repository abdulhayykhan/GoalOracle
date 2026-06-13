"use client";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

interface Team {
  name: string;
  code: string;
  elo_rating: number;
}

interface EloChartsProps {
  teams: Team[];
}

export default function EloCharts({ teams }: EloChartsProps) {
  const sorted = [...teams].sort((a, b) => b.elo_rating - a.elo_rating);
  const top10 = sorted.slice(0, 10).map((t) => ({
    name: t.name,
    elo: Number(t.elo_rating.toFixed(1)),
  }));

  const highest = sorted[0];
  const lowest = sorted[sorted.length - 1];
  const avgElo = sorted.length
    ? (sorted.reduce((sum, t) => sum + t.elo_rating, 0) / sorted.length).toFixed(1)
    : "N/A";
  const spread = sorted.length
    ? (sorted[0].elo_rating - sorted[sorted.length - 1].elo_rating).toFixed(1)
    : "N/A";

  const CustomTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length) {
      return (
        <div
          style={{
            backgroundColor: "#111827",
            border: "1px solid #1f2937",
            borderRadius: "8px",
            padding: "8px 12px",
          }}
        >
          <p style={{ color: "#9ca3af", marginBottom: "4px", fontSize: "12px" }}>
            {payload[0].payload.name}
          </p>
          <p style={{ color: "#10b981", fontFamily: "monospace", fontWeight: "bold" }}>
            {payload[0].value.toFixed(1)}
          </p>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-[#f9fafb]">📈 Statistics</h2>

      {/* Stat Cards Row */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: "Highest Elo", name: highest?.name, value: highest?.elo_rating?.toFixed(1) },
          { label: "Lowest Elo", name: lowest?.name, value: lowest?.elo_rating?.toFixed(1) },
          { label: "Average Elo", name: "WC Teams", value: avgElo },
          { label: "Elo Spread", name: "Max − Min", value: spread },
        ].map((card) => (
          <div
            key={card.label}
            className="bg-[#111827] border border-[#1f2937] rounded-xl p-4"
          >
            <div className="text-[#9ca3af] text-xs font-bold uppercase tracking-wider mb-2">
              {card.label}
            </div>
            <div className="text-[#10b981] font-mono text-xl font-black">{card.value}</div>
            <div className="text-[#9ca3af] text-xs mt-1 truncate">{card.name}</div>
          </div>
        ))}
      </div>

      {/* Horizontal Bar Chart */}
      <div className="bg-[#111827] border border-[#1f2937] rounded-xl p-6">
        <h3 className="text-[#f9fafb] font-bold mb-4">Top 10 WC Teams by Elo Rating</h3>
        <ResponsiveContainer width="100%" height={320}>
          <BarChart
            layout="vertical"
            data={top10}
            margin={{ top: 4, right: 40, left: 10, bottom: 4 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" horizontal={false} />
            <XAxis
              type="number"
              domain={[1400, 2200]}
              tick={{ fill: "#9ca3af", fontSize: 12 }}
              axisLine={{ stroke: "#1f2937" }}
              tickLine={false}
            />
            <YAxis
              type="category"
              dataKey="name"
              width={110}
              tick={{ fill: "#f9fafb", fontSize: 12 }}
              axisLine={{ stroke: "#1f2937" }}
              tickLine={false}
            />
            <Tooltip content={<CustomTooltip />} cursor={{ fill: "rgba(16,185,129,0.05)" }} />
            <Bar dataKey="elo" fill="#10b981" radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
