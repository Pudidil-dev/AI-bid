import sys
import os
import time
import pickle
import pandas as pd
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QGridLayout, QFrame, QScrollArea, QGroupBox, QProgressBar
)
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor, QFont
import queue

from backend.multi_stock_fetcher import MultiStockFetcher
from backend.feature_engine import FeatureEngine, get_feature_names
from backend.config import LABEL_DELAY

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(SCRIPT_DIR, "data", "multi_stock_dataset.parquet")
MODEL_PATH = os.path.join(SCRIPT_DIR, "models", "bidoffer_model.pkl")
# N_LEVELS = 0 means capture ALL available levels from API (dynamic)
# Set to specific number (e.g. 10) to limit levels
MAX_LEVELS = 50  # Maximum levels to capture (safety limit)

def load_stylesheet():
    """Load QSS stylesheet from file."""
    qss_path = os.path.join(SCRIPT_DIR, "styles", "multi_stock.qss")
    if os.path.exists(qss_path):
        with open(qss_path, 'r', encoding='utf-8') as f:
            return f.read()
    return ""

def is_market_open():
    """
    Check if IDX market is open based on real trading sessions.
    
    IDX Trading Sessions:
    Mon-Thu:
      - Session I:  09:00 - 12:00
      - Break:      12:00 - 13:30
      - Session II: 13:30 - 15:50
    Friday:
      - Session I:  09:00 - 11:30
      - Break:      11:30 - 14:00
      - Session II: 14:00 - 15:50
    """
    from datetime import datetime
    now = datetime.now()
    
    # Weekend check
    if now.weekday() >= 5:  # Saturday=5, Sunday=6
        return False
    
    hour = now.hour
    minute = now.minute
    current_time = hour * 60 + minute  # Convert to minutes
    
    is_friday = now.weekday() == 4
    
    if is_friday:
        # Friday sessions
        session1_start = 9 * 60     # 09:00
        session1_end = 11 * 60 + 30 # 11:30
        session2_start = 14 * 60    # 14:00
        session2_end = 15 * 60 + 50 # 15:50
    else:
        # Mon-Thu sessions
        session1_start = 9 * 60     # 09:00
        session1_end = 12 * 60      # 12:00
        session2_start = 13 * 60 + 30  # 13:30
        session2_end = 15 * 60 + 50    # 15:50
    
    # Check if in any session
    in_session1 = session1_start <= current_time < session1_end
    in_session2 = session2_start <= current_time < session2_end
    
    return in_session1 or in_session2

def get_market_status():
    """Get human-readable market status with session info."""
    from datetime import datetime
    now = datetime.now()
    
    if now.weekday() >= 5:
        return "CLOSED (Weekend)"
    
    hour = now.hour
    minute = now.minute
    current_time = hour * 60 + minute
    
    is_friday = now.weekday() == 4
    day_name = "Jumat" if is_friday else "Sen-Kam"
    
    if is_friday:
        session1_end = 11 * 60 + 30
        session2_start = 14 * 60
        session2_end = 15 * 60 + 50
    else:
        session1_end = 12 * 60
        session2_start = 13 * 60 + 30
        session2_end = 15 * 60 + 50
    
    session1_start = 9 * 60
    
    if current_time < session1_start:
        mins_left = session1_start - current_time
        return f"CLOSED (Session I at 09:00, {mins_left}m)"
    elif current_time < session1_end:
        mins_left = session1_end - current_time
        return f"OPEN Session I ({mins_left}m left)"
    elif current_time < session2_start:
        mins_left = session2_start - current_time
        return f"BREAK ({mins_left}m to Session II)"
    elif current_time < session2_end:
        mins_left = session2_end - current_time
        return f"OPEN Session II ({mins_left}m left)"
    else:
        return "CLOSED (Market ended)"


