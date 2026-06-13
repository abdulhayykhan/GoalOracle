export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function getTeams(wcOnly: boolean = false) {
  const url = wcOnly ? `${API_BASE}/api/teams?wc_only=true` : `${API_BASE}/api/teams`;
  const res = await fetch(url, { next: { revalidate: 300 } });
  if (!res.ok) throw new Error("Failed to fetch teams");
  return res.json();
}

export async function getDashboard() {
  const res = await fetch(`${API_BASE}/api/bracket/dashboard`, { next: { revalidate: 300 } });
  if (!res.ok) throw new Error("Failed to fetch dashboard");
  return res.json();
}

export async function getTeam(id: string) {
  const res = await fetch(`${API_BASE}/api/teams/${id}`, { cache: "no-store" });
  if (!res.ok) {
    if (res.status === 404) return null;
    throw new Error("Failed to fetch team");
  }
  return res.json();
}

export async function getPredictions() {
  const res = await fetch(`${API_BASE}/api/predictions/current`, { next: { revalidate: 300 } });
  if (!res.ok) throw new Error("Failed to fetch current predictions");
  return res.json();
}

export async function getPredictionHistory(id: string) {
  const res = await fetch(`${API_BASE}/api/predictions/history/${id}`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to fetch prediction history");
  return res.json();
}

export async function getMatches() {
  const res = await fetch(`${API_BASE}/api/matches`, { next: { revalidate: 300 } });
  if (!res.ok) throw new Error("Failed to fetch matches");
  return res.json();
}

export async function getBracket() {
  const res = await fetch(`${API_BASE}/api/bracket`, { next: { revalidate: 300 } });
  if (!res.ok) throw new Error("Failed to fetch bracket");
  return res.json();
}

export async function getThirdPlace() {
  const res = await fetch(`${API_BASE}/api/third-place`, { next: { revalidate: 300 } });
  if (!res.ok) throw new Error("Failed to fetch third-place standings");
  return res.json();
}
