import Link from "next/link";

interface TeamCardProps {
  id: number;
  name: string;
  elo: number;
  winProbability?: number;
  isEliminated?: boolean;
}

export default function TeamCard({ id, name, elo, winProbability, isEliminated }: TeamCardProps) {
  return (
    <Link href={`/team/${id}`}>
      <div className={`p-4 rounded-lg border transition-all hover:shadow-lg ${isEliminated ? 'bg-gray-800 border-gray-700 opacity-60' : 'bg-gray-800 border-gray-700 hover:border-blue-500'}`}>
        <div className="flex justify-between items-start">
          <h3 className={`font-bold text-lg ${isEliminated ? 'text-gray-400 line-through' : 'text-white'}`}>{name}</h3>
          {isEliminated && <span className="text-xs font-semibold bg-red-900 text-red-200 px-2 py-1 rounded">Eliminated</span>}
        </div>
        <div className="mt-4 flex flex-col gap-1 text-sm text-gray-300">
          <div className="flex justify-between">
            <span>Elo Rating:</span>
            <span className="font-mono">{elo.toFixed(1)}</span>
          </div>
          {winProbability !== undefined && (
            <div className="flex justify-between">
              <span>Win Prob:</span>
              <span className="font-mono text-blue-400">{winProbability.toFixed(1)}%</span>
            </div>
          )}
        </div>
      </div>
    </Link>
  );
}
