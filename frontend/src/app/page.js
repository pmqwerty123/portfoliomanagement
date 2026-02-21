'use client';

import React, { useState, useEffect, useCallback } from 'react';
import DashboardHeader from '@/components/DashboardHeader';
import SummaryCards from '@/components/SummaryCards';
import PerformanceChart from '@/components/PerformanceChart';
import AllocationDonut from '@/components/AllocationDonut';
import ReturnsBarChart from '@/components/ReturnsBarChart';
import MarketTrendsChart from '@/components/MarketTrendsChart';
import HoldingsHeatmap from '@/components/HoldingsHeatmap';
import RiskMetrics from '@/components/RiskMetrics';
import { CircularProgress, Box, Typography } from '@mui/material';

export default function DashboardPage() {
  const [investment, setInvestment] = useState(100000);
  const [risk, setRisk] = useState('neutral');
  const [view, setView] = useState('days'); // Keeps state for the toggle
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);
  const [loading, setLoading] = useState(true);

  const fetchDashboardData = useCallback(async () => {
    setLoading(true);
    try {
     setError(false);
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:5000';
      const response = await fetch(`${apiUrl}/api/dashboard?investment=${investment}&risk=${risk}&view=${view}`);
      
      if (!response.ok) throw new Error('Network response was not ok');
      
      const result = await response.json();
      setData(result);
    } catch (err) {
      console.error("Failed to fetch data:", err);
      setError(true);
    } finally {
      setLoading(false);
    }
  }, [investment, risk, view]);

  useEffect(() => {
    const timeout = setTimeout(() => {
      fetchDashboardData();
    }, 500);
    return () => clearTimeout(timeout);
  }, [fetchDashboardData]);

  if (error) {
    return (
      <Box className="min-h-screen flex flex-col items-center justify-center bg-white text-slate-800">
        <Typography variant="h5" color="error" className="font-bold mb-2">Failed to connect to backend</Typography>
        <Typography variant="body1" className="text-slate-500 mb-4">Ensure your Flask server is running on http://127.0.0.1:5000</Typography>
        <button onClick={() => window.location.reload()} className="px-4 py-2 bg-slate-800 text-white rounded-lg hover:bg-slate-700 transition">Retry</button>
      </Box>
    );
  }

  if (loading && !data) {
    return (
      <Box className="min-h-screen flex flex-col items-center justify-center bg-white">
        <CircularProgress style={{ color: '#0F172A' }} size={50} thickness={4} />
        <Typography variant="body2" className="mt-4 text-slate-500 font-medium">Fetching live market data...</Typography>
      </Box>
    );
  }

  return (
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
          {/* Performance Chart with Toggle Props */}
          <PerformanceChart 
            history={data.history} 
            view={view} 
            onViewChange={setView} 
          />
          <AllocationDonut allocation={data.allocation} />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <ReturnsBarChart returns={data.returns} />
          {/* Market Trends now receives its own dedicated data array */}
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