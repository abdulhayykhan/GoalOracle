import { getTeam, getPredictionHistory } from "@/lib/api";
import ProbabilityChart from "@/components/ProbabilityChart";
import { notFound } from "next/navigation";

export default async function TeamPage({ params }: { params: { id: string } }) {
  const team = await getTeam(params.id);
  
  if (!team) {
    notFound();
  }

  const history = await getPredictionHistory(params.id);

  return (
    <div className="space-y-6">
      <div className="border-b border-[#1f2937] pb-4 flex justify-between items-end">
        <div>
          <h1 className="text-4xl font-bold tracking-tight text-[#f9fafb] flex items-center gap-4">
            <span className="font-mono text-[#10b981]">{team.code}</span>
            <span>{team.name}</span>
          </h1>
          <p className="text-[#9ca3af] mt-2 text-lg">
            {team.group_name ? `Group ${team.group_name}` : "Group TBD"}
          </p>
        </div>
        <div>
          {team.is_eliminated ? (
            <span className="px-3 py-1 inline-flex text-sm leading-5 font-semibold rounded-full bg-red-900/50 text-red-400 border border-red-800">
              Eliminated
            </span>
          ) : (
            <span className="px-3 py-1 inline-flex text-sm leading-5 font-semibold rounded-full bg-green-900/50 text-green-400 border border-green-800">
              Active in Tournament
            </span>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-[#111827] p-6 rounded-xl border border-[#1f2937]">
          <h2 className="text-xl font-semibold mb-4 text-[#f9fafb]">Current Status</h2>
          <dl className="space-y-4">
            <div className="flex justify-between border-b border-[#1f2937] pb-2">
              <dt className="text-[#9ca3af]">Elo Rating</dt>
              <dd className="font-mono text-[#f9fafb] text-lg">{team.elo_rating?.toFixed(1) || 'N/A'}</dd>
            </div>
            <div className="flex justify-between border-b border-[#1f2937] pb-2">
              <dt className="text-[#9ca3af]">Win Tournament</dt>
              <dd className="font-mono text-[#10b981] text-lg">
                {team.win_probability !== undefined ? `${(team.win_probability * 100).toFixed(1)}%` : 'N/A'}
              </dd>
            </div>
            <div className="flex justify-between border-b border-[#1f2937] pb-2">
              <dt className="text-[#9ca3af]">Reach Final</dt>
              <dd className="font-mono text-[#f9fafb]">
                {team.final_probability !== undefined ? `${(team.final_probability * 100).toFixed(1)}%` : 'N/A'}
              </dd>
            </div>
            <div className="flex justify-between border-b border-[#1f2937] pb-2">
              <dt className="text-[#9ca3af]">Reach Semi-Final</dt>
              <dd className="font-mono text-[#f9fafb]">
                {team.sf_probability !== undefined ? `${(team.sf_probability * 100).toFixed(1)}%` : 'N/A'}
              </dd>
            </div>
          </dl>
        </div>

        <div className="bg-[#111827] p-6 rounded-xl border border-[#1f2937]">
          <h2 className="text-xl font-semibold mb-4 text-[#f9fafb]">Prediction History</h2>
          <ProbabilityChart data={history} />
        </div>
      </div>
    </div>
  );
}
