"use client";
import { useEffect, useState } from "react";
import StatCard from "@/components/StatCard";
import { apiGet } from "@/lib/api";

type Dashboard = {
  total_employees: number;
  active_employees: number;
  new_joiners: number;
  new_joiners_without_seat: number;
  total_projects: number;
  active_projects: number;
  total_seats: number;
  occupied_seats: number;
  available_seats: number;
  reserved_seats: number;
  utilization_pct: number;
  by_building: {
    building: string;
    total_seats: number;
    occupied: number;
    available: number;
    utilization_pct: number;
  }[];
  by_department: { department: string; employee_count: number }[];
  top_projects: { code: string; name: string; headcount: number }[];
};

export default function DashboardPage() {
  const [data, setData] = useState<Dashboard | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    apiGet<Dashboard>("/api/dashboard").then(setData).catch((e) => setErr(String(e)));
  }, []);

  if (err) return <div className="text-rose-600">Failed to load: {err}</div>;
  if (!data) return <div className="text-slate-500">Loading dashboard…</div>;

  return (
    <div className="space-y-8">
      <header>
        <h1 className="text-2xl font-bold">Dashboard</h1>
        <p className="text-slate-500">
          Live seat and headcount metrics across the organization.
        </p>
      </header>

      <section className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard label="Employees" value={data.total_employees} hint={`${data.active_employees} active`} />
        <StatCard label="Projects" value={data.total_projects} hint={`${data.active_projects} active`} />
        <StatCard
          label="Seats"
          value={data.total_seats}
          hint={`${data.available_seats} available`}
        />
        <StatCard
          label="Utilization"
          value={`${data.utilization_pct}%`}
          tone={data.utilization_pct > 85 ? "warn" : "good"}
          hint={`${data.occupied_seats} occupied`}
        />
        <StatCard label="New Joiners" value={data.new_joiners} />
        <StatCard
          label="New Joiners without seat"
          value={data.new_joiners_without_seat}
          tone={data.new_joiners_without_seat > 0 ? "warn" : "good"}
        />
        <StatCard label="Reserved seats" value={data.reserved_seats} />
        <StatCard label="Available seats" value={data.available_seats} tone="good" />
      </section>

      <section>
        <h2 className="font-semibold mb-3">Seats by Building</h2>
        <div className="overflow-x-auto bg-white border border-slate-200 rounded-lg">
          <table className="min-w-full text-sm">
            <thead className="bg-slate-100 text-left">
              <tr>
                <th className="p-2">Building</th>
                <th className="p-2">Total</th>
                <th className="p-2">Occupied</th>
                <th className="p-2">Available</th>
                <th className="p-2">Utilization %</th>
              </tr>
            </thead>
            <tbody>
              {data.by_building.map((b) => (
                <tr key={b.building} className="border-t border-slate-100">
                  <td className="p-2 font-medium">{b.building}</td>
                  <td className="p-2">{b.total_seats}</td>
                  <td className="p-2">{b.occupied}</td>
                  <td className="p-2">{b.available}</td>
                  <td className="p-2">{b.utilization_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <div className="grid md:grid-cols-2 gap-6">
        <section>
          <h2 className="font-semibold mb-3">Employees by Department</h2>
          <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-100 text-left">
                <tr>
                  <th className="p-2">Department</th>
                  <th className="p-2">Employees</th>
                </tr>
              </thead>
              <tbody>
                {data.by_department.map((d) => (
                  <tr key={d.department} className="border-t border-slate-100">
                    <td className="p-2">{d.department}</td>
                    <td className="p-2">{d.employee_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section>
          <h2 className="font-semibold mb-3">Top Projects by Headcount</h2>
          <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-100 text-left">
                <tr>
                  <th className="p-2">Code</th>
                  <th className="p-2">Name</th>
                  <th className="p-2">Headcount</th>
                </tr>
              </thead>
              <tbody>
                {data.top_projects.map((p) => (
                  <tr key={p.code} className="border-t border-slate-100">
                    <td className="p-2 font-mono">{p.code}</td>
                    <td className="p-2">{p.name}</td>
                    <td className="p-2">{p.headcount}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
}
