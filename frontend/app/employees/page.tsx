"use client";
import { useEffect, useState } from "react";
import { apiGet, apiPost } from "@/lib/api";

type Employee = {
  id: number;
  employee_code: string;
  name: string;
  email: string;
  department: string;
  role: string;
  is_new_joiner: boolean;
  status: string;
  project_code: string | null;
  project_name: string | null;
  seat_code: string | null;
  building_name: string | null;
  floor_number: number | null;
};

type Paginated = {
  total: number;
  page: number;
  page_size: number;
  items: Employee[];
};

export default function EmployeesPage() {
  const [data, setData] = useState<Paginated | null>(null);
  const [q, setQ] = useState("");
  const [department, setDepartment] = useState("");
  const [hasSeat, setHasSeat] = useState<string>("");
  const [isNewJoiner, setIsNewJoiner] = useState<string>("");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (department) params.set("department", department);
    if (hasSeat) params.set("has_seat", hasSeat);
    if (isNewJoiner) params.set("is_new_joiner", isNewJoiner);
    params.set("page", String(page));
    params.set("page_size", "25");
    apiGet<Paginated>(`/api/employees?${params.toString()}`)
      .then(setData)
      .catch((e) => setMsg(String(e)))
      .finally(() => setLoading(false));
  };

  useEffect(load, [page]);

  const allocate = async (employee_id: number) => {
    try {
      await apiPost("/api/allocations/allocate", { employee_id });
      setMsg(`Allocated a seat to employee ${employee_id}`);
      load();
    } catch (e) {
      setMsg(String(e));
    }
  };
  const release = async (employee_id: number) => {
    try {
      await apiPost(`/api/allocations/release/${employee_id}`, {});
      setMsg(`Released seat for employee ${employee_id}`);
      load();
    } catch (e) {
      setMsg(String(e));
    }
  };

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Employees</h1>

      <div className="flex flex-wrap gap-2 items-end">
        <div>
          <label className="block text-xs text-slate-500">Search</label>
          <input
            className="border border-slate-300 rounded px-2 py-1 text-sm"
            placeholder="name, email, code"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </div>
        <div>
          <label className="block text-xs text-slate-500">Department</label>
          <input
            className="border border-slate-300 rounded px-2 py-1 text-sm"
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
          />
        </div>
        <div>
          <label className="block text-xs text-slate-500">Has seat</label>
          <select
            className="border border-slate-300 rounded px-2 py-1 text-sm"
            value={hasSeat}
            onChange={(e) => setHasSeat(e.target.value)}
          >
            <option value="">Any</option>
            <option value="true">Yes</option>
            <option value="false">No</option>
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-500">New joiner</label>
          <select
            className="border border-slate-300 rounded px-2 py-1 text-sm"
            value={isNewJoiner}
            onChange={(e) => setIsNewJoiner(e.target.value)}
          >
            <option value="">Any</option>
            <option value="true">Yes</option>
            <option value="false">No</option>
          </select>
        </div>
        <button
          onClick={() => {
            setPage(1);
            load();
          }}
          className="bg-brand text-white text-sm px-3 py-1.5 rounded"
        >
          Apply
        </button>
      </div>

      {msg && <div className="text-sm text-slate-600">{msg}</div>}

      <div className="overflow-x-auto bg-white border border-slate-200 rounded-lg">
        <table className="min-w-full text-sm">
          <thead className="bg-slate-100 text-left">
            <tr>
              <th className="p-2">Code</th>
              <th className="p-2">Name</th>
              <th className="p-2">Dept</th>
              <th className="p-2">Role</th>
              <th className="p-2">Project</th>
              <th className="p-2">Seat</th>
              <th className="p-2">Building</th>
              <th className="p-2">Flags</th>
              <th className="p-2">Actions</th>
            </tr>
          </thead>
          <tbody>
            {loading && (
              <tr>
                <td className="p-2 text-slate-500" colSpan={9}>
                  Loading…
                </td>
              </tr>
            )}
            {!loading &&
              data?.items.map((e) => (
                <tr key={e.id} className="border-t border-slate-100 hover:bg-slate-50">
                  <td className="p-2 font-mono">{e.employee_code}</td>
                  <td className="p-2">
                    <div className="font-medium">{e.name}</div>
                    <div className="text-xs text-slate-500">{e.email}</div>
                  </td>
                  <td className="p-2">{e.department}</td>
                  <td className="p-2">{e.role}</td>
                  <td className="p-2">
                    {e.project_code ? (
                      <span title={e.project_name ?? undefined}>
                        {e.project_code}
                      </span>
                    ) : (
                      <span className="text-slate-400">—</span>
                    )}
                  </td>
                  <td className="p-2 font-mono">
                    {e.seat_code ?? <span className="text-slate-400">—</span>}
                  </td>
                  <td className="p-2">
                    {e.building_name
                      ? `${e.building_name} · F${e.floor_number}`
                      : "—"}
                  </td>
                  <td className="p-2 space-x-1">
                    {e.is_new_joiner && (
                      <span className="text-xs bg-amber-100 text-amber-700 px-1.5 rounded">
                        new
                      </span>
                    )}
                    {e.status !== "active" && (
                      <span className="text-xs bg-slate-200 text-slate-700 px-1.5 rounded">
                        {e.status}
                      </span>
                    )}
                  </td>
                  <td className="p-2 space-x-1">
                    {e.seat_code ? (
                      <button
                        onClick={() => release(e.id)}
                        className="text-xs px-2 py-1 rounded bg-rose-50 text-rose-700 border border-rose-200"
                      >
                        Release
                      </button>
                    ) : (
                      <button
                        onClick={() => allocate(e.id)}
                        className="text-xs px-2 py-1 rounded bg-emerald-50 text-emerald-700 border border-emerald-200"
                      >
                        Allocate
                      </button>
                    )}
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>

      {data && (
        <div className="flex items-center gap-3 text-sm">
          <span>
            {(data.page - 1) * data.page_size + 1}–
            {Math.min(data.page * data.page_size, data.total)} of {data.total}
          </span>
          <button
            disabled={page <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            className="border px-2 py-1 rounded disabled:opacity-50"
          >
            Prev
          </button>
          <button
            disabled={data.page * data.page_size >= data.total}
            onClick={() => setPage((p) => p + 1)}
            className="border px-2 py-1 rounded disabled:opacity-50"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
