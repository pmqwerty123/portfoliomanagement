import React, { useMemo } from 'react';
import { Card, CardContent, Typography } from '@mui/material';
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from 'recharts';

const RAINBOW_COLORS = [
  '#EF4444', '#F97316', '#F59E0B', '#84CC16', '#10B981', 
  '#06B6D4', '#3B82F6', '#6366F1', '#A855F7', '#EC4899'
];

export default function AllocationDonut({ allocation }) {
  const dataWithColors = useMemo(() => {
    return allocation.map((item, index) => ({
      ...item,
      fill: RAINBOW_COLORS[index % RAINBOW_COLORS.length]
    }));
  }, [allocation]);

  // FIX: Filter out 0% assets for the Pie Chart ONLY
  const chartData = dataWithColors.filter(item => item.value > 0);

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
                data={chartData} // Use the FILTERED data here
                innerRadius={60}
                outerRadius={80}
                paddingAngle={2}
                dataKey="value"
                stroke="none"
              >
                {chartData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.fill} />
                ))}
              </Pie>
              <Tooltip formatter={(value, name) => [`${value}%`, name]} />
            </PieChart>
          </ResponsiveContainer>
          
          <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
            <div className="text-center">
              <span className="block text-3xl font-extrabold text-slate-800">
                {chartData.length} 
              </span>
              <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">
                Active Assets
              </span>
            </div>
          </div>
        </div>

        {/* Legend: Show ALL assets, even 0% ones */}
        <div className="mt-6 grid grid-cols-2 gap-y-2 gap-x-4">
          {dataWithColors.map((entry) => (
            <div key={entry.name} className={`flex items-center justify-between ${entry.value === 0 ? 'opacity-40' : ''}`}>
              <div className="flex items-center gap-2 overflow-hidden">
                <span 
                  className="w-3 h-3 rounded-full flex-shrink-0" 
                  style={{ backgroundColor: entry.value === 0 ? '#cbd5e1' : entry.fill }}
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