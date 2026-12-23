import { useNavigate } from "react-router-dom";
import { useAuth } from "../auth";
import { Button, Card, PageHeader } from "../ui";

export default function Settings() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();

  function logout() {
    signOut();
    navigate("/login");
  }

  return (
    <div>
      <PageHeader title="Settings" subtitle="Your account details and session." />
      <Card className="max-w-xl space-y-4">
        <div>
          <p className="text-xs uppercase tracking-wide text-charcoal/50">Name</p>
          <p className="text-lg">{user?.name}</p>
        </div>
        <div>
          <p className="text-xs uppercase tracking-wide text-charcoal/50">Email</p>
          <p className="text-lg">{user?.email}</p>
        </div>
        <p className="text-sm text-charcoal/70">
          Your session is kept in this browser. Logging out removes it from this device.
        </p>
        <Button variant="danger" onClick={logout}>Log out</Button>
      </Card>
    </div>
  );
}
