export default function Footer() {
  return (
    <footer className="bg-asphalt-900 text-concrete-200">
      <div className="mx-auto grid max-w-6xl gap-4 px-4 py-8 text-sm md:grid-cols-2">
        <div>
          <p className="font-display text-xl text-white">RoadWatch AI</p>
          <p className="mt-1 max-w-md">A college project that detects potholes in photos, ranks citizen complaints for review, and suggests inspection steps. Results are decision support, not engineering assessments.</p>
        </div>
        <div className="md:text-right">
          <p>Contact: roadwatch.project@example.com</p>
          <p className="mt-1">Detection model: YOLO (Ultralytics). Dataset: see backend/DATASET.md</p>
        </div>
      </div>
    </footer>
  );
}
