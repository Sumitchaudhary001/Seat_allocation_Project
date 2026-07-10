"use client";
import { useState } from "react";
import { apiPost } from "@/lib/api";

export default function AllocationsPage() {
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [limit, setLimit] = useState(100);
  const [empId, setEmpId] = useState("");
  const [seatId, setSeatId] = useState("");

  const onboard = async () => {
    setBusy(true);
    setMsg(null);
    try {
      const r = await apiPost<{
        processed: number;
        allocated: number;
        skipped: number;
      }>(`/api/allocations/onboard-new-joiners?limit=${limit}`, {});
      setMsg(
        `Processed ${r.processed}: allocated ${r.allocated}, skipped ${r.skipped}.`
      );
    } catch (e) {
      setMsg(String(e));
    } finally {
      setBusy(false);
    }
  };

  const manualAllocate = async () => {
    setBusy(true);
    setMsg(null);
    try {
      const body: Record<string, number> = { employee_id: Number(empId) };
      if (seatId) body.seat_id = Number(seatId);
      const r = await apiPost("/api/allocations/allocate", body);
      setMsg("Allocated: " + JSON.stringify(r));
    } catch (e) {
      setMsg(String(e));
    } finally {
      setBusy(false);
    }
  };

  const manualRelease = async () => {
    setBusy(true);
    setMsg(null);
    try {
      const r = await apiPost(`/api/allocations/release/${empId}`, {});
      setMsg("Released: " + JSON.stringify(r));
    } catch (e) {
      setMsg(String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Allocations</h1>

      <section className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
        <h2 className="font-semibold">Onboard new joiners</h2>
        <p className="text-sm text-slate-500">
          Auto-allocate the first available seat to each new joiner without a
          seat.
        </p>
        <div className="flex gap-2 items-end">
          <div>
            <label className="block text-xs text-slate-500">Batch size</label>
            <input
              type="number"
              value={limit}
              onChange={(e) => setLimit(Number(e.target.value))}
              className="border border-slate-300 rounded px-2 py-1 text-sm w-24"
            />
          </div>
          <button
            onClick={onboard}
            disabled={busy}
            className="bg-brand text-white text-sm px-3 py-1.5 rounded disabled:opacity-50"
          >
            Run
          </button>
        </div>
      </section>

      <section className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
        <h2 className="font-semibold">Manual allocate / release</h2>
        <div className="flex gap-2 items-end">
          <div>
            <label className="block text-xs text-slate-500">Employee ID</label>
            <input
              value={empId}
              onChange={(e) => setEmpId(e.target.value)}
              className="border border-slate-300 rounded px-2 py-1 text-sm w-32"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-500">
              Seat ID (optional)
            </label>
            <input
              value={seatId}
              onChange={(e) => setSeatId(e.target.value)}
              className="border border-slate-300 rounded px-2 py-1 text-sm w-32"
            />
          </div>
          <button
            onClick={manualAllocate}
            disabled={busy || !empId}
            className="bg-emerald-600 text-white text-sm px-3 py-1.5 rounded disabled:opacity-50"
          >
            Allocate
          </button>
          <button
            onClick={manualRelease}
            disabled={busy || !empId}
            className="bg-rose-600 text-white text-sm px-3 py-1.5 rounded disabled:opacity-50"
          >
            Release
          </button>
        </div>
      </section>

      {msg && (
        <div className="bg-slate-100 border border-slate-200 rounded p-3 text-sm">
          {msg}
        </div>
      )}
    </div>
  );
}
