"""
Multi-Stock Orderbook Fetcher

Fetches orderbook data for multiple stocks using per-symbol API.
Endpoint: /company-price-feed/v2/orderbook/companies/{SYMBOL}
"""
import requests
import threading
import time
from backend.config import STOCKBIT_TOKEN, STOCKBIT_API_BASE, ACTIVE_SYMBOLS

class MultiStockFetcher:
    """
    Fetches full orderbook depth for multiple stocks.
    Uses: /company-price-feed/v2/orderbook/companies/{SYMBOL}
    Supports ANY stock symbol.
    """
    def __init__(self):
        self.headers = {
            "Authorization": f"Bearer {STOCKBIT_TOKEN}",
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json"
        }
        self.base_url = f"{STOCKBIT_API_BASE}/company-price-feed/v2/orderbook/companies"
        self.running = False
        self.thread = None
        self.callback = None
        self.stocks_data = {}  # {symbol: {bids, offers, lastprice, ...}}
        
    def start(self, callback):
        """Start polling. Callback receives (symbol, data_dict) for each stock."""
        self.callback = callback
        self.running = True
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        print("[MultiStockFetcher] Started.")
        print(f"[MultiStockFetcher] Tracking: {ACTIVE_SYMBOLS}")
        
    def stop(self):
        self.running = False
        if self.thread:
            try:
                self.thread.join(timeout=2)
            except:
                pass
        print("[MultiStockFetcher] Stopped.")
        
    def _run_loop(self):
        while self.running:
            try:
                self._fetch_all()
            except Exception as e:
                print(f"[MultiStockFetcher] Error: {e}")
            time.sleep(1)
            
    def _fetch_all(self):
        """Fetch orderbook for all active symbols."""
        for symbol in ACTIVE_SYMBOLS:
            if not self.running:
                break
            self._fetch_symbol(symbol)
            time.sleep(0.1)  # Small delay between requests to avoid rate limit
            
    def _fetch_symbol(self, symbol):
        """Fetch orderbook for a single symbol."""
        url = f"{self.base_url}/{symbol}"
        try:
            resp = requests.get(url, headers=self.headers, timeout=5)
            if resp.status_code == 200:
                data = resp.json().get('data', {})
                bids = data.get('bid', [])
                offers = data.get('offer', [])
                
                stock_data = {
                    'symbol': symbol,
                    'bids': bids,
                    'offers': offers,
                    'lastprice': data.get('lastprice', data.get('average', 0)),
                    'average': data.get('average', 0),
                    'change': data.get('change', 0),
                    'volume': data.get('volume', 0),
                    'timestamp': time.time()
                }
                
                self.stocks_data[symbol] = stock_data
                
                if self.callback:
                    self.callback(symbol, stock_data)
                    
            elif resp.status_code == 429:
                print(f"[MultiStockFetcher] Rate limited for {symbol}, sleeping...")
                time.sleep(3)
            elif resp.status_code == 401:
                print(f"[MultiStockFetcher] Token expired! Please update STOCKBIT_TOKEN")
            else:
                print(f"[MultiStockFetcher] API Error for {symbol}: {resp.status_code}")
        except Exception as e:
            print(f"[MultiStockFetcher] Request error for {symbol}: {e}")
            
    def get_stock_data(self, symbol):
        return self.stocks_data.get(symbol)
        
    def get_all_data(self):
        return self.stocks_data
        
    def get_symbols(self):
        return list(self.stocks_data.keys())

