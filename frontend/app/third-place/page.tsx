import { API_BASE } from "@/lib/api";

export const revalidate = 300;

async function getThirdPlace() {
  const res = await fetch(`${API_BASE}/api/third-place`, { next: { revalidate: 300 } });
  if (!res.ok) throw new Error("Failed to fetch third place standings");
  return res.json();
}

export default async function ThirdPlacePage() {
  const standings = await getThirdPlace();

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div className="border-b border-[#1f2937] pb-4">
        <h1 className="text-3xl font-bold tracking-tight text-[#f9fafb]">Third-Place Standings</h1>
        <p className="text-[#9ca3af] mt-2">Top 8 third-place teams advance to the Round of 32</p>
      </div>

      {(!standings || standings.length === 0) ? (
        <div className="flex justify-center items-center py-20">
          <div className="text-[#9ca3af]">No third-place standings available yet.</div>
        </div>
      ) : (
        <div className="space-y-3">
        {standings.map((standing: any, idx: number) => {
          const isAdvancing = idx < 8;
          return (
            <div key={standing.team_id} className="relative">
              {idx === 8 && (
                <div className="my-6 border-t-2 border-dashed border-eliminated relative">
                  <span className="absolute -top-3 left-1/2 -translate-x-1/2 bg-background px-4 text-xs font-bold text-eliminated tracking-widest">
                    ELIMINATION LINE
                  </span>
                </div>
              )}
              <div 
                className={`bg-card rounded-lg p-4 flex items-center justify-between transition-colors ${
                  isAdvancing 
                    ? "border-l-4 border-l-primary hover:bg-gray-800" 
                    : "border border-gray-800 opacity-75 hover:opacity-100"
                }`}
              >
                <div className="flex items-center space-x-4">
                  <div className="text-xl font-mono text-textSecondary w-6 text-center">{idx + 1}</div>
                  <div className="font-mono text-2xl font-black w-16 text-center">{standing.code}</div>
                  <div className="font-bold text-lg tracking-tight text-textPrimary">{standing.name}</div>
                  <div className="text-sm font-mono text-textSecondary bg-gray-900 px-2 py-1 rounded">Grp {standing.group_name}</div>
                </div>

                <div className="flex items-center space-x-6">
                  <div className="flex space-x-6 text-center font-mono">
                    <div>
                      <div className="text-xs text-textSecondary">PTS</div>
                      <div className="font-bold text-lg">{standing.points}</div>
                    </div>
                    <div>
                      <div className="text-xs text-textSecondary">GD</div>
                      <div className="font-bold text-lg">{standing.goal_difference > 0 ? `+${standing.goal_difference}` : standing.goal_difference}</div>
                    </div>
                  </div>
                  
                  <div className="w-32 flex justify-end">
                    {isAdvancing ? (
                      <span className="px-3 py-1 text-xs font-bold rounded-full bg-primary/20 text-primary border border-primary/50">
                        ✓ ADVANCING
                      </span>
                    ) : (
                      <span className="px-3 py-1 text-xs font-bold rounded-full bg-eliminated/20 text-eliminated border border-eliminated/50">
                        ELIMINATED
                      </span>
                    )}
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>
      )}
    </div>
  );
}
