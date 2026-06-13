import { getTeams, getDashboard } from "@/lib/api";
import Link from "next/link";
import EloCharts from "@/components/EloCharts";

export const revalidate = 300;

export default async function Home() {
  const teams = await getTeams(true);
  const dashboard = await getDashboard();

  const getMedal = (idx: number) => {
    if (idx === 0) return "🥇 ";
    if (idx === 1) return "🥈 ";
    if (idx === 2) return "🥉 ";
    return "";
  };

  return (
    <div className="space-y-12">
      {/* Section 1 - Hero */}
      <div className="w-full py-20 text-center">
        <h1 
          className="text-7xl font-black text-[#10b981]"
          style={{ textShadow: '0 0 40px rgba(16,185,129,0.8)' }}
        >
          ⚽ GoalOracle
        </h1>
        <p className="text-xl text-[#9ca3af] mt-4">
          2026 World Cup Teams — Elo Rankings
        </p>
      </div>

      {/* Section Dashboard */}
      <div className="space-y-6">
        {/* Row 1 - Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-gradient-to-br from-[#111827] to-[#111827] border border-[#10b981]/20 rounded-xl p-6 relative overflow-hidden">
            <div className="absolute inset-0 bg-[#10b981]/5 z-0"></div>
            <div className="relative z-10">
              <h3 className="text-[#9ca3af] text-sm font-bold uppercase tracking-wider mb-2">🏆 Top Contender</h3>
              {dashboard.top_team ? (
                <>
                  <div className="text-3xl font-black text-[#f9fafb]">{dashboard.top_team.name}</div>
                  <div className="text-[#10b981] font-mono mt-1 text-lg">{Number(dashboard.top_team.elo_rating).toFixed(2)}</div>
                </>
              ) : (
                <div className="text-textSecondary">Loading...</div>
              )}
            </div>
          </div>

          <div className="bg-[#111827] border border-[#1f2937] rounded-xl p-6">
            <h3 className="text-[#9ca3af] text-sm font-bold uppercase tracking-wider mb-2">⚽ Latest Match</h3>
            {dashboard.latest_match ? (
              <>
                <div className="text-xl font-bold text-[#f9fafb]">
                  {dashboard.latest_match.home_team} <span className="text-[#10b981] mx-2">{dashboard.latest_match.home_goals} - {dashboard.latest_match.away_goals}</span> {dashboard.latest_match.away_team}
                </div>
                <div className="text-[#9ca3af] text-sm mt-1">
                  {new Date(dashboard.latest_match.match_date).toLocaleDateString()}
                </div>
                <div className="mt-2 inline-block bg-[#1f2937] text-xs font-bold text-[#f9fafb] px-2 py-1 rounded">
                  {dashboard.latest_match.stage.replace(/_/g, ' ').toUpperCase()}
                </div>
              </>
            ) : (
              <div className="text-[#9ca3af]">No matches yet</div>
            )}
          </div>

          <div className="bg-[#111827] border border-[#1f2937] rounded-xl p-6">
            <h3 className="text-[#9ca3af] text-sm font-bold uppercase tracking-wider mb-4">📊 Stats</h3>
            <div className="space-y-3">
              <div className="flex justify-between items-center text-sm">
                <span className="text-[#9ca3af]">Historical Matches</span>
                <span className="font-mono text-[#f9fafb] font-bold">{dashboard.total_matches_processed?.toLocaleString() || 0}</span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-[#9ca3af]">WC Teams Tracked</span>
                <span className="font-mono text-[#f9fafb] font-bold">{dashboard.wc_teams_count || 48}</span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-[#9ca3af]">Updated</span>
                <span className="font-mono text-[#10b981] font-bold">Every 10 Min</span>
              </div>
            </div>
          </div>
        </div>

        {/* Row 2 - Elo Ticker */}
        {dashboard.recent_elo_changes && dashboard.recent_elo_changes.length > 0 && (
          <div className="w-full overflow-x-auto pb-4 scrollbar-hide">
            <div className="flex space-x-4">
              {dashboard.recent_elo_changes.map((match: any, i: number) => (
                <div key={i} className="min-w-[280px] bg-[#0d1117] border border-[#1f2937] rounded-lg p-4 flex-shrink-0">
                  <div className="text-xs text-[#9ca3af] mb-2 font-bold tracking-wider">LATEST ELO CHANGES</div>
                  <div className="flex justify-between items-center">
                    <span className="font-bold text-[#f9fafb] truncate w-24">{match.home_team}</span>
                    <span className="text-xs font-mono px-2 py-1 rounded bg-[#111827] border border-[#1f2937]">VS</span>
                    <span className="font-bold text-[#f9fafb] truncate w-24 text-right">{match.away_team}</span>
                  </div>
                  <div className="flex justify-between items-center mt-2 font-mono text-sm">
                    <span className={match.home_elo_change > 0 ? "text-[#10b981]" : "text-[#ef4444]"}>
                      {match.home_elo_change > 0 ? "▲" : "▼"}
                      {match.home_elo_change > 0 ? "+" : ""}
                      {match.home_elo_change.toFixed(1)}
                    </span>
                    <span className={match.away_elo_change > 0 ? "text-[#10b981]" : "text-[#ef4444]"}>
                      {match.away_elo_change > 0 ? "▲" : "▼"}
                      {match.away_elo_change > 0 ? "+" : ""}
                      {match.away_elo_change.toFixed(1)}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Section 3 - Charts */}
      <EloCharts teams={teams} />

      {/* Section 2 - Teams table */}
      <div>
        <div className="mb-4">
          <h2 className="text-2xl font-bold text-[#f9fafb]">48 World Cup Teams</h2>
        </div>
        <div className="bg-[#111827] rounded-xl overflow-hidden">
          <table className="min-w-full text-left">
            <thead className="bg-[#0d1117] text-[#9ca3af] text-xs uppercase tracking-wider">
              <tr>
                <th className="px-6 py-4 font-medium">Rank</th>
                <th className="px-6 py-4 font-medium">Team</th>
                <th className="px-6 py-4 font-medium text-right">Elo Rating</th>
                <th className="px-6 py-4 font-medium text-center">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1f2937]">
              {teams.map((team: any, idx: number) => (
                <tr 
                  key={team.id}
                  className="hover:bg-[#1a2332] cursor-pointer transition-all border-l-4 border-transparent hover:border-[#10b981]"
                >
                  <td className="px-6 py-4 text-[#9ca3af]">
                    {getMedal(idx)}{idx + 1}
                  </td>
                  <td className="px-6 py-4">
                    <Link href={`/team/${team.id}`} className="flex items-center w-full h-full">
                      <span className="font-mono text-2xl font-black text-[#f9fafb]">
                        {team.code}
                      </span>
                      <span className="text-[#9ca3af] text-sm ml-2">
                        {team.name}
                      </span>
                    </Link>
                  </td>
                  <td className="px-6 py-4 text-right">
                    <span className="font-mono text-[#10b981]">
                      {Number(team.elo_rating).toFixed(2)}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-center">
                    {team.is_eliminated ? (
                      <span className="bg-[#ef4444]/20 text-[#ef4444] rounded px-2 py-1 text-xs font-bold uppercase">
                        Eliminated
                      </span>
                    ) : (
                      <span className="bg-[#10b981]/20 text-[#10b981] rounded px-2 py-1 text-xs font-bold uppercase">
                        Active
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
