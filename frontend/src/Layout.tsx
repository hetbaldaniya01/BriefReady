import { useState } from "react";
import { Award, FolderKanban, LayoutDashboard, LogOut, Menu, MessageCircle, Plus, Settings, Users, X } from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "./auth";

const NAV = [
  { to: "/app", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/app/projects", label: "My Projects", icon: FolderKanban, end: true },
  { to: "/app/projects/new", label: "New Analysis", icon: Plus, end: true },
  { to: "/app/clarifications", label: "Clarifications", icon: MessageCircle, end: true },
  { to: "/app/shared", label: "Shared With Me", icon: Users, end: true },
  { to: "/app/approved", label: "Approved Briefs", icon: Award, end: true },
  { to: "/app/settings", label: "Settings", icon: Settings, end: true },
];

export default function Layout() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  function logout() {
    signOut();
    navigate("/login");
  }

  return (
    <div className="min-h-screen md:flex">
      <header className="flex items-center justify-between border-b border-gold/30 bg-forest px-4 py-3 text-ivory md:hidden">
        <span className="font-serif text-lg">BriefReady</span>
        <button onClick={() => setOpen((v) => !v)} aria-label="Toggle menu" className="p-1">
          {open ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
        </button>
      </header>

      <aside className={`${open ? "flex" : "hidden"} w-full flex-col bg-forest text-ivory md:sticky md:top-0 md:flex md:h-screen md:w-64 md:shrink-0 md:p-5`}>
        <div className="hidden px-2 pb-6 pt-2 md:block">
          <span className="font-serif text-2xl tracking-wide">BriefReady</span>
          <div className="mt-1 h-px w-12 bg-gold" />
        </div>
        <nav className="space-y-1 p-3 md:p-0">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={() => setOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition ${
                  isActive ? "bg-gold/20 text-ivory" : "text-ivory/80 hover:bg-ivory/10"
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto space-y-3 border-t border-gold/30 p-4 md:p-2">
          <div className="text-xs text-ivory/70">
            <div className="font-medium text-ivory">{user?.name}</div>
            <div className="truncate">{user?.email}</div>
          </div>
          <button onClick={logout} className="flex items-center gap-2 text-sm text-ivory/80 hover:text-gold">
            <LogOut className="h-4 w-4" /> Logout
          </button>
        </div>
      </aside>

      <main className="flex-1 p-4 md:p-8">
        <Outlet />
      </main>
    </div>
  );
}
