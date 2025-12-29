import React, { useMemo } from 'react';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts';
import { FeedbackItem } from '@/api/client';

interface Props {
  data: FeedbackItem[];
}

export const PulseChart: React.FC<Props> = ({ data }) => {
  // Aggregate data by Date
  const chartData = useMemo(() => {
    const grouped: Record<string, { count: number; sentiment: number }> = {};
    
    data.forEach(item => {
      const date = new Date(item.created_at).toLocaleDateString();
      if (!grouped[date]) grouped[date] = { count: 0, sentiment: 0 };
      grouped[date].count += 1;
      grouped[date].sentiment += item.metadata.sentiment_score;
    });

    return Object.keys(grouped).map(date => ({
      date,
      sentiment: Number((grouped[date].sentiment / grouped[date].count).toFixed(2)),
      volume: grouped[date].count
    })).sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime());
  }, [data]);

  return (
    <div className="h-64 w-full bg-white p-4 rounded-xl shadow-sm border border-gray-100">
      <h3 className="text-sm font-semibold text-gray-500 mb-4">Sentiment Trend (30 Days)</h3>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={chartData}>
          <defs>
            <linearGradient id="colorSentiment" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#8884d8" stopOpacity={0.8}/>
              <stop offset="95%" stopColor="#8884d8" stopOpacity={0}/>
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="date" fontSize={12} tickLine={false} axisLine={false} />
          <YAxis domain={[-1, 1]} fontSize={12} tickLine={false} axisLine={false} />
          <Tooltip />
          <Area type="monotone" dataKey="sentiment" stroke="#8884d8" fillOpacity={1} fill="url(#colorSentiment)" />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};