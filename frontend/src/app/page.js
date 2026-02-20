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

const BACKEND_URL = 'http://localhost:5000';

export default function DashboardPage() {
  const [investment, setInvestment] = useState(100000);
  const [risk, setRisk] = useState('neutral');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Fetch dashboard data
  const fetchDashboard = async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await fetch(`${BACKEND_URL}/api/dashboard`);
      if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
      }
      const dashboardData = await response.json();
      setData(dashboardData);
    } catch (err) {
      console.error('Failed to fetch dashboard:', err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboard();
  }, []);

  // POST strategy changes to backend
  useEffect(() => {
    const postStrategy = async () => {
      try {
        const response = await fetch(`${BACKEND_URL}/api/strategy`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            investment: investment,
            risk: risk
          })
        });
        
        if (!response.ok) {
          const errorData = await response.json();
          console.error('Strategy error:', errorData);
        } else {
          const result = await response.json();
          console.log('Strategy saved:', result);
          // refresh dashboard after successful strategy update
          fetchDashboard();
        }
      } catch (err) {
        console.error('Failed to post strategy:', err);
      }
    };

    postStrategy();
  }, [investment, risk]);

  if (loading) {
    return (
      <Box className="min-h-screen flex items-center justify-center bg-white">
        <CircularProgress style={{ color: '#0F172A' }} />
      </Box>
    );
  }

  if (error) {
    return (
      <Box className="min-h-screen flex items-center justify-center bg-white">
        <div className="text-center">
          <p className="text-red-600 font-semibold">Failed to load dashboard</p>
          <p className="text-gray-600 text-sm mt-2">{error}</p>
        </div>
      </Box>
    );
  }

  if (!data) {
    return (
      <Box className="min-h-screen flex items-center justify-center bg-white">
        <p className="text-gray-600">No data available</p>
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