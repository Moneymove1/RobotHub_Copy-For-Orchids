/**
 * Export utilities for CSV and PDF generation
 */

import dayjs from 'dayjs';

interface ExportColumn {
  key: string;
  title: string;
  format?: (value: any, record: any) => string;
}

/**
 * Convert data to CSV format
 */
export const convertToCSV = <T extends Record<string, any>>(
  data: T[],
  columns: ExportColumn[]
): string => {
  if (!data.length) return '';

  // Header row
  const headers = columns.map((col) => `"${col.title}"`).join(',');

  // Data rows
  const rows = data.map((record) =>
    columns
      .map((col) => {
        let value = record[col.key];
        if (col.format) {
          value = col.format(value, record);
        }
        if (value === null || value === undefined) {
          return '""';
        }
        // Escape quotes and wrap in quotes
        const stringValue = String(value).replace(/"/g, '""');
        return `"${stringValue}"`;
      })
      .join(',')
  );

  return [headers, ...rows].join('\n');
};

/**
 * Download data as CSV file
 */
export const downloadCSV = <T extends Record<string, any>>(
  data: T[],
  columns: ExportColumn[],
  filename: string
): void => {
  const csv = convertToCSV(data, columns);
  const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' }); // BOM for Excel
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `${filename}_${dayjs().format('YYYY-MM-DD')}.csv`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
};

/**
 * Export trades data
 */
export const exportTrades = (trades: any[]): void => {
  const columns: ExportColumn[] = [
    { key: 'id', title: 'Trade ID' },
    { key: 'symbol', title: 'Symbol' },
    { key: 'direction', title: 'Direction' },
    { key: 'volume', title: 'Volume' },
    { key: 'entry_price', title: 'Entry Price', format: (v) => v?.toFixed(5) || '' },
    { key: 'exit_price', title: 'Exit Price', format: (v) => v?.toFixed(5) || '' },
    { key: 'take_profit', title: 'Take Profit', format: (v) => v?.toFixed(5) || '' },
    { key: 'stop_loss', title: 'Stop Loss', format: (v) => v?.toFixed(5) || '' },
    { key: 'pnl', title: 'P&L ($)', format: (v) => v?.toFixed(2) || '0.00' },
    { key: 'commission', title: 'Commission ($)', format: (v) => v?.toFixed(2) || '0.00' },
    { key: 'status', title: 'Status' },
    { key: 'opened_at', title: 'Opened At', format: (v) => v ? dayjs(v).format('YYYY-MM-DD HH:mm:ss') : '' },
    { key: 'closed_at', title: 'Closed At', format: (v) => v ? dayjs(v).format('YYYY-MM-DD HH:mm:ss') : '' },
  ];

  downloadCSV(trades, columns, 'trades_export');
};

/**
 * Export signals data
 */
export const exportSignals = (signals: any[]): void => {
  const columns: ExportColumn[] = [
    { key: 'id', title: 'Signal ID' },
    { key: 'symbol', title: 'Symbol' },
    { key: 'direction', title: 'Direction' },
    { key: 'entry_price', title: 'Entry Price', format: (v) => v?.toFixed(5) || '' },
    { key: 'take_profit', title: 'Take Profit', format: (v) => v?.toFixed(5) || '' },
    { key: 'stop_loss', title: 'Stop Loss', format: (v) => v?.toFixed(5) || '' },
    { key: 'rsi_value', title: 'RSI Value', format: (v) => v?.toFixed(2) || '' },
    { key: 'timeframe', title: 'Timeframe' },
    { key: 'status', title: 'Status' },
    { key: 'result', title: 'Result' },
    { key: 'pips', title: 'Pips', format: (v) => v?.toFixed(1) || '' },
    { key: 'created_at', title: 'Created At', format: (v) => v ? dayjs(v).format('YYYY-MM-DD HH:mm:ss') : '' },
  ];

  downloadCSV(signals, columns, 'signals_export');
};

/**
 * Export users data (admin)
 */
export const exportUsers = (users: any[]): void => {
  const columns: ExportColumn[] = [
    { key: 'id', title: 'User ID' },
    { key: 'email', title: 'Email' },
    { key: 'first_name', title: 'First Name' },
    { key: 'last_name', title: 'Last Name' },
    { key: 'phone', title: 'Phone' },
    { key: 'country', title: 'Country' },
    { key: 'role', title: 'Role' },
    { key: 'status', title: 'Status' },
    { key: 'email_verified', title: 'Email Verified', format: (v) => v ? 'Yes' : 'No' },
    { key: 'created_at', title: 'Created At', format: (v) => v ? dayjs(v).format('YYYY-MM-DD HH:mm:ss') : '' },
    { key: 'last_login_at', title: 'Last Login', format: (v) => v ? dayjs(v).format('YYYY-MM-DD HH:mm:ss') : '' },
  ];

  downloadCSV(users, columns, 'users_export');
};

/**
 * Export orders data (admin)
 */
export const exportOrders = (orders: any[]): void => {
  const columns: ExportColumn[] = [
    { key: 'id', title: 'Order ID' },
    { key: 'order_number', title: 'Order Number' },
    { key: 'user_email', title: 'User Email' },
    { key: 'product_name', title: 'Product' },
    { key: 'amount', title: 'Amount ($)', format: (v) => v?.toFixed(2) || '' },
    { key: 'currency', title: 'Currency' },
    { key: 'status', title: 'Status' },
    { key: 'payment_method', title: 'Payment Method' },
    { key: 'coupon_code', title: 'Coupon Code' },
    { key: 'discount_amount', title: 'Discount ($)', format: (v) => v?.toFixed(2) || '' },
    { key: 'created_at', title: 'Order Date', format: (v) => v ? dayjs(v).format('YYYY-MM-DD HH:mm:ss') : '' },
  ];

  downloadCSV(orders, columns, 'orders_export');
};

/**
 * Export performance report
 */
export const exportPerformanceReport = (stats: any, dailyData: any[]): void => {
  const columns: ExportColumn[] = [
    { key: 'date', title: 'Date', format: (v) => dayjs(v).format('YYYY-MM-DD') },
    { key: 'trades', title: 'Trades' },
    { key: 'winning_trades', title: 'Winning Trades' },
    { key: 'losing_trades', title: 'Losing Trades' },
    { key: 'win_rate', title: 'Win Rate (%)', format: (v) => v?.toFixed(2) || '' },
    { key: 'pnl', title: 'P&L ($)', format: (v) => v?.toFixed(2) || '' },
    { key: 'cumulative_pnl', title: 'Cumulative P&L ($)', format: (v) => v?.toFixed(2) || '' },
  ];

  downloadCSV(dailyData, columns, 'performance_report');
};

/**
 * Format currency for display
 */
export const formatCurrency = (value: number, currency = 'USD'): string => {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
};

/**
 * Format percentage
 */
export const formatPercentage = (value: number, decimals = 2): string => {
  return `${value.toFixed(decimals)}%`;
};

/**
 * Format number with K/M/B suffixes
 */
export const formatCompactNumber = (value: number): string => {
  if (value >= 1000000000) {
    return `${(value / 1000000000).toFixed(2)}B`;
  }
  if (value >= 1000000) {
    return `${(value / 1000000).toFixed(2)}M`;
  }
  if (value >= 1000) {
    return `${(value / 1000).toFixed(2)}K`;
  }
  return value.toString();
};

export default {
  convertToCSV,
  downloadCSV,
  exportTrades,
  exportSignals,
  exportUsers,
  exportOrders,
  exportPerformanceReport,
  formatCurrency,
  formatPercentage,
  formatCompactNumber,
};

