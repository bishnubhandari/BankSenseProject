'use client';

import { useState, useEffect, useRef } from 'react';
import { Send, Loader2, Menu as MenuIcon, ArrowLeft } from 'lucide-react';

interface Message {
    role: 'user' | 'assistant';
    content: string;
}

interface AgenticChatProps {
    bankSlug: string;
    bankName: string;
}

export default function AgenticChat({ bankSlug, bankName }: AgenticChatProps) {
    const [messages, setMessages] = useState<Message[]>([]);
    const [input, setInput] = useState('');
    const [loading, setLoading] = useState(false);
    const [sessionId, setSessionId] = useState('');
    const [wsConnected, setWsConnected] = useState(false);
    const [showMenu, setShowMenu] = useState(false);
    const messagesEndRef = useRef<HTMLDivElement>(null);
    const wsRef = useRef<WebSocket | null>(null);

    useEffect(() => {
        const initializeSession = async () => {
            const storageKey = `chat_session_${bankSlug}`;
            const storedSessionId = localStorage.getItem(storageKey);

            if (storedSessionId) {
                setSessionId(storedSessionId);
                setLoading(true);
                try {
                    const res = await fetch(`http://127.0.0.1:8000/api/chat/session/${storedSessionId}`);
                    if (res.ok) {
                        const data = await res.json();
                        if (data.history && Array.isArray(data.history) && data.history.length > 0) {
                            const loadedMessages = data.history.filter((m: any) => m.role === 'user' || m.role === 'assistant');
                            setMessages(loadedMessages);
                            setLoading(false);
                            return;
                        }
                    } else {
                        localStorage.removeItem(storageKey);
                    }
                } catch (e) {
                    console.error("Failed to restore session:", e);
                }
            }

            // Fallback
            const newSessionId = `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
            setSessionId(newSessionId);
            localStorage.setItem(storageKey, newSessionId);
            sendMessage('Hi', true);
        };
        initializeSession();
    }, [bankSlug]);

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages]);

    // WebSocket Connection with Auto-Reconnect
    useEffect(() => {
        if (!sessionId) return;

        let ws: WebSocket | null = null;
        let reconnectTimeout: NodeJS.Timeout;
        let pingInterval: NodeJS.Timeout;

        const connect = () => {
            const hostname = typeof window !== 'undefined' ? window.location.hostname : 'localhost';
            const wsUrl = `ws://${hostname}:8000/ws/chat/user/${sessionId}`;
            ws = new WebSocket(wsUrl);

            ws.onopen = () => {
                console.log("Connected to User WS");
                setWsConnected(true);
                // Keep-alive
                pingInterval = setInterval(() => {
                    if (ws?.readyState === WebSocket.OPEN) {
                        ws.send(JSON.stringify({ type: 'ping' }));
                    }
                }, 30000);
            };

            ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);

                    // DEBUG: Log incoming data
                    console.log("WS Data Received:", data);

                    if (data.type === 'new_message') {
                        setMessages(prev => [...prev, {
                            role: data.sender_type === 'agent' || data.sender_type === 'bot' ? 'assistant' : 'user',
                            content: data.content || `[Empty Message: ${JSON.stringify(data)}]`
                        }]);
                    }
                } catch (e) { }
            };

            ws.onclose = () => {
                console.log("WS Closed. Reconnecting in 3s...");
                setWsConnected(false);
                if (pingInterval) clearInterval(pingInterval);
                reconnectTimeout = setTimeout(connect, 3000);
            };

            wsRef.current = ws;
        };

        connect();

        return () => {
            if (ws) {
                ws.onclose = null;
                ws.close();
            }
            if (reconnectTimeout) clearTimeout(reconnectTimeout);
            if (pingInterval) clearInterval(pingInterval);
        }
    }, [sessionId]);

    const sendMessage = async (messageText: string, isInitial = false) => {
        if (!messageText.trim() && !isInitial) return;

        const userMessage = messageText.trim();

        if (!isInitial) {
            setMessages(prev => [...prev, { role: 'user', content: userMessage }]);
        }

        setInput('');
        setLoading(true);

        try {
            const response = await fetch(`http://127.0.0.1:8000/api/chat/bank/${bankSlug}/agentic`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: userMessage,
                    session_id: sessionId,
                    history: messages
                })
            });

            const data = await response.json();

            if (data.session_id && data.session_id !== sessionId) {
                setSessionId(data.session_id);
                localStorage.setItem(`chat_session_${bankSlug}`, data.session_id);
            }

            const responseText = data.response || "I'm having trouble connecting. Please try again.";
            setMessages(prev => [...prev, { role: 'assistant', content: responseText }]);
        } catch (error) {
            console.error('Error:', error);
            setMessages(prev => [...prev, {
                role: 'assistant',
                content: 'Sorry, I encountered an error. Please try again.'
            }]);
        } finally {
            setLoading(false);
        }
    };

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        sendMessage(input);
    };

    const handleMenuClick = (menuText: string) => {
        sendMessage(menuText);
    };

    const extractMenuItems = (content: string): string[] => {
        if (!content) return [];
        const menuMatch = content.match(/📋 \*\*Quick Menu:\*\*([\s\S]*?)(?=⚠️|$)/);
        if (!menuMatch) return [];

        const menuText = menuMatch[1];
        const items: string[] = [];

        // Extract main menu items (•)
        const mainItems = menuText.match(/• ([^\n]+)/g);
        if (mainItems) {
            mainItems.forEach(item => {
                items.push(item.replace('• ', '').trim());
            });
        }

        // Extract sub-menu items (-)
        const subItems = menuText.match(/- ([^\n]+)/g);
        if (subItems) {
            subItems.forEach(item => {
                items.push(item.replace('- ', '').trim());
            });
        }

        return items;
    };

    const renderMessage = (message: Message, index: number) => {
        const isBot = message.role === 'assistant';
        const menuItems = isBot ? extractMenuItems(message.content) : [];

        // Clean content for display (remove menu section if showing as buttons)
        let displayContent = message.content;
        if (menuItems.length > 0) {
            displayContent = displayContent.replace(/📋 \*\*Quick Menu:\*\*([\s\S]*?)(?=⚠️|$)/, '');
        }

        return (
            <div key={index} className={`flex ${isBot ? 'justify-start' : 'justify-end'} mb-4`}>
                <div className={`max-w-[80%] ${isBot ? 'bg-slate-800/50' : 'bg-blue-600'} rounded-2xl px-4 py-3`}>
                    <div className="text-sm text-white whitespace-pre-wrap">
                        {displayContent ? displayContent : <span className="text-red-400 italic">Error: Empty Message Content</span>}
                    </div>

                    {/* Menu Buttons */}
                    {menuItems.length > 0 && (
                        <div className="mt-4 space-y-2">
                            {menuItems.map((item, idx) => (
                                <button
                                    key={idx}
                                    onClick={() => handleMenuClick(item)}
                                    className="w-full text-left px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm transition-colors flex items-center gap-2"
                                >
                                    <MenuIcon className="w-4 h-4" />
                                    {item}
                                </button>
                            ))}
                        </div>
                    )}
                </div>
            </div>
        );
    };

    return (
        <div className="flex flex-col h-[600px] bg-slate-900/50 border border-white/10 rounded-2xl overflow-hidden">
            {/* Header */}
            <div className="bg-gradient-to-r from-blue-600 to-purple-600 p-4 flex items-center gap-3">
                <div className="w-10 h-10 bg-white/20 rounded-full flex items-center justify-center">
                    <MenuIcon className="w-6 h-6 text-white" />
                </div>
                <div>
                    <h3 className="font-bold text-white">{bankName} Saathi</h3>
                    <p className="text-xs text-white/80 flex items-center gap-1">
                        AI Assistant • {wsConnected ? 'Connected' : 'Reconnecting...'}
                        <span className={`w-1.5 h-1.5 rounded-full ${wsConnected ? 'bg-green-400' : 'bg-red-400'}`} title={wsConnected ? 'Connected' : 'Disconnected'}></span>
                    </p>
                </div>
            </div>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
                {messages.map((message, index) => renderMessage(message, index))}

                {loading && (
                    <div className="flex justify-start mb-4">
                        <div className="bg-slate-800/50 rounded-2xl px-4 py-3 flex items-center gap-2">
                            <Loader2 className="w-4 h-4 text-blue-400 animate-spin" />
                            <span className="text-sm text-slate-300">Typing...</span>
                        </div>
                    </div>
                )}

                <div ref={messagesEndRef} />
            </div>

            {/* Input */}
            <form onSubmit={handleSubmit} className="p-4 border-t border-white/10">
                <div className="flex gap-2">
                    <input
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder="Type your message..."
                        className="flex-1 px-4 py-3 bg-slate-800 border border-white/10 rounded-xl text-white placeholder-slate-400 focus:outline-none focus:border-blue-500"
                        disabled={loading}
                    />
                    <button
                        type="submit"
                        disabled={loading || !input.trim()}
                        className="px-6 py-3 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-xl transition-colors flex items-center gap-2"
                    >
                        <Send className="w-5 h-5" />
                    </button>
                </div>
            </form>
        </div>
    );
}
