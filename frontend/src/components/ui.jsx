export const sevColor = { Low: "bg-sev-low", Medium: "bg-sev-med", High: "bg-sev-high" };

export function SeverityBadge({ level }) {
  if (!level) return <span className="rounded bg-concrete-200 px-2 py-0.5 text-sm text-asphalt-700">Not assessed</span>;
  return <span className={`${sevColor[level]} rounded px-2 py-0.5 text-sm font-semibold text-white`}>{level}</span>;
}

export function StatusBadge({ status }) {
  const c = status === "Resolved" ? "bg-sev-low text-white" : status === "Rejected" ? "bg-concrete-200 text-asphalt-700"
    : status === "Submitted" ? "bg-line text-asphalt-900" : "bg-asphalt-600 text-white";
  return <span className={`${c} rounded px-2 py-0.5 text-sm font-medium`}>{status}</span>;
}

export const ErrorBox = ({ children }) => children ? <div role="alert" className="rounded-md border border-sev-high bg-red-50 p-3 text-sev-high">{children}</div> : null;
export const InfoBox = ({ children }) => children ? <div className="rounded-md border border-line bg-yellow-50 p-3 text-asphalt-800">{children}</div> : null;
export const Spinner = ({ label = "Loading..." }) => <p className="py-8 text-center text-concrete-500" role="status">{label}</p>;

export function Stat({ label, value, tone }) {
  return (
    <div className="panel border-l-4" style={{ borderLeftColor: tone || "#F5B700" }}>
      <p className="font-display text-4xl font-bold">{value ?? "-"}</p>
      <p className="text-sm text-concrete-500">{label}</p>
    </div>
  );
}

export const fmtDate = (s) => new Date(s + (s.endsWith("Z") ? "" : "Z")).toLocaleString();
