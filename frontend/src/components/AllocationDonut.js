import React, { useMemo } from 'react';
import { Card, CardContent, Typography } from '@mui/material';
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from 'recharts';

// Rainbow Palette - 10 Distinct Colors
const RAINBOW_COLORS = [
  '#EF4444', // Red
  '#F97316', // Orange
  '#F59E0B', // Amber
  '#84CC16', // Lime
  '#10B981', // Emerald
  '#06B6D4', // Cyan
  '#3B82F6', // Blue
  '#6366F1', // Indigo
  '#A855F7', // Purple
  '#EC4899', // Pink
];

export default function AllocationDonut({ allocation }) {
  // Merge colors into data
  const dataWithColors = useMemo(() => {
    return allocation.map((item, index) => ({
      ...item,
      // Cycle through rainbow colors
      fill: RAINBOW_COLORS[index % RAINBOW_COLORS.length]
    }));
  }, [allocation]);

  return (
    <Card className="shadow-sm rounded-xl border border-slate-200 bg-white">
      <CardContent>
        <Typography variant="h6" className="font-bold mb-4 text-slate-800">
          Asset Allocation
        </Typography>
        
        <div className="h-[250px] relative">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={dataWithColors}
                innerRadius={60}
                outerRadius={80}
                paddingAngle={2}
                dataKey="value"
                stroke="none"
              >
                {dataWithColors.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.fill} />
                ))}
              </Pie>
              <Tooltip 
                formatter={(value, name) => [`${value}%`, name]}
                contentStyle={{ 
                  borderRadius: '12px', 
                  border: 'none', 
                  boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
                  backgroundColor: 'rgba(255, 255, 255, 0.95)'
                }}
              />
            </PieChart>
          </ResponsiveContainer>
          
          {/* Centered Label */}
          <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
            <div className="text-center">
              <span className="block text-3xl font-extrabold text-slate-800">
                {allocation.length}
              </span>
              <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">
                Assets
              </span>
            </div>
          </div>
        </div>

        {/* Legend - Showing ALL 10 Assets */}
        <div className="mt-6 grid grid-cols-2 sm:grid-cols-2 gap-y-2 gap-x-4">
          {dataWithColors.map((entry) => (
            <div key={entry.name} className="flex items-center justify-between">
              <div className="flex items-center gap-2 overflow-hidden">
                <span 
                  className="w-3 h-3 rounded-full flex-shrink-0" 
                  style={{ backgroundColor: entry.fill }}
                />
                <span className="text-xs text-slate-600 font-medium truncate">
                  {entry.name}
                </span>
              </div>
              <span className="text-xs font-bold text-slate-400">
                {entry.value}%
              </span>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}