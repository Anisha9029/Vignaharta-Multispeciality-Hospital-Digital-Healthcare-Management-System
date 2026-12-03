/** Patient-only deterministic assistant: quick actions, real-record answers, navigation. */
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bot, Send, X } from "lucide-react";
import { post } from "../lib/api";

interface QuickReply {
  label: string;
  message: string;
}
interface ChatResponse {
  session_id: number;
  reply: string;
  intent: string;
  navigation: string | null;
  action: string;
  quick_replies: QuickReply[];
}
interface Msg {
  role: "user" | "assistant";
  content: string;
  navigation?: string | null;
}

const DEFAULT_QUICK_REPLIES: QuickReply[] = [
  { label: "My appointments", message: "What is my appointment status?" },
  { label: "Book a slot", message: "I want to book an appointment" },
  { label: "My nurse", message: "Who is my assigned nurse?" },
  { label: "Medicines", message: "What is my prescription status?" },
  { label: "Records", message: "Show my medical records" },
  { label: "Departments", message: "Which departments are available?" },
];

export function ChatWidget() {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [quickReplies, setQuickReplies] = useState(DEFAULT_QUICK_REPLIES);
  const logRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    logRef.current?.scrollTo({ top: logRef.current.scrollHeight });
  }, [messages, open]);

  const send = async (text: string) => {
    const message = text.trim();
    if (!message || busy) return;
    setInput("");
    setMessages((m) => [...m, { role: "user", content: message }]);
    setBusy(true);
    try {
      const out = await post<ChatResponse>("/chatbot/message", {
        message,
        session_id: sessionId ?? undefined,
      });
      setSessionId(out.session_id);
      setQuickReplies(out.quick_replies?.length ? out.quick_replies : DEFAULT_QUICK_REPLIES);
      setMessages((m) => [
        ...m,
        { role: "assistant", content: out.reply, navigation: out.navigation },
      ]);
    } catch (error) {
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          content: error instanceof Error ? error.message : "I couldn't reach the server. Please try again.",
        },
      ]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <button className="chat-fab" onClick={() => setOpen((v) => !v)} aria-label="Toggle patient assistant">
        {open ? <X size={22} /> : <Bot size={24} />}
      </button>
      {open && (
        <div className="chat-panel">
          <header>
            <span style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span className="dot" aria-hidden /> Patient Assistant
            </span>
            <button onClick={() => setOpen(false)} aria-label="Close chat">
              <X size={16} />
            </button>
          </header>
          <div className="chat-log" ref={logRef}>
            <div className="chat-msg assistant">
              Namaste! I can check your appointments, nurse, prescriptions, records and hospital
              departments from your own records. I am rule-based, not a doctor — for medical advice
              please consult one; for emergencies call 112.
            </div>
            {messages.map((m, i) => (
              <div key={i} className={`chat-msg ${m.role}`}>
                {m.content}
                {m.role === "assistant" && m.navigation && (
                  <button
                    className="btn btn-ghost sm mt-2"
                    onClick={() => { navigate(m.navigation!); setOpen(false); }}
                  >
                    Open page
                  </button>
                )}
              </div>
            ))}
            {busy && <div className="chat-msg assistant">…</div>}
          </div>
          <div className="chat-quick" aria-label="Quick questions">
            {quickReplies.map((quick) => (
              <button
                key={quick.label}
                className="btn btn-secondary sm"
                disabled={busy}
                onClick={() => void send(quick.message)}
              >
                {quick.label}
              </button>
            ))}
          </div>
          <div className="chat-input">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && void send(input)}
              placeholder="Ask about your appointments, nurse, medicines…"
              aria-label="Chat message"
            />
            <button className="btn btn-primary sm" onClick={() => void send(input)} disabled={busy} aria-label="Send message">
              <Send size={15} aria-hidden /> Send
            </button>
          </div>
        </div>
      )}
    </>
  );
}
