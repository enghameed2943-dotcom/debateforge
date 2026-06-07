import { useState } from "react";
import DebateFeed from "./components/DebateFeed";
import VerdictPanel from "./components/VerdictPanel";
import QuestionForm from "./components/QuestionForm";
import useDebateStream from "./hooks/useDebateStream";

export default function App() {
  const [question, setQuestion] = useState("");
  const [domain, setDomain] = useState("general");
  const { messages, verdict, status, startDebate, reset } = useDebateStream();

  const handleSubmit = (q, d) => {
    setQuestion(q);
    setDomain(d);
    startDebate(q, d);
  };

  return (
    <div className="min-h-screen bg-gray-50 font-sans">
      <header className="bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between">
        <div>
          <h1 className="text-xl font-medium text-gray-900">DebateForge</h1>
          <p className="text-sm text-gray-500">Adversarial multi-agent reasoning</p>
        </div>
        <span className="text-xs bg-purple-100 text-purple-800 px-3 py-1 rounded-full">
          Track 3: Agent Society
        </span>
      </header>

      <main className="max-w-5xl mx-auto px-4 py-8">
        {status === "idle" && (
          <QuestionForm onSubmit={handleSubmit} />
        )}

        {(status === "running" || status === "complete") && (
          <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
            <div className="lg:col-span-3">
              <DebateFeed messages={messages} status={status} />
            </div>
            <div className="lg:col-span-2">
              <VerdictPanel verdict={verdict} status={status} onReset={reset} />
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
