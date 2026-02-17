'use client';

import React, { useState, useEffect } from 'react';
import { generateDashboardData } from '@/utils/mockData';
import DashboardHeader from '@/components/DashboardHeader';
import SummaryCards from '@/components/SummaryCards';
import PerformanceChart from '@/components/PerformanceChart';
import AllocationDonut from '@/components/AllocationDonut';
import ReturnsBarChart from '@/components/ReturnsBarChart';
import MarketTrendsChart from '@/components/MarketTrendsChart';
import HoldingsHeatmap from '@/components/HoldingsHeatmap';
import RiskMetrics from '@/components/RiskMetrics';
import { CircularProgress, Box } from '@mui/material';

export default function DashboardPage() {
  const [investment, setInvestment] = useState(100000);
  const [risk, setRisk] = useState('neutral');
  const [data, setData] = useState(null);

  useEffect(() => {
    const timeout = setTimeout(() => {
      setData(generateDashboardData(investment, risk));
    }, 100);
    return () => clearTimeout(timeout);
  }, [investment, risk]);

  if (!data) {
    return (
      <Box className="min-h-screen flex items-center justify-center bg-white">
        <CircularProgress style={{ color: '#0F172A' }} />
      </Box>
    );
  }

  return (
    // Changed bg-slate-50 to bg-white for pure #FFFFFF background
    <div className="min-h-screen bg-white pb-10 font-sans">
      <DashboardHeader 
        investment={investment} 
        setInvestment={setInvestment} 
        risk={risk} 
        setRisk={setRisk} 
      />

      <main className="max-w-7xl mx-auto px-6 pt-8 space-y-6">
        <SummaryCards summary={data.summary} investment={investment} />

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <PerformanceChart history={data.history} />
          <AllocationDonut allocation={data.allocation} />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <ReturnsBarChart returns={data.returns} />
          <MarketTrendsChart history={data.history} />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <HoldingsHeatmap holdings={data.holdings} />
          <RiskMetrics metrics={data.riskMetrics} />
        </div>
      </main>
    </div>
  );
}