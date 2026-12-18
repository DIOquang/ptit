import React, { useEffect, useState } from "react";
import { motion, AnimatePresence } from "motion/react";

interface Balloon {
  id: number;
  color: string;
  size: number;
  duration: number;
  delay: number;
  startX: string;
  endX: string;
}

const COLORS = [
  "#FF3B30", "#FF9500", "#FFCC00", "#4CD964",
  "#5AC8FA", "#007AFF", "#5856D6", "#FF2D55"
];

export function Balloons() {
  const [balloons, setBalloons] = useState<Balloon[]>([]);

  useEffect(() => {
    const handleTrigger = () => {
      const burstBalloons = Array.from({ length: 25 }).map((_, i) => ({
        id: Date.now() + Math.random() + i,
        color: COLORS[Math.floor(Math.random() * COLORS.length)],
        size: Math.random() * 30 + 40,
        duration: Math.random() * 3 + 4,
        delay: Math.random() * 2,
        startX: `${Math.random() * 100}vw`,
        endX: `${Math.random() * 100}vw`,
      }));
      setBalloons(prev => [...prev, ...burstBalloons]);
      setTimeout(() => {
        if (isActive) {
          setBalloons(prev => prev.filter(b => !burstBalloons.find(bb => bb.id === b.id)));
        }
      }, 7000);
    };

    window.addEventListener("trigger-balloons", handleTrigger);
    
    let isActive = true;
    const spawnBalloons = () => {
      if (!isActive) return;
      const count = 1;
      const newBalloons = Array.from({ length: count }).map(() => ({
        id: Date.now() + Math.random(),
        color: COLORS[Math.floor(Math.random() * COLORS.length)],
        size: Math.random() * 15 + 20,
        duration: Math.random() * 4 + 8,
        delay: Math.random() * 1,
        startX: `${90 + Math.random() * 20}vw`,
        endX: `-${10 + Math.random() * 20}vw`,
      }));
      setBalloons((prev) => [...prev.slice(-10), ...newBalloons]);
      setTimeout(spawnBalloons, 15000);
    };
    const initialTimeout = setTimeout(spawnBalloons, 1000);

    return () => {
      isActive = false;
      clearTimeout(initialTimeout);
      window.removeEventListener("trigger-balloons", handleTrigger);
    };
  }, []);

  return (
    <div className="pointer-events-none fixed inset-0 z-50 overflow-hidden">
      <AnimatePresence>
        {balloons.map((balloon) => (
          <motion.div
            key={balloon.id}
            initial={{ y: "110vh", x: balloon.startX, opacity: 0 }}
            animate={{
              y: "-20vh",
              x: balloon.endX,
              opacity: [0, 1, 1, 1, 0]
            }}
            transition={{
              y: { duration: balloon.duration, ease: "linear", delay: balloon.delay },
              x: { duration: balloon.duration, ease: "linear", delay: balloon.delay },
              opacity: { duration: balloon.duration, times: [0, 0.1, 0.8, 1], delay: balloon.delay }
            }}
            className="absolute flex flex-col items-center"
          >
            {/* Balloon Body */}
            <div
              className="relative rounded-[50%] shadow-lg"
              style={{
                width: `${balloon.size}px`,
                height: `${balloon.size * 1.2}px`,
                backgroundColor: balloon.color,
                background: `radial-gradient(circle at 30% 30%, white 0%, ${balloon.color} 20%, ${balloon.color} 80%, rgba(0,0,0,0.2) 100%)`
              }}
            >
              {/* Knot */}
              <div
                className="absolute -bottom-1.5 left-1/2 -translate-x-1/2"
                style={{
                  width: 0,
                  height: 0,
                  borderLeft: `${balloon.size * 0.15}px solid transparent`,
                  borderRight: `${balloon.size * 0.15}px solid transparent`,
                  borderBottom: `${balloon.size * 0.2}px solid ${balloon.color}`
                }}
              />
            </div>
            {/* String */}
            <div
              className="w-px opacity-30"
              style={{
                height: `${balloon.size * 2}px`,
                background: "linear-gradient(to bottom, #fff, transparent)"
              }}
            />
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
}
