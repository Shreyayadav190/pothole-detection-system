import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api";
import { Stat } from "../components/ui.jsx";

const steps = [
  ["Photograph the road", "Take a clear photo of the pothole, or upload one you already have."],
  ["Get an AI check", "A YOLO model marks each pothole and estimates how severe it looks."],
  ["Report it with details", "Add the street, location and what happened. The complaint is scanned for safety risks."],
  ["Track the repair", "Road staff review the ranking, update the status and record notes."],
];
const features = [
  ["Pothole detection", "Bounding boxes and confidence scores from a model you train on real road images."],
  ["Estimated severity", "Low, Medium or High from visual evidence, with the reasoning shown. Staff can correct it."],
  ["Complaint reading", "Sentiment plus explicit risk cues such as schools, injuries and traffic."],
  ["Repair guidance", "Inspection-first suggestions that always defer to the responsible engineer."],
  ["Live dashboard", "Counts, trends, map and filters computed from real reports."],
  ["Admin workflow", "Review, re-rate, prioritise, update status and export CSV."],
];

export default function Home() {
  const [s, setS] = useState(null);
  useEffect(() => { api.get("/api/dashboard/stats").then((r) => setS(r.data)).catch(() => setS(null)); }, []);
  return (
    <div className="space-y-14">
      <section className="rounded-xl bg-asphalt-800 p-8 text-white md:p-14">
        <h1 className="max-w-2xl text-5xl font-bold leading-tight md:text-6xl">Find the pothole. Rank the risk. Plan the repair.</h1>
        <p className="mt-4 max-w-xl text-lg text-concrete-200">Upload a road photo and a trained detector marks the potholes. Citizen complaints are scored so the most dangerous reports reach a road engineer first.</p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link to="/detect" className="btn-primary">Upload an image</Link>
          <Link to="/report" className="btn-ghost">Report a pothole</Link>
        </div>
        <div className="mt-10 h-2 rounded bg-asphalt-600" aria-hidden="true" style={{ backgroundImage: "repeating-linear-gradient(90deg,#F5B700 0 40px,transparent 40px 70px)" }} />
      </section>

      <section aria-label="Project statistics" className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <Stat label="Reports received" value={s?.total_reports} />
        <Stat label="Potholes found by AI" value={s?.ai_detected_reports} />
        <Stat label="Open reports" value={s?.open_reports} tone="#B7791F" />
        <Stat label="Resolved" value={s?.resolved_reports} tone="#2F7D5B" />
      </section>

      <section>
        <h2 className="mb-5 text-3xl font-bold">How it works</h2>
        <ol className="grid gap-4 md:grid-cols-4">
          {steps.map(([t, d], i) => (
            <li key={t} className="panel">
              <span className="font-display text-3xl font-bold text-line-dark">{i + 1}</span>
              <h3 className="mt-1 text-xl font-semibold">{t}</h3>
              <p className="mt-1 text-concrete-500">{d}</p>
            </li>
          ))}
        </ol>
      </section>

      <section>
        <h2 className="mb-5 text-3xl font-bold">What it does</h2>
        <div className="grid gap-4 md:grid-cols-3">
          {features.map(([t, d]) => (
            <div key={t} className="panel"><h3 className="text-xl font-semibold">{t}</h3><p className="mt-1 text-concrete-500">{d}</p></div>
          ))}
        </div>
      </section>
    </div>
  );
}
