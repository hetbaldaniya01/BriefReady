import { Link, Route, Routes } from "react-router-dom";
import Layout from "./Layout";
import { RequireAuth } from "./auth";
import Landing from "./pages/Landing";
import { ForgotPassword, Login, Register, ResetPassword } from "./pages/Auth";
import Dashboard from "./pages/Dashboard";
import ProjectsPage from "./pages/Projects";
import NewProject from "./pages/NewProject";
import ProjectPage from "./pages/project/ProjectPage";
import Clarifications from "./pages/Clarifications";
import { ApprovedBriefs, SharedWithMe } from "./pages/Lists";
import Settings from "./pages/Settings";
import ClientReview from "./pages/ClientReview";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route path="/review/:token" element={<ClientReview />} />
      <Route path="/app" element={<RequireAuth><Layout /></RequireAuth>}>
        <Route index element={<Dashboard />} />
        <Route path="projects" element={<ProjectsPage />} />
        <Route path="projects/new" element={<NewProject />} />
        <Route path="projects/:id" element={<ProjectPage />} />
        <Route path="clarifications" element={<Clarifications />} />
        <Route path="shared" element={<SharedWithMe />} />
        <Route path="approved" element={<ApprovedBriefs />} />
        <Route path="settings" element={<Settings />} />
      </Route>
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}

function NotFound() {
  return (
    <div className="grid min-h-screen place-items-center p-6 text-center">
      <div>
        <h1 className="text-3xl text-forest">Page not found</h1>
        <Link className="mt-4 inline-block text-forest underline" to="/">Back to BriefReady</Link>
      </div>
    </div>
  );
}
