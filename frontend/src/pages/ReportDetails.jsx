import { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api, errMsg, fileUrl } from "../services/api";
import { useAuth } from "../services/auth.jsx";
import ReportMap from "../components/ReportMap.jsx";
import { ErrorBox, InfoBox, SeverityBadge, Spinner, StatusBadge, fmtDate } from "../components/ui.jsx";

const STATUSES = ["Submitted", "Under Review", "Scheduled", "In Progress", "Resolved", "Rejected"];
const urgencyTone = { Normal: "bg-concrete-200", Elevated: "bg-line", Urgent: "bg-sev-high text-white" };

export default function ReportDetails() {
  const { id } = useParams();
  const { isAdmin } = useAuth();
  const [r, setR] = useState(null);
  const [error, setError] = useState("");
  const load = useCallback(() => api.get(`/api/reports/${id}`).then((x) => setR(x.data)).catch((e) => setError(errMsg(e))), [id]);
  useEffect(() => { load(); }, [load, isAdmin]);

  if (error && !r) return <ErrorBox>{error}</ErrorBox>;
  if (!r) return <Spinner />;
  const a = r.analysis, d = r.detection;
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-4xl font-bold">Report #{r.id}: {r.road_name}</h1>
        <StatusBadge status={r.status} /><SeverityBadge level={r.severity} />
      </div>
      <p className="text-concrete-500">{r.city} - {fmtDate(r.created_at)}{r.reporter_name ? ` - reported by ${r.reporter_name}` : ""}</p>

      <div className="grid gap-4 md:grid-cols-2">
        <figure className="panel"><figcaption className="label">Uploaded photo</figcaption><img className="w-full rounded" src={fileUrl(r.image_url)} alt="Reported pothole" /></figure>
        <figure className="panel"><figcaption className="label">AI detection</figcaption>
          {r.annotated_url ? <img className="w-full rounded" src={fileUrl(r.annotated_url)} alt="Annotated detections" /> : <InfoBox>Image analysis was not available when this report was filed.</InfoBox>}</figure>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <section className="panel space-y-2">
          <h2 className="text-2xl font-semibold">AI result</h2>
          {d ? (<>
            <p>Potholes detected: <strong>{d.count}</strong>{d.mean_confidence != null && <> - mean confidence <strong>{(d.mean_confidence * 100).toFixed(0)}%</strong></>}</p>
            <p>AI estimated severity: <SeverityBadge level={r.ai_severity} />{r.admin_severity && <> - corrected by staff to <SeverityBadge level={r.admin_severity} /></>}</p>
            <p className="text-sm text-concrete-500">{d.severity_explanation}</p>
            <p className="text-xs text-concrete-500">Model {d.model_version}</p>
          </>) : <p className="text-concrete-500">No AI detection stored for this report.</p>}
        </section>
        <section className="panel space-y-2">
          <h2 className="text-2xl font-semibold">Complaint analysis</h2>
          <p className="rounded bg-concrete-50 p-3 italic">"{r.description}"</p>
          {a && (<>
            <p>Sentiment: <strong>{a.sentiment}</strong> - Urgency: <span className={`${urgencyTone[a.urgency]} rounded px-2 py-0.5 text-sm font-semibold`}>{a.urgency}</span></p>
            {a.risk_indicators.length > 0 && <ul className="list-disc pl-5">{a.risk_indicators.map((x) => <li key={x.key}>{x.label} <span className="text-sm text-concrete-500">({x.keywords.join(", ")})</span></li>)}</ul>}
            <p className="text-sm text-concrete-500">{a.explanation}</p>
          </>)}
          <p>Priority score: <strong>{r.priority_score}</strong>{r.admin_priority && <> - set by staff: <strong>{r.admin_priority}</strong></>}</p>
          {r.priority_breakdown && <p className="text-sm text-concrete-500">Severity {r.priority_breakdown.visual_severity_points} + risk cues {r.priority_breakdown.risk_indicator_points} + negative tone {r.priority_breakdown.negative_tone_points}</p>}
        </section>
      </div>

      {r.recommendation && (
        <section className="panel">
          <h2 className="text-2xl font-semibold">Recommended next steps</h2>
          <ul className="mt-2 list-disc space-y-1 pl-5">{r.recommendation.suggested_action.split("\n").map((l, i) => <li key={i}>{l.replace(/^- /, "")}</li>)}</ul>
          <p className="mt-3 text-sm text-concrete-500"><strong>Why:</strong> {r.recommendation.rationale}</p>
          <p className="mt-1 text-sm">Review status: {r.recommendation.review_status}</p>
        </section>
      )}

      <section className="panel"><h2 className="mb-2 text-2xl font-semibold">Location</h2>
        <ReportMap points={[{ id: r.id, lat: r.latitude, lng: r.longitude, severity: r.severity, road_name: r.road_name }]} height={280} /></section>

      <section className="panel"><h2 className="mb-2 text-2xl font-semibold">History</h2>
        <ol className="space-y-2">{r.history.map((h, i) => (
          <li key={i} className="border-l-4 border-line pl-3"><p className="font-medium">{h.previous_status ? `${h.previous_status} to ${h.new_status}` : h.new_status}</p>
            <p className="text-sm text-concrete-500">{fmtDate(h.timestamp)} - {h.updated_by}{h.notes ? ` - ${h.notes}` : ""}</p></li>))}</ol></section>

      {isAdmin && <AdminPanel r={r} onChange={setR} />}
      <FeedbackForm id={r.id} />
      {isAdmin && r.feedback?.length > 0 && (
        <section className="panel"><h2 className="mb-2 text-2xl font-semibold">Citizen feedback</h2>
          <ul className="divide-y divide-concrete-100">{r.feedback.map((f, i) => <li key={i} className="py-2"><strong>{f.rating}/5</strong> {f.name && `- ${f.name}`}<p className="text-sm">{f.comment}</p></li>)}</ul></section>)}
    </div>
  );
}

function AdminPanel({ r, onChange }) {
  const [status, setStatus] = useState(r.status);
  const [sev, setSev] = useState(r.admin_severity || "");
  const [prio, setPrio] = useState(r.admin_priority || "");
  const [notes, setNotes] = useState(r.admin_notes || "");
  const [msg, setMsg] = useState(""); const [error, setError] = useState("");

  const run = async (fn) => { setMsg(""); setError(""); try { onChange((await fn()).data); setMsg("Saved."); } catch (e) { setError(errMsg(e)); } };
  return (
    <section className="panel space-y-4 border-2 border-line">
      <h2 className="text-2xl font-semibold">Administrator actions</h2>
      <p className="text-sm text-concrete-500">Contact: {r.contact || "not provided"}</p>
      <div className="grid gap-3 md:grid-cols-3">
        <div><label className="label" htmlFor="as">Severity (overrides AI)</label><select id="as" className="input" value={sev} onChange={(e) => setSev(e.target.value)}><option value="">Keep AI estimate</option>{["Low", "Medium", "High"].map((x) => <option key={x}>{x}</option>)}</select></div>
        <div><label className="label" htmlFor="ap">Repair priority</label><select id="ap" className="input" value={prio} onChange={(e) => setPrio(e.target.value)}><option value="">Not set</option>{["Low", "Medium", "High", "Critical"].map((x) => <option key={x}>{x}</option>)}</select></div>
        <div><label className="label" htmlFor="at">Status</label><select id="at" className="input" value={status} onChange={(e) => setStatus(e.target.value)}>{STATUSES.map((x) => <option key={x}>{x}</option>)}</select></div>
      </div>
      <div><label className="label" htmlFor="an">Repair notes</label><textarea id="an" rows={3} className="input" value={notes} onChange={(e) => setNotes(e.target.value)} /></div>
      <div className="flex flex-wrap gap-3">
        <button className="btn-dark" onClick={() => run(() => api.patch(`/api/reports/${r.id}/review`, { severity: sev || null, priority: prio || null, notes }))}>Save review</button>
        <button className="btn-primary" onClick={() => run(() => api.patch(`/api/reports/${r.id}/status`, { status, notes: notes || null }))}>Update status</button>
        <button className="btn-ghost" onClick={() => { setStatus("Resolved"); run(() => api.patch(`/api/reports/${r.id}/status`, { status: "Resolved", notes: notes || "Marked resolved" })); }}>Mark resolved</button>
      </div>
      {msg && <p className="text-sev-low">{msg}</p>}<ErrorBox>{error}</ErrorBox>
    </section>
  );
}

function FeedbackForm({ id }) {
  const [rating, setRating] = useState(5); const [comment, setComment] = useState(""); const [name, setName] = useState("");
  const [done, setDone] = useState(false); const [error, setError] = useState("");
  const send = async (e) => { e.preventDefault(); setError(""); try { await api.post(`/api/reports/${id}/feedback`, { rating: Number(rating), comment: comment || null, name: name || null }); setDone(true); } catch (x) { setError(errMsg(x)); } };
  if (done) return <InfoBox>Thanks for your feedback.</InfoBox>;
  return (
    <form onSubmit={send} className="panel space-y-3">
      <h2 className="text-2xl font-semibold">Leave feedback on this report</h2>
      <div className="grid gap-3 md:grid-cols-3">
        <div><label className="label" htmlFor="fr">Rating</label><select id="fr" className="input" value={rating} onChange={(e) => setRating(e.target.value)}>{[5, 4, 3, 2, 1].map((n) => <option key={n}>{n}</option>)}</select></div>
        <div className="md:col-span-2"><label className="label" htmlFor="fn">Name (optional)</label><input id="fn" className="input" value={name} onChange={(e) => setName(e.target.value)} /></div>
      </div>
      <div><label className="label" htmlFor="fc">Comment</label><textarea id="fc" rows={2} className="input" value={comment} onChange={(e) => setComment(e.target.value)} /></div>
      <ErrorBox>{error}</ErrorBox><button className="btn-dark">Send feedback</button>
    </form>
  );
}
