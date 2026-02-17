import React from 'react';
import { TextField, MenuItem, Select, FormControl, InputLabel } from '@mui/material';
import { TrendingUp } from '@mui/icons-material';

export default function DashboardHeader({ investment, setInvestment, risk, setRisk }) {
  return (
    <nav className="bg-white/80 backdrop-blur-md border-b border-slate-200 px-6 py-4 flex justify-between items-center sticky top-0 z-20">
      {/* Left Side: Brand */}
      <div className="flex items-center gap-3">
        <div className="bg-gradient-to-br from-slate-800 to-slate-900 text-white p-2.5 rounded-xl shadow-lg shadow-slate-200">
          <TrendingUp fontSize="small" />
        </div>
        <div>
          <h1 className="font-extrabold text-xl leading-none text-slate-900 tracking-tight">
            Portfolio Quant
          </h1>
          <span className="text-xs font-medium text-slate-500">Multi-Asset Management</span>
        </div>
      </div>
      
      {/* Right Side: Controls Only */}
      <div>
        <div className="flex gap-3 bg-slate-50 p-1.5 rounded-xl border border-slate-200 shadow-sm">
          <TextField 
            label="Capital ($)" 
            type="number" 
            size="small" 
            variant="outlined"
            value={investment}
            onChange={(e) => setInvestment(Number(e.target.value))}
            className="w-36 bg-white rounded-lg"
            sx={{ '& .MuiOutlinedInput-root': { borderRadius: '8px' } }}
          />
          <FormControl size="small" className="w-36 bg-white">
            <InputLabel>Risk Strategy</InputLabel>
            <Select 
              value={risk} 
              label="Risk Strategy" 
              onChange={(e) => setRisk(e.target.value)}
              sx={{ borderRadius: '8px' }}
            >
              <MenuItem value="careful">🛡️ Careful</MenuItem>
              <MenuItem value="neutral">⚖️ Neutral</MenuItem>
              <MenuItem value="attack">🚀 Attack</MenuItem>
            </Select>
          </FormControl>
        </div>
      </div>
    </nav>
  );
}