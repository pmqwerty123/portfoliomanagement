import React from 'react';
import { Card, CardContent, Typography } from '@mui/material';

export default function SummaryCards({ summary, investment }) {
  const diff = (summary.totalValue - investment);
  const isPositive = diff >= 0;

  const items = [
    { 
      title: "Total Portfolio Value", 
      value: `$${summary.totalValue.toLocaleString()}`, 
      sub: `${isPositive ? '+' : ''}${(diff/1000).toFixed(1)}k this month`,
      highlight: true 
    },
    { title: "Total Return (YTD)", value: `${isPositive ? '+' : ''}${summary.roi}%`, sub: "Performance benchmark" },
    { title: "Total Risk (Volatility)", value: `${summary.volatility}%`, sub: "Annualized" },
    { title: "Sharpe Ratio", value: summary.sharpe, sub: "Risk-adjusted returns" },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
      {items.map((item, idx) => (
        <Card key={idx} className="shadow-sm rounded-xl border border-gray-100">
          <CardContent>
            <Typography variant="body2" className="text-gray-500 mb-1">{item.title}</Typography>
            <Typography variant="h4" className="font-bold mb-1 tracking-tight">{item.value}</Typography>
            <Typography variant="caption" className={item.highlight ? "text-emerald-600 font-medium" : "text-gray-400"}>
              {item.sub}
            </Typography>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}