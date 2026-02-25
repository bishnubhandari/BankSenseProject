'use client';

import Link from 'next/link';
import { useQuery } from '@tanstack/react-query';
import { bankAPI } from '@/utils/api';
import { BankCard } from '@/components/BankCard';
import { Search, Sparkles, TrendingUp } from 'lucide-react';
import { useState } from 'react';

export default function HomePage() {
    const [searchQuery, setSearchQuery] = useState('');

    const { data: banksData, isLoading } = useQuery({
        queryKey: ['banks'],
        queryFn: async () => {
            const response = await bankAPI.getAll();
            return response.data;
        },
    });

    const banks = banksData || [];
    const filteredBanks = banks.filter((bank: any) =>
        bank.name.toLowerCase().includes(searchQuery.toLowerCase())
    );

    return (
        <div className="min-h-screen">
            {/* Header */}
            <header className="glass-effect sticky top-0 z-50 border-b border-gray-200">
                <div className="container mx-auto px-4 py-4">
                    <div className="flex items-center justify-between">
                        <Link href="/" className="flex items-center gap-2">
                            <Sparkles className="w-8 h-8 text-blue-600" />
                            <h1 className="text-2xl font-bold text-gradient">BankSense</h1>
                        </Link>
                        <nav className="flex items-center gap-6">
                            <Link href="/compare" className="flex items-center gap-2 text-gray-700 hover:text-blue-600 transition-colors">
                                <TrendingUp className="w-5 h-5" />
                                <span className="font-semibold">Compare Banks</span>
                            </Link>
                            <Link href="/admin" className="btn-secondary text-sm">
                                Admin Portal
                            </Link>
                        </nav>
                    </div>
                </div>
            </header>

            {/* Hero Section */}
            <section className="container mx-auto px-4 py-16">
                <div className="text-center max-w-3xl mx-auto mb-12 animate-fade-in">
                    <h2 className="text-5xl font-bold mb-4 text-gradient">
                        AI-Powered Chatbots for Your Business
                    </h2>
                    <p className="text-xl text-gray-400 mb-8">
                        Deploy intelligent, LLM-powered chatbots trained on your data. Instant answers, 24/7 support, seamless integration.
                    </p>

                    {/* Search Bar */}
                    <div className="relative max-w-xl mx-auto">
                        <Search className="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-500 w-5 h-5" />
                        <input
                            type="text"
                            placeholder="Search for a bank..."
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            className="input-field pl-12"
                        />
                    </div>
                </div>

                {/* Banks Grid */}
                {isLoading ? (
                    <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-6">
                        {[...Array(8)].map((_, i) => (
                            <div key={i} className="card animate-pulse">
                                <div className="h-24 bg-gray-200 rounded mb-4"></div>
                                <div className="h-4 bg-gray-200 rounded w-3/4"></div>
                            </div>
                        ))}
                    </div>
                ) : filteredBanks.length > 0 ? (
                    <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-6 animate-slide-up">
                        {filteredBanks.map((bank: any) => (
                            <BankCard key={bank.id} bank={bank} />
                        ))}
                    </div>
                ) : (
                    <div className="text-center py-16">
                        <p className="text-gray-500 text-lg">No banks found matching "{searchQuery}"</p>
                    </div>
                )}
            </section>

            {/* Footer */}
            <footer className="bg-gray-900 text-white py-8 mt-16">
                <div className="container mx-auto px-4 text-center">
                    <p className="text-gray-400">
                        © 2024 BankSense. Powered by AI for better banking decisions.
                    </p>
                </div>
            </footer>
        </div>
    );
}
