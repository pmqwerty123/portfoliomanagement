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
          const gradientStyle = getDynamicGradient(perf);

          return (
            <div 
              key={asset.ticker} 
              style={{ background: gradientStyle }}
              className="p-4 rounded-xl shadow-md transition-all hover:scale-105 hover:shadow-xl cursor-pointer border border-white/10"
            >
              {/* Top Row: Ticker & Share Count */}
              <div className="flex justify-between items-start mb-2">
                <span className="font-bold text-sm text-white drop-shadow-md">
                  {asset.ticker}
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

// --- RICH & DEEP COLOR LOGIC ---

// Anchors: [Threshold, R, G, B]
// These are "Jewel Tones" - Rich and dark, but colorful.
const COLOR_STOPS = [
  [30,  76,  29,  149], // Deep Amethyst (High +)
  [15,  30,  58,  138], // Royal Blue
  [5,   21,  128, 61],  // Forest Green (Small +)
  [-2,  180, 83,  9],   // Burnt Orange/Bronze (Neutral/Small -)
  [-15, 185, 28,  28],  // Deep Crimson (Loss)
  [-30, 80,  0,   0]    // Dark Maroon (Crash)
];

function getDynamicGradient(perf) {
  // 1. Find the two stops to blend between
  let start = COLOR_STOPS[COLOR_STOPS.length - 1]; 
  let end = COLOR_STOPS[0];   

  for (let i = 0; i < COLOR_STOPS.length - 1; i++) {
    const current = COLOR_STOPS[i];
    const next = COLOR_STOPS[i + 1]; // Compare with next threshold
    
    // Check if perf is between current and next
    if (perf <= current[0] && perf >= next[0]) {
      start = next;
      end = current;
      break;
    }
  }

  // 2. Calculate blended color based on percentage
  const range = end[0] - start[0];
  const progress = range === 0 ? 0 : (perf - start[0]) / range;

  // Base Color (Interpolated)
  const r = Math.round(start[1] + (end[1] - start[1]) * progress);
  const g = Math.round(start[2] + (end[2] - start[2]) * progress);
  const b = Math.round(start[3] + (end[3] - start[3]) * progress);

  // 3. Create Gradient: Base Color -> Slightly Darker Shade
  // This adds "weight" without turning black.
  const color1 = `rgb(${r}, ${g}, ${b})`;
  
  // Darken by 20% for the second color to create subtle depth
  const r2 = Math.floor(r * 0.8);
  const g2 = Math.floor(g * 0.8);
  const b2 = Math.floor(b * 0.8);
  const color2 = `rgb(${r2}, ${g2}, ${b2})`;

  return `linear-gradient(135deg, ${color1}, ${color2})`;
}