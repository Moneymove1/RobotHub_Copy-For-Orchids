/**
 * TradingView Widget Component
 * Embeds TradingView advanced chart
 * 
 * FIXED: No more constant reload - widget persists across re-renders
 */
import React, { useEffect, useRef, useMemo, useCallback } from 'react';

interface TradingViewWidgetProps {
    symbol?: string;
    interval?: string;
    theme?: 'dark' | 'light';
    height?: number;
    width?: string | number;
    showToolbar?: boolean;
    watchlist?: string[];
}

// Default watchlist - defined outside component to prevent recreation
const DEFAULT_WATCHLIST = ['OANDA:XAUUSD', 'OANDA:XAGUSD', 'FX:EURUSD', 'FX:GBPUSD'];

const TradingViewWidget: React.FC<TradingViewWidgetProps> = ({
    symbol = 'OANDA:XAUUSD',
    interval = 'D',
    theme = 'dark',
    height = 600,
    width = '100%',
    showToolbar = true,
    watchlist,
}) => {
    const containerRef = useRef<HTMLDivElement>(null);
    const widgetRef = useRef<any>(null);
    const containerId = useMemo(() => `tradingview_${Math.random().toString(36).substring(7)}`, []);

    // Memoize watchlist to prevent array reference changes
    const stableWatchlist = useMemo(() => {
        return watchlist || DEFAULT_WATCHLIST;
    }, [watchlist?.join(',')]);

    // Create widget function - stable across re-renders unless essential props change
    const createWidget = useCallback(() => {
        if (!containerRef.current || !(window as any).TradingView) return;

        // Destroy existing widget if any
        if (widgetRef.current) {
            try {
                // If it's already the same symbol/interval, maybe we don't need to recreate?
                // But the embed widget usually needs recreation for many settings.
                widgetRef.current.remove?.();
            } catch (e) {
                console.warn('Widget remove error:', e);
            }
            widgetRef.current = null;
        }

        // Clear container and ensure it exists
        const container = document.getElementById(containerId);
        if (!container) return;
        container.innerHTML = '';

        try {
            widgetRef.current = new (window as any).TradingView.widget({
                autosize: true,
                width: '100%',
                height: '100%',
                symbol,
                interval,
                timezone: 'Etc/UTC',
                theme,
                style: '1',
                locale: 'en',
                toolbar_bg: theme === 'dark' ? '#1e293b' : '#f1f5f9',
                enable_publishing: false,
                withdateranges: true,
                hide_side_toolbar: !showToolbar,
                allow_symbol_change: true,
                watchlist: stableWatchlist,
                details: true,
                hotlist: true,
                calendar: false,
                studies: [
                    'MASimple@tv-basicstudies',
                    'RSI@tv-basicstudies'
                ],
                show_popup_button: true,
                popup_width: '1000',
                popup_height: '650',
                container_id: containerId,
                save_image: false,
                hide_legend: false,
            });
        } catch (error) {
            console.error('TradingView widget creation error:', error);
        }
    }, [symbol, interval, theme, showToolbar, stableWatchlist, containerId]);

    // Script loading and initial creation
    useEffect(() => {
        let isMounted = true;

        const init = async () => {
            if (!(window as any).TradingView) {
                await new Promise<void>((resolve, reject) => {
                    const script = document.createElement('script');
                    script.id = 'tradingview-widget-script';
                    script.src = 'https://s3.tradingview.com/tv.js';
                    script.async = true;
                    script.onload = () => resolve();
                    script.onerror = () => reject(new Error('Failed to load TradingView script'));

                    // Check if already in DOM
                    if (!document.getElementById('tradingview-widget-script')) {
                        document.head.appendChild(script);
                    } else {
                        // If script exists but window.TradingView doesn't, it might be loading
                        const checkInterval = setInterval(() => {
                            if ((window as any).TradingView) {
                                clearInterval(checkInterval);
                                resolve();
                            }
                        }, 100);
                        setTimeout(() => {
                            clearInterval(checkInterval);
                            reject(new Error('TradingView script loading timeout'));
                        }, 10000);
                    }
                });
            }

            if (isMounted) {
                createWidget();
            }
        };

        init().catch(err => console.error(err));

        return () => {
            isMounted = false;
            if (widgetRef.current) {
                try {
                    widgetRef.current.remove?.();
                } catch (e) { }
                widgetRef.current = null;
            }
        };
    }, [createWidget, containerId]); // Use createWidget as dependency

    return (
        <div
            id={containerId}
            ref={containerRef}
            className="tradingview-widget-container"
            style={{
                borderRadius: '16px',
                overflow: 'hidden',
                backgroundColor: theme === 'dark' ? '#0f172a' : '#ffffff',
                height: height,
                width: width,
            }}
        />
    );
};

export default React.memo(TradingViewWidget);
