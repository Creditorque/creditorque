// The Context Engine API (context_layer/context_layer/app.py). Reads and search need no passcode;
// a client made with one sends it, and only the writes (create, ingest, unlock) require it.
// Errors come back as { detail }.

export type GraphNode = { id: string; name: string; summary: string; labels: string[]; degree: number };
export type Source = { id: string; title: string; available_at: string };
// `known_at`: when the first text stating the fact was published. `ended_by`: the later text
// that contradicted it, and `ended_known_at` when that text was published (null while live).
export type GraphEdge = {
  id: string; source: string; target: string; name: string; fact: string;
  valid_at: string | null; invalid_at: string | null; sources: Source[];
  known_at: string | null; ended_by: Source | null; ended_known_at: string | null;
};
// `dated`: viewed as of a date, so summaries and fact ends (which later texts rewrite) are withheld.
export type Payload = { nodes: GraphNode[]; edges: GraphEdge[]; dated: boolean };
export type View = Payload & { totals: { entities: number; facts: number; episodes: number } };
// What became known each day (UTC), for the timeline and the totals as of any date.
export type Day = { day: string; texts: number; entities: number; facts: number; ended: number };
export type TextView = Payload & {
  text: Source & { content: string; source: string };
  entities: { id: string; name: string; labels: string[] }[];
};
export type Added = {
  episode: string;
  entities: { id: string; name: string }[];
  facts: { id: string; name: string; fact: string }[];
};

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export function client(base: string, passcode: string) {
  async function call<T>(path: string, init?: RequestInit): Promise<T> {
    const res = await fetch(`${base}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", "X-Passcode": passcode, ...init?.headers },
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) {
      const detail = typeof body.detail === "string" ? body.detail : `request failed (${res.status})`;
      throw new ApiError(res.status, detail);
    }
    return body as T;
  }
  const g = (graph: string) => `/api/graphs/${encodeURIComponent(graph)}`;
  const day = (asOf: string) => (asOf ? `as_of=${asOf}` : "");
  return {
    unlock: () => call<{ ok: boolean }>("/api/unlock"),
    graphs: () => call<{ graphs: string[] }>("/api/graphs"),
    create: (name: string) =>
      call<{ graph: string }>("/api/graphs", { method: "POST", body: JSON.stringify({ name }) }),
    ingest: (graph: string, text: string, title: string, availableAt: string | null) =>
      call<Added>(`${g(graph)}/episodes`, {
        method: "POST",
        body: JSON.stringify({ text, title, available_at: availableAt }),
      }),
    view: (graph: string, limit: number, asOf: string) =>
      call<View>(`${g(graph)}/view?limit=${limit}&${day(asOf)}`),
    neighbors: (graph: string, node: string, asOf: string) =>
      call<Payload>(`${g(graph)}/nodes/${encodeURIComponent(node)}/neighbors?${day(asOf)}`),
    search: (graph: string, query: string, asOf: string, center: string | null = null) =>
      call<Payload>(`${g(graph)}/search`, {
        method: "POST",
        body: JSON.stringify({ query, as_of: asOf || null, center }),
      }),
    timeline: (graph: string) => call<{ days: Day[] }>(`${g(graph)}/timeline`),
    text: (graph: string, id: string, asOf: string) =>
      call<TextView>(`${g(graph)}/episodes/${encodeURIComponent(id)}?${day(asOf)}`),
  };
}

export type Client = ReturnType<typeof client>;
