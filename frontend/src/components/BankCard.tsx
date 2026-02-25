'use client';

import Link from 'next/link';
import { Building2 } from 'lucide-react';

interface BankCardProps {
    bank: {
        id: number;
        name: string;
        slug: string;
        logo_url?: string;
        theme_color: string;
    };
}

export function BankCard({ bank }: BankCardProps) {
    return (
        <Link href={`/bank/${bank.slug}`}>
            <div
                className="card group cursor-pointer overflow-hidden relative"
                style={{
                    borderTop: `4px solid ${bank.theme_color}`,
                }}
            >
                {/* Hover Effect Overlay */}
                <div
                    className="absolute inset-0 opacity-0 group-hover:opacity-10 transition-opacity duration-300"
                    style={{ backgroundColor: bank.theme_color }}
                ></div>

                {/* Logo */}
                <div className="flex items-center justify-center h-24 mb-4 relative">
                    {bank.logo_url ? (
                        <img
                            src={bank.logo_url}
                            alt={bank.name}
                            className="max-h-full max-w-full object-contain group-hover:scale-110 transition-transform duration-300"
                        />
                    ) : (
                        <Building2
                            className="w-16 h-16 group-hover:scale-110 transition-transform duration-300"
                            style={{ color: bank.theme_color }}
                        />
                    )}
                </div>

                {/* Bank Name */}
                <h3 className="text-center font-semibold text-gray-200 group-hover:text-blue-400 transition-colors">
                    {bank.name}
                </h3>

                {/* Chat Indicator */}
                <div className="mt-4 text-center">
                    <span className="text-sm text-gray-400 group-hover:text-blue-400 transition-colors">
                        Click to chat →
                    </span>
                </div>
            </div>
        </Link>
    );
}
