"use client";

import { useState, useEffect } from "react";
import { API_BASE } from "@/lib/api";

const GROUPS = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L"];

function assignGroups(teams: any[]) {
  // Sort by elo descending, then assign round-robin to groups A–L
  const sorted = [...teams].sort((a, b) => b.elo_rating - a.elo_rating);
  const groups: Record<string, any[]> = {};
  GROUPS.forEach((g) => (groups[g] = []));
  sorted.forEach((team, idx) => {
    const groupLetter = GROUPS[idx % 12];
    groups[groupLetter].push(team);
  });
  return groups;
}

export default function WCPage() {
  const [teams, setTeams] = useState<any[]>([]);
  const [matches, setMatches] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAll = async () => {
      try {
        const [teamsRes, matchesRes] = await Promise.all([
          fetch(`${API_BASE}/api/teams?wc_only=true`),
          fetch(`${API_BASE}/api/matches?limit=20&offset=0`),
        ]);
        const teamsData = teamsRes.ok ? await teamsRes.json() : [];
        const matchesData = matchesRes.ok ? await matchesRes.json() : { matches: [] };
        setTeams(teamsData);
        setMatches(matchesData.matches || []);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchAll();
  }, []);

  const groups = assignGroups(teams);

  const stageLabel = (stage: string) =>
    stage?.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) || "Unknown";

  return (
    <div className="space-y-12 max-w-7xl mx-auto">
      {/* Header */}
      <div className="text-center py-12">
        <h1
          className="text-5xl font-black text-[#f9fafb]"
          style={{ textShadow: "0 0 30px rgba(16,185,129,0.4)" }}
        >
          FIFA World Cup 2026
        </h1>
        <p className="text-[#9ca3af] mt-3 text-lg">Groups · Schedule · Live Results</p>
      </div>



      {/* Section 1 - Group Tables */}
      <div>
        <h2 className="text-2xl font-bold text-[#f9fafb] mb-6">Group Stage</h2>
        {loading ? (
          <div className="flex justify-center items-center py-16">
            <div className="text-[#9ca3af] animate-pulse">Loading groups…</div>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {GROUPS.map((letter) => (
              <div
                key={letter}
                className="bg-[#111827] border border-[#1f2937] rounded-xl overflow-hidden"
              >
                {/* Group header */}
                <div
                  className="px-4 py-3 font-bold text-sm uppercase tracking-widest"
                  style={{
                    background:
                      "linear-gradient(90deg,rgba(16,185,129,0.15),transparent)",
                    borderBottom: "1px solid #1f2937",
                    color: "#10b981",
                  }}
                >
                  Group {letter}
                </div>

                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-[#9ca3af] text-xs">
                      <th className="px-3 py-2 text-left font-medium">Team</th>
                      <th className="px-2 py-2 font-medium">Elo</th>
                      <th className="px-2 py-2 font-medium">P</th>
                      <th className="px-2 py-2 font-medium">W</th>
                      <th className="px-2 py-2 font-medium">D</th>
                      <th className="px-2 py-2 font-medium">L</th>
                      <th className="px-2 py-2 font-medium">GD</th>
                      <th className="px-2 py-2 font-medium">Pts</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#1f2937]">
                    {(groups[letter] || []).map((team: any, idx: number) => (
                      <tr
                        key={team.id}
                        className={`hover:bg-[#1a2332] transition-colors ${
                          idx < 2 ? "border-l-2 border-[#10b981]" : ""
                        }`}
                      >
                        <td className="px-3 py-2">
                          <div className="flex items-center gap-1">
                            <span className="font-mono font-black text-[#f9fafb] text-xs">
                              {team.code}
                            </span>
                          </div>
                        </td>
                        <td className="px-2 py-2 font-mono text-[#10b981] text-xs text-center">
                          {Number(team.elo_rating).toFixed(0)}
                        </td>
                        {["P", "W", "D", "L", "GD", "Pts"].map((col) => (
                          <td
                            key={col}
                            className="px-2 py-2 text-center text-[#9ca3af] text-xs"
                          >
                            0
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ))}
          </div>
        )}
        <p className="text-[#9ca3af] text-xs mt-3 text-center">
          Groups are provisional (Elo-seeded). Official draw TBD. Top 2 per group + 8 best 3rd-place teams advance.
        </p>
      </div>

      {/* Section 2 - Match Schedule */}
      <div>
        <h2 className="text-2xl font-bold text-[#f9fafb] mb-2">Recent Results</h2>
        <p className="text-[#9ca3af] text-sm mb-6">
          Historical matches shown until WC 2026 schedule is available via API.
        </p>

        {loading ? (
          <div className="flex justify-center items-center py-12">
            <div className="text-[#9ca3af] animate-pulse">Loading matches…</div>
          </div>
        ) : matches.length === 0 ? (
          <div className="text-center py-12 text-[#9ca3af]">No matches available yet.</div>
        ) : (
          <div className="space-y-3">
            {matches.map((match: any, i: number) => (
              <div
                key={match.id ?? i}
                className="bg-[#111827] border border-[#1f2937] rounded-xl px-6 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4 hover:bg-[#1a2332] transition-colors"
              >
                {/* Home */}
                <div className="flex-1 flex items-center justify-end gap-3">
                  <div className="text-right">
                    <div className="font-bold text-[#f9fafb]">{match.home_team_name}</div>
                    <div className="font-mono text-xs text-[#9ca3af]">{match.home_team_code}</div>
                  </div>
                </div>

                {/* Score */}
                <div className="flex flex-col items-center w-32 shrink-0">
                  <div className="font-black text-3xl font-mono text-[#f9fafb] tracking-widest">
                    {match.home_goals !== null && match.away_goals !== null
                      ? `${match.home_goals} – ${match.away_goals}`
                      : "VS"}
                  </div>
                  <div
                    className="mt-1 text-xs font-bold px-2 py-0.5 rounded"
                    style={{
                      backgroundColor: "rgba(245,158,11,0.12)",
                      color: "#f59e0b",
                    }}
                  >
                    {stageLabel(match.stage)}
                  </div>
                  {match.match_date && (
                    <div className="text-[#9ca3af] text-xs mt-1">
                      {new Date(match.match_date).toLocaleDateString()}
                    </div>
                  )}
                </div>

                {/* Away */}
                <div className="flex-1 flex items-center justify-start gap-3">
                  <div className="text-left">
                    <div className="font-bold text-[#f9fafb]">{match.away_team_name}</div>
                    <div className="font-mono text-xs text-[#9ca3af]">{match.away_team_code}</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
