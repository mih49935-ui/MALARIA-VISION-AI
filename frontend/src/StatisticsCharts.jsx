import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Activity, BarChart3 } from "lucide-react";

const PARASITIZED = "#d56a6a";
const UNINFECTED = "#48a58e";

function ChartTooltip({ active, payload, label, unit = "lượt" }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="statistics-chart-tooltip">
      {label != null && <strong>{label}</strong>}
      {payload.map((item) => (
        <div key={item.dataKey || item.name}>
          <span style={{ background: item.color || item.payload?.fill }} />
          <b>{item.name}</b>
          <em>{item.value} {unit}</em>
        </div>
      ))}
    </div>
  );
}

function ChartCard({ title, subtitle, icon: Icon = BarChart3, wide = false, children }) {
  return (
    <section className={`panel statistics-chart-card ${wide ? "statistics-chart-wide" : ""}`}>
      <div className="panel-heading">
        <div>
          <h3>{title}</h3>
          <p>{subtitle}</p>
        </div>
        <Icon size={21} />
      </div>
      {children}
    </section>
  );
}

export default function StatisticsCharts({ statistics, timeMode }) {
  const total = statistics?.total_analyses || 0;
  const parasitized = statistics?.parasitized || 0;
  const uninfected = statistics?.uninfected || 0;
  const parasitizedRate = statistics?.parasitized_rate || 0;
  const uninfectedRate = statistics?.uninfected_rate || 0;

  const timeLabel = timeMode === "month" ? "tháng" : timeMode === "year" ? "năm" : "ngày";
  const timeSeries = timeMode === "month"
    ? (statistics?.by_month || [])
    : timeMode === "year"
      ? (statistics?.by_year || [])
      : (statistics?.by_day || []);

  const predictionSeries = timeMode === "month"
    ? (statistics?.prediction_by_month || [])
    : timeMode === "year"
      ? (statistics?.prediction_by_year || [])
      : (statistics?.prediction_by_day || []);

  const pieData = [
    { name: "Parasitized", value: parasitized, fill: PARASITIZED },
    { name: "Uninfected", value: uninfected, fill: UNINFECTED },
  ].filter((item) => item.value > 0);

  if (total === 0) return null;

  return (
    <div className="statistics-charts-grid">
      <ChartCard
        title="Tỷ lệ kết quả dự đoán"
        subtitle="Không phải tỷ lệ chẩn đoán mắc bệnh"
        icon={Activity}
      >
        <div className="statistics-donut-wrap">
          <div className="statistics-donut-chart" role="img" aria-label={`${parasitized} Parasitized và ${uninfected} Uninfected`}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={pieData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius="64%"
                  outerRadius="88%"
                  paddingAngle={pieData.length > 1 ? 2 : 0}
                  stroke="transparent"
                >
                  {pieData.map((entry) => <Cell key={entry.name} fill={entry.fill} />)}
                </Pie>
                <Tooltip content={<ChartTooltip unit="lượt" />} />
              </PieChart>
            </ResponsiveContainer>
            <div className="statistics-donut-center">
              <strong>{total}</strong>
              <span>lượt phân tích</span>
            </div>
          </div>
          <div className="statistics-donut-legend">
            <div><i style={{ background: PARASITIZED }} /><span>Parasitized</span><strong>{parasitized} lượt · {parasitizedRate.toFixed(2)}%</strong></div>
            <div><i style={{ background: UNINFECTED }} /><span>Uninfected</span><strong>{uninfected} lượt · {uninfectedRate.toFixed(2)}%</strong></div>
          </div>
        </div>
      </ChartCard>

      <ChartCard title={`Lượt phân tích theo ${timeLabel}`} subtitle="Đơn vị: lượt phân tích thành công">
        {timeSeries.length ? (
          <div className="statistics-rechart-box">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={timeSeries} margin={{ top: 12, right: 8, left: -16, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="period" tickLine={false} axisLine={false} minTickGap={18} />
                <YAxis allowDecimals={false} tickLine={false} axisLine={false} label={{ value: "Lượt", angle: -90, position: "insideLeft" }} />
                <Tooltip content={<ChartTooltip />} />
                <Legend formatter={() => "Số lượt phân tích"} />
                <Bar name="Số lượt phân tích" dataKey="count" fill="#48a58e" radius={[6, 6, 2, 2]} maxBarSize={42} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : <div className="statistics-chart-empty">Không có dữ liệu theo {timeLabel}.</div>}
      </ChartCard>

      <ChartCard title={`Xu hướng theo ${timeLabel}`} subtitle="Đường biểu diễn tổng lượt phân tích theo thời gian" wide>
        {timeSeries.length ? (
          <div className="statistics-rechart-box statistics-rechart-wide">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={timeSeries} margin={{ top: 12, right: 18, left: -16, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="period" tickLine={false} axisLine={false} minTickGap={24} />
                <YAxis allowDecimals={false} tickLine={false} axisLine={false} label={{ value: "Lượt", angle: -90, position: "insideLeft" }} />
                <Tooltip content={<ChartTooltip />} />
                <Legend formatter={() => "Số lượt phân tích"} />
                <Line name="Số lượt phân tích" type="monotone" dataKey="count" stroke="#087e8b" strokeWidth={3} dot={{ r: 3, fill: "#ffffff", strokeWidth: 2 }} activeDot={{ r: 6 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        ) : <div className="statistics-chart-empty">Không có dữ liệu xu hướng theo {timeLabel}.</div>}
      </ChartCard>

      <ChartCard title={`So sánh kết quả theo ${timeLabel}`} subtitle="Parasitized và Uninfected — đơn vị: lượt dự đoán" wide>
        {predictionSeries.length ? (
          <div className="statistics-rechart-box statistics-rechart-wide">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={predictionSeries} margin={{ top: 12, right: 18, left: -16, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="period" tickLine={false} axisLine={false} minTickGap={24} />
                <YAxis allowDecimals={false} tickLine={false} axisLine={false} label={{ value: "Lượt", angle: -90, position: "insideLeft" }} />
                <Tooltip content={<ChartTooltip />} />
                <Legend />
                <Bar name="Parasitized" dataKey="parasitized" fill={PARASITIZED} radius={[5, 5, 2, 2]} maxBarSize={38} />
                <Bar name="Uninfected" dataKey="uninfected" fill={UNINFECTED} radius={[5, 5, 2, 2]} maxBarSize={38} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : <div className="statistics-chart-empty">Không có dữ liệu so sánh theo {timeLabel}.</div>}
      </ChartCard>

      <ChartCard title="Thống kê theo giới tính" subtitle="Số lượt phân tích theo giới tính">
        {statistics?.by_gender?.length ? (
          <div className="statistics-rechart-box">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={statistics.by_gender} margin={{ top: 12, right: 8, left: -16, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="group" tickLine={false} axisLine={false} />
                <YAxis allowDecimals={false} tickLine={false} axisLine={false} />
                <Tooltip content={<ChartTooltip />} />
                <Legend />
                <Bar name="Parasitized" dataKey="parasitized" stackId="gender" fill={PARASITIZED} maxBarSize={42} />
                <Bar name="Uninfected" dataKey="uninfected" stackId="gender" fill={UNINFECTED} maxBarSize={42} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : <div className="statistics-chart-empty">Không có dữ liệu giới tính.</div>}
      </ChartCard>

      <ChartCard title="Thống kê theo nhóm tuổi" subtitle="Số lượt phân tích theo nhóm tuổi">
        {statistics?.by_age_group?.length ? (
          <div className="statistics-rechart-box">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={statistics.by_age_group} margin={{ top: 12, right: 8, left: -16, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="group" tickLine={false} axisLine={false} />
                <YAxis allowDecimals={false} tickLine={false} axisLine={false} />
                <Tooltip content={<ChartTooltip />} />
                <Legend />
                <Bar name="Parasitized" dataKey="parasitized" stackId="age" fill={PARASITIZED} maxBarSize={42} />
                <Bar name="Uninfected" dataKey="uninfected" stackId="age" fill={UNINFECTED} maxBarSize={42} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : <div className="statistics-chart-empty">Không có dữ liệu nhóm tuổi.</div>}
      </ChartCard>
    </div>
  );
}
