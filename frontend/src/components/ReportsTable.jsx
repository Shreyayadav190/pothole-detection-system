import { Link } from "react-router-dom";
import { SeverityBadge, StatusBadge, fmtDate } from "./ui.jsx";

export default function ReportsTable({ items, showPriority }) {
  if (!items.length) return <p className="rounded-md bg-concrete-50 p-6 text-center text-concrete-500">No reports match these filters.</p>;
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[640px] text-left">
        <thead className="border-b border-concrete-200 text-sm text-concrete-500">
          <tr><th className="py-2 pr-3">ID</th><th className="pr-3">Road</th><th className="pr-3">City</th><th className="pr-3">Severity</th>{showPriority && <th className="pr-3">Priority score</th>}<th className="pr-3">Status</th><th>Date</th></tr>
        </thead>
        <tbody className="divide-y divide-concrete-100">
          {items.map((r) => (
            <tr key={r.id} className="hover:bg-concrete-50">
              <td className="py-2 pr-3"><Link className="font-semibold underline" to={`/reports/${r.id}`}>#{r.id}</Link></td>
              <td className="pr-3">{r.road_name}</td><td className="pr-3">{r.city}</td>
              <td className="pr-3"><SeverityBadge level={r.severity} /></td>
              {showPriority && <td className="pr-3">{r.priority_score}{r.priority ? ` (${r.priority})` : ""}</td>}
              <td className="pr-3"><StatusBadge status={r.status} /></td>
              <td className="text-sm text-concrete-500">{fmtDate(r.created_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
