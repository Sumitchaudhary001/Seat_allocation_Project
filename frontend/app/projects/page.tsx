"use client";
import { useEffect, useState } from "react";
import { apiGet } from "@/lib/api";

type Project = {
  id: number;
  code: string;
  name: string;
  department: string;
  manager_name: string;
  status: string;
  start_date: string;
  end_date: string | null;
  employee_count: number;
};

export default function ProjectsPage() {
  const [rows, setRows] = useState<Project[]>([]);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");

  const load = () => {
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (status) params.set("status", status);
    apiGet<Project[]>(`/api/projects?${params.toString()}`).then(setRows);
  };
  useEffect(load, []);

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Projects</h1>
      <div className="flex gap-2 items-end">
        <input
          className="border border-slate-300 rounded px-2 py-1 text-sm"
          placeholder="search name / code"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <select
          className="border border-slate-300 rounded px-2 py-1 text-sm"
          value={status}
          onChange={(e) => setStatus(e.target.value)}
        >
          <option value="">Any status</option>
          <option value="active">active</option>
          <option value="on_hold">on_hold</option>
          <option value="completed">completed</option>
        </select>
        <button
          onClick={load}
          className="bg-brand text-white text-sm px-3 py-1.5 rounded"
        >
          Apply
        </button>
      </div>

      <div className="overflow-x-auto bg-white border border-slate-200 rounded-lg">
        <table className="min-w-full text-sm">
          <thead className="bg-slate-100 text-left">
            <tr>
              <th className="p-2">Code</th>
              <th className="p-2">Name</th>
              <th className="p-2">Dept</th>
              <th className="p-2">Manager</th>
              <th className="p-2">Status</th>
              <th className="p-2">Start</th>
              <th className="p-2">End</th>
              <th className="p-2">Employees</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((p) => (
              <tr key={p.id} className="border-t border-slate-100">
                <td className="p-2 font-mono">{p.code}</td>
                <td className="p-2">{p.name}</td>
                <td className="p-2">{p.department}</td>
                <td className="p-2">{p.manager_name}</td>
                <td className="p-2">
                  <span
                    className={
                      "text-xs px-1.5 rounded " +
                      (p.status === "active"
                        ? "bg-emerald-100 text-emerald-700"
                        : p.status === "on_hold"
                        ? "bg-amber-100 text-amber-700"
                        : "bg-slate-200 text-slate-700")
                    }
                  >
                    {p.status}
                  </span>
                </td>
                <td className="p-2">{p.start_date}</td>
                <td className="p-2">{p.end_date ?? "—"}</td>
                <td className="p-2">{p.employee_count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
