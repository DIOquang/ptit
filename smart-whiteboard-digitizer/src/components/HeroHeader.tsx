import React, { useRef } from "react";
import { Button } from "@/components/ui/button";
import { ImageIcon, Video } from "lucide-react";
import sidebarBg from "../assets/sidebar-bg.jpg";

interface HeroHeaderProps {
  isAnalyzing: boolean;
  onFileUpload: (e: React.ChangeEvent<HTMLInputElement>) => void;
  onVideoUpload: () => void;
}

export function HeroHeader({ isAnalyzing, onFileUpload, onVideoUpload }: HeroHeaderProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  return (
    <div id="digitizer-section" className="container mx-auto px-4 md:px-8 mt-6 mb-4">
      <div 
        className="relative w-full overflow-hidden rounded-[24px] bg-cover bg-center shadow-2xl"
        style={{
          backgroundImage: `linear-gradient(to right, rgba(0,0,0,0.85) 0%, rgba(0,0,0,0.3) 45%, rgba(0,0,0,0) 75%), url(${sidebarBg})`,
          height: '34vw',
          minHeight: '400px'
        }}
      >
        <div className="absolute flex flex-col items-start gap-3 md:gap-[1.2vw] max-w-[80%] md:max-w-[45%] bottom-[12%] left-[6vw] animate-in fade-in duration-2000">
          <h2 className="text-3xl sm:text-4xl lg:text-[max(3.8vw,24px)] font-bold text-white leading-tight drop-shadow-lg">
            Digitize your whiteboard
          </h2>
          
          <p className="hidden md:block text-white text-sm lg:text-[0.9vw] leading-relaxed opacity-90">
            Upload a photo or video of your whiteboard to automatically enhance, OCR, and organize your lesson content using Advanced AI.
          </p>
          
          <div className="flex flex-col sm:flex-row items-center gap-3 mt-1">
            <input
              ref={fileInputRef}
              type="file"
              className="hidden"
              accept="image/*"
              onChange={onFileUpload}
            />
            <Button
              disabled={isAnalyzing}
              onClick={() => fileInputRef.current?.click()}
              className="bg-white text-[#747474] hover:bg-[#fff4f2] border-none rounded-full px-5 py-3 md:px-[1.8vw] md:py-[0.8vw] h-auto text-xs md:text-[max(0.8vw,12px)] font-medium transition-all shadow-sm"
            >
              <ImageIcon size={16} className="mr-2 hidden sm:inline" />
              {isAnalyzing ? "Analyzing..." : "Upload Image"}
            </Button>
            
            <Button
              disabled={isAnalyzing}
              onClick={onVideoUpload}
              className="bg-[#0068FF] text-white hover:bg-[#0056D2] border-none rounded-full px-5 py-3 md:px-[1.8vw] md:py-[0.8vw] h-auto text-xs md:text-[max(0.8vw,12px)] font-medium transition-all shadow-md"
            >
              <Video size={16} className="mr-2 hidden sm:inline" />

              {isAnalyzing ? "Analyzing..." : "Upload Video"}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
