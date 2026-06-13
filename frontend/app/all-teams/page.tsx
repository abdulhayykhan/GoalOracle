"use client";

import { useState, useEffect } from "react";
import { API_BASE } from "@/lib/api";
import Link from "next/link";

export default function AllTeamsPage() {
  const [teams, setTeams] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 50;

  useEffect(() => {
    const fetchTeams = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/teams`);
        if (!res.ok) throw new Error("Failed to fetch teams");
        const data = await res.json();
        setTeams(data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchTeams();
  }, []);

  if (loading) {
    return (
      <div className="flex justify-center items-center py-20">
        <div className="text-textSecondary animate-pulse">Loading teams...</div>
      </div>
    );
  }

  const totalTeams = teams.length;
  const totalPages = Math.ceil(totalTeams / itemsPerPage);
  
  const startIndex = (currentPage - 1) * itemsPerPage;
  const endIndex = Math.min(startIndex + itemsPerPage, totalTeams);
  const currentTeams = teams.slice(startIndex, endIndex);

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      <div className="border-b border-gray-800 pb-4 flex justify-between items-end">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-[#f9fafb]">All Teams</h1>
          <p className="text-[#9ca3af] mt-2">Global database of all tracked national teams.</p>
        </div>
        <div className="text-sm font-mono text-[#9ca3af] bg-[#111827] px-3 py-1 rounded border border-[#1f2937]">
          Showing {startIndex + 1}-{endIndex} of {totalTeams} teams
        </div>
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
            {currentTeams.map((team: any, idx: number) => {
              const globalRank = startIndex + idx + 1;
              return (
                <tr 
                  key={team.id}
                  className="hover:bg-[#1a2332] cursor-pointer transition-all border-l-4 border-transparent hover:border-[#10b981]"
                >
                  <td className="px-6 py-4 text-[#9ca3af]">
                    {globalRank}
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
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="flex justify-between items-center pt-4">
        <button
          onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
          disabled={currentPage === 1}
          className="bg-[#111827] hover:bg-[#1f2937] border border-[#1f2937] text-[#f9fafb] px-4 py-2 rounded transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Previous
        </button>
        <div className="text-[#9ca3af] font-mono text-sm">
          Page {currentPage} of {totalPages}
        </div>
        <button
          onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
          disabled={currentPage === totalPages}
          className="bg-[#111827] hover:bg-[#1f2937] border border-[#1f2937] text-[#f9fafb] px-4 py-2 rounded transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Next
        </button>
      </div>
    </div>
  );
}
