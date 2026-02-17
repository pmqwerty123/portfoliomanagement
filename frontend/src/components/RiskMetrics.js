import React from 'react';
import { Card, CardContent, Typography } from '@mui/material';

export default function RiskMetrics({ metrics }) {
  return (
    <Card className="shadow-sm rounded-xl border border-gray-100 h-fit">
      <CardContent className="space-y-6">
        <Typography variant="h6" className="font-bold">Risk Metrics</Typography>
        
        <MetricRow 
          label="Value at Risk (VaR)" 
          sub="95% confidence, 1-day"
          value={`${metrics.var}%`}
          color="border-l-4 border-emerald-400"
        />
        <MetricRow 
          label="Maximum Drawdown" 
          sub="Historical max loss"
          value={`${metrics.drawdown}%`}
          color="border-l-4 border-yellow-400"
        />
        <MetricRow 
          label="Beta" 
          sub="vs S&P 500"
          value={metrics.beta}
          color="border-l-4 border-green-200"
        />
        <MetricRow 
          label="Correlation Risk" 
          sub="Diversification index"
          value={metrics.correlation}
          color="border-l-4 border-orange-400"
        />
      </CardContent>
    </Card>
  );
}

function MetricRow({ label, sub, value, color }) {
  return (
    <div className={`pl-4 py-2 bg-gray-50 rounded-r-lg ${color}`}>
      <div className="flex justify-between items-center pr-4">
        <div>
          <div className="font-semibold text-sm text-gray-800">{label}</div>
          <div className="text-xs text-gray-500">{sub}</div>
        </div>
        <div className="text-xl font-bold text-gray-800">{value}</div>
      </div>
    </div>
  );
}