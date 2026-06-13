"use client";

import { useRouter } from "next/navigation";

export default function TeamTable({ teams }: { teams: any[] }) {
  const router = useRouter();

  const getMedal = (idx: number) => {
    if (idx === 0) return "🥇 ";
    if (idx === 1) return "🥈 ";
    if (idx === 2) return "🥉 ";
    return "";
  };

  return (
    <div className="overflow-x-auto bg-card rounded-lg border border-gray-800">
      <table className="min-w-full divide-y divide-gray-800">
        <thead className="bg-gray-900">
          <tr>
            <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-textSecondary uppercase tracking-wider">Rank</th>
            <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-textSecondary uppercase tracking-wider">Team</th>
            <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-textSecondary uppercase tracking-wider">Group</th>
            <th scope="col" className="px-6 py-3 text-right text-xs font-medium text-textSecondary uppercase tracking-wider">Elo Rating</th>
            <th scope="col" className="px-6 py-3 text-center text-xs font-medium text-textSecondary uppercase tracking-wider">Status</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-800">
          {teams.map((team: any, idx: number) => (
            <tr 
              key={team.id} 
              onClick={() => router.push(`/team/${team.id}`)}
              className={`cursor-pointer transition-colors hover:border-l-2 hover:border-l-primary hover:bg-gray-800 ${
                team.is_eliminated ? "opacity-50" : ""
              } ${idx % 2 === 0 ? 'bg-card' : 'bg-[#151d2d]'}`}
            >
              <td className="px-6 py-4 whitespace-nowrap text-sm text-textSecondary font-mono">
                {getMedal(idx)}{idx + 1}
              </td>
              <td className="px-6 py-4 whitespace-nowrap">
                <div className="flex items-center">
                  <span className="font-mono text-2xl font-black mr-3">{team.code}</span>
                  <span className={`text-sm font-bold tracking-tight ${team.is_eliminated ? 'text-gray-500 line-through' : 'text-textPrimary'}`}>
                    {team.name}
                  </span>
                </div>
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-textSecondary">
                Group {team.group_name}
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-textSecondary text-right font-mono">
                {Number(team.elo_rating).toFixed(2)}
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-center">
                {team.is_eliminated ? (
                  <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-red-900/50 text-eliminated border border-eliminated">
                    Eliminated
                  </span>
                ) : (
                  <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-green-900/50 text-primary border border-primary">
                    Active
                  </span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
