'use client';

import { chatAPI } from '@/utils/api';
import { ChatInterface } from '@/components/ChatInterface';
import { ArrowLeft, TrendingUp } from 'lucide-react';
import Link from 'next/link';

export default function ComparePage() {
    const handleSendMessage = async (message: string, history: any[]) => {
        const response = await chatAPI.compareChat({
            message,
            history,
        });
        return response.data;
    };

    return (
        <div className="min-h-screen flex flex-col">
            {/* Header */}
            <header className="glass-effect border-b border-purple-200">
                <div className="container mx-auto px-4 py-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-4">
                            <Link href="/" className="text-gray-600 hover:text-gray-800">
                                <ArrowLeft className="w-6 h-6" />
                            </Link>

                            <div className="flex items-center gap-3">
                                <div className="w-12 h-12 rounded-full bg-gradient-to-r from-purple-600 to-blue-600 flex items-center justify-center">
                                    <TrendingUp className="w-7 h-7 text-white" />
                                </div>
                                <div>
                                    <h1 className="text-2xl font-bold text-gradient">
                                        BankSense Master Assistant
                                    </h1>
                                    <p className="text-sm text-gray-600">
                                        Compare products and services across all banks
                                    </p>
                                </div>
                            </div>
                        </div>

                        <Link href="/" className="btn-secondary text-sm">
                            Back to Banks
                        </Link>
                    </div>
                </div>
            </header>

            {/* Chat Container */}
            <div className="flex-1 container mx-auto px-4 py-6">
                <div className="h-full max-w-5xl mx-auto glass-effect rounded-2xl overflow-hidden">
                    <ChatInterface
                        onSendMessage={handleSendMessage}
                        themeColor="#7c3aed"
                        placeholder="Compare banks, products, interest rates, and more..."
                        botName="BankSense Master"
                    />
                </div>
            </div>

            {/* Suggestions */}
            <div className="container mx-auto px-4 pb-6">
                <div className="max-w-5xl mx-auto">
                    <p className="text-sm text-gray-600 mb-3">Try asking:</p>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        {[
                            'Compare savings account interest rates across all banks',
                            'Which bank offers the best home loan rates?',
                            'Compare credit card benefits and fees',
                            'What are the differences in fixed deposit rates?',
                        ].map((suggestion, index) => (
                            <div
                                key={index}
                                className="bg-white rounded-lg p-3 text-sm text-gray-700 hover:bg-purple-50 cursor-pointer transition-colors border border-gray-200"
                            >
                                {suggestion}
                            </div>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    );
}
