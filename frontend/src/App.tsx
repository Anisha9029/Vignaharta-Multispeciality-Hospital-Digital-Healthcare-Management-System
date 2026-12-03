import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { useAuth } from "./lib/store";

import { LoginPage } from "./pages/Login";
import { RegisterPage } from "./pages/Register";
import { PatientDashboard } from "./pages/patient/PatientDashboard";
import { BookAppointment } from "./pages/patient/BookAppointment";
import { MyRecords } from "./pages/patient/MyRecords";
import { MyBills } from "./pages/patient/MyBills";
import { MyPrescriptions } from "./pages/patient/MyPrescriptions";
import { VitalsTrends } from "./pages/patient/VitalsTrends";
import { DoctorDashboard } from "./pages/doctor/DoctorDashboard";
import { Consultation } from "./pages/doctor/Consultation";
import { MyPatients } from "./pages/doctor/MyPatients";
import { DoctorPatientDetail } from "./pages/doctor/DoctorPatientDetail";
import { NurseDashboard } from "./pages/nurse/NurseDashboard";
import { RecordVitals } from "./pages/nurse/RecordVitals";
import { CareRecords } from "./pages/nurse/CareRecords";
import { NursePatientDetail } from "./pages/nurse/NursePatientDetail";
import { MedicalHistory } from "./pages/patient/MedicalHistory";
import { PharmacyDashboard } from "./pages/pharmacy/PharmacyDashboard";
import { InventoryPage } from "./pages/pharmacy/InventoryPage";
import { AdminDashboard } from "./pages/admin/AdminDashboard";
import { DepartmentsPage } from "./pages/admin/DepartmentsPage";
import { MLAnalysisPage } from "./pages/admin/MLAnalysisPage";
import { NurseScheduling } from "./pages/admin/NurseScheduling";
import { DoctorScheduling } from "./pages/admin/DoctorScheduling";
import { UsersPage } from "./pages/admin/UsersPage";
import { AuditPage } from "./pages/admin/AuditPage";
import { SettingsPage } from "./pages/admin/SettingsPage";
import { AnalyticsPage } from "./pages/analytics/AnalyticsPage";

function RequireAuth({ roles, children }: { roles?: string[]; children: React.ReactNode }) {
  const { session } = useAuth();
  const location = useLocation();
  if (!session) return <Navigate to="/login" state={{ from: location }} replace />;
  if (roles && !roles.includes(session.role)) return <Navigate to="/" replace />;
  return <AppShell>{children}</AppShell>;
}

const HOME_BY_ROLE: Record<string, string> = {
  PATIENT: "/patient",
  DOCTOR: "/doctor",
  NURSE: "/nurse",
  PHARMACIST: "/pharmacy",
  ADMIN: "/admin",
};

function Home() {
  const { session } = useAuth();
  if (!session) return <Navigate to="/login" replace />;
  return <Navigate to={HOME_BY_ROLE[session.role] ?? "/patient"} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/" element={<Home />} />

      {/* Patient */}
      <Route path="/patient" element={<RequireAuth roles={["PATIENT"]}><PatientDashboard /></RequireAuth>} />
      <Route path="/patient/book" element={<RequireAuth roles={["PATIENT"]}><BookAppointment /></RequireAuth>} />
      <Route path="/patient/appointments" element={<RequireAuth roles={["PATIENT"]}><PatientDashboard /></RequireAuth>} />
      <Route path="/patient/records" element={<RequireAuth roles={["PATIENT"]}><MyRecords /></RequireAuth>} />
      <Route path="/patient/prescriptions" element={<RequireAuth roles={["PATIENT"]}><MyPrescriptions /></RequireAuth>} />
      <Route path="/patient/bills" element={<RequireAuth roles={["PATIENT"]}><MyBills /></RequireAuth>} />
      <Route path="/patient/vitals-trends" element={<RequireAuth roles={["PATIENT"]}><VitalsTrends /></RequireAuth>} />
      <Route path="/patient/history" element={<RequireAuth roles={["PATIENT"]}><MedicalHistory /></RequireAuth>} />

      {/* Doctor */}
      <Route path="/doctor" element={<RequireAuth roles={["DOCTOR"]}><DoctorDashboard /></RequireAuth>} />
      <Route path="/doctor/patients" element={<RequireAuth roles={["DOCTOR"]}><MyPatients /></RequireAuth>} />
      <Route path="/doctor/patients/:patientId" element={<RequireAuth roles={["DOCTOR"]}><DoctorPatientDetail /></RequireAuth>} />
      <Route path="/doctor/consult/:appointmentId" element={<RequireAuth roles={["DOCTOR"]}><Consultation /></RequireAuth>} />

      {/* Nurse */}
      <Route path="/nurse" element={<RequireAuth roles={["NURSE"]}><NurseDashboard /></RequireAuth>} />
      <Route path="/nurse/patient/:patientId" element={<RequireAuth roles={["NURSE"]}><NursePatientDetail /></RequireAuth>} />
      <Route path="/nurse/assigned-patients/:patientId" element={<RequireAuth roles={["NURSE"]}><NursePatientDetail /></RequireAuth>} />
      <Route path="/nurse/vitals" element={<RequireAuth roles={["NURSE"]}><RecordVitals /></RequireAuth>} />
      <Route path="/nurse/care-records" element={<RequireAuth roles={["NURSE"]}><CareRecords /></RequireAuth>} />

      {/* Pharmacy */}
      <Route path="/pharmacy" element={<RequireAuth roles={["PHARMACIST", "ADMIN"]}><PharmacyDashboard /></RequireAuth>} />
      <Route path="/pharmacy/inventory" element={<RequireAuth roles={["PHARMACIST", "ADMIN"]}><InventoryPage /></RequireAuth>} />
      <Route path="/pharmacy/alerts" element={<RequireAuth roles={["PHARMACIST", "ADMIN"]}><PharmacyDashboard /></RequireAuth>} />

      {/* Admin */}
      <Route path="/admin" element={<RequireAuth roles={["ADMIN"]}><AdminDashboard /></RequireAuth>} />
      <Route path="/admin/users" element={<RequireAuth roles={["ADMIN"]}><UsersPage /></RequireAuth>} />
      <Route path="/admin/departments" element={<RequireAuth roles={["ADMIN"]}><DepartmentsPage /></RequireAuth>} />
      <Route path="/admin/ml-analysis" element={<RequireAuth roles={["ADMIN"]}><MLAnalysisPage /></RequireAuth>} />
      <Route path="/admin/audit" element={<RequireAuth roles={["ADMIN"]}><AuditPage /></RequireAuth>} />
      <Route path="/admin/settings" element={<RequireAuth roles={["ADMIN"]}><SettingsPage /></RequireAuth>} />
      <Route path="/admin/nurse-scheduling" element={<RequireAuth roles={["ADMIN"]}><NurseScheduling /></RequireAuth>} />
      <Route path="/admin/doctor-scheduling" element={<RequireAuth roles={["ADMIN"]}><DoctorScheduling /></RequireAuth>} />

      {/* Shared */}
      <Route path="/analytics" element={<RequireAuth roles={["ADMIN", "DOCTOR"]}><AnalyticsPage /></RequireAuth>} />

      <Route path="*" element={<Home />} />
    </Routes>
  );
}
