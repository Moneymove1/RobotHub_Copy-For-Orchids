import React from 'react';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  ComposedChart,
} from 'recharts';
import { Card, Segmented } from 'antd';

// Color palette
const COLORS = {
  primary: '#1890ff',
  success: '#52c41a',
  warning: '#faad14',
  danger: '#ff4d4f',
  purple: '#722ed1',
  cyan: '#13c2c2',
};

const PIE_COLORS = ['#52c41a', '#ff4d4f', '#faad14', '#1890ff', '#722ed1'];

interface ChartDataPoint {
  name: string;
  [key: string]: string | number;
}

interface EquityChartProps {
  data: ChartDataPoint[];
  height?: number;
}

export const EquityChart: React.FC<EquityChartProps> = ({ data, height = 300 }) => {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data}>
        <defs>
          <linearGradient id="colorEquity" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor={COLORS.primary} stopOpacity={0.3} />
            <stop offset="95%" stopColor={COLORS.primary} stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
        <XAxis dataKey="name" tick={{ fontSize: 12 }} />
        <YAxis tick={{ fontSize: 12 }} />
        <Tooltip
          contentStyle={{
            background: '#fff',
            border: '1px solid #e8e8e8',
            borderRadius: 8,
          }}
        />
        <Area
          type="monotone"
          dataKey="equity"
          stroke={COLORS.primary}
          fillOpacity={1}
          fill="url(#colorEquity)"
          strokeWidth={2}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
};

interface PnLChartProps {
  data: ChartDataPoint[];
  height?: number;
}

export const PnLChart: React.FC<PnLChartProps> = ({ data, height = 300 }) => {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
        <XAxis dataKey="name" tick={{ fontSize: 12 }} />
        <YAxis tick={{ fontSize: 12 }} />
        <Tooltip
          contentStyle={{
            background: '#fff',
            border: '1px solid #e8e8e8',
            borderRadius: 8,
          }}
        />
        <Legend />
        <Bar
          dataKey="profit"
          fill={COLORS.success}
          name="Profit"
          radius={[4, 4, 0, 0]}
        />
        <Bar
          dataKey="loss"
          fill={COLORS.danger}
          name="Loss"
          radius={[4, 4, 0, 0]}
        />
        <Line
          type="monotone"
          dataKey="cumulative"
          stroke={COLORS.primary}
          strokeWidth={2}
          name="Cumulative"
          dot={false}
        />
      </ComposedChart>
    </ResponsiveContainer>
  );
};

interface WinRatePieProps {
  wins: number;
  losses: number;
  breakeven?: number;
  height?: number;
}

export const WinRatePie: React.FC<WinRatePieProps> = ({
  wins,
  losses,
  breakeven = 0,
  height = 250,
}) => {
  const data = [
    { name: 'Wins', value: wins, color: COLORS.success },
    { name: 'Losses', value: losses, color: COLORS.danger },
    ...(breakeven > 0 ? [{ name: 'Breakeven', value: breakeven, color: COLORS.warning }] : []),
  ];

  const total = wins + losses + breakeven;
  const winRate = total > 0 ? ((wins / total) * 100).toFixed(1) : '0';

  return (
    <div className="relative">
      <ResponsiveContainer width="100%" height={height}>
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="50%"
            innerRadius={60}
            outerRadius={80}
            paddingAngle={5}
            dataKey="value"
          >
            {data.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.color} />
            ))}
          </Pie>
          <Tooltip />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
      <div
        className="absolute inset-0 flex items-center justify-center"
        style={{ pointerEvents: 'none' }}
      >
        <div className="text-center">
          <div className="text-2xl font-bold">{winRate}%</div>
          <div className="text-gray-500 text-sm">Win Rate</div>
        </div>
      </div>
    </div>
  );
};

interface TradeDistributionProps {
  data: { symbol: string; trades: number; pnl: number }[];
  height?: number;
}

export const TradeDistribution: React.FC<TradeDistributionProps> = ({
  data,
  height = 300,
}) => {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} layout="vertical">
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
        <XAxis type="number" tick={{ fontSize: 12 }} />
        <YAxis dataKey="symbol" type="category" tick={{ fontSize: 12 }} width={80} />
        <Tooltip
          contentStyle={{
            background: '#fff',
            border: '1px solid #e8e8e8',
            borderRadius: 8,
          }}
        />
        <Bar
          dataKey="trades"
          fill={COLORS.primary}
          name="Trades"
          radius={[0, 4, 4, 0]}
        />
      </BarChart>
    </ResponsiveContainer>
  );
};

