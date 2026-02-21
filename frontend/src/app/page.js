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
import { CircularProgress, Box, Typography, Snackbar, Alert } from '@mui/material';

export default function DashboardPage() {
  const [investment, setInvestment] = useState(100000);
  const [risk, setRisk] = useState('neutral');
  const [view, setView] = useState('days');
  const [data, setData] = useState(null);
  const [showNotification, setShowNotification] = useState(false);
  const [notificationMessage, setNotificationMessage] = useState('');
  const [notificationType, setNotificationType] = useState('error');
  const [loading, setLoading] = useState(true);

  const fetchDashboardData = useCallback(async () => {
    setLoading(true);
    try {
      // Added &view=${view} to satisfy the new backend requirement
      const response = await fetch(`http://127.0.0.1:5000/api/dashboard?investment=${investment}&risk=${risk}&view=${view}`);
      
      if (!response.ok) {
        const errorData = await response.json();
        if (response.status === 400 && errorData.error === 'Capital must be greater than 0') {
          setNotificationMessage('Capital must be greater than 0. Please enter a valid amount.');
        } else {
          setNotificationMessage('Failed to connect to backend. Ensure your Flask server is running.');
        }
        setNotificationType('error');
        setShowNotification(true);
        return;
      }
      
      const result = await response.json();
      setData(result);
    } catch (err) {
      console.error("Failed to fetch data:", err);
      setNotificationMessage('Network error. Please try again.');
      setNotificationType('error');
      setShowNotification(true);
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

      <Snackbar
        open={showNotification}
        autoHideDuration={5000}
        onClose={() => setShowNotification(false)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <Alert
          onClose={() => setShowNotification(false)}
          severity={notificationType}
          sx={{ width: '100%' }}
        >
          {notificationMessage}
        </Alert>
      </Snackbar>
    </div>
  );
}