import { Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar.jsx";
import Footer from "./components/Footer.jsx";
import Home from "./pages/Home.jsx";
import Detect from "./pages/Detect.jsx";
import ReportForm from "./pages/ReportForm.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import ReportDetails from "./pages/ReportDetails.jsx";
import Admin from "./pages/Admin.jsx";
import Login from "./pages/Login.jsx";

export default function App() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/detect" element={<Detect />} />
          <Route path="/report" element={<ReportForm />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/reports/:id" element={<ReportDetails />} />
          <Route path="/admin" element={<Admin />} />
          <Route path="/login" element={<Login />} />
          <Route path="*" element={<p className="py-20 text-center text-lg">Page not found.</p>} />
        </Routes>
      </main>
      <Footer />
    </div>
  );
}
