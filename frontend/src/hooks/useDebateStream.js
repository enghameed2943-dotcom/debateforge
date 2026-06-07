import { useState, useRef, useCallback } from "react";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

export default function useDebateStream() {
  const [messages, setMessages] = useState([]);
  const [verdict, setVerdict] = useState(null);
  const [status, setStatus] = useState("idle"); // idle | running | complete | error
  const esRef = useRef(null);

  const startDebate = useCallback((question, domain = "general", rounds = 2) => {
    // Reset state
    setMessages([]);
    setVerdict(null);
    setStatus("running");

    const params = new URLSearchParams({ question, domain, rounds });
    const url = `${API_BASE}/api/v1/debate/stream?${params}`;

    const es = new EventSource(url);
    esRef.current = es;

    es.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);

        switch (data.event) {
          case "start":
            setMessages((prev) => [
              ...prev,
              { type: "system", agent: "system", content: `Debate started: ${data.content.debate_id}`, timestamp: Date.now() },
            ]);
            break;

          case "round_start":
            setMessages((prev) => [
              ...prev,
              { type: "round", agent: "system", content: `Round ${data.content.round}`, timestamp: Date.now() },
            ]);
            break;

          case "thinking":
            setMessages((prev) => [
              ...prev,
              { type: "thinking", agent: data.agent, content: data.content, timestamp: Date.now() },
            ]);
            break;

          case "message":
            setMessages((prev) => [
              ...prev,
              { type: "message", agent: data.agent, content: data.content, timestamp: Date.now() },
            ]);
            break;

          case "verdict":
            setVerdict(data.content);
            setMessages((prev) => [
              ...prev,
              { type: "verdict", agent: "synthesizer", content: data.content, timestamp: Date.now() },
            ]);
            break;

          case "complete":
            setStatus("complete");
            es.close();
            break;

          default:
            break;
        }
      } catch (err) {
        console.error("SSE parse error:", err);
      }
    };

    es.onerror = () => {
      setStatus("error");
      es.close();
    };
  }, []);

  const reset = useCallback(() => {
    if (esRef.current) {
      esRef.current.close();
    }
    setMessages([]);
    setVerdict(null);
    setStatus("idle");
  }, []);

  return { messages, verdict, status, startDebate, reset };
}
