import requests
import threading
import time
from backend.config import STOCKBIT_TOKEN, STOCKBIT_API_BASE

class OrderbookFetcher:
    """
    Fetches full orderbook depth from Stockbit API.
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
        self.last_data = None
        
    def start(self, callback):
        """Start polling. Callback receives (symbol, bids, offers) on each update."""
        self.callback = callback
        self.running = True
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        print("[OrderbookFetcher] Started.")
        
    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()
        print("[OrderbookFetcher] Stopped.")
        
    def _run_loop(self):
        while self.running:
            try:
                self._fetch()
            except Exception as e:
                print(f"[OrderbookFetcher] Error: {e}")
            time.sleep(1)  # Poll every 1 second
            
    def _fetch(self):
        resp = requests.get(self.url, headers=self.headers, timeout=5)
        if resp.status_code == 200:
            data = resp.json().get('data', {})
            items = data.get('item', [])
            
            # Find BBCA (or first item)
            for item in items:
                symbol = item.get('symbol', 'UNKNOWN')
                bids = item.get('bid', [])
                offers = item.get('offer', [])
                
                # Store and callback
                self.last_data = {
                    'symbol': symbol,
                    'bids': bids,
                    'offers': offers,
                    'lastprice': item.get('lastprice', 0),
                    'change': item.get('change', 0),
                    'volume': item.get('volume', 0)
                }
                
                if self.callback:
                    self.callback(symbol, bids, offers)
                    
                break  # Only first item for now (BBCA)
        elif resp.status_code == 429:
            print("[OrderbookFetcher] Rate limited, sleeping...")
            time.sleep(5)
        else:
            print(f"[OrderbookFetcher] API Error: {resp.status_code}")
            
    def get_last_data(self):
        return self.last_data
