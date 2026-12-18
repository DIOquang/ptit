import React, { useRef, useState, useEffect } from "react";
import { Video, Loader2, CheckCircle2, LayoutGrid, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { VideoProcessor, Keyframe, ProcessingEvent } from "../lib/videoProcessor";
import { cn } from "@/lib/utils";

interface VideoUploaderProps {
  onAnalyze: (keyframes: string[]) => void;
  isAnalyzing: boolean;
}

export function VideoUploader({ onAnalyze, isAnalyzing }: VideoUploaderProps) {
  const [isProcessing, setIsProcessing] = useState(false);
  const [progress, setProgress] = useState(0);
  const [currentFrame, setCurrentFrame] = useState<string | null>(null);
  const [keyframes, setKeyframes] = useState<Keyframe[]>([]);
  const [selectedIndices, setSelectedIndices] = useState<Set<number>>(new Set());
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Reset state
    setKeyframes([]);
    setCurrentFrame(null);
    setSelectedIndices(new Set());
    setProgress(0);
    setIsProcessing(true);

    try {
      const processor = new VideoProcessor();
      const extracted = await processor.process(file, {
        onProgress: (p) => setProgress(p),
        onEvent: (event: ProcessingEvent) => {
          if (event.type === "progress" && event.frame) {
            setCurrentFrame(event.frame);
          } else if (event.type === "result" && event.dataUrl && event.time !== undefined) {
            const newKeyframe = { time: event.time, dataUrl: event.dataUrl };
            setKeyframes((prev) => {
              const exists = prev.some(k => Math.abs(k.time - newKeyframe.time) < 0.1);
              if (exists) return prev;
              
              const next = [...prev, newKeyframe];
              // Do not auto-select, let user choose manually
              return next;
            });
          }
        }
      });

      setKeyframes(extracted);
    } catch (error) {
      console.error("Failed to process video:", error);
      alert("There was an error processing the video.");
    } finally {
      setIsProcessing(false);
      setCurrentFrame(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const toggleSelection = (index: number) => {
    setSelectedIndices((prev) => {
      const next = new Set(prev);
      if (next.has(index)) {
        next.delete(index);
      } else {
        next.add(index);
      }
      return next;
    });
  };

  const handleConfirm = () => {
    const selectedDataUrls = keyframes
      .filter((_, i) => selectedIndices.has(i))
      .map((k) => k.dataUrl);
      
    if (selectedDataUrls.length === 0) return;
    onAnalyze(selectedDataUrls);
  };

  if (isProcessing) {
    return (
      <div className="space-y-8 py-8">
        <div className="flex flex-col items-center text-center">
          <div className="w-16 h-16 bg-blue-50 rounded-full flex items-center justify-center text-[#0068FF] mb-6 relative">
            <Loader2 size={32} className="animate-spin" />
            <div className="absolute inset-0 border-4 border-blue-100 border-t-transparent rounded-full animate-spin" style={{ animationDuration: '3s' }} />
          </div>
          <h3 className="text-2xl font-bold mb-2">Analyzing Video</h3>
          <p className="text-[#6B7280] max-w-md">
            Using AI-powered person masking to reconstruct the whiteboard. Results will appear below as they are found.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 max-w-6xl mx-auto">
          {/* Live Preview */}
          <div className="space-y-4">
            <div className="flex items-center gap-2 text-sm font-medium text-gray-500">
              <Play size={16} /> LIVE PROCESSING PREVIEW
            </div>
            <Card className="overflow-hidden border-2 border-blue-100 shadow-xl bg-black aspect-video relative">
              {currentFrame ? (
                <img src={currentFrame} className="w-full h-full object-contain" alt="Live Processing" />
              ) : (
                <div className="w-full h-full flex items-center justify-center text-gray-500">
                  <Loader2 className="animate-spin mr-2" /> Starting AI Model...
                </div>
              )}
              <div className="absolute bottom-4 left-4 right-4 space-y-2">
                <div className="flex justify-between text-xs text-white font-bold drop-shadow-md">
                  <span>PROGRESS</span>
                  <span>{Math.round(progress)}%</span>
                </div>
                <div className="h-1.5 w-full bg-white/20 rounded-full overflow-hidden backdrop-blur-sm">
                  <div 
                    className="h-full bg-[#0068FF] transition-all duration-300" 
                    style={{ width: `${progress}%` }}
                  />
                </div>
              </div>
            </Card>
          </div>

          {/* Real-time Results */}
          <div className="space-y-4">
            <div className="flex items-center gap-2 text-sm font-medium text-gray-500">
              <LayoutGrid size={16} /> EXTRACTED OUTPUTS ({keyframes.length})
            </div>
            <div className="grid grid-cols-1 gap-6 h-[500px] overflow-y-auto pr-4 pb-10 custom-scrollbar">
              {keyframes.length === 0 ? (
                <div className="col-span-2 border-2 border-dashed border-gray-200 rounded-xl flex flex-col items-center justify-center text-gray-400 py-12">
                  <LayoutGrid size={32} className="mb-2 opacity-20" />
                  <p className="text-sm">Waiting for clean frames...</p>
                </div>
              ) : (
                keyframes.map((kf, i) => (
                  <Card key={i} className="overflow-hidden animate-in fade-in zoom-in duration-300 border-2 border-blue-50 shadow-sm hover:shadow-md transition-shadow shrink-0 min-h-[200px]">
                    <div className="relative aspect-video bg-gray-900 flex items-center justify-center">
                      <img src={kf.dataUrl} className="w-full h-full object-contain" alt={`Result ${i}`} />
                      <div className="absolute bottom-1 right-1 bg-black/60 text-white text-[10px] px-1.5 py-0.5 rounded font-mono">
                        {Math.floor(kf.time / 60)}:{(kf.time % 60).toFixed(0).padStart(2, '0')}
                      </div>
                    </div>
                  </Card>
                )).reverse() // Show newest first
              )}
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (keyframes.length > 0) {
    return (
      <div className="space-y-6">
        <div className="flex justify-between items-end">
          <div>
            <h3 className="text-xl font-bold">Review Extracted Frames</h3>
            <p className="text-sm text-gray-500">
              We found {keyframes.length} stable frames (teacher removed). Select the ones you want to analyze.
            </p>
          </div>
          <div className="flex gap-3">
            <Button variant="outline" onClick={() => setKeyframes([])} disabled={isAnalyzing}>
              Cancel
            </Button>
            <Button 
              onClick={handleConfirm} 
              disabled={selectedIndices.size === 0 || isAnalyzing}
              className="bg-[#0068FF] hover:bg-[#0056D2] text-white"
            >
              {isAnalyzing ? (
                <><Loader2 size={16} className="animate-spin mr-2"/> Analyzing...</>
              ) : (
                `Analyze ${selectedIndices.size} Frames`
              )}
            </Button>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {keyframes.map((kf, i) => {
            const isSelected = selectedIndices.has(i);
            const minutes = Math.floor(kf.time / 60);
            const seconds = Math.floor(kf.time % 60).toString().padStart(2, "0");
            
            return (
              <Card 
                key={i} 
                className={cn(
                  "cursor-pointer transition-all overflow-hidden border-2",
                  isSelected ? "border-[#0068FF] shadow-md" : "border-transparent opacity-60"
                )}
                onClick={() => toggleSelection(i)}
              >
                <div className="relative aspect-video bg-black">
                  <img src={kf.dataUrl} className="w-full h-full object-contain" alt={`Frame ${i}`} />
                  <div className="absolute top-2 left-2 bg-black/60 text-white text-xs px-2 py-1 rounded font-mono">
                    ~{minutes}:{seconds}
                  </div>
                  {isSelected && (
                    <div className="absolute top-2 right-2 bg-[#0068FF] text-white rounded-full p-1">
                      <CheckCircle2 size={16} />
                    </div>
                  )}
                </div>
              </Card>
            );
          })}
        </div>
      </div>
    );
  }

  return (
    <div className="py-12">
      <input
        ref={fileInputRef}
        type="file"
        accept="video/*"
        className="hidden"
        onChange={handleFileUpload}
      />
      <div 
        className="border-2 border-dashed border-gray-300 rounded-2xl p-12 text-center hover:bg-gray-50 transition-colors cursor-pointer"
        onClick={() => fileInputRef.current?.click()}
      >
        <div className="w-16 h-16 bg-blue-50 rounded-full flex items-center justify-center text-[#0068FF] mx-auto mb-6">
          <Video size={32} />
        </div>
        <h3 className="text-xl font-bold mb-2">Upload Lecture Video</h3>
        <p className="text-gray-500 mb-6 max-w-md mx-auto">
          We use AI-powered person masking (YOLOv8) to automatically remove the teacher from the board and capture perfectly clean frames.
        </p>
        <Button className="bg-[#0068FF] hover:bg-[#0056D2] text-white">
          Select Video File
        </Button>
      </div>
    </div>
  );
}
