import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, errMsg } from "../services/api";
import { useAuth } from "../services/auth.jsx";
import Filters, { cleanParams, emptyFilters } from "../components/Filters.jsx";
import ReportsTable from "../components/ReportsTable.jsx";
import { ErrorBox, Spinner } from "../components/ui.jsx";

export default function Admin() {
  const { isAdmin, ready } = useAuth();
  const [filters, setFilters] = useState(emptyFilters);
  const [sort, setSort] = useState("priority");
  const [page, setPage] = useState(1);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => { setPage(1); }, [filters, sort]);
  useEffect(() => {
    if (!isAdmin) return;
    api.get("/api/reports", { params: { ...cleanParams(filters), sort, page, page_size: 15 } })
      .then((r) => { setData(r.data); setError(""); }).catch((e) => setError(errMsg(e)));
  }, [filters, sort, page, isAdmin]);

  const exportCsv = async () => {
    try {
      const r = await api.get("/api/reports/export/csv", { params: cleanParams(filters), responseType: "blob" });
      const url = URL.createObjectURL(r.data);
      const a = Object.assign(document.createElement("a"), { href: url, download: "pothole_reports.csv" });
      a.click(); URL.revokeObjectURL(url);
    } catch (e) { setError(errMsg(e)); }
  };

  if (!ready) return <Spinner />;
  if (!isAdmin) return <div className="panel mx-auto max-w-md text-center"><h1 className="text-2xl font-bold">Administrators only</h1><p className="mt-2">Log in with an administrator account to review reports.</p><Link to="/login" className="btn-primary mt-4">Log in</Link></div>;

  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="text-4xl font-bold">Review queue</h1>
        <div className="flex items-end gap-3">
          <div><label className="label" htmlFor="so">Sort</label><select id="so" className="input" value={sort} onChange={(e) => setSort(e.target.value)}><option value="priority">Highest priority score</option><option value="newest">Newest</option></select></div>
          <button className="btn-dark" onClick={exportCsv}>Export CSV</button>
        </div>
      </div>
      <Filters value={filters} onChange={setFilters} />
      <ErrorBox>{error}</ErrorBox>
      <div className="panel">
        {!data ? <Spinner /> : <ReportsTable items={data.items} showPriority />}
        <div className="mt-4 flex items-center justify-between text-sm">
          <span>{data?.total ?? 0} reports</span>
          <div className="flex items-center gap-2">
            <button className="btn-ghost !py-1" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
            <span>Page {page} of {pages}</span>
            <button className="btn-ghost !py-1" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
          </div>
        </div>
      </div>
      <p className="text-sm text-concrete-500">The priority score ranks reports for human review. It combines estimated visual severity and explicit risk cues in the complaint; open a report to see the breakdown.</p>
    </div>
  );
}
