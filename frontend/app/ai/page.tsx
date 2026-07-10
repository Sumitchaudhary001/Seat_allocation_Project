"use client";
import { useEffect, useState } from "react";
import { apiGet, apiPost } from "@/lib/api";

type AIResponse = {
  query: string;
  interpreted: Record<string, unknown>;
  result_type: string;
  count: number;
  data: Record<string, unknown>[] | Record<string, unknown>;
  explanation: string;
};

export default function AIPage() {
  const [q, setQ] = useState("");
  const [resp, setResp] = useState<AIResponse | null>(null);
  const [examples, setExamples] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    apiGet<{ examples: string[] }>("/api/ai/examples").then((r) =>
      setExamples(r.examples)
    );
  }, []);

  const ask = async (text?: string) => {
    const query = text ?? q;
    if (!query.trim()) return;
    setBusy(true);
    setErr(null);
    setResp(null);
    try {
      const r = await apiPost<AIResponse>("/api/ai/query", { query });
      setResp(r);
    } catch (e) {
      setErr(String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">AI Assistant</h1>
      <p className="text-slate-500 text-sm">
        Ask natural-language questions about employees, seats, and projects.
        The parser is rule-based — no API key required.
      </p>

      <div className="flex gap-2">
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && ask()}
          placeholder='e.g. "How many new joiners without a seat?"'
          className="flex-1 border border-slate-300 rounded px-3 py-2 text-sm"
        />
        <button
          onClick={() => ask()}
          disabled={busy}
          className="bg-brand text-white text-sm px-4 py-2 rounded disabled:opacity-50"
        >
          Ask
        </button>
      </div>

      {examples.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {examples.map((ex) => (
            <button
              key={ex}
              onClick={() => {
                setQ(ex);
                ask(ex);
              }}
              className="text-xs bg-slate-100 border border-slate-200 rounded px-2 py-1 hover:bg-slate-200"
            >
              {ex}
            </button>
          ))}
        </div>
      )}

      {err && <div className="text-rose-600 text-sm">{err}</div>}
      {busy && <div className="text-slate-500 text-sm">Thinking…</div>}

      {resp && (
        <div className="space-y-3">
          <div className="bg-slate-100 border border-slate-200 rounded p-3 text-sm">
            <div>
              <b>Interpreted:</b>{" "}
              <code>{JSON.stringify(resp.interpreted)}</code>
            </div>
            <div>
              <b>Explanation:</b> {resp.explanation}
            </div>
            <div>
              <b>Count:</b> {resp.count}
            </div>
          </div>
          {Array.isArray(resp.data) ? (
            <div className="overflow-x-auto bg-white border border-slate-200 rounded-lg">
              <table className="min-w-full text-sm">
                <thead className="bg-slate-100 text-left">
                  <tr>
                    {resp.data[0] &&
                      Object.keys(resp.data[0]).map((k) => (
                        <th key={k} className="p-2">
                          {k}
                        </th>
                      ))}
                  </tr>
                </thead>
                <tbody>
                  {resp.data.map((row, i) => (
                    <tr key={i} className="border-t border-slate-100">
                      {Object.values(row).map((v, j) => (
                        <td key={j} className="p-2">
                          {v === null || v === undefined ? "—" : String(v)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <pre className="bg-white border border-slate-200 rounded p-3 text-sm">
              {JSON.stringify(resp.data, null, 2)}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}
