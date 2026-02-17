// utils/mockData.js

const ASSETS = ['SPY', 'QQQ', 'IWM', 'VEA', 'VWO', 'TLT', 'IEF', 'LQD', 'GLD', 'BTC-USD'];

// Configuration for risk profiles
const RISK_PROFILES = {
  careful: {
    allocations: { 'TLT': 20, 'IEF': 20, 'LQD': 15, 'SPY': 15, 'VEA': 10, 'GLD': 10, 'QQQ': 5, 'IWM': 3, 'VWO': 2, 'BTC-USD': 0 },
    volatility: 0.05,
    returnRate: 1.06, // 6%
  },
  neutral: {
    allocations: { 'SPY': 25, 'QQQ': 15, 'VEA': 10, 'TLT': 10, 'IEF': 10, 'LQD': 10, 'IWM': 5, 'VWO': 5, 'GLD': 5, 'BTC-USD': 5 },
    volatility: 0.12,
    returnRate: 1.12, // 12%
  },
  attack: {
    allocations: { 'BTC-USD': 25, 'QQQ': 25, 'IWM': 15, 'SPY': 10, 'VWO': 10, 'VEA': 5, 'GLD': 5, 'TLT': 2, 'IEF': 2, 'LQD': 1 },
    volatility: 0.25,
    returnRate: 1.22, // 22%
  }
};

export const generateDashboardData = (initialInvestment, riskLevel) => {
  const profile = RISK_PROFILES[riskLevel];
  const totalValue = initialInvestment * profile.returnRate;
  
  // 1. Generate Historical Line Chart Data (Simulated)
  const history = [];
  let currentValue = initialInvestment;
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  
  months.forEach((month, index) => {
    // Add some randomness based on volatility
    const change = 1 + ((Math.random() * profile.volatility) - (profile.volatility / 2.5)); 
    // Force upward trend for demo
    const trend = 1 + ((profile.returnRate - 1) / 12);
    
    currentValue = currentValue * change * trend;
    
    history.push({
      name: month,
      value: Math.round(currentValue),
      benchmark: Math.round(initialInvestment * (1 + (0.10 / 12 * (index + 1)))) // SPY benchmark
    });
  });

  // 2. Generate Allocation Data for Donut Chart
  const allocation = Object.keys(profile.allocations).map(key => ({
    name: key,
    value: profile.allocations[key],
    amount: Math.round(totalValue * (profile.allocations[key] / 100))
  })).sort((a, b) => b.value - a.value);

  // 3. Generate Returns Bar Chart
  const returns = [
    { name: '1M', return: (profile.returnRate - 1) * 10, benchmark: 2.5 },
    { name: '3M', return: (profile.returnRate - 1) * 25, benchmark: 6.2 },
    { name: '6M', return: (profile.returnRate - 1) * 50, benchmark: 9.8 },
    { name: '1Y', return: (profile.returnRate - 1) * 100, benchmark: 15.2 },
    { name: 'YTD', return: (profile.returnRate - 1) * 90, benchmark: 14.1 },
  ].map(item => ({
    ...item,
    return: parseFloat(item.return.toFixed(1)),
    benchmark: parseFloat(item.benchmark.toFixed(1))
  }));

  // 4. Holdings Heatmap Data
  const holdings = allocation.map(asset => ({
    ticker: asset.name,
    name: getAssetName(asset.name),
    alloc: asset.value,
    perf: (Math.random() * 30 - 5).toFixed(1), // Random performance between -5% and +25%
    shares: Math.floor(asset.amount / (Math.random() * 200 + 50))
  }));

  return {
    summary: {
      totalValue: Math.round(currentValue),
      roi: ((currentValue - initialInvestment) / initialInvestment * 100).toFixed(1),
      volatility: (profile.volatility * 100).toFixed(1),
      sharpe: (profile.returnRate / (profile.volatility * 10)).toFixed(2)
    },
    history,
    allocation,
    returns,
    holdings,
    riskMetrics: {
      var: (profile.volatility * 15).toFixed(1),
      drawdown: (profile.volatility * -40).toFixed(1),
      beta: (profile.volatility * 4).toFixed(2),
      correlation: (0.9 - profile.volatility).toFixed(2)
    }
  };
};

const getAssetName = (ticker) => {
  const map = {
    'SPY': 'S&P 500 ETF', 'QQQ': 'Invesco QQQ', 'IWM': 'Russell 2000', 
    'VEA': 'Vanguard Dev Mkts', 'VWO': 'Emerging Mkts', 'TLT': '20+ Yr Treasury', 
    'IEF': '7-10 Yr Treasury', 'LQD': 'Inv Grade Corp Bond', 'GLD': 'SPDR Gold Shares', 
    'BTC-USD': 'Bitcoin'
  };
  return map[ticker] || 'Asset';
};