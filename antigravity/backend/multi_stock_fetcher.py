"""
Multi-Stock Orderbook Fetcher

Fetches orderbook data for multiple stocks simultaneously.
Returns data for all stocks in the API response.
"""
import requests
import threading
import time
from backend.config import STOCKBIT_TOKEN, STOCKBIT_API_BASE

class MultiStockFetcher:
    """
    Fetches full orderbook depth for multiple stocks.
    Uses: /company-price-feed/v2/orderbook/template/0
    """
    def __init__(self):
        self.headers = {
            "Authorization": f"Bearer {STOCKBIT_TOKEN}",
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json"
        }
        self.url = f"{STOCKBIT_API_BASE}/company-price-feed/v2/orderbook/template/0"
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
                self._fetch()
            except Exception as e:
                print(f"[MultiStockFetcher] Error: {e}")
            time.sleep(1)
            
    def _fetch(self):
        resp = requests.get(self.url, headers=self.headers, timeout=5)
        if resp.status_code == 200:
            data = resp.json().get('data', {})
            items = data.get('item', [])
            
            # Process ALL stocks
            for item in items:
                symbol = item.get('symbol', 'UNKNOWN')
                bids = item.get('bid', [])
                offers = item.get('offer', [])
                
                stock_data = {
                    'symbol': symbol,
                    'bids': bids,
                    'offers': offers,
                    'lastprice': item.get('lastprice', 0),
                    'change': item.get('change', 0),
                    'volume': item.get('volume', 0),
                    'timestamp': time.time()
                }
                
                self.stocks_data[symbol] = stock_data
                
                if self.callback:
                    self.callback(symbol, stock_data)
                    
        elif resp.status_code == 429:
            print("[MultiStockFetcher] Rate limited, sleeping...")
            time.sleep(5)
        else:
            print(f"[MultiStockFetcher] API Error: {resp.status_code}")
            
    def get_stock_data(self, symbol):
        return self.stocks_data.get(symbol)
        
    def get_all_data(self):
        return self.stocks_data
        
    def get_symbols(self):
        return list(self.stocks_data.keys())
