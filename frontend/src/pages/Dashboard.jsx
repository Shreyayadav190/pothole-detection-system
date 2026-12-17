import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, errMsg } from "../services/api";
import Filters, { cleanParams, emptyFilters } from "../components/Filters.jsx";
import ReportMap from "../components/ReportMap.jsx";
import ReportsTable from "../components/ReportsTable.jsx";
import { ErrorBox, Spinner, Stat } from "../components/ui.jsx";

const PALETTE = ["#F5B700", "#3B444A", "#2F7D5B", "#B7791F", "#C0392B", "#9AA5AD"];
const SEV = { Low: "#2F7D5B", Medium: "#B7791F", High: "#C0392B", Unassessed: "#9AA5AD" };

export default function Dashboard() {
  const [filters, setFilters] = useState(emptyFilters);
  const [s, setS] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const t = setTimeout(() => {
      api.get("/api/dashboard/stats", { params: cleanParams(filters) }).then((r) => { setS(r.data); setError(""); }).catch((e) => setError(errMsg(e)));
    }, 250);
    return () => clearTimeout(t);
  }, [filters]);

  const sevData = s ? Object.entries(s.severity).map(([name, value]) => ({ name, value })) : [];
  return (
    <div className="space-y-6">
      <h1 className="text-4xl font-bold">Dashboard</h1>
      <Filters value={filters} onChange={setFilters} />
      <ErrorBox>{error}</ErrorBox>
      {!s ? <Spinner /> : (
        <>
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            <Stat label="Total reports" value={s.total_reports} />
            <Stat label="Potholes found by AI" value={s.ai_detected_reports} />
            <Stat label="Open" value={s.open_reports} tone="#B7791F" />
            <Stat label="Resolved" value={s.resolved_reports} tone="#2F7D5B" />
            <Stat label="Low severity" value={s.severity.Low} tone={SEV.Low} />
            <Stat label="Medium severity" value={s.severity.Medium} tone={SEV.Medium} />
            <Stat label="High severity" value={s.severity.High} tone={SEV.High} />
            <Stat label="Reviewed by staff" value={s.reviewed_by_admin} tone="#3B444A" />
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="panel"><h2 className="mb-2 text-xl font-semibold">Reports over time</h2>
              <div style={{ height: 240 }}><ResponsiveContainer><LineChart data={s.over_time}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="date" /><YAxis allowDecimals={false} /><Tooltip /><Line dataKey="reports" stroke="#161A1D" strokeWidth={2} dot /></LineChart></ResponsiveContainer></div></div>
            <div className="panel"><h2 className="mb-2 text-xl font-semibold">Reports by city</h2>
              <div style={{ height: 240 }}><ResponsiveContainer><BarChart data={s.by_city}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="name" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="value" name="Reports" fill="#F5B700" /></BarChart></ResponsiveContainer></div></div>
            <div className="panel"><h2 className="mb-2 text-xl font-semibold">Severity</h2>
              <div style={{ height: 240 }}><ResponsiveContainer><BarChart data={sevData}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="name" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="value" name="Reports">{sevData.map((d) => <Cell key={d.name} fill={SEV[d.name]} />)}</Bar></BarChart></ResponsiveContainer></div></div>
            <div className="panel"><h2 className="mb-2 text-xl font-semibold">Repair status</h2>
              <div style={{ height: 240 }}><ResponsiveContainer><PieChart><Pie data={s.by_status.filter((x) => x.value > 0)} dataKey="value" nameKey="name" outerRadius={85}>{s.by_status.map((_, i) => <Cell key={i} fill={PALETTE[i % PALETTE.length]} />)}</Pie><Tooltip /><Legend /></PieChart></ResponsiveContainer></div></div>
          </div>
          <div className="panel"><h2 className="mb-3 text-xl font-semibold">Map</h2><ReportMap points={s.map_points.map((p) => ({ ...p }))} height={360} /></div>
          <div className="panel"><h2 className="mb-3 text-xl font-semibold">Recent reports</h2><ReportsTable items={s.recent} /></div>
        </>
      )}
    </div>
  );
}
