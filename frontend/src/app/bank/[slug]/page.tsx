'use client';

import { useParams } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { bankAPI } from '@/utils/api';
import { Building2, Phone, Mail, MapPin, Globe, Award, Users, TrendingUp, Shield, Clock, ChevronLeft, ChevronRight } from 'lucide-react';
import FloatingChat from '@/components/FloatingChat';
import { useState, useEffect } from 'react';

export default function BankChatPage() {
    const params = useParams();
    const bankSlug = params.slug as string;
    const [currentSlide, setCurrentSlide] = useState(0);

    const { data: bank, isLoading } = useQuery({
        queryKey: ['bank', bankSlug],
        queryFn: async () => {
            const response = await bankAPI.getBySlug(bankSlug);
            return response.data;
        },
    });

    // Slider images - banking themed
    const slides = [
        {
            title: "Digital Banking Made Easy",
            subtitle: "Experience seamless online banking with our advanced platform",
            gradient: "from-blue-600 to-purple-600"
        },
        {
            title: "Secure Your Future",
            subtitle: "Trusted banking solutions for your financial growth",
            gradient: "from-emerald-600 to-teal-600"
        },
        {
            title: "24/7 Customer Support",
            subtitle: "We're here to help you anytime, anywhere",
            gradient: "from-orange-600 to-red-600"
        },
        {
            title: "Competitive Interest Rates",
            subtitle: "Maximize your savings with our best-in-class rates",
            gradient: "from-indigo-600 to-blue-600"
        }
    ];

    // Auto-play slider
    useEffect(() => {
        const timer = setInterval(() => {
            setCurrentSlide((prev) => (prev + 1) % slides.length);
        }, 5000); // Change slide every 5 seconds

        return () => clearInterval(timer);
    }, [slides.length]);

    const nextSlide = () => {
        setCurrentSlide((prev) => (prev + 1) % slides.length);
    };

    const prevSlide = () => {
        setCurrentSlide((prev) => (prev - 1 + slides.length) % slides.length);
    };

    if (isLoading) {
        return (
            <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900">
                <div className="text-center">
                    <div className="w-16 h-16 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
                    <p className="text-slate-300">Loading bank information...</p>
                </div>
            </div>
        );
    }

    if (!bank) {
        return (
            <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900">
                <div className="text-center">
                    <h2 className="text-2xl font-bold text-white mb-4">Bank not found</h2>
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900">
            {/* Hero Section with Slider */}
            <div className="relative h-[700px] overflow-hidden">
                {/* Slider Container */}
                <div className="relative h-full">
                    {slides.map((slide, index) => (
                        <div
                            key={index}
                            className={`absolute inset-0 transition-all duration-1000 ${index === currentSlide
                                ? 'opacity-100 scale-100'
                                : 'opacity-0 scale-105'
                                }`}
                        >
                            {/* Gradient Background */}
                            <div className={`absolute inset-0 bg-gradient-to-br ${slide.gradient} opacity-20`}></div>

                            {/* Animated Shapes */}
                            <div className="absolute inset-0">
                                <div className="absolute top-20 left-20 w-72 h-72 bg-white/5 rounded-full blur-3xl animate-pulse"></div>
                                <div className="absolute bottom-20 right-20 w-96 h-96 bg-white/5 rounded-full blur-3xl animate-pulse" style={{ animationDelay: '1s' }}></div>
                            </div>
                        </div>
                    ))}

                    {/* Content Overlay */}
                    <div className="absolute inset-0 flex items-center justify-center z-10">
                        <div className="container mx-auto px-6 text-center">
                            {/* Bank Logo */}
                            {bank.logo_url ? (
                                <img
                                    src={bank.logo_url}
                                    alt={bank.name}
                                    className="h-24 mx-auto mb-8 drop-shadow-2xl"
                                />
                            ) : (
                                <div
                                    className="w-24 h-24 mx-auto mb-8 rounded-2xl flex items-center justify-center shadow-2xl"
                                    style={{ backgroundColor: bank.theme_color }}
                                >
                                    <Building2 className="w-12 h-12 text-white" />
                                </div>
                            )}

                            {/* Bank Name */}
                            <h1 className="text-6xl font-bold text-white mb-6 drop-shadow-lg">
                                {bank.name}
                            </h1>

                            {/* Tagline */}
                            <p className="text-2xl text-slate-300 mb-8 max-w-2xl mx-auto">
                                {slides[currentSlide].subtitle}
                            </p>

                            {/* CTA Button */}
                            <a
                                href={bank.website_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-flex items-center gap-2 px-8 py-4 rounded-xl font-semibold text-white shadow-2xl hover:scale-105 transition-transform"
                                style={{ backgroundColor: bank.theme_color }}
                            >
                                <Globe className="w-5 h-5" />
                                Visit Official Website
                            </a>
                        </div>
                    </div>

                    {/* Slider Navigation */}
                    <button
                        onClick={prevSlide}
                        className="absolute left-4 top-1/2 -translate-y-1/2 p-3 rounded-full bg-white/10 hover:bg-white/20 text-white transition-colors z-20"
                    >
                        <ChevronLeft size={24} />
                    </button>
                    <button
                        onClick={nextSlide}
                        className="absolute right-4 top-1/2 -translate-y-1/2 p-3 rounded-full bg-white/10 hover:bg-white/20 text-white transition-colors z-20"
                    >
                        <ChevronRight size={24} />
                    </button>

                    {/* Slider Dots */}
                    <div className="absolute bottom-8 left-1/2 -translate-x-1/2 flex space-x-2 z-20">
                        {slides.map((_, index) => (
                            <button
                                key={index}
                                onClick={() => setCurrentSlide(index)}
                                className={`w-3 h-3 rounded-full transition-all ${index === currentSlide ? 'bg-white' : 'bg-white/50 hover:bg-white/75'
                                    }`}
                            ></button>
                        ))}
                    </div>
                </div>
            </div>

            {/* Features Section */}
            <div className="container mx-auto px-6 py-20">
                <h2 className="text-4xl font-bold text-white text-center mb-16">
                    Why Choose {bank.name}?
                </h2>

                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
                    {/* Feature 1 */}
                    <div className="bg-white/5 backdrop-blur-lg border border-white/10 rounded-2xl p-8 hover:bg-white/10 transition-all hover:scale-105">
                        <div
                            className="w-16 h-16 rounded-xl flex items-center justify-center mb-6"
                            style={{ backgroundColor: `${bank.theme_color}20` }}
                        >
                            <Shield className="w-8 h-8" style={{ color: bank.theme_color }} />
                        </div>
                        <h3 className="text-xl font-bold text-white mb-3">Secure Banking</h3>
                        <p className="text-slate-400">
                            Advanced security measures to protect your assets and transactions
                        </p>
                    </div>

                    {/* Feature 2 */}
                    <div className="bg-white/5 backdrop-blur-lg border border-white/10 rounded-2xl p-8 hover:bg-white/10 transition-all hover:scale-105">
                        <div
                            className="w-16 h-16 rounded-xl flex items-center justify-center mb-6"
                            style={{ backgroundColor: `${bank.theme_color}20` }}
                        >
                            <Clock className="w-8 h-8" style={{ color: bank.theme_color }} />
                        </div>
                        <h3 className="text-xl font-bold text-white mb-3">24/7 Service</h3>
                        <p className="text-slate-400">
                            Round-the-clock customer support and online banking services
                        </p>
                    </div>

                    {/* Feature 3 */}
                    <div className="bg-white/5 backdrop-blur-lg border border-white/10 rounded-2xl p-8 hover:bg-white/10 transition-all hover:scale-105">
                        <div
                            className="w-16 h-16 rounded-xl flex items-center justify-center mb-6"
                            style={{ backgroundColor: `${bank.theme_color}20` }}
                        >
                            <TrendingUp className="w-8 h-8" style={{ color: bank.theme_color }} />
                        </div>
                        <h3 className="text-xl font-bold text-white mb-3">Best Rates</h3>
                        <p className="text-slate-400">
                            Competitive interest rates on savings and attractive loan options
                        </p>
                    </div>

                    {/* Feature 4 */}
                    <div className="bg-white/5 backdrop-blur-lg border border-white/10 rounded-2xl p-8 hover:bg-white/10 transition-all hover:scale-105">
                        <div
                            className="w-16 h-16 rounded-xl flex items-center justify-center mb-6"
                            style={{ backgroundColor: `${bank.theme_color}20` }}
                        >
                            <Award className="w-8 h-8" style={{ color: bank.theme_color }} />
                        </div>
                        <h3 className="text-xl font-bold text-white mb-3">Award Winning</h3>
                        <p className="text-slate-400">
                            Recognized excellence in banking services and customer satisfaction
                        </p>
                    </div>
                </div>
            </div>

            {/* Contact Section */}
            <div className="container mx-auto px-6 py-20">
                <div className="bg-white/5 backdrop-blur-lg border border-white/10 rounded-3xl p-12">
                    <h2 className="text-4xl font-bold text-white text-center mb-12">
                        Get in Touch
                    </h2>

                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
                        {/* Phone */}
                        <div className="text-center">
                            <div
                                className="w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4"
                                style={{ backgroundColor: `${bank.theme_color}20` }}
                            >
                                <Phone className="w-8 h-8" style={{ color: bank.theme_color }} />
                            </div>
                            <h3 className="text-lg font-semibold text-white mb-2">Phone</h3>
                            <p className="text-slate-400">+977-1-5970970</p>
                        </div>

                        {/* Email */}
                        <div className="text-center">
                            <div
                                className="w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4"
                                style={{ backgroundColor: `${bank.theme_color}20` }}
                            >
                                <Mail className="w-8 h-8" style={{ color: bank.theme_color }} />
                            </div>
                            <h3 className="text-lg font-semibold text-white mb-2">Email</h3>
                            <p className="text-slate-400">info@{bankSlug}.com</p>
                        </div>

                        {/* Location */}
                        <div className="text-center">
                            <div
                                className="w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4"
                                style={{ backgroundColor: `${bank.theme_color}20` }}
                            >
                                <MapPin className="w-8 h-8" style={{ color: bank.theme_color }} />
                            </div>
                            <h3 className="text-lg font-semibold text-white mb-2">Location</h3>
                            <p className="text-slate-400">Kathmandu, Nepal</p>
                        </div>

                        {/* Branches */}
                        <div className="text-center">
                            <div
                                className="w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4"
                                style={{ backgroundColor: `${bank.theme_color}20` }}
                            >
                                <Users className="w-8 h-8" style={{ color: bank.theme_color }} />
                            </div>
                            <h3 className="text-lg font-semibold text-white mb-2">Branches</h3>
                            <p className="text-slate-400">300+ Nationwide</p>
                        </div>
                    </div>
                </div>
            </div>

            {/* Footer */}
            <footer className="border-t border-white/10 py-8">
                <div className="container mx-auto px-6 text-center text-slate-400">
                    <p>© 2024 {bank.name}. All rights reserved.</p>
                    <p className="text-sm mt-2">Powered by BankSense AI</p>
                </div>
            </footer>

            {/* Floating Chat Widget */}
            <FloatingChat
                bankSlug={bankSlug}
                bankName={bank.name}
                themeColor={bank.theme_color}
                logoUrl={bank.logo_url}
                botAvatarUrl={bank.bot_avatar_url}
                welcomeMessage={bank.welcome_message}
            />
        </div>
    );
}
