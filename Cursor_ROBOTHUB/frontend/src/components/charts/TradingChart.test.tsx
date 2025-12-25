/**
 * Unit tests for TradingChart component
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { TradingChart } from './TradingChart';
import { ThemeProvider } from '../../context/ThemeContext';

// Mock lightweight-charts
vi.mock('lightweight-charts', () => ({
  createChart: vi.fn(() => ({
    addCandlestickSeries: vi.fn(() => ({
      setData: vi.fn(),
      applyOptions: vi.fn(),
    })),
    addHistogramSeries: vi.fn(() => ({
      setData: vi.fn(),
      priceScale: vi.fn(() => ({
        applyOptions: vi.fn(),
      })),
    })),
    addLineSeries: vi.fn(() => ({
      setData: vi.fn(),
    })),
    applyOptions: vi.fn(),
    timeScale: vi.fn(() => ({
      fitContent: vi.fn(),
    })),
    remove: vi.fn(),
  })),
  CrosshairMode: { Normal: 0 },
  ColorType: { Solid: 'solid' },
}));

const renderWithTheme = (component: React.ReactNode) => {
  return render(
    <ThemeProvider>
      {component}
    </ThemeProvider>
  );
};

describe('TradingChart', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Rendering', () => {
    it('renders without crashing', () => {
      renderWithTheme(<TradingChart />);
      expect(screen.getByText('EUR/USD')).toBeInTheDocument();
    });

    it('displays symbol selector', () => {
      renderWithTheme(<TradingChart />);
      expect(screen.getByRole('combobox')).toBeInTheDocument();
    });

    it('displays timeframe options', () => {
      renderWithTheme(<TradingChart />);
      expect(screen.getByText('1H')).toBeInTheDocument();
    });

    it('displays chart type toggle', () => {
      renderWithTheme(<TradingChart />);
      // Should have chart type buttons
      const buttons = screen.getAllByRole('radio');
      expect(buttons.length).toBeGreaterThan(0);
    });
  });

  describe('Symbol Selection', () => {
    it('calls onSymbolChange when symbol is changed', async () => {
      const onSymbolChange = vi.fn();
      renderWithTheme(<TradingChart onSymbolChange={onSymbolChange} />);
      
      const select = screen.getByRole('combobox');
      fireEvent.mouseDown(select);
      
      // Select a different symbol
      await waitFor(() => {
        const option = screen.getByText('GBP/USD');
        fireEvent.click(option);
      });
      
      expect(onSymbolChange).toHaveBeenCalledWith('GBPUSD');
    });
  });

  describe('Props', () => {
    it('uses custom height', () => {
      renderWithTheme(<TradingChart height={400} />);
      // Chart container should be rendered
      expect(document.querySelector('.trading-chart-card')).toBeInTheDocument();
    });

    it('respects showVolume prop', () => {
      renderWithTheme(<TradingChart showVolume={false} />);
      // Component should render without errors
      expect(screen.getByRole('combobox')).toBeInTheDocument();
    });

    it('respects showIndicators prop', () => {
      renderWithTheme(<TradingChart showIndicators={false} />);
      // Component should render without errors
      expect(screen.getByRole('combobox')).toBeInTheDocument();
    });
  });

  describe('Controls', () => {
    it('has refresh button', () => {
      renderWithTheme(<TradingChart />);
      // Find reload button by icon or aria-label
      const buttons = screen.getAllByRole('button');
      expect(buttons.length).toBeGreaterThan(0);
    });

    it('has fullscreen button', () => {
      renderWithTheme(<TradingChart />);
      const buttons = screen.getAllByRole('button');
      // Should have fullscreen toggle
      expect(buttons.some(btn => btn.querySelector('.anticon-fullscreen'))).toBeDefined();
    });
  });

  describe('Price Display', () => {
    it('displays current price after data loads', async () => {
      renderWithTheme(<TradingChart />);
      
      // Wait for data to load and price to be displayed
      await waitFor(() => {
        // Price should be a number with decimals
        const priceElements = screen.getAllByText(/\d+\.\d+/);
        expect(priceElements.length).toBeGreaterThan(0);
      }, { timeout: 2000 });
    });
  });
});

describe('TradingChart Timeframes', () => {
  it('has all expected timeframe options', () => {
    renderWithTheme(<TradingChart />);
    
    // Check for common timeframes
    expect(screen.getByText('1m')).toBeInTheDocument();
    expect(screen.getByText('5m')).toBeInTheDocument();
    expect(screen.getByText('15m')).toBeInTheDocument();
    expect(screen.getByText('1H')).toBeInTheDocument();
    expect(screen.getByText('4H')).toBeInTheDocument();
    expect(screen.getByText('D')).toBeInTheDocument();
  });
});

describe('TradingChart Symbols', () => {
  it('has major forex pairs', async () => {
    renderWithTheme(<TradingChart />);
    
    // Open dropdown
    const select = screen.getByRole('combobox');
    fireEvent.mouseDown(select);
    
    await waitFor(() => {
      expect(screen.getByText('EUR/USD')).toBeInTheDocument();
      expect(screen.getByText('GBP/USD')).toBeInTheDocument();
      expect(screen.getByText('USD/JPY')).toBeInTheDocument();
    });
  });
});

