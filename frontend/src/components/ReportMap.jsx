import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { Link } from "react-router-dom";

const color = { Low: "#2F7D5B", Medium: "#B7791F", High: "#C0392B" };

/** points: [{id, lat, lng, severity, road_name}] */
export default function ReportMap({ points, height = 320, zoom }) {
  const pts = points.filter((p) => p.lat != null && p.lng != null);
  if (!pts.length) return <p className="rounded-md bg-concrete-50 p-6 text-center text-concrete-500">No located reports to show on the map yet.</p>;
  const center = [pts.reduce((s, p) => s + p.lat, 0) / pts.length, pts.reduce((s, p) => s + p.lng, 0) / pts.length];
  return (
    <div style={{ height }}>
      <MapContainer center={center} zoom={zoom ?? (pts.length === 1 ? 16 : 11)} scrollWheelZoom={false}>
        <TileLayer attribution="&copy; OpenStreetMap contributors" url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
        {pts.map((p) => (
          <CircleMarker key={p.id} center={[p.lat, p.lng]} radius={9} pathOptions={{ color: "#161A1D", weight: 2, fillColor: color[p.severity] || "#6B767E", fillOpacity: 0.9 }}>
            <Popup><Link to={`/reports/${p.id}`}>#{p.id} {p.road_name}</Link><br />Severity: {p.severity || "not assessed"}</Popup>
          </CircleMarker>
        ))}
      </MapContainer>
    </div>
  );
}
