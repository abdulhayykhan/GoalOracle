"use client";

import { useState, useEffect } from "react";
import { getPredictions } from "@/lib/api";

export default function PredictionsPage() {
  const [predictions, setPredictions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getPredictions()
      .then((data) => {
        setPredictions(data);
        setLoading(false);
      })
      .catch((err) => {
        console.error(err);
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div className="flex justify-center items-center py-20">
        <div className="text-textSecondary animate-pulse">Loading predictions...</div>
      </div>
    );
  }

  if (predictions.length === 0) {
    return (
      <div className="flex flex-col justify-center items-center py-32 space-y-4">
        <div className="text-6xl animate-bounce">⚽</div>
        <div className="text-2xl font-bold tracking-tight text-primary animate-pulse">
          Waiting for first match result...
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div className="border-b border-gray-800 pb-4">
        <h1 className="text-3xl font-bold tracking-tight text-textPrimary">Tournament Predictions</h1>
        <p className="text-textSecondary mt-2 font-medium">Win probabilities based on current Elo ratings</p>
      </div>

      <div className="space-y-4 pt-4">
        {predictions.map((pred: any, idx: number) => {
          const percentage = (pred.win_probability * 100).toFixed(1);
          return (
            <div key={pred.id} className="relative bg-card rounded-lg border border-gray-800 p-4 overflow-hidden group">
              <div 
                className="absolute top-0 left-0 h-full bg-primary/20 -z-10 transition-all duration-1000 ease-out"
                style={{ width: `${Math.max(1, pred.win_probability * 100)}%` }}
              />
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-4">
                  <div className="font-mono text-3xl font-black w-16 text-center">{pred.code}</div>
                  <div className="font-bold tracking-tight text-lg text-textPrimary">{pred.name}</div>
                </div>
                <div className="font-mono text-xl text-primary font-bold">
                  {percentage}%
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
