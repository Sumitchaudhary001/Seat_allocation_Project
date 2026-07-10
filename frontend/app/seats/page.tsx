"use client";
import { useEffect, useState } from "react";
import { apiGet } from "@/lib/api";

type Building = { id: number; name: string; city: string };
type Seat = {
  id: number;
  seat_code: string;
  status: string;
  floor: { floor_number: number; building: Building };
};

export default function SeatsPage() {
  const [rows, setRows] = useState<Seat[]>([]);
  const [buildings, setBuildings] = useState<Building[]>([]);
  const [buildingId, setBuildingId] = useState<string>("");
  const [floorNumber, setFloorNumber] = useState<string>("");
  const [status, setStatus] = useState<string>("");
  const [q, setQ] = useState<string>("");

  useEffect(() => {
    apiGet<Building[]>("/api/seats/buildings").then(setBuildings);
  }, []);

  const load = () => {
    const params = new URLSearchParams();
    if (buildingId) params.set("building_id", buildingId);
    if (floorNumber) params.set("floor_number", floorNumber);
    if (status) params.set("status", status);
    if (q) params.set("q", q);
    params.set("limit", "200");
    apiGet<Seat[]>(`/api/seats?${params.toString()}`).then(setRows);
  };
  useEffect(load, []);

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Seats</h1>
      <div className="flex flex-wrap gap-2 items-end">
        <div>
          <label className="block text-xs text-slate-500">Building</label>
          <select
            className="border border-slate-300 rounded px-2 py-1 text-sm"
            value={buildingId}
            onChange={(e) => setBuildingId(e.target.value)}
          >
            <option value="">All</option>
            {buildings.map((b) => (
              <option key={b.id} value={b.id}>
                {b.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-500">Floor</label>
          <input
            type="number"
            className="border border-slate-300 rounded px-2 py-1 text-sm w-24"
            value={floorNumber}
            onChange={(e) => setFloorNumber(e.target.value)}
          />
        </div>
        <div>
          <label className="block text-xs text-slate-500">Status</label>
          <select
            className="border border-slate-300 rounded px-2 py-1 text-sm"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="">Any</option>
            <option value="available">available</option>
            <option value="occupied">occupied</option>
            <option value="reserved">reserved</option>
            <option value="maintenance">maintenance</option>
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-500">Search code</label>
          <input
            className="border border-slate-300 rounded px-2 py-1 text-sm"
            placeholder="e.g. A-01-005"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </div>
        <button
          onClick={load}
          className="bg-brand text-white text-sm px-3 py-1.5 rounded"
        >
          Apply
        </button>
      </div>

      <div className="grid sm:grid-cols-3 md:grid-cols-5 lg:grid-cols-8 gap-2">
        {rows.map((s) => (
          <div
            key={s.id}
            className={
              "p-2 rounded border text-xs " +
              (s.status === "available"
                ? "bg-emerald-50 border-emerald-200"
                : s.status === "occupied"
                ? "bg-rose-50 border-rose-200"
                : s.status === "reserved"
                ? "bg-amber-50 border-amber-200"
                : "bg-slate-100 border-slate-200")
            }
            title={`${s.floor.building.name} — Floor ${s.floor.floor_number}`}
          >
            <div className="font-mono">{s.seat_code}</div>
            <div className="text-slate-500">{s.status}</div>
          </div>
        ))}
      </div>
      {rows.length === 0 && (
        <div className="text-slate-500 text-sm">No seats match.</div>
      )}
    </div>
  );
}
