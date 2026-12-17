import { useEffect, useState } from "react";
import { api, errMsg, fileUrl } from "../services/api";
import { ErrorBox, InfoBox, SeverityBadge } from "../components/ui.jsx";

const MAX_MB = 8;

export default function Detect() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [res, setRes] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => () => preview && URL.revokeObjectURL(preview), [preview]);

  const pick = (f) => {
    setRes(null); setError("");
    if (!f) return;
    if (!/\.(jpe?g|png)$/i.test(f.name) || !/^image\/(jpeg|png)$/.test(f.type)) return setError("Only JPG, JPEG and PNG images are supported.");
    if (f.size > MAX_MB * 1024 * 1024) return setError(`That image is larger than ${MAX_MB} MB. Choose a smaller one.`);
    setFile(f); setPreview(URL.createObjectURL(f));
  };

  const run = async () => {
    setBusy(true); setError(""); setRes(null);
    try {
      const fd = new FormData(); fd.append("file", file);
      setRes((await api.post("/api/detect", fd)).data);
    } catch (e) { setError(errMsg(e)); } finally { setBusy(false); }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-4xl font-bold">Detect potholes in a photo</h1>
      <div className="panel space-y-4">
        <label className="label" htmlFor="img">Road image (JPG or PNG, up to {MAX_MB} MB)</label>
        <input id="img" type="file" accept=".jpg,.jpeg,.png,image/jpeg,image/png" className="input" onChange={(e) => pick(e.target.files[0])} />
        {preview && <img src={preview} alt="Selected road" className="max-h-72 rounded-md" />}
        <button className="btn-primary" disabled={!file || busy} onClick={run}>{busy ? "Analysing..." : "Detect potholes"}</button>
        <ErrorBox>{error}</ErrorBox>
      </div>

      {res && (
        <div className="space-y-4">
          {res.count === 0 ? <InfoBox>No pothole detected in this image (confidence threshold {res.confidence_threshold}). Try a clearer, closer photo taken in daylight.</InfoBox> : (
            <div className="panel flex flex-wrap items-center gap-6">
              <div><p className="font-display text-5xl font-bold">{res.count}</p><p className="text-concrete-500">pothole{res.count > 1 ? "s" : ""} detected</p></div>
              <div><p className="mb-1 text-sm text-concrete-500">Estimated severity</p><SeverityBadge level={res.severity} /></div>
              <div><p className="text-sm text-concrete-500">Mean confidence</p><p className="text-xl font-semibold">{(res.mean_confidence * 100).toFixed(0)}%</p></div>
            </div>
          )}
          <div className="grid gap-4 md:grid-cols-2">
            <figure className="panel"><figcaption className="label">Original</figcaption><img src={fileUrl(res.original_url)} alt="Original" className="w-full rounded" /></figure>
            <figure className="panel"><figcaption className="label">Detections</figcaption><img src={fileUrl(res.annotated_url)} alt="Annotated with detected potholes" className="w-full rounded" /></figure>
          </div>
          {res.count > 0 && (
            <div className="grid gap-4 md:grid-cols-2">
              <div className="panel">
                <h2 className="text-2xl font-semibold">Detections</h2>
                <ul className="mt-2 divide-y divide-concrete-200">
                  {res.detections.map((d, i) => <li key={i} className="flex justify-between py-1.5"><span>{d.label} #{i + 1}</span><span className="font-medium">{(d.confidence * 100).toFixed(1)}%</span></li>)}
                </ul>
                <p className="mt-3 text-sm text-concrete-500">{res.severity_explanation}</p>
              </div>
              <div className="panel">
                <h2 className="text-2xl font-semibold">Suggested next steps</h2>
                <ul className="mt-2 list-disc space-y-1 pl-5">{res.recommendation.suggested_action.split("\n").map((l, i) => <li key={i}>{l.replace(/^- /, "")}</li>)}</ul>
                <p className="mt-3 text-sm text-concrete-500">{res.recommendation.rationale}</p>
              </div>
            </div>
          )}
          <p className="text-sm text-concrete-500">Model: {res.model_version}</p>
        </div>
      )}
    </div>
  );
}
