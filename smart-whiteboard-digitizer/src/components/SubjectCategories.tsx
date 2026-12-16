import React, { useState } from "react";
import { Calculator, Zap, FlaskConical, Leaf, BookOpen, Landmark, Globe, Languages, Search } from "lucide-react";
import { cn } from "@/lib/utils";

export const subjects = [
  { id: "math", name: "Mathematics", icon: Calculator, color: "bg-blue-100 text-blue-600", bgImage: "linear-gradient(135deg, #e0f2fe 0%, #bae6fd 100%)" },
  { id: "physics", name: "Physics", icon: Zap, color: "bg-amber-100 text-amber-600", bgImage: "linear-gradient(135deg, #fef3c7 0%, #fde68a 100%)" },
  { id: "chemistry", name: "Chemistry", icon: FlaskConical, color: "bg-emerald-100 text-emerald-600", bgImage: "linear-gradient(135deg, #d1fae5 0%, #a7f3d0 100%)" },
  { id: "biology", name: "Biology", icon: Leaf, color: "bg-green-100 text-green-600", bgImage: "linear-gradient(135deg, #dcfce7 0%, #bbf7d0 100%)" },
  { id: "literature", name: "Literature", icon: BookOpen, color: "bg-rose-100 text-rose-600", bgImage: "linear-gradient(135deg, #ffe4e6 0%, #fecdd3 100%)" },
  { id: "history", name: "History", icon: Landmark, color: "bg-orange-100 text-orange-600", bgImage: "linear-gradient(135deg, #ffedd5 0%, #fed7aa 100%)" },
  { id: "geography", name: "Geography", icon: Globe, color: "bg-teal-100 text-teal-600", bgImage: "linear-gradient(135deg, #ccfbf1 0%, #99f6e4 100%)" },
  { id: "languages", name: "Languages", icon: Languages, color: "bg-indigo-100 text-indigo-600", bgImage: "linear-gradient(135deg, #e0e7ff 0%, #c7d2fe 100%)" },
  { id: "other", name: "Other", icon: Search, color: "bg-gray-100 text-gray-600", bgImage: "linear-gradient(135deg, #f3f4f6 0%, #e5e7eb 100%)" },
];

interface SubjectCategoriesProps {
  onCategorySelect?: (categoryId: string) => void;
}

export function SubjectCategories({ onCategorySelect }: SubjectCategoriesProps) {
  const [activeCategory, setActiveCategory] = useState<string | null>(null);

  const handleCategoryClick = (id: string) => {
    const newCategory = activeCategory === id ? null : id;
    setActiveCategory(newCategory);
    if (onCategorySelect) {
      onCategorySelect(newCategory || "");
    }
  };

  return (
    <div className="flex flex-col gap-4 mb-12 animate-in fade-in duration-700">
      <h2 className="text-2xl font-bold text-[#111827]">Explore Subjects</h2>
      <p className="text-[#6B7280] max-w-2xl text-sm leading-relaxed mb-4">
        Choose from a diverse range of subjects. Filter your digitized boards to quickly find lesson content, OCR notes, and quizzes for your specific study domain.
      </p>
      
      {/* Scrollable container for smaller screens, flex wrap for larger */}
      <div className="flex items-center gap-8 md:gap-14 lg:gap-20 overflow-x-auto pb-6 pt-2 scrollbar-hide px-1">
        {subjects.map((subject) => (
          <div 
            key={subject.id} 
            className="flex flex-col items-center gap-3 cursor-pointer shrink-0 group"
            onClick={() => handleCategoryClick(subject.id)}
          >
            <div 
              className={cn(
                "w-20 h-20 md:w-22 md:h-22 lg:w-24 lg:h-24 rounded-full flex items-center justify-center transition-all duration-300 shadow-sm border-[3px] border-white relative",
                activeCategory === subject.id 
                  ? "ring-4 ring-[#0068FF] ring-offset-2 scale-105" 
                  : "group-hover:scale-105 group-hover:shadow-md"
              )}
              style={{ background: subject.bgImage }}
            >
              <subject.icon size={30} strokeWidth={1.5} className={cn("transition-transform duration-300", activeCategory === subject.id ? "scale-110" : "group-hover:scale-110", subject.color.split(' ')[1])} />
            </div>
            <span className={cn(
              "text-[10px] font-black uppercase tracking-widest transition-all duration-300 px-3 py-1 rounded-full whitespace-nowrap shadow-sm",
              subject.color,
              activeCategory === subject.id 
                ? "ring-2 ring-offset-2 ring-[#0068FF] scale-110 shadow-md" 
                : "opacity-80 group-hover:opacity-100 group-hover:scale-105 group-hover:shadow-md"
            )}>
              {subject.name}
            </span>
          </div>
        ))}
      </div>
      
      <hr className="border-[#E5E7EB] mt-4" />
    </div>
  );
}
