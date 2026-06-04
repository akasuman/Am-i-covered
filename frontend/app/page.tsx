"use client";

import { useState, useRef, useEffect } from "react";

export default function Home() {
  const [query, setQuery] = useState("");
  const [messages, setMessages] = useState([
    { role: "ai", content: "Hello! I am your AI insurance assistant. You can ask me general questions, or click the paperclip to upload your own policy PDF!" }
  ]);
  const [isLoading, setIsLoading] = useState(false);
  const [isUploading, setIsUploading] = useState(false); // NEW: Track upload status
  
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  // ==========================================
  // ROUTE 1: SENDING MESSAGES
  // ==========================================
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return; 

    const newMessages = [...messages, { role: "user", content: query }];
    setMessages(newMessages);
    setQuery(""); 
    setIsLoading(true);

    try {
      const response = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ history: newMessages }), 
      });
      
      const data = await response.json();
      setMessages([...newMessages, { role: "ai", content: data.reply }]);
      
    } catch (error) {
      setMessages([...newMessages, { role: "ai", content: "Error: Could not reach the Python server. Is it running?" }]);
    } finally {
      setIsLoading(false);
    }
  };

  // ==========================================
  // ROUTE 2: UPLOADING PDFS
  // ==========================================
  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    
    // Create a form payload just like a standard HTML file upload
    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch("http://127.0.0.1:8000/upload", {
        method: "POST",
        body: formData, // No JSON headers needed for FormData!
      });

      const data = await response.json();
      
      // Have the AI announce it successfully read the file!
      setMessages(prev => [...prev, { role: "ai", content: `📁 ${data.message} I am ready to answer questions about it.` }]);
    } catch (error) {
      setMessages(prev => [...prev, { role: "ai", content: "❌ Error: Failed to upload the document." }]);
    } finally {
      setIsUploading(false);
      // Reset the input so you can upload the same file again if needed
      e.target.value = ''; 
    }
  };

  return (
    <main className="flex min-h-screen flex-col items-center py-12 px-4 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-slate-900 via-slate-950 to-black text-white font-sans">
      
      <div className="text-center mb-8">
        <h1 className="text-4xl font-extrabold mb-2 bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-indigo-400">
          Am I Covered?
        </h1>
        <p className="text-slate-400 font-medium">Your Personal Policy Assistant</p>
      </div>

      <div className="w-full max-w-3xl bg-white/5 backdrop-blur-xl rounded-3xl border border-white/10 shadow-[0_0_40px_rgba(0,0,0,0.5)] flex flex-col h-[650px] overflow-hidden">
        
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {messages.map((msg, index) => (
            <div key={index} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`max-w-[80%] rounded-2xl px-6 py-4 shadow-lg ${
                msg.role === "user" 
                  ? "bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-br-sm" 
                  : "bg-white/10 text-slate-200 border border-white/5 rounded-bl-sm"
              }`}>
                {msg.content}
              </div>
            </div>
          ))}
          
          {isLoading && (
            <div className="flex justify-start">
              <div className="bg-white/10 border border-white/5 rounded-2xl rounded-bl-sm px-6 py-4 flex gap-2 items-center">
                <div className="w-2 h-2 bg-blue-500 rounded-full animate-bounce"></div>
                <div className="w-2 h-2 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                <div className="w-2 h-2 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        <form onSubmit={handleSubmit} className="p-5 bg-black/40 border-t border-white/10 flex gap-3 backdrop-blur-md items-center">
          
          {/* THE NEW UPLOAD BUTTON */}
          <input 
            type="file" 
            accept=".pdf" 
            id="file-upload" 
            className="hidden" 
            onChange={handleFileUpload} 
          />
          <label 
            htmlFor="file-upload" 
            className={`cursor-pointer flex items-center justify-center p-4 rounded-xl border border-white/10 transition-all ${
              isUploading ? 'bg-indigo-600/50 animate-pulse' : 'bg-white/5 hover:bg-white/10 hover:border-white/20'
            }`}
            title="Upload Policy PDF"
          >
            {isUploading ? (
               <span className="text-indigo-300 font-bold text-sm">...</span>
            ) : (
              <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-slate-400 hover:text-white transition-colors">
                <path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"></path>
              </svg>
            )}
          </label>

          <input
            suppressHydrationWarning
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="E.g., What happens if I hit a deer?"
            className="flex-1 bg-white/5 border border-white/10 text-white rounded-xl px-5 py-4 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 transition-all placeholder-slate-500"
          />
          <button
            suppressHydrationWarning
            type="submit"
            disabled={isLoading || isUploading}
            className="bg-blue-600 hover:bg-indigo-500 disabled:bg-slate-800 disabled:text-slate-500 text-white px-8 py-4 rounded-xl font-bold transition-all shadow-[0_0_15px_rgba(37,99,235,0.4)] hover:shadow-[0_0_25px_rgba(99,102,241,0.6)]"
          >
            Send
          </button>
        </form>
      </div>
    </main>
  );
}