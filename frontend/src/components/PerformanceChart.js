import React from 'react';
import { Card, CardContent, Typography, ToggleButton, ToggleButtonGroup, Box } from '@mui/material';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

export default function PerformanceChart({ history = [], view = 'days', onViewChange }) {
  
  const handleToggle = (event, nextView) => {
    if (nextView !== null) onViewChange(nextView);
  };

  // Dynamic Domain Calculation: 
  // We want to zoom in on the action, not show empty space down to $0
  const yDomain = useMemo(() => {
    if (!history || history.length === 0) return [0, 'auto'];
    
    const values = history.flatMap(d => [d.value, d.benchmark]);
    const min = Math.min(...values);
    const max = Math.max(...values);
    
    // Add 2% padding to the top and bottom so lines don't touch the edges
    const pad = (max - min) * 0.02;
    return [Math.floor(min - pad), Math.ceil(max + pad)];
  }, [history]);

  return (
    <Card className="lg:col-span-2 shadow-sm rounded-xl border border-gray-100">
      <CardContent>
        <Box display="flex" justifyContent="space-between" alignItems="center" mb={4}>
          <Typography variant="h6" className="font-bold">Portfolio Performance</Typography>
          <ToggleButtonGroup value={view} exclusive onChange={handleToggle} size="small" sx={{ height: 32 }}>
            <ToggleButton value="days" sx={{ textTransform: 'none', px: 2 }}>Days</ToggleButton>
            <ToggleButton value="months" sx={{ textTransform: 'none', px: 2 }}>Months</ToggleButton>
          </ToggleButtonGroup>
        </Box>

        <div className="h-[300px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={history}>
              <defs>
                <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#0F172A" stopOpacity={0.1}/>
                  <stop offset="95%" stopColor="#0F172A" stopOpacity={0}/>
                </linearGradient>
                <linearGradient id="colorBench" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#F59E0B" stopOpacity={0.1}/>
                  <stop offset="95%" stopColor="#F59E0B" stopOpacity={0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F3F4F6" />
              <XAxis 
                dataKey="name" 
                axisLine={false} 
                tickLine={false} 
                tick={{fill: '#94A3B8', fontSize: 11}} 
                minTickGap={view === 'days' ? 45 : 10} 
              />
              <YAxis 
                domain={['dataMin - 1000', 'dataMax + 1000']} // This creates the dynamic zoom
                allowDataOverflow={false}
                axisLine={false} 
                tickLine={false} 
                tick={{fill: '#94A3B8', fontSize: 11}} 
                tickFormatter={(v) => `$${(v/1000).toFixed(1)}k`} 
              />
              <Tooltip 
                contentStyle={{borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgba(0,0,0,0.1)'}}
                formatter={(val, name) => [`$${val.toLocaleString()}`, name === 'value' ? 'Portfolio' : 'S&P 500']}
              />
              <Area 
                type="monotone" 
                dataKey="benchmark" 
                stroke="#F59E0B" 
                strokeWidth={2} 
                fillOpacity={1} 
                fill="url(#colorBench)" 
                name="benchmark" 
                animationDuration={1000}
              />
              <Area 
                type="monotone" 
                dataKey="value" 
                stroke="#0F172A" 
                strokeWidth={3} 
                fillOpacity={1} 
                fill="url(#colorValue)" 
                name="value" 
                animationDuration={1000}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}