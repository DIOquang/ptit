import React from "react";
import { Sparkles, Facebook, Twitter, Linkedin, Instagram } from "lucide-react";

export function Footer() {
  return (
    <footer className="bg-white border-t border-[#E5E7EB] pt-16 pb-8">
      <div className="container mx-auto px-4 md:px-8">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-12 mb-12">
          
          {/* Column 1: Logo & Description */}
          <div className="flex flex-col gap-6">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 bg-[#0068FF] rounded-lg flex items-center justify-center text-white">
                <Sparkles size={20} />
              </div>
              <h2 className="font-black text-xl tracking-tighter text-[#111827]">Board<span className="text-[#0068FF]">Vision</span></h2>
            </div>
            <p className="text-[#6B7280] leading-relaxed max-w-sm">
              Smart whiteboard digitizer. Effortlessly transform your physical boards into interactive digital learning materials.
            </p>
            <div className="flex items-center gap-4 text-[#4B5563]">
              <a href="#" className="w-10 h-10 rounded-full border border-[#E5E7EB] flex items-center justify-center hover:text-[#0068FF] hover:border-[#0068FF] transition-colors">
                <Facebook size={18} />
              </a>
              <a href="#" className="w-10 h-10 rounded-full border border-[#E5E7EB] flex items-center justify-center hover:text-[#0068FF] hover:border-[#0068FF] transition-colors">
                <Twitter size={18} />
              </a>
              <a href="#" className="w-10 h-10 rounded-full border border-[#E5E7EB] flex items-center justify-center hover:text-[#0068FF] hover:border-[#0068FF] transition-colors">
                <Linkedin size={18} />
              </a>
              <a href="#" className="w-10 h-10 rounded-full border border-[#E5E7EB] flex items-center justify-center hover:text-[#0068FF] hover:border-[#0068FF] transition-colors">
                <Instagram size={18} />
              </a>
            </div>
          </div>

          {/* Column 2: Company Links */}
          <div className="flex flex-col gap-6">
            <h3 className="font-bold text-[#111827] uppercase tracking-wider text-sm">Company</h3>
            <ul className="flex flex-col gap-4 text-[#4B5563]">
              <li><a href="#" className="hover:text-[#0068FF] transition-colors">Home</a></li>
              <li><a href="#" className="hover:text-[#0068FF] transition-colors">About us</a></li>
              <li><a href="#" className="hover:text-[#0068FF] transition-colors">Features</a></li>
              <li><a href="#" className="hover:text-[#0068FF] transition-colors">Privacy policy</a></li>
            </ul>
          </div>

          {/* Column 3: Get In Touch */}
          <div className="flex flex-col gap-6">
            <h3 className="font-bold text-[#111827] uppercase tracking-wider text-sm">Get In Touch</h3>
            <ul className="flex flex-col gap-4 text-[#4B5563]">
              <li>+84 936 923 716</li>
              <li>contact@boardvision.ai</li>
              <li>119 Pho Duc Chinh, Ba Dinh, Hanoi</li>
            </ul>
          </div>

        </div>

        <div className="border-t border-[#E5E7EB] pt-8 flex flex-col md:flex-row items-center justify-center text-center text-[#6B7280] text-sm">
          <p>Copyright 2026 BoardVision - All Rights Reserved.</p>
        </div>
      </div>
    </footer>
  );
}
