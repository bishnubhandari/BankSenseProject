'use client';

import { useState } from 'react';
import { MessageCircle, X, Minimize2 } from 'lucide-react';
import { ChatInterface } from './ChatInterface';

interface FloatingChatProps {
    bankSlug: string;
    bankName: string;
    themeColor: string;
    botName?: string;
    welcomeMessage?: string;
    logoUrl?: string;
    botAvatarUrl?: string;
}

export default function FloatingChat({
    bankSlug,
    bankName,
    themeColor,
    botName = `${bankName} Saathi`,
    welcomeMessage,
    logoUrl,
    botAvatarUrl
}: FloatingChatProps) {
    const [isOpen, setIsOpen] = useState(false);
    const [isMinimized, setIsMinimized] = useState(false);

    // Display avatar priority: Bot Avatar -> Bank Logo -> Default
    const displayAvatar = botAvatarUrl || logoUrl;

    return (
        <>
            {/* Chat Window */}
            {isOpen && (
                <div
                    className={`fixed right-0 z-50 transition-all duration-300 flex flex-col
                        ${isMinimized ? 'bottom-24 right-6 w-0 h-0 opacity-0 overflow-hidden' : 'bottom-0 top-0 left-0 sm:left-auto sm:top-auto sm:bottom-24 sm:right-6 sm:w-[400px] sm:h-[600px] h-[100dvh] w-full'}
                    `}
                >
                    <div className="h-full bg-slate-900 border border-white/20 sm:rounded-2xl shadow-2xl overflow-hidden flex flex-col">
                        {/* Chat Header */}
                        <div
                            className="px-6 py-4 flex items-center justify-between border-b border-white/10"
                            style={{ backgroundColor: themeColor }}
                        >
                            <div className="flex items-center gap-3">
                                <div className="w-10 h-10 bg-white/20 rounded-full flex items-center justify-center overflow-hidden">
                                    {displayAvatar ? (
                                        <img src={displayAvatar} alt={botName} className="w-full h-full object-cover" />
                                    ) : (
                                        <MessageCircle className="w-6 h-6 text-white" />
                                    )}
                                </div>
                                <div>
                                    <h3 className="font-bold text-white">{botName}</h3>
                                    <p className="text-xs text-white/80">AI Assistant • Online</p>
                                </div>
                            </div>
                            <div className="flex items-center gap-2">
                                <button
                                    onClick={() => setIsMinimized(!isMinimized)}
                                    className="p-2 hover:bg-white/10 rounded-lg transition-colors"
                                >
                                    <Minimize2 className="w-5 h-5 text-white" />
                                </button>
                                <button
                                    onClick={() => setIsOpen(false)}
                                    className="p-2 hover:bg-white/10 rounded-lg transition-colors"
                                >
                                    <X className="w-5 h-5 text-white" />
                                </button>
                            </div>
                        </div>

                        {/* Chat Interface */}
                        <div className="flex-1 overflow-hidden bg-slate-900 relative">
                            <ChatInterface
                                bankSlug={bankSlug}
                                bankName={bankName}
                                themeColor={themeColor}
                                botName={botName}
                                welcomeMessage={welcomeMessage}
                            />
                        </div>
                    </div>
                </div>
            )}

            {/* Floating Button */}
            <button
                onClick={() => {
                    setIsOpen(!isOpen);
                    setIsMinimized(false);
                }}
                className="fixed bottom-6 right-6 w-16 h-16 rounded-full shadow-2xl flex items-center justify-center z-50 hover:scale-110 transition-all group overflow-hidden"
                style={{ backgroundColor: themeColor }}
            >
                {isOpen ? (
                    <X className="w-7 h-7 text-white" />
                ) : (
                    <>
                        {botAvatarUrl ? (
                            <img src={botAvatarUrl} alt="Chat" className="w-full h-full object-cover" />
                        ) : (
                            <MessageCircle className="w-7 h-7 text-white" />
                        )}
                        {/* Notification Dot - only show if no avatar or maybe overlay it? */}
                        {!botAvatarUrl && <span className="absolute top-0 right-0 w-4 h-4 bg-red-500 rounded-full border-2 border-white animate-pulse"></span>}
                    </>
                )}

                {/* Ripple Effect */}
                {!isOpen && (
                    <span
                        className="absolute inset-0 rounded-full animate-ping opacity-75"
                        style={{ backgroundColor: themeColor }}
                    ></span>
                )}
            </button>

            {/* Tooltip */}
            {!isOpen && (
                <div className="fixed bottom-6 right-24 bg-slate-800 text-white px-4 py-2 rounded-lg shadow-lg z-40 animate-bounce">
                    <p className="text-sm font-medium">Need help? Chat with us!</p>
                    <div
                        className="absolute right-0 top-1/2 -translate-y-1/2 translate-x-2 w-0 h-0 border-8 border-transparent border-l-slate-800"
                    ></div>
                </div>
            )}
        </>
    );
}
