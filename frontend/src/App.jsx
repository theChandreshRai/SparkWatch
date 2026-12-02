import { useEffect, useState } from "react";
import { Navigate, Route, Routes, useNavigate } from "react-router";
import { apiRequest } from "./api/client";
import { useAuth } from "./auth/AuthProvider";

function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  if (user) return <Navigate to="/" replace />;

  async function submit(event) {
    event.preventDefault();
    setError("");
    try {
      await login(email, password);
      navigate("/", { replace: true });
    } catch (reason) {
      setError(reason.message);
    }
  }

  return (
    <main className="mx-auto mt-20 max-w-sm rounded-xl bg-white p-8 shadow">
      <h1 className="mb-2 text-2xl font-bold">SparkWatch</h1>
      <p className="mb-6 text-sm text-slate-600">Sign in with a local demo account.</p>
      <form onSubmit={submit} className="space-y-4">
        <label className="block text-sm">Email
          <input className="mt-1 w-full rounded border p-2" type="email" required value={email} onChange={(event) => setEmail(event.target.value)} />
        </label>
        <label className="block text-sm">Password
          <input className="mt-1 w-full rounded border p-2" type="password" required value={password} onChange={(event) => setPassword(event.target.value)} />
        </label>
        {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
        <button className="w-full rounded bg-emerald-700 px-4 py-2 font-medium text-white" type="submit">Sign in</button>
      </form>
    </main>
  );
}

function DashboardStarter() {
  const { user, logout } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      apiRequest("/api/v1/buildings"),
      apiRequest("/api/v1/dashboard/summary"),
    ])
      .then(([buildings, summary]) => setData({ buildings, summary }))
      .catch((reason) => setError(reason.message));
  }, []);

  return (
    <main className="mx-auto max-w-4xl p-8">
      <header className="mb-8 flex items-center justify-between">
        <div><h1 className="text-3xl font-bold">SparkWatch</h1><p className="text-slate-600">Signed in as {user.name} ({user.role})</p></div>
        <button className="rounded border px-4 py-2" onClick={logout}>Sign out</button>
      </header>
      {error && <p role="alert" className="rounded bg-red-50 p-4 text-red-700">{error}</p>}
      {!data && !error && <p>Loading dashboard…</p>}
      {data && <section className="grid gap-4 sm:grid-cols-3">
        <div className="rounded bg-white p-5 shadow"><p className="text-sm text-slate-600">Electricity</p><strong className="text-2xl">{data.summary.electricity_kwh} kWh</strong></div>
        <div className="rounded bg-white p-5 shadow"><p className="text-sm text-slate-600">Water</p><strong className="text-2xl">{data.summary.water_litres} L</strong></div>
        <div className="rounded bg-white p-5 shadow"><p className="text-sm text-slate-600">Meters</p><strong className="text-2xl">{data.summary.meter_count}</strong></div>
        <div className="rounded bg-white p-5 shadow sm:col-span-3"><p className="text-sm text-slate-600">Buildings in your scope</p><p>{data.buildings.map((building) => building.name).join(", ") || "None yet"}</p></div>
      </section>}
      <p className="mt-8 text-sm text-slate-500">Dashboard pages and charts will be added by the frontend contributor.</p>
    </main>
  );
}

function ProtectedDashboard() {
  const { user, loading } = useAuth();
  if (loading) return <p className="p-8">Checking your login…</p>;
  return user ? <DashboardStarter /> : <Navigate to="/login" replace />;
}

export default function App() {
  return <Routes>
    <Route path="/login" element={<Login />} />
    <Route path="/" element={<ProtectedDashboard />} />
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes>;
}
