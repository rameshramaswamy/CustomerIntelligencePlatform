import React from 'react';
import { FeedbackItem } from '@/api/client';
import { clsx } from 'clsx';

export const FeedbackTable: React.FC<{ data: FeedbackItem[] }> = ({ data }) => {
  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50 text-gray-500 font-medium">
            <tr>
              <th className="px-6 py-3">Source</th>
              <th className="px-6 py-3">Content</th>
              <th className="px-6 py-3">Category</th>
              <th className="px-6 py-3">Sentiment</th>
              <th className="px-6 py-3">Urgency</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {data.map((item) => (
              <tr key={item.id} className="hover:bg-gray-50">
                <td className="px-6 py-4 font-medium text-gray-900">{item.source}</td>
                <td className="px-6 py-4 max-w-md truncate text-gray-600" title={item.content}>
                  {item.content}
                </td>
                <td className="px-6 py-4">
                  <span className="px-2 py-1 rounded-full bg-blue-50 text-blue-700 text-xs font-medium">
                    {item.metadata.category}
                  </span>
                </td>
                <td className="px-6 py-4">
                   <div className={clsx(
                     "w-12 text-center py-1 rounded text-xs font-bold",
                     item.metadata.sentiment_score > 0 ? "bg-green-100 text-green-700" : 
                     item.metadata.sentiment_score < 0 ? "bg-red-100 text-red-700" : "bg-gray-100 text-gray-700"
                   )}>
                     {item.metadata.sentiment_score}
                   </div>
                </td>
                <td className="px-6 py-4">
                  {item.metadata.urgency === 'High' ? (
                    <span className="text-red-500 font-bold flex items-center gap-1">
                      Critical
                    </span>
                  ) : (
                    <span className="text-gray-500">Normal</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};