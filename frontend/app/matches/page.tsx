"use client";

import { useState, useEffect } from "react";
import { API_BASE } from "@/lib/api";

export default function MatchesPage() {
  const [matches, setMatches] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const limit = 50;

  const fetchMatches = async (currentOffset: number, append: boolean = false) => {
    try {
      const res = await fetch(`${API_BASE}/api/matches?limit=${limit}&offset=${currentOffset}`);
      if (!res.ok) throw new Error("Failed to fetch matches");
      const data = await res.json();
      
      if (append) {
        setMatches(prev => [...prev, ...data.matches]);
      } else {
        setMatches(data.matches);
      }
      setTotal(data.total);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  };

  useEffect(() => {
    fetchMatches(0);
  }, []);

  const handleLoadMore = () => {
    const nextOffset = offset + limit;
    setOffset(nextOffset);
    setLoadingMore(true);
    fetchMatches(nextOffset, true);
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center py-20">
        <div className="text-textSecondary animate-pulse">Loading matches...</div>
      </div>
    );
  }

  const formatEloChange = (before: number, after: number) => {
    if (before == null || after == null) return null;
    const diff = after - before;
    const isPositive = diff > 0;
    return (
      <span className={isPositive ? "text-primary" : "text-eliminated"}>
        {isPositive ? "+" : ""}{diff.toFixed(1)}
      </span>
    );
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="border-b border-gray-800 pb-4 flex justify-between items-end">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-textPrimary">Match History</h1>
          <p className="text-textSecondary mt-2">All completed matches and their impact on Elo ratings.</p>
        </div>
        {matches && matches.length > 0 && (
          <div className="text-sm font-mono text-textSecondary bg-card px-3 py-1 rounded border border-gray-800">
            Showing {matches.length} of {total} matches
          </div>
        )}
      </div>

      <div className="space-y-4">
        {(matches || []).map((match: any) => (
          <div key={match.id} className="bg-card border border-gray-800 rounded-lg p-6 flex flex-col md:flex-row md:items-center justify-between gap-6 hover:bg-gray-800 transition-colors">
            {/* Home Team */}
            <div className="flex-1 flex items-center justify-end space-x-6">
              <div className="text-right">
                <span className="font-bold text-textPrimary text-lg">{match.home_team_name}</span>
                <div className="text-sm font-mono mt-1">
                  {match.home_elo_before != null ? (
                    <>
                      <span className="text-textSecondary">{Number(match.home_elo_before).toFixed(1)}</span>{" "}
                      {formatEloChange(match.home_elo_before, match.home_elo_after)}
                    </>
                  ) : <span className="text-textSecondary">N/A</span>}
                </div>
              </div>
              <div className="font-mono text-4xl font-black text-textPrimary">{match.home_team_code}</div>
            </div>
            
            {/* Score & Stage */}
            <div className="flex flex-col items-center px-4 w-40 shrink-0">
              <div className="text-[10px] font-bold text-secondary uppercase tracking-widest mb-2 bg-secondary/10 px-2 py-1 rounded">
                {match.stage.replace(/_/g, ' ')}
              </div>
              <div className="font-black text-4xl text-textPrimary tracking-widest font-mono">
                {match.home_goals !== null ? `${match.home_goals} - ${match.away_goals}` : 'VS'}
              </div>
            </div>

            {/* Away Team */}
            <div className="flex-1 flex items-center justify-start space-x-6">
              <div className="font-mono text-4xl font-black text-textPrimary">{match.away_team_code}</div>
              <div className="text-left">
                <span className="font-bold text-textPrimary text-lg">{match.away_team_name}</span>
                <div className="text-sm font-mono mt-1">
                  {match.away_elo_before != null ? (
                    <>
                      <span className="text-textSecondary">{Number(match.away_elo_before).toFixed(1)}</span>{" "}
                      {formatEloChange(match.away_elo_before, match.away_elo_after)}
                    </>
                  ) : <span className="text-textSecondary">N/A</span>}
                </div>
              </div>
            </div>
          </div>
        ))}
        
        {(!matches || matches.length === 0) && (
          <div className="text-center py-12 text-textSecondary">
            No matches have been played yet.
          </div>
        )}
      </div>

      {matches && matches.length < total && (
        <div className="pt-6 flex justify-center">
          <button
            onClick={handleLoadMore}
            disabled={loadingMore}
            className="bg-card hover:bg-gray-800 border border-gray-700 text-textPrimary font-bold py-3 px-8 rounded-full transition-colors disabled:opacity-50"
          >
            {loadingMore ? "Loading..." : "Load More Matches"}
          </button>
        </div>
      )}
    </div>
  );
}
