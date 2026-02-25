'use client';

import { useState, useRef, useEffect } from 'react';
import { Send, Loader2, Bot, Menu as MenuIcon, User } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { motion, AnimatePresence } from 'framer-motion';

interface Message {
    role: 'user' | 'assistant';
    content: string;
}

interface ChatInterfaceProps {
    bankSlug: string;
    bankName?: string;
    themeColor?: string;
    placeholder?: string;
    botName?: string;
    welcomeMessage?: string;
    botAvatarUrl?: string; // New prop
}

export function ChatInterface({
    bankSlug,
    bankName = 'BankSense',
    themeColor = '#3b82f6',
    placeholder = 'How can I assist you?',
    botName = 'AI Assistant',
    welcomeMessage,
    botAvatarUrl
}: ChatInterfaceProps) {
    const [messages, setMessages] = useState<Message[]>([]);
    const [input, setInput] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [sessionId, setSessionId] = useState('');
    const messagesEndRef = useRef<HTMLDivElement>(null);
    const messagesStartRef = useRef<HTMLDivElement>(null);
    const textareaRef = useRef<HTMLTextAreaElement>(null);

    const [wsConnected, setWsConnected] = useState(false);
    const wsRef = useRef<WebSocket | null>(null);

    const [showDetailsForm, setShowDetailsForm] = useState(false);
    const [detailsSubmitted, setDetailsSubmitted] = useState(false);
    const [formName, setFormName] = useState('');
    const [formMobile, setFormMobile] = useState('');

    useEffect(() => {
        if (textareaRef.current) {
            textareaRef.current.style.height = 'auto';
            textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 120)}px`;
        }
    }, [input]);

    useEffect(() => {
        if (!sessionId) return;
        let ws: WebSocket | null = null;
        let reconnectTimeout: NodeJS.Timeout;
        const connect = () => {
            const hostname = typeof window !== 'undefined' ? window.location.hostname : 'localhost';
            const wsUrl = `ws://${hostname}:8000/ws/chat/user/${sessionId}`;
            ws = new WebSocket(wsUrl);
            ws.onopen = () => setWsConnected(true);
            ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    if (data.type === 'new_message') {
                        setMessages(prev => {
                            const role = (data.sender_type === 'agent' || data.sender_type === 'bot') ? 'assistant' : 'user';
                            return [...prev, { role: role, content: data.content }];
                        });
                        if (data.content.includes('Connecting you to a live agent') && !detailsSubmitted) {
                            setShowDetailsForm(true);
                        }
                    }
                } catch (e) { }
            };
            ws.onclose = () => { setWsConnected(false); reconnectTimeout = setTimeout(connect, 3000); };
            wsRef.current = ws;
        };
        connect();
        return () => { if (ws) ws.close(); if (reconnectTimeout) clearTimeout(reconnectTimeout); };
    }, [sessionId, detailsSubmitted]);

    useEffect(() => {
        const initializeSession = async () => {
            const storageKey = `chat_session_${bankSlug}`;
            const storedSessionId = localStorage.getItem(storageKey);
            if (storedSessionId) {
                setSessionId(storedSessionId);
                setIsLoading(true);
                try {
                    const res = await fetch(`http://127.0.0.1:8000/api/chat/session/${storedSessionId}`);
                    if (res.ok) {
                        const data = await res.json();
                        if (data.history && Array.isArray(data.history) && data.history.length > 0) {
                            const loadedMessages = data.history.filter((m: any) => m.role === 'user' || m.role === 'assistant');
                            setMessages(loadedMessages);
                            setIsLoading(false);
                            return;
                        }
                    } else { localStorage.removeItem(storageKey); }
                } catch (e) { }
            }
            const newSessionId = `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
            setSessionId(newSessionId);
            localStorage.setItem(storageKey, newSessionId);
            sendInitialMessage(newSessionId);
        };
        initializeSession();
    }, [bankSlug]);

    const scrollToBottom = () => {
        if (messages.length <= 1) messagesStartRef.current?.scrollIntoView({ behavior: 'smooth' });
        else messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => { scrollToBottom(); }, [messages, isLoading]);

    const sendInitialMessage = async (sid: string) => {
        setIsLoading(true);
        try {
            const response = await fetch(`http://127.0.0.1:8000/api/chat/bank/${bankSlug}/agentic`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: 'Hi', session_id: sid })
            });
            const data = await response.json();
            if (data.session_id && data.session_id !== sid) {
                setSessionId(data.session_id);
                localStorage.setItem(`chat_session_${bankSlug}`, data.session_id);
            }
            setMessages([{ role: 'assistant', content: data.response }]);
        } catch (error) {
            setMessages([{ role: 'assistant', content: "Sorry, I'm having trouble connecting right now." }]);
        } finally { setIsLoading(false); }
    };

    const goToHome = async () => {
        setIsLoading(true);
        const newSessionId = `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
        setSessionId(newSessionId);
        localStorage.setItem(`chat_session_${bankSlug}`, newSessionId);
        setMessages([]);
        try {
            const response = await fetch(`http://127.0.0.1:8000/api/chat/bank/${bankSlug}/agentic`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: 'Hi', session_id: newSessionId })
            });
            const data = await response.json();
            setMessages([{ role: 'assistant', content: data.response }]);
            setInput('');
        } catch (error) { console.error(error); } finally { setIsLoading(false); }
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!input.trim() || isLoading) return;
        const userMessage: Message = { role: 'user', content: input };
        setMessages((prev) => [...prev, userMessage]);
        setInput('');
        setIsLoading(true);
        try {
            const response = await fetch(`http://127.0.0.1:8000/api/chat/bank/${bankSlug}/agentic`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: input, session_id: sessionId, history: messages })
            });
            const data = await response.json();
            const assistantMessage: Message = { role: 'assistant', content: data.response };
            setMessages((prev) => [...prev, assistantMessage]);

            const meta = data.metadata || {};
            const isHandoff = (meta.decision_type === 'tool_call' &&
                (meta.tool_call?.name === 'live_agent_handover' || meta.tool_call?.name === 'handoff_to_agent')) ||
                data.response.includes('Connecting you to a live agent');

            if (isHandoff && !detailsSubmitted) {
                setShowDetailsForm(true);
            }

            handleWorkflowCompletion(data.response, [...messages, userMessage, assistantMessage]);
        } catch (error) {
            setMessages((prev) => [...prev, { role: 'assistant', content: 'Sorry, request failed due to connection error.' }]);
        } finally {
            setIsLoading(false);
            setTimeout(() => { if (textareaRef.current) textareaRef.current.focus(); }, 100);
        }
    };

    const handleDetailsSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            // 1. Update Context (Name/Mobile)
            await fetch(`http://127.0.0.1:8000/api/chat/session/${sessionId}/context`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ full_name: formName, mobile_number: formMobile })
            });

            // 2. Request Handoff (Enter Queue)
            await fetch(`http://127.0.0.1:8000/api/chat/session/${sessionId}/handoff`, {
                method: 'POST'
            });

            setDetailsSubmitted(true);
            setShowDetailsForm(false);

            setMessages(prev => [...prev, {
                role: 'assistant',
                content: 'Thank you. I am connecting you to a live agent now. Please wait a moment...'
            }]);
        } catch (e) {
            console.error(e);
            // Don't close form on error, maybe show error?
            // For now just close to avoid stuck state
            setShowDetailsForm(false);
        }
    };

    const handleWorkflowCompletion = (response: string, currentHistory: Message[]) => {
        if (response.includes('✅') || response.includes('successful')) {
            setTimeout(async () => {
                const homeResponse = await fetch(`http://127.0.0.1:8000/api/chat/bank/${bankSlug}/agentic`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ message: 'show menu', session_id: sessionId, history: currentHistory })
                });
                const homeData = await homeResponse.json();
                setMessages((prev) => [...prev, { role: 'assistant', content: `**What else can I help you with?**\n\n${homeData.response}` }]);
            }, 2000);
        }
    };

    const handleMenuClick = (menuText: string) => {
        const userMessage: Message = { role: 'user', content: menuText };
        setMessages((prev) => [...prev, userMessage]);
        setIsLoading(true);
        fetch(`http://127.0.0.1:8000/api/chat/bank/${bankSlug}/agentic`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: menuText, session_id: sessionId, history: messages })
        })
            .then(res => res.json())
            .then(data => {
                const assistantMessage: Message = { role: 'assistant', content: data.response };
                setMessages((prev) => [...prev, assistantMessage]);
                handleWorkflowCompletion(data.response, [...messages, userMessage, assistantMessage]);
            })
            .catch(() => setMessages(prev => [...prev, { role: 'assistant', content: "Error processing request." }]))
            .finally(() => setIsLoading(false));
    };

    const extractMenuItems = (content: string): string[] => {
        const items: string[] = [];
        const menuMatch = content.match(/📋 \*\*Quick Menu:\*\*([\s\S]*?)(?=⚠️|$)/);
        if (menuMatch) {
            const mainItems = menuMatch[1].match(/• ([^\n]+)/g);
            if (mainItems) mainItems.forEach(item => items.push(item.replace('• ', '').trim()));
        }
        const submenuMatch = content.match(/🔘 SUBMENU:\n([^\n]+)/);
        if (submenuMatch) submenuMatch[1].split('|').forEach(item => item.trim() && items.push(item.trim()));
        const optionsMatch = content.match(/Options:\n([\s\S]*?)(?=$)/);
        if (optionsMatch) optionsMatch[1].match(/- ([^\n]+)/g)?.forEach(item => items.push(item.replace('- ', '').trim()));
        if (content.includes('**Would you like to start over?**')) { items.push('Yes'); items.push('No'); }
        return items;
    };

    const renderMessage = (message: Message, index: number) => {
        const isBot = message.role === 'assistant';
        const menuItems = isBot ? extractMenuItems(message.content) : [];
        let displayContent = message.content;
        if (menuItems.length > 0) {
            displayContent = displayContent
                .replace(/📋 \*\*Quick Menu:\*\*([\s\S]*?)(?=⚠️|$)/, '')
                .replace(/🔘 SUBMENU:\n([^\n]+)/, '')
                .replace(/Options:\n([\s\S]*?)(?=$)/, '')
                .replace(/- \*\*Yes:\*\* Restart the process/, '')
                .replace(/- \*\*No:\*\* Return to main menu/, '');
        }

        return (
            <motion.div
                initial={{ opacity: 0, y: 20, scale: 0.95 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                transition={{ duration: 0.3, ease: 'easeOut' }}
                key={index}
                className={`flex w-full mb-4 ${isBot ? 'justify-start' : 'justify-end'}`}
            >
                <div className={`flex flex-col max-w-[75%] ${isBot ? 'items-start' : 'items-end'}`}>
                    <div className={`relative px-4 py-3 text-[13px] leading-relaxed shadow-sm transition-all ${isBot ? 'bg-white/10 backdrop-blur-md text-slate-100 border border-white/10 rounded-2xl rounded-tl-sm' : 'text-white rounded-2xl rounded-tr-sm shadow-md'}`} style={!isBot ? { backgroundColor: themeColor } : {}}>
                        <ReactMarkdown remarkPlugins={[remarkGfm]} components={{ p: ({ node, ...props }) => <p className="mb-1.5 last:mb-0" {...props} />, strong: ({ node, ...props }) => <strong className="font-semibold text-white" {...props} />, ul: ({ node, ...props }) => <ul className="mb-1.5 pl-4 space-y-0.5 list-disc" {...props} />, ol: ({ node, ...props }) => <ol className="mb-1.5 pl-4 space-y-0.5 list-decimal" {...props} />, li: ({ node, ...props }) => <li className="" {...props} />, code: ({ node, ...props }) => <code className="bg-black/20 px-1 py-0.5 rounded text-[11px] font-mono" {...props} /> }}>
                            {displayContent}
                        </ReactMarkdown>
                    </div>
                    {isBot && menuItems.length > 0 && (
                        <div className="mt-2 grid grid-cols-1 sm:grid-cols-2 gap-2 w-full animate-in fade-in slide-in-from-top-2 duration-500">
                            {menuItems.map((item, idx) => (
                                <button key={idx} onClick={() => handleMenuClick(item)} className="px-3 py-2 rounded-lg text-[12px] font-medium transition-all hover:-translate-y-0.5 hover:shadow-lg border border-white/10 hover:border-white/20 bg-white/5 backdrop-blur-sm text-left truncate active:scale-95 flex items-center gap-2 group">
                                    <div className="w-1.5 h-1.5 rounded-full bg-blue-400 group-hover:bg-blue-300 transition-colors" style={{ backgroundColor: themeColor }} />
                                    <span className="text-slate-200 group-hover:text-white truncate">{item}</span>
                                </button>
                            ))}
                        </div>
                    )}
                </div>
            </motion.div>
        );
    };

    return (
        <div className="flex flex-col h-full bg-[#0B0F19] relative overflow-hidden font-sans">
            <div className="absolute inset-0 pointer-events-none">
                <div className="absolute top-[-20%] left-[-10%] w-[500px] h-[500px] rounded-full bg-blue-600/10 blur-[100px]" style={{ backgroundColor: `${themeColor}10` }} />
                <div className="absolute bottom-[-20%] right-[-10%] w-[400px] h-[400px] rounded-full bg-purple-600/10 blur-[100px]" />
            </div>

            <AnimatePresence>
                {showDetailsForm && (
                    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="absolute inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
                        <motion.div initial={{ scale: 0.9, y: 20 }} animate={{ scale: 1, y: 0 }} className="bg-[#0f172a] border border-slate-700 p-6 rounded-2xl w-full max-w-sm shadow-2xl relative">
                            <button onClick={() => setShowDetailsForm(false)} className="absolute top-4 right-4 text-slate-500 hover:text-white"><div className="w-5 h-5">✕</div></button>
                            <div className="w-12 h-12 rounded-full bg-blue-900/40 flex items-center justify-center text-blue-400 mb-4 mx-auto"><User className="w-6 h-6" /></div>
                            <h3 className="text-lg font-bold text-white mb-2 text-center">Connect with an Agent</h3>
                            <p className="text-sm text-slate-400 mb-6 text-center">Please provide your details so we can assist you better.</p>
                            <form onSubmit={handleDetailsSubmit} className="space-y-4">
                                <div><label className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1 block">Full Name</label><input value={formName} onChange={e => setFormName(e.target.value)} placeholder="e.g. John Doe" className="w-full bg-slate-800 border border-slate-700 text-white rounded-lg px-4 py-2.5 text-sm focus:border-blue-500 outline-none transition-colors" required /></div>
                                <div><label className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1 block">Mobile Number</label><input value={formMobile} onChange={e => setFormMobile(e.target.value)} placeholder="e.g. 9841..." className="w-full bg-slate-800 border border-slate-700 text-white rounded-lg px-4 py-2.5 text-sm focus:border-blue-500 outline-none transition-colors" required /></div>
                                <button type="submit" className="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium py-2.5 rounded-lg transition-colors shadow-lg shadow-blue-900/20">Start Chat</button>

                            </form>
                        </motion.div>
                    </motion.div>
                )}
            </AnimatePresence>

            <div className="flex-1 overflow-y-auto p-3 space-y-3 scrollbar-thin scrollbar-thumb-white/10 hover:scrollbar-thumb-white/20">
                <div ref={messagesStartRef} />
                <AnimatePresence initial={false}>
                    {messages.map((message, index) => renderMessage(message, index))}
                </AnimatePresence>
                {isLoading && (
                    <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="flex justify-start">
                        <div className="bg-white/5 border border-white/5 backdrop-blur-md rounded-2xl px-5 py-4 flex items-center gap-3">
                            <div className="flex gap-1">
                                <span className="w-1.5 h-1.5 rounded-full bg-sky-400 animate-bounce [animation-delay:-0.3s]" style={{ backgroundColor: themeColor }} />
                                <span className="w-1.5 h-1.5 rounded-full bg-sky-400 animate-bounce [animation-delay:-0.15s]" style={{ backgroundColor: themeColor }} />
                                <span className="w-1.5 h-1.5 rounded-full bg-sky-400 animate-bounce" style={{ backgroundColor: themeColor }} />
                            </div>
                            <span className="text-xs font-medium text-slate-400/80 tracking-wide uppercase">Processing</span>
                        </div>
                    </motion.div>
                )}
                <div ref={messagesEndRef} className="h-4" />
            </div>

            <div className="flex-none bg-[#0B0F19] border-t border-white/5 px-2 pt-2 pb-1 shadow-[0_-5px_20px_rgba(0,0,0,0.5)] z-20">
                <div className="max-w-4xl mx-auto bg-white/5 backdrop-blur-xl border border-white/10 rounded-xl p-0.5 shadow-xl relative group focus-within:border-white/20 transition-all">
                    <form onSubmit={handleSubmit} className="flex gap-1.5 items-end">
                        <button type="button" onClick={goToHome} className="p-1.5 text-slate-400 hover:text-white hover:bg-white/10 rounded-lg transition-all" title="Reset / Menu"><MenuIcon className="w-5 h-5" /></button>
                        <textarea ref={textareaRef} value={input} autoFocus={true} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSubmit(e); } }} placeholder={placeholder} rows={1} className="flex-1 bg-transparent text-white placeholder-slate-500 text-[13px] p-2 focus:outline-none resize-none max-h-32 min-h-[36px] leading-relaxed scrollbar-hide" disabled={isLoading} />
                        <button type="submit" disabled={!input.trim() || isLoading} className="p-1.5 bg-blue-600 hover:bg-blue-500 text-white rounded-lg disabled:opacity-50 disabled:cursor-not-allowed shadow-lg shadow-blue-500/20 transition-all hover:scale-105 active:scale-95" style={{ backgroundColor: input.trim() ? themeColor : undefined }}>
                            {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                        </button>
                    </form>
                </div>
                <div className="h-6 flex items-center justify-center">
                    <p className="text-center text-[10px] text-slate-500 font-medium tracking-wide">{bankName} uses AI. Responses may not be 100% accurate.</p>
                </div>
            </div>
        </div>
    );
}
