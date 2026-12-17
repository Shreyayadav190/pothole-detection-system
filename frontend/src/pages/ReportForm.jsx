import { useState } from "react";
import { Link } from "react-router-dom";
import { api, errMsg } from "../services/api";
import { ErrorBox, InfoBox } from "../components/ui.jsx";

const conditions = [["unknown", "Not sure"], ["dry", "Dry"], ["wet", "Wet"], ["waterlogged", "Water collected in the pothole"], ["damaged_edges", "Road edges are breaking"]];
const empty = { reporter_name: "", road_name: "", city: "", latitude: "", longitude: "", description: "", road_condition: "unknown", contact: "" };

export default function ReportForm() {
  const [f, setF] = useState(empty);
  const [image, setImage] = useState(null);
  const [errs, setErrs] = useState({});
  const [error, setError] = useState("");
  const [done, setDone] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  const locate = () => navigator.geolocation?.getCurrentPosition(
    (p) => setF((x) => ({ ...x, latitude: p.coords.latitude.toFixed(6), longitude: p.coords.longitude.toFixed(6) })),
    () => setError("Could not read your location. Enter the coordinates manually or leave them blank."));

  const validate = () => {
    const e = {};
    if (f.road_name.trim().length < 2) e.road_name = "Enter the road or street name.";
    if (f.city.trim().length < 2) e.city = "Enter the city.";
    if (f.description.trim().length < 5) e.description = "Describe the problem in at least a few words.";
    if (!image) e.image = "Attach a photo of the pothole.";
    else if (!/\.(jpe?g|png)$/i.test(image.name)) e.image = "Only JPG, JPEG and PNG images are supported.";
    else if (image.size > 8 * 1024 * 1024) e.image = "The image is larger than 8 MB.";
    if ((f.latitude === "") !== (f.longitude === "")) e.latitude = "Provide both latitude and longitude, or neither.";
    if (f.latitude !== "" && (isNaN(f.latitude) || Math.abs(f.latitude) > 90)) e.latitude = "Latitude must be between -90 and 90.";
    if (f.longitude !== "" && (isNaN(f.longitude) || Math.abs(f.longitude) > 180)) e.longitude = "Longitude must be between -180 and 180.";
    return e;
  };

  const submit = async (ev) => {
    ev.preventDefault(); setError("");
    const e = validate(); setErrs(e);
    if (Object.keys(e).length) return;
    setBusy(true);
    try {
      const fd = new FormData();
      Object.entries(f).forEach(([k, v]) => v !== "" && fd.append(k, v));
      fd.append("image", image);
      setDone((await api.post("/api/reports", fd)).data);
    } catch (x) { setError(errMsg(x)); } finally { setBusy(false); }
  };

  if (done) return (
    <div className="panel mx-auto max-w-xl space-y-3">
      <h1 className="text-3xl font-bold">Report #{done.id} submitted</h1>
      <p>Thank you. Road staff will review it. Status: <strong>{done.status}</strong>.</p>
      <InfoBox>{done.warning}</InfoBox>
      <div className="flex gap-3"><Link className="btn-primary" to={`/reports/${done.id}`}>View report</Link><button className="btn-ghost" onClick={() => { setDone(null); setF(empty); setImage(null); }}>Report another</button></div>
    </div>
  );

  const Err = ({ k }) => errs[k] ? <p className="mt-1 text-sm text-sev-high">{errs[k]}</p> : null;
  return (
    <form onSubmit={submit} className="mx-auto max-w-2xl space-y-4" noValidate>
      <h1 className="text-4xl font-bold">Report a pothole</h1>
      <div className="panel grid gap-4 md:grid-cols-2">
        <div><label className="label" htmlFor="rn">Your name (optional)</label><input id="rn" className="input" value={f.reporter_name} onChange={set("reporter_name")} /></div>
        <div><label className="label" htmlFor="ct">Contact (optional)</label><input id="ct" className="input" placeholder="Phone or email" value={f.contact} onChange={set("contact")} /></div>
        <div><label className="label" htmlFor="rd">Road or street name *</label><input id="rd" className="input" value={f.road_name} onChange={set("road_name")} /><Err k="road_name" /></div>
        <div><label className="label" htmlFor="cy">City *</label><input id="cy" className="input" value={f.city} onChange={set("city")} /><Err k="city" /></div>
        <div><label className="label" htmlFor="la">Latitude</label><input id="la" className="input" inputMode="decimal" value={f.latitude} onChange={set("latitude")} /></div>
        <div><label className="label" htmlFor="lo">Longitude</label><input id="lo" className="input" inputMode="decimal" value={f.longitude} onChange={set("longitude")} /></div>
        <div className="md:col-span-2"><button type="button" className="btn-ghost" onClick={locate}>Use my current location</button><Err k="latitude" /></div>
        <div className="md:col-span-2"><label className="label" htmlFor="rc">Road condition</label>
          <select id="rc" className="input" value={f.road_condition} onChange={set("road_condition")}>{conditions.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></div>
        <div className="md:col-span-2"><label className="label" htmlFor="ds">What is the problem? *</label>
          <textarea id="ds" rows={4} className="input" placeholder="Where exactly is it, who is affected, has anything happened?" value={f.description} onChange={set("description")} /><Err k="description" /></div>
        <div className="md:col-span-2"><label className="label" htmlFor="im">Photo of the pothole *</label>
          <input id="im" type="file" accept=".jpg,.jpeg,.png,image/jpeg,image/png" className="input" onChange={(e) => setImage(e.target.files[0] || null)} /><Err k="image" /></div>
      </div>
      <ErrorBox>{error}</ErrorBox>
      <button className="btn-primary" disabled={busy}>{busy ? "Submitting..." : "Submit report"}</button>
    </form>
  );
}
