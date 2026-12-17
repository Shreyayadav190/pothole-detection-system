const STATUSES = ["Submitted", "Under Review", "Scheduled", "In Progress", "Resolved", "Rejected"];

export default function Filters({ value, onChange }) {
  const set = (k) => (e) => onChange({ ...value, [k]: e.target.value });
  return (
    <div className="panel grid gap-3 sm:grid-cols-2 lg:grid-cols-5" role="search" aria-label="Filter reports">
      <div><label className="label" htmlFor="f1">From</label><input id="f1" type="date" className="input" value={value.date_from} onChange={set("date_from")} /></div>
      <div><label className="label" htmlFor="f2">To</label><input id="f2" type="date" className="input" value={value.date_to} onChange={set("date_to")} /></div>
      <div><label className="label" htmlFor="f3">Severity</label>
        <select id="f3" className="input" value={value.severity} onChange={set("severity")}><option value="">All</option>{["Low", "Medium", "High"].map((s) => <option key={s}>{s}</option>)}</select></div>
      <div><label className="label" htmlFor="f4">Status</label>
        <select id="f4" className="input" value={value.status} onChange={set("status")}><option value="">All</option>{STATUSES.map((s) => <option key={s}>{s}</option>)}</select></div>
      <div><label className="label" htmlFor="f5">City</label><input id="f5" className="input" placeholder="e.g. Mumbai" value={value.city} onChange={set("city")} /></div>
    </div>
  );
}
export const emptyFilters = { date_from: "", date_to: "", severity: "", status: "", city: "" };
export const cleanParams = (f) => Object.fromEntries(Object.entries(f).filter(([, v]) => v !== ""));