class StockCard(QFrame):
    """Card widget for single stock display."""
    
    def __init__(self, symbol=""):
        super().__init__()
        self.symbol = symbol
        self.setObjectName("StockCard")
        self.setMinimumSize(280, 480)  # Increased height for 10 levels
        self.feature_engine = FeatureEngine()
        
        self._build_ui()
        
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        
        # Header: Symbol + Price
        header = QHBoxLayout()
        self.symbol_label = QLabel(self.symbol)
        self.symbol_label.setObjectName("SymbolLabel")
        header.addWidget(self.symbol_label)
        
        self.price_label = QLabel("--")
        self.price_label.setObjectName("PriceLabel")
        self.price_label.setAlignment(Qt.AlignRight)
        header.addWidget(self.price_label)
        layout.addLayout(header)
        
        # Change
        self.change_label = QLabel("")
        self.change_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.change_label)
        
        # Orderbook container with scroll
        ob_container = QFrame()
        ob_container.setStyleSheet("background: rgba(20,20,35,0.8); border-radius: 5px;")
        ob_container_layout = QVBoxLayout(ob_container)
        ob_container_layout.setContentsMargins(5, 5, 5, 5)
        ob_container_layout.setSpacing(0)
        
        # Headers (fixed, outside scroll)
        hdr = QHBoxLayout()
        for t in ["Lot", "Bid", "Offer", "Lot"]:
            l = QLabel(t)
            l.setStyleSheet("color: #888; font-size: 10px;")
            l.setAlignment(Qt.AlignCenter)
            hdr.addWidget(l)
        ob_container_layout.addLayout(hdr)
        
        # Scrollable area for orderbook rows
        self.ob_scroll = QScrollArea()
        self.ob_scroll.setWidgetResizable(True)
        self.ob_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.ob_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.ob_scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical { width: 6px; background: transparent; }
            QScrollBar::handle:vertical { background: #555; border-radius: 3px; }
        """)
        self.ob_scroll.setMaximumHeight(200)  # Fixed max height, scrollable
        
        # Inner widget for rows
        self.ob_widget = QWidget()
        self.ob_layout = QVBoxLayout(self.ob_widget)
        self.ob_layout.setContentsMargins(0, 0, 0, 0)
        self.ob_layout.setSpacing(1)
        
        # Pre-create MAX rows (will show/hide as needed)
        self.ob_rows = []
        for _ in range(MAX_LEVELS):
            row_widget = QWidget()
            row = QHBoxLayout(row_widget)
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(2)
            labels = []
            for _ in range(4):
                l = QLabel("--")
                l.setAlignment(Qt.AlignCenter)
                l.setStyleSheet("font-family: monospace; font-size: 10px;")
                row.addWidget(l)
                labels.append(l)
            self.ob_layout.addWidget(row_widget)
            self.ob_rows.append({'widget': row_widget, 'labels': labels})
        
        self.ob_scroll.setWidget(self.ob_widget)
        ob_container_layout.addWidget(self.ob_scroll)
        
        layout.addWidget(ob_container)
        
        # Features summary
        self.features_label = QLabel("BidRatio: -- | RVOL: --")
        self.features_label.setStyleSheet("color: #888; font-size: 11px;")
        self.features_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.features_label)
        
        # AI Signal
        self.signal_label = QLabel("WAITING")
        self.signal_label.setObjectName("SignalLabel")
        self.signal_label.setAlignment(Qt.AlignCenter)
        self.signal_label.setStyleSheet("background: #333; color: #888;")
        layout.addWidget(self.signal_label)
        
        # Confidence bar
        self.confidence_bar = QProgressBar()
        self.confidence_bar.setRange(0, 100)
        self.confidence_bar.setValue(50)
        self.confidence_bar.setTextVisible(False)
        self.confidence_bar.setMaximumHeight(8)
        self.confidence_bar.setStyleSheet("""
            QProgressBar { background: #333; border-radius: 4px; }
            QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00d4ff, stop:1 #00ff88); border-radius: 4px; }
        """)
        layout.addWidget(self.confidence_bar)
        
    def update_data(self, data):
        """Update card with stock data."""
        self.symbol = data.get('symbol', self.symbol)
        self.symbol_label.setText(self.symbol)
        
        price = data.get('lastprice', 0)
        change = data.get('change', 0)
        
        # Calculate percentage
        prev_price = price - change if price else 0
        pct = (change / prev_price * 100) if prev_price != 0 else 0
        
        self.price_label.setText(f"{price:,}")
        
        if change >= 0:
            self.price_label.setStyleSheet("color: #22c55e; font-size: 24px; font-weight: bold;")
            self.change_label.setText(f"+{change} ({pct:+.2f}%)")
            self.change_label.setStyleSheet("color: #22c55e;")
        else:
            self.price_label.setStyleSheet("color: #ef4444; font-size: 24px; font-weight: bold;")
            self.change_label.setText(f"{change} ({pct:.2f}%)")
            self.change_label.setStyleSheet("color: #ef4444;")
            
        # Update orderbook (dynamic levels with scroll)
        bids = data.get('bids', [])
        offers = data.get('offers', [])
        n_levels = max(len(bids), len(offers))
        
        for i in range(MAX_LEVELS):
            row = self.ob_rows[i]
            if i < n_levels:
                row['widget'].show()
                labels = row['labels']
                if i < len(bids):
                    labels[0].setText(f"{int(bids[i].get('volume', 0))/100:,.0f}")
                    labels[1].setText(str(bids[i].get('price', '')))
                    labels[1].setStyleSheet("color: #22c55e; font-family: monospace; font-size: 10px;")
                else:
                    labels[0].setText("--")
                    labels[1].setText("--")
                if i < len(offers):
                    labels[2].setText(str(offers[i].get('price', '')))
                    labels[2].setStyleSheet("color: #ef4444; font-family: monospace; font-size: 10px;")
                    labels[3].setText(f"{int(offers[i].get('volume', 0))/100:,.0f}")
                else:
                    labels[2].setText("--")
                    labels[3].setText("--")
            else:
                row['widget'].hide()
                
        # Update feature engine
        self.feature_engine.on_orderbook(bids, offers)
        if price and bids and offers:
            mid = (float(bids[0]['price']) + float(offers[0]['price'])) / 2
            side = 'buy' if price >= mid else 'sell'
            self.feature_engine.on_trade(price, data.get('volume', 0), side)
            
        features = self.feature_engine.compute_features()
        self.features_label.setText(
            f"BidRatio: {features.get('bid_offer_ratio', 0):.2f} | RVOL: {features.get('rvol', 0):.2f}"
        )
        
        return features
        
    def update_signal(self, signal, confidence):
        """Update AI signal display."""
        if signal == "BUY":
            self.signal_label.setText("BUY")
            self.signal_label.setStyleSheet("background: #22c55e; color: #000; font-size: 16px; font-weight: bold; padding: 5px 10px; border-radius: 5px;")
        elif signal == "SELL":
            self.signal_label.setText("SELL")
            self.signal_label.setStyleSheet("background: #ef4444; color: #fff; font-size: 16px; font-weight: bold; padding: 5px 10px; border-radius: 5px;")
        else:
            self.signal_label.setText("HOLD")
            self.signal_label.setStyleSheet("background: #f59e0b; color: #000; font-size: 16px; font-weight: bold; padding: 5px 10px; border-radius: 5px;")
            
        self.confidence_bar.setValue(int(confidence * 100))
        
    def get_features(self):
        return self.feature_engine.compute_features()


class MultiStockDashboard(QMainWindow):
    """Main dashboard with multiple stock cards."""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Antigravity - Multi-Stock Dashboard")
        self.resize(1600, 950)
        self.setStyleSheet(load_stylesheet())
        
        self.fetcher = MultiStockFetcher()
        self.cards = {}  # {symbol: StockCard}
        self.delay_queues = {}  # {symbol: [snapshots]}
        self.labeled_data = []
        self.snapshot_count = 0
        self.last_snapshot_time = 0
        
        # Thread-safe queue for stock updates
        self.pending_updates = queue.Queue()
        
        # Load model
        self.model = None
        self.feature_names = []
        self._load_model()
        
        self._build_ui()
        
        # Start fetcher with queue callback
        self.fetcher.start(self._queue_update)
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.tick)
        self.timer.start(200)
        
    def _load_model(self):
        if os.path.exists(MODEL_PATH):
            with open(MODEL_PATH, 'rb') as f:
                data = pickle.load(f)
                self.model = data['model']
                self.feature_names = data['features']
            print(f"[AI] Model loaded: {len(self.feature_names)} features")
        else:
            print("[AI] No model found")
            
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        
        # Header
        header = QHBoxLayout()
        title = QLabel("📊 Multi-Stock Monitor")
        title.setFont(QFont("Arial", 24, QFont.Bold))
        title.setStyleSheet("color: #00d4ff;")
        header.addWidget(title)
        
        self.status_label = QLabel("Stocks: 0 | Snapshots: 0 | Labeled: 0")
        self.status_label.setStyleSheet("color: #888;")
        header.addStretch()
        header.addWidget(self.status_label)
        main_layout.addLayout(header)
        
        # Cards Grid
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("border: none;")
        
        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setSpacing(15)
        scroll.setWidget(self.grid_widget)
        
        main_layout.addWidget(scroll)
        
    def _queue_update(self, symbol, data):
        """Thread-safe: queue update for main thread processing."""
        self.pending_updates.put((symbol, data))
        
    def _process_pending_updates(self):
        """Process all pending updates in main thread."""
        while not self.pending_updates.empty():
            try:
                symbol, data = self.pending_updates.get_nowait()
                self._update_stock(symbol, data)
            except queue.Empty:
                break
                
    def _update_stock(self, symbol, data):
        """Update stock card in main thread."""
        # Create card if not exists
        if symbol not in self.cards:
            card = StockCard(symbol)
            self.cards[symbol] = card
            
            # Add to grid (2 rows x 5 cols)
            idx = len(self.cards) - 1
            row = idx // 5
            col = idx % 5
            self.grid_layout.addWidget(card, row, col)
            
            # Init delay queue
            self.delay_queues[symbol] = []
            
        # Update card
        card = self.cards[symbol]
        features = card.update_data(data)
        
        # AI inference
        self._run_inference(symbol, features)
        
    def _run_inference(self, symbol, features):
        if not self.model or symbol not in self.cards:
            return
            
        X = [[features.get(f, 0) for f in self.feature_names]]
        prediction = self.model.predict(X)[0]
        probs = self.model.predict_proba(X)[0]
        
        if prediction == 2:
            signal = "BUY"
            conf = probs[2] if len(probs) > 2 else 0.5
        elif prediction == 0:
            signal = "SELL"
            conf = probs[0] if len(probs) > 0 else 0.5
        else:
            signal = "HOLD"
            conf = probs[1] if len(probs) > 1 else 0.5
            
        self.cards[symbol].update_signal(signal, conf)
        
    def tick(self):
        # Process pending updates from background thread (thread-safe)
        self._process_pending_updates()
        
        now = time.time()
        
        # Take snapshots every second
        if now - self.last_snapshot_time >= 1.0:
            self._take_snapshots()
            self.last_snapshot_time = now
            
        self._process_labels()
        self._update_status()
        
    def _take_snapshots(self):
        # Don't collect data when market is closed
        if not is_market_open():
            return
            
        for symbol, card in self.cards.items():
            data = self.fetcher.get_stock_data(symbol)
            if not data:
                continue
                
            price = data.get('lastprice', 0)
            if price <= 0:
                continue
                
            self.snapshot_count += 1
            
            snapshot = {
                'timestamp': time.time(),
                'symbol': symbol,
                'price': price,
                'bids': data.get('bids', [])[:MAX_LEVELS],  # All levels up to max
                'offers': data.get('offers', [])[:MAX_LEVELS],
                'features': card.get_features(),
                'n_bid_levels': len(data.get('bids', [])),  # Track actual levels
                'n_offer_levels': len(data.get('offers', []))
            }
            
            if symbol not in self.delay_queues:
                self.delay_queues[symbol] = []
            self.delay_queues[symbol].append(snapshot)
            
    def _process_labels(self):
        now = time.time()
        
        for symbol, queue in self.delay_queues.items():
            data = self.fetcher.get_stock_data(symbol)
            if not data:
                continue
                
            future_price = data.get('lastprice', 0)
            
            ready = [s for s in queue if now - s['timestamp'] >= LABEL_DELAY]
            for snap in ready:
                if future_price > 0 and snap['price'] > 0:
                    change_pct = (future_price - snap['price']) / snap['price'] * 100
                    
                    if change_pct >= 0.3:
                        label = 2  # BUY
                    elif change_pct <= -0.3:
                        label = 0  # SELL
                    else:
                        label = 1  # HOLD
                        
                    row = self._build_row(snap, future_price, change_pct / 100, label)
                    self.labeled_data.append(row)
                    
                    # AUTO-SAVE every 10 labels to prevent data loss
                    if len(self.labeled_data) % 10 == 0:
                        self._auto_save()
                    
                queue.remove(snap)
                
    def _build_row(self, snap, future_price, change, label):
        row = {
            'timestamp': snap['timestamp'],
            'symbol': snap['symbol'],
            'snapshot_price': snap['price'],
            'future_price': future_price,
            'price_change_pct': change * 100,
            'label': label,
            'n_bid_levels': snap.get('n_bid_levels', len(snap['bids'])),
            'n_offer_levels': snap.get('n_offer_levels', len(snap['offers']))
        }
        
        # Capture ALL available levels dynamically
        n_levels = max(len(snap['bids']), len(snap['offers']))
        for i in range(n_levels):
            b = snap['bids'][i] if i < len(snap['bids']) else {}
            o = snap['offers'][i] if i < len(snap['offers']) else {}
            row[f'bid_price_{i+1}'] = float(b.get('price', 0))
            row[f'bid_lot_{i+1}'] = int(b.get('volume', 0)) / 100
            row[f'bid_freq_{i+1}'] = int(b.get('que_num', 0))
            row[f'offer_price_{i+1}'] = float(o.get('price', 0))
            row[f'offer_lot_{i+1}'] = int(o.get('volume', 0)) / 100
            row[f'offer_freq_{i+1}'] = int(o.get('que_num', 0))
            
        row.update(snap['features'])
        return row
        
    def _update_status(self):
        market = get_market_status()
        self.status_label.setText(
            f"Market: {market} | Stocks: {len(self.cards)} | Snapshots: {self.snapshot_count} | Labeled: {len(self.labeled_data)}"
        )
        
    def closeEvent(self, event):
        self.fetcher.stop()
        self._save_dataset()
        event.accept()
    
    def _auto_save(self):
        """Auto-save incrementally to prevent data loss. Non-blocking."""
        try:
            if not self.labeled_data:
                return
                
            df_new = pd.DataFrame(self.labeled_data)
            
            # Append to existing file
            if os.path.exists(DATA_PATH):
                existing = pd.read_parquet(DATA_PATH)
                df_all = pd.concat([existing, df_new], ignore_index=True)
            else:
                df_all = df_new
            
            os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
            df_all.to_parquet(DATA_PATH, index=False)
            
            # Clear already-saved data from memory
            self.labeled_data.clear()
            
            print(f"[AUTO-SAVE] Saved {len(df_new)} rows -> Total: {len(df_all)} rows")
            
        except Exception as e:
            print(f"[AUTO-SAVE ERROR] {e}")
        
    def _save_dataset(self):
        """Final save on close."""
        if not self.labeled_data:
            print("[SAVE] No new data to save")
            return
            
        df = pd.DataFrame(self.labeled_data)
        
        if os.path.exists(DATA_PATH):
            existing = pd.read_parquet(DATA_PATH)
            df = pd.concat([existing, df], ignore_index=True)
            
        os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
        df.to_parquet(DATA_PATH, index=False)
        
        # Also save to Excel for easy viewing
        try:
            df.to_excel(DATA_PATH.replace('.parquet', '.xlsx'), index=False)
        except:
            pass  # Excel save is optional
        
        print(f"[SAVED] {len(self.labeled_data)} rows -> {DATA_PATH}")
        print(f"  Total: {len(df)} rows, Symbols: {df['symbol'].nunique()}")


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MultiStockDashboard()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
