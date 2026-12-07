import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell,
} from "recharts";

const STATUS_COLOR = {
  Present: "#0D9488",
  Absent: "#EF4444",
  Leave: "#F59E0B",
};

const TOOLTIP_STYLE = {
  background: "#ffffff",
  border: "1px solid #E2E8F0",
  borderRadius: "10px",
  color: "#0F172A",
  fontSize: "0.8rem",
};

export default function AttendanceChart({ records }) {
  if (!records || records.length === 0) return null;

  const chartData = [...records]
    .sort((a, b) => a.date.localeCompare(b.date))
    .slice(-30)
    .map((r) => ({
      date: r.date.slice(5),
      value: 1,
      status: r.status,
    }));

  return (
    <div className="px-5 pt-4 pb-2 border-b border-slate-100 dark:border-slate-800">
      <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-2">
        Attendance History (Last 30 entries)
      </div>
      <ResponsiveContainer width="100%" height={96}>
        <BarChart data={chartData} barCategoryGap="20%">
          <XAxis
            dataKey="date"
            stroke="transparent"
            tick={{ fontSize: 10, fill: "#94A3B8" }}
            axisLine={false}
            tickLine={false}
            interval="preserveStartEnd"
          />
          <YAxis hide domain={[0, 1]} allowDecimals={false} />
          <Tooltip
            contentStyle={TOOLTIP_STYLE}
            cursor={{ fill: "rgba(79,70,229,0.05)" }}
            formatter={(_, __, props) => [props.payload.status, "Status"]}
          />
          <Bar dataKey="value" radius={[4, 4, 0, 0]}>
            {chartData.map((entry, i) => (
              <Cell key={i} fill={STATUS_COLOR[entry.status] || "#CBD5E1"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
