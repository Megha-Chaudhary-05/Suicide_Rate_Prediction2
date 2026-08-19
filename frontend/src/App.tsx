import { Route, Routes } from "react-router-dom";
import AppLayout from "@/components/layout/AppLayout";
import Dashboard from "@/pages/Dashboard";
import DataExplorer from "@/pages/DataExplorer";
import Predictor from "@/pages/Predictor";
import Causes from "@/pages/Causes";
import About from "@/pages/About";

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/explorer" element={<DataExplorer />} />
        <Route path="/causes" element={<Causes />} />
        <Route path="/predict" element={<Predictor />} />
        <Route path="/about" element={<About />} />
        <Route path="*" element={<Dashboard />} />
      </Route>
    </Routes>
  );
}
