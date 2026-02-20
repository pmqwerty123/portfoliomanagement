import React from 'react';
import { Typography } from '@mui/material';

export default function HoldingsHeatmap({ holdings }) {
  return (
    <div className="lg:col-span-2">
      <Typography variant="h6" className="font-bold mb-4 text-slate-800">
        Holdings Performance Heatmap
      </Typography>
      
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {holdings.map((asset) => {
          const perf = parseFloat(asset.perf);
          const alloc = parseFloat(asset.alloc || 0); // Ensure alloc exists
          
          // Generate the dynamic gradient based on perf & alloc
          const gradientStyle = getDynamicGradient(perf, alloc);

          return (
            <div 
              key={asset.ticker} 
              style={{ background: gradientStyle }}
              className={`p-4 rounded-xl shadow-md transition-all duration-300 border border-white/10 ${alloc > 0 ? 'hover:scale-105 hover:shadow-xl cursor-pointer' : 'opacity-70 grayscale-[50%] cursor-default'}`}
            >
              {/* Top Row: Ticker & Share Count */}
              <div className="flex justify-between items-start mb-2">
                <span className="font-bold text-sm text-white drop-shadow-md">
                  {asset.ticker}
                </span>
                <span className="text-xs font-medium text-white/80">
                  {asset.shares} sh
                </span>
              </div>
              
              {/* Middle: Asset Name */}
              <div className="text-xs truncate mb-4 font-medium text-white/70">
                {asset.name}
              </div>
              
              {/* Bottom: Allocation & Performance */}
              <div className="flex justify-between items-end">
                <div className="flex flex-col">
                  <span className="text-[10px] uppercase tracking-wider text-white/60">
                    Alloc
                  </span>
                  <span className="text-sm font-semibold text-white/90">
                    {asset.alloc}%
                  </span>
                </div>
                
                <span className="text-lg font-bold tracking-tight text-white drop-shadow-md">
                  {perf > 0 ? '+' : ''}{perf}%
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

// --- COLOR LOGIC: JEWEL TONES ---

// Anchors: [Threshold, R, G, B]
const COLOR_STOPS = [
  [30,  76,  29,  149], // Deep Amethyst (High +)
  [15,  30,  58,  138], // Royal Blue
  [5,   21,  128, 61],  // Forest Green (Small +)
  [-2,  180, 83,  9],   // Burnt Bronze/Orange (Neutral/Small -)
  [-15, 185, 28,  28],  // Deep Crimson (Loss)
  [-30, 80,  0,   0]    // Dark Maroon (Crash)
];

function getDynamicGradient(perf, alloc) {
  // 1. HANDLE 0% ALLOCATION (Ghost Mode)
  // Returns a neutral Slate Grey gradient
  if (alloc === 0) {
    return `linear-gradient(135deg, rgb(71, 85, 105), rgb(30, 41, 59))`; // Slate-600 to Slate-800
  }

  // 2. FIND COLOR STOPS
  let start = COLOR_STOPS[COLOR_STOPS.length - 1]; 
  let end = COLOR_STOPS[0];   

  for (let i = 0; i < COLOR_STOPS.length - 1; i++) {
    const current = COLOR_STOPS[i];
    const next = COLOR_STOPS[i + 1];
    
    if (perf <= current[0] && perf >= next[0]) {
      start = next;
      end = current;
      break;
    }
  }

  // 3. CALCULATE INTERPOLATION (0.0 to 1.0)
  const range = end[0] - start[0];
  const progress = range === 0 ? 0 : (perf - start[0]) / range;

  // 4. BLEND COLORS
  const r = Math.round(start[1] + (end[1] - start[1]) * progress);
  const g = Math.round(start[2] + (end[2] - start[2]) * progress);
  const b = Math.round(start[3] + (end[3] - start[3]) * progress);

  // 5. CREATE GRADIENT
  // Color 1: Base Interpolated Color
  const color1 = `rgb(${r}, ${g}, ${b})`;
  
  // Color 2: Darkened by 20% for depth (Premium Look)
  const r2 = Math.floor(r * 0.8);
  const g2 = Math.floor(g * 0.8);
  const b2 = Math.floor(b * 0.8);
  const color2 = `rgb(${r2}, ${g2}, ${b2})`;

  return `linear-gradient(135deg, ${color1}, ${color2})`;
}