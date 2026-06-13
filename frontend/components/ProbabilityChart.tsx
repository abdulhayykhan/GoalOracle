"use client";

import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

interface HistoryData {
  timestamp: string;
  win_probability: number;
  final_probability: number;
}

export default function ProbabilityChart({ data }: { data: HistoryData[] }) {
  const chartData = data.map(d => ({
    time: new Date(d.timestamp).toLocaleDateString() + ' ' + new Date(d.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    Win: d.win_probability * 100,
    Final: d.final_probability * 100
  }));

  if (!data || data.length === 0) {
    return <div className="text-gray-500 h-64 flex items-center justify-center">No prediction history available.</div>;
  }

  return (
    <div className="h-96 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={chartData} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
          <XAxis dataKey="time" stroke="#9ca3af" fontSize={12} tickFormatter={(val) => val.split(' ')[0]} />
          <YAxis stroke="#9ca3af" fontSize={12} domain={[0, 100]} tickFormatter={(val) => `${val}%`} />
          <Tooltip 
            contentStyle={{ backgroundColor: '#1f2937', borderColor: '#374151', color: '#f3f4f6' }}
            itemStyle={{ color: '#f3f4f6' }}
            formatter={(value: any) => [`${Number(value).toFixed(1)}%`]}
          />
          <Legend />
          <Line type="monotone" dataKey="Win" stroke="#3b82f6" strokeWidth={2} dot={{ r: 4 }} activeDot={{ r: 6 }} />
          <Line type="monotone" dataKey="Final" stroke="#10b981" strokeWidth={2} dot={{ r: 4 }} activeDot={{ r: 6 }} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