interface DrawdownChartProps {
  data: ChartDataPoint[];
  height?: number;
}

export const DrawdownChart: React.FC<DrawdownChartProps> = ({ data, height = 200 }) => {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data}>
        <defs>
          <linearGradient id="colorDrawdown" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor={COLORS.danger} stopOpacity={0.3} />
            <stop offset="95%" stopColor={COLORS.danger} stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
        <XAxis dataKey="name" tick={{ fontSize: 12 }} />
        <YAxis tick={{ fontSize: 12 }} />
        <Tooltip />
        <Area
          type="monotone"
          dataKey="drawdown"
          stroke={COLORS.danger}
          fillOpacity={1}
          fill="url(#colorDrawdown)"
          strokeWidth={2}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
};

interface MonthlyReturnsProps {
  data: { month: string; return: number }[];
  height?: number;
}

export const MonthlyReturnsChart: React.FC<MonthlyReturnsProps> = ({
  data,
  height = 250,
}) => {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
        <XAxis dataKey="month" tick={{ fontSize: 12 }} />
        <YAxis tick={{ fontSize: 12 }} tickFormatter={(val) => `${val}%`} />
        <Tooltip
          formatter={(value: number) => [`${value.toFixed(2)}%`, 'Return']}
        />
        <Bar
          dataKey="return"
          radius={[4, 4, 0, 0]}
          fill={COLORS.primary}
        >
          {data.map((entry, index) => (
            <Cell
              key={`cell-${index}`}
              fill={entry.return >= 0 ? COLORS.success : COLORS.danger}
            />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
};

interface TradingHoursProps {
  data: { hour: string; trades: number; winRate: number }[];
  height?: number;
}

export const TradingHoursChart: React.FC<TradingHoursProps> = ({
  data,
  height = 250,
}) => {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
        <XAxis dataKey="hour" tick={{ fontSize: 12 }} />
        <YAxis yAxisId="left" tick={{ fontSize: 12 }} />
        <YAxis
          yAxisId="right"
          orientation="right"
          tick={{ fontSize: 12 }}
          tickFormatter={(val) => `${val}%`}
        />
        <Tooltip />
        <Legend />
        <Bar
          yAxisId="left"
          dataKey="trades"
          fill={COLORS.primary}
          name="Trades"
          radius={[4, 4, 0, 0]}
        />
        <Line
          yAxisId="right"
          type="monotone"
          dataKey="winRate"
          stroke={COLORS.success}
          strokeWidth={2}
          name="Win Rate"
          dot={false}
        />
      </ComposedChart>
    </ResponsiveContainer>
  );
};

// Demo data generators
export const generateEquityData = (days: number = 30): ChartDataPoint[] => {
  const data: ChartDataPoint[] = [];
  let equity = 10000;

  for (let i = 0; i < days; i++) {
    const change = (Math.random() - 0.45) * 200;
    equity = Math.max(equity + change, 5000);
    data.push({
      name: `Day ${i + 1}`,
      equity: Math.round(equity),
    });
  }

  return data;
};

export const generatePnLData = (days: number = 14): ChartDataPoint[] => {
  const data: ChartDataPoint[] = [];
  let cumulative = 0;

  for (let i = 0; i < days; i++) {
    const profit = Math.random() > 0.4 ? Math.random() * 200 : 0;
    const loss = Math.random() > 0.5 ? Math.random() * 150 : 0;
    cumulative += profit - loss;

    data.push({
      name: `Day ${i + 1}`,
      profit: Math.round(profit),
      loss: Math.round(-loss),
      cumulative: Math.round(cumulative),
    });
  }

  return data;
};

export const generateMonthlyReturns = (): { month: string; return: number }[] => {
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  return months.map((month) => ({
    month,
    return: (Math.random() - 0.3) * 15,
  }));
};

export const generateSymbolData = (): { symbol: string; trades: number; pnl: number }[] => {
  const symbols = ['EURUSD', 'GBPUSD', 'USDJPY', 'XAUUSD', 'BTCUSD'];
  return symbols.map((symbol) => ({
    symbol,
    trades: Math.floor(Math.random() * 50) + 10,
    pnl: (Math.random() - 0.3) * 1000,
  }));
};

export const generateHourlyData = (): { hour: string; trades: number; winRate: number }[] => {
  const hours = [];
  for (let i = 0; i < 24; i++) {
    hours.push({
      hour: `${i.toString().padStart(2, '0')}:00`,
      trades: Math.floor(Math.random() * 20),
      winRate: 40 + Math.random() * 40,
    });
  }
  return hours;
};

