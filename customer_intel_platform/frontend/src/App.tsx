import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query';
import { fetchFeedback } from './api/client';
import { PulseChart } from './features/dashboard/PulseChart';
import { FeedbackTable } from './features/dashboard/FeedbackTable';
import { ChatInterface } from './features/chat/ChatInterface';

const queryClient = new QueryClient();

function Dashboard() {
  const { data: feedback, isLoading } = useQuery({ 
    queryKey: ['feedback'], 
    queryFn: fetchFeedback 
  });

  if (isLoading) return <div className="p-10 text-center">Loading Intelligence Platform...</div>;
  if (!feedback) return <div>No Data</div>;

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-7xl mx-auto space-y-8">
        <header className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Customer Intelligence</h1>
          <p className="text-gray-500">Real-time insights from your feedback data</p>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Main Content */}
          <div className="lg:col-span-2 space-y-8">
            <section>
              <h2 className="text-lg font-semibold mb-4 text-gray-700">Sentiment Pulse</h2>
              <PulseChart data={feedback} />
            </section>

            <section>
              <h2 className="text-lg font-semibold mb-4 text-gray-700">Recent Feedback</h2>
              <FeedbackTable data={feedback} />
            </section>
          </div>

          {/* Sidebar Chat */}
          <div className="lg:col-span-1">
             <div className="sticky top-8">
                <ChatInterface />
             </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Dashboard />
    </QueryClientProvider>
  );
}

export default App;