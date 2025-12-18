"""
App: Mirroring Dashboard (PyQt GUI with Modern Style)

Full-featured dashboard combining:
1. Realtime orderbook display (full depth)
2. Snapshot collection with live table
3. Feature visualization
4. Modern dark glassmorphism theme
"""
import sys
import os
import time
import pandas as pd
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox,
    QProgressBar, QListWidget, QListWidgetItem, QSplitter, QFrame
)
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor, QFont, QPalette

from backend.orderbook_fetcher import OrderbookFetcher
from backend.feature_engine import FeatureEngine, get_feature_names
from backend.config import LABEL_DELAY

# Use absolute path for consistency
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(SCRIPT_DIR, "data", "bidoffer_dataset.parquet")
N_LEVELS = 10

# Modern Dark Theme QSS
MODERN_STYLE = """
QMainWindow {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, 
                                stop:0 #0f0f1a, stop:1 #1a1a2e);
}

QWidget {
    background-color: transparent;
    color: #e0e0e0;
    font-family: 'Segoe UI', 'Arial', sans-serif;
}

QGroupBox {
    background: rgba(30, 30, 50, 0.8);
    border: 1px solid rgba(100, 100, 150, 0.3);
    border-radius: 12px;
    margin-top: 20px;
    padding-top: 15px;
    font-weight: bold;
    font-size: 14px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 15px;
    padding: 0 10px;
    color: #00d4ff;
}

QTableWidget {
    background: rgba(20, 20, 35, 0.9);
    border: 1px solid rgba(80, 80, 120, 0.4);
    border-radius: 8px;
    gridline-color: rgba(60, 60, 80, 0.5);
    selection-background-color: rgba(0, 212, 255, 0.3);
}

QTableWidget::item {
    padding: 6px;
}

QHeaderView::section {
    background: rgba(40, 40, 60, 0.9);
    color: #00d4ff;
    padding: 8px;
    border: none;
    border-bottom: 2px solid #00d4ff;
    font-weight: bold;
}

QProgressBar {
    background: rgba(40, 40, 60, 0.8);
    border: none;
    border-radius: 4px;
    height: 8px;
}

QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                stop:0 #00d4ff, stop:1 #00ff88);
    border-radius: 4px;
}

QListWidget {
    background: rgba(20, 20, 35, 0.9);
    border: 1px solid rgba(80, 80, 120, 0.4);
    border-radius: 8px;
}

QListWidget::item {
    padding: 8px;
    border-bottom: 1px solid rgba(60, 60, 80, 0.3);
}

QListWidget::item:hover {
    background: rgba(0, 212, 255, 0.1);
}

QLabel#PriceLabel {
    font-size: 32px;
    font-weight: bold;
    padding: 15px;
}

QLabel#StatusLabel {
    color: #888;
    font-size: 12px;
}
"""

class OrderbookTable(QTableWidget):
    def __init__(self):
        super().__init__()
        self.setColumnCount(6)
        self.setHorizontalHeaderLabels(["Freq", "Lot", "Bid", "Offer", "Lot", "Freq"])
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.verticalHeader().setVisible(False)
        self.setShowGrid(True)
        
    def update_data(self, bids, offers):
        max_rows = min(N_LEVELS, max(len(bids), len(offers)))
        self.setRowCount(max_rows)
        
        bid_color = QColor(34, 197, 94)
        offer_color = QColor(239, 68, 68)
        
        for i in range(max_rows):
            if i < len(bids):
                self._set_cell(i, 0, bids[i].get('que_num', 0), bid_color)
                self._set_cell(i, 1, f"{int(bids[i].get('volume', 0))/100:,.0f}")
                self._set_cell(i, 2, bids[i].get('price', 0), bid_color)
            if i < len(offers):
                self._set_cell(i, 3, offers[i].get('price', 0), offer_color)
                self._set_cell(i, 4, f"{int(offers[i].get('volume', 0))/100:,.0f}")
                self._set_cell(i, 5, offers[i].get('que_num', 0), offer_color)
                
    def _set_cell(self, row, col, value, color=None):
        item = QTableWidgetItem(str(value))
        item.setTextAlignment(Qt.AlignCenter)
        if color:
            item.setForeground(color)
        self.setItem(row, col, item)


class SnapshotTable(QTableWidget):
    def __init__(self):
        super().__init__()
        self.setColumnCount(7)
        self.setHorizontalHeaderLabels(["Time", "Price", "BidRatio", "Delta", "ExecBias", "Status", "Label"])
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.verticalHeader().setVisible(False)
        
    def add_snapshot(self, ts, price, features, status="Queued", label=None):
        self.insertRow(0)
        time_str = time.strftime("%H:%M:%S", time.localtime(ts))
        self._set_cell(0, 0, time_str)
        self._set_cell(0, 1, f"{price:,.0f}")
        self._set_cell(0, 2, f"{features.get('bid_offer_ratio', 0):.2f}")
        self._set_cell(0, 3, f"{features.get('delta_volume', 0):,.0f}")
        self._set_cell(0, 4, f"{features.get('execution_bias', 0):.3f}")
        self._set_cell(0, 5, status, QColor(255, 200, 0) if status == "Queued" else QColor(100, 255, 100))
        self._set_cell(0, 6, str(label) if label is not None else "-")
        
        while self.rowCount() > 50:
            self.removeRow(self.rowCount() - 1)
            
    def _set_cell(self, row, col, value, color=None):
        item = QTableWidgetItem(str(value))
        item.setTextAlignment(Qt.AlignCenter)
        if color:
            item.setForeground(color)
        self.setItem(row, col, item)


class FeaturePanel(QGroupBox):
    def __init__(self):
        super().__init__("📊 Realtime Features")
        layout = QVBoxLayout(self)
        
        self.bars = {}
        feature_names = get_feature_names()
        
        for name in feature_names:
            row = QHBoxLayout()
            
            lbl = QLabel(name)
            lbl.setFixedWidth(130)
            lbl.setStyleSheet("color: #888;")
            
            val = QLabel("--")
            val.setFixedWidth(80)
            val.setAlignment(Qt.AlignRight)
            val.setStyleSheet("color: #00ff88; font-family: monospace; font-weight: bold;")
            
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(50)
            bar.setFixedHeight(10)
            
            row.addWidget(lbl)
            row.addWidget(val)
            row.addWidget(bar)
            layout.addLayout(row)
            
            self.bars[name] = (val, bar)
            
    def update_features(self, features):
        for name, (val_lbl, bar) in self.bars.items():
            value = features.get(name, 0)
            val_lbl.setText(f"{value:.4f}")
            
            # Normalize
            if name == 'bid_offer_ratio':
                pct = min(100, int((value / 3) * 100))
            elif name == 'rvol':
                pct = min(100, int((value / 2) * 100))
            else:
                pct = 50
            bar.setValue(max(0, min(100, pct)))


class MirroringDashboard(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Antigravity - Mirroring Dashboard + AI")
        self.resize(1600, 900)
        
        self.fetcher = OrderbookFetcher()
        self.feature_engine = FeatureEngine()
        self.delay_queue = []
        self.labeled_data = []
        self.snapshot_count = 0
        self.last_snapshot_time = 0
        
        # Load AI Model
        self.model = None
        self.feature_names = []
        self._load_model()
        
        self._build_ui()
        self.setStyleSheet(MODERN_STYLE)
        
        self.fetcher.start(self.on_orderbook_update)
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.tick)
        self.timer.start(100)
        
    def _load_model(self):
        import pickle
        model_path = "models/bidoffer_model.pkl"
        if os.path.exists(model_path):
            with open(model_path, 'rb') as f:
                data = pickle.load(f)
                self.model = data['model']
                self.feature_names = data['features']
            print(f"[AI] Model loaded: {len(self.feature_names)} features")
        else:
            print("[AI] No model found - collect data and train first")
        
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main = QHBoxLayout(central)
        
        # Left: Orderbook
        left = QVBoxLayout()
        
        self.price_label = QLabel("Loading...")
        self.price_label.setObjectName("PriceLabel")
        self.price_label.setStyleSheet("color: #00ff88;")
        left.addWidget(self.price_label)
        
        ob_group = QGroupBox("📈 Orderbook Depth")
        ob_layout = QVBoxLayout(ob_group)
        self.orderbook_table = OrderbookTable()
        ob_layout.addWidget(self.orderbook_table)
        left.addWidget(ob_group)
        
        main.addLayout(left, 2)
        
        # Middle: Features
        self.feature_panel = FeaturePanel()
        main.addWidget(self.feature_panel, 1)
        
        # Right: AI Decision + Snapshots
        right = QVBoxLayout()
        
        # AI Decision Panel
        ai_group = QGroupBox("🧠 AI Decision (SELL/HOLD/BUY)")
        ai_layout = QVBoxLayout(ai_group)
        
        self.ai_signal = QLabel("WAITING")
        self.ai_signal.setFont(QFont("Arial", 36, QFont.Bold))
        self.ai_signal.setAlignment(Qt.AlignCenter)
        self.ai_signal.setStyleSheet("color: #888; padding: 20px; background: rgba(20,20,35,0.9); border-radius: 10px;")
        ai_layout.addWidget(self.ai_signal)
        
        self.ai_confidence = QLabel("Confidence: --%")
        self.ai_confidence.setAlignment(Qt.AlignCenter)
        self.ai_confidence.setStyleSheet("color: #aaa; font-size: 16px;")
        ai_layout.addWidget(self.ai_confidence)
        
        # Signal History
        self.signal_list = QListWidget()
        self.signal_list.setMaximumHeight(150)
        ai_layout.addWidget(self.signal_list)
        
        right.addWidget(ai_group)
        
        # Status
        self.status_label = QLabel("Snapshots: 0 | Queued: 0 | Labeled: 0")
        self.status_label.setObjectName("StatusLabel")
        right.addWidget(self.status_label)
        
        # Snapshot Log
        snap_group = QGroupBox("📸 Snapshot Log")
        snap_layout = QVBoxLayout(snap_group)
        self.snapshot_table = SnapshotTable()
        snap_layout.addWidget(self.snapshot_table)
        right.addWidget(snap_group)
        
        main.addLayout(right, 2)
        
    def on_orderbook_update(self, symbol, bids, offers):
        self.current_bids = bids
        self.current_offers = offers
        self.orderbook_table.update_data(bids, offers)
        self.feature_engine.on_orderbook(bids, offers)
        
        data = self.fetcher.get_last_data()
        if data and bids and offers:
            price = data.get('lastprice', 0)
            best_bid = float(bids[0]['price'])
            best_ask = float(offers[0]['price'])
            mid = (best_bid + best_ask) / 2
            side = 'buy' if price >= mid else 'sell'
            self.feature_engine.on_trade(price, data.get('volume', 0), side)
            
    def tick(self):
        self._update_price()
        
        now = time.time()
        if now - self.last_snapshot_time >= 1.0:
            self._take_snapshot()
            self.last_snapshot_time = now
            
        self._process_labels()
        self._update_status()
        
    def _run_ai_inference(self, features):
        """Run AI model and update signal display."""
        if not self.model:
            self.ai_signal.setText("NO MODEL")
            self.ai_signal.setStyleSheet("color: #888; padding: 20px; background: rgba(20,20,35,0.9); border-radius: 10px;")
            return
            
        # Build feature vector
        X = [[features.get(f, 0) for f in self.feature_names]]
        
        # Predict
        prediction = self.model.predict(X)[0]
        probs = self.model.predict_proba(X)[0]
        
        # Map to signal
        if prediction == 2:
            signal = "BUY"
            color = "#22c55e"
            confidence = probs[2] if len(probs) > 2 else 0.5
        elif prediction == 0:
            signal = "SELL"
            color = "#ef4444"
            confidence = probs[0] if len(probs) > 0 else 0.5
        else:
            signal = "HOLD"
            color = "#f59e0b"
            confidence = probs[1] if len(probs) > 1 else 0.5
            
        self.ai_signal.setText(signal)
        self.ai_signal.setStyleSheet(f"color: {color}; padding: 20px; background: rgba(20,20,35,0.9); border-radius: 10px;")
        self.ai_confidence.setText(f"Confidence: {confidence*100:.1f}%")
        
        # Add to history on signal change
        if not hasattr(self, '_last_signal'):
            self._last_signal = None
        if signal != self._last_signal and signal in ["BUY", "SELL"]:
            self._last_signal = signal
            ts = time.strftime("%H:%M:%S")
            data = self.fetcher.get_last_data()
            price = data.get('lastprice', 0) if data else 0
            item = QListWidgetItem(f"[{ts}] {signal} @ {price:,} ({confidence*100:.1f}%)")
            item.setForeground(QColor(34, 197, 94) if signal == "BUY" else QColor(239, 68, 68))
            self.signal_list.insertItem(0, item)
        
    def _update_price(self):
        data = self.fetcher.get_last_data()
        if data:
            symbol = data.get('symbol', 'BBCA')
            price = data.get('lastprice', 0)
            change = data.get('change', 0)
            sign = "+" if change >= 0 else ""
            color = "#00ff88" if change >= 0 else "#ff4444"
            self.price_label.setText(f"{symbol}  {price:,}  ({sign}{change})")
            self.price_label.setStyleSheet(f"color: {color}; font-size: 32px; font-weight: bold; padding: 15px;")
            
    def _take_snapshot(self):
        data = self.fetcher.get_last_data()
        if not data:
            return
        price = data.get('lastprice', 0)
        if price <= 0:
            return
            
        bids = getattr(self, 'current_bids', [])
        offers = getattr(self, 'current_offers', [])
        features = self.feature_engine.compute_features()
        
        self.snapshot_count += 1
        ts = time.time()
        
        self.delay_queue.append({
            'timestamp': ts, 'symbol': data.get('symbol'), 'price': price,
            'bids': bids[:N_LEVELS], 'offers': offers[:N_LEVELS], 'features': features
        })
        
        self.snapshot_table.add_snapshot(ts, price, features)
        self.feature_panel.update_features(features)
        
        # Run AI inference on each snapshot
        self._run_ai_inference(features)
        
    def _process_labels(self):
        now = time.time()
        data = self.fetcher.get_last_data()
        if not data:
            return
        future_price = data.get('lastprice', 0)
        
        ready = [s for s in self.delay_queue if now - s['timestamp'] >= LABEL_DELAY]
        for snap in ready:
            if future_price > 0 and snap['price'] > 0:
                change_pct = (future_price - snap['price']) / snap['price'] * 100
                
                # 3-Class Labeling based on price change after 5 minutes:
                # Label 0 = SELL (price dropped >= 0.3%)
                # Label 1 = HOLD (price stayed within ±0.3%)  
                # Label 2 = BUY (price increased >= 0.3%)
                if change_pct >= 0.3:
                    label = 2  # BUY
                elif change_pct <= -0.3:
                    label = 0  # SELL
                else:
                    label = 1  # HOLD
                    
                row = self._build_row(snap, future_price, change_pct / 100, label)
                self.labeled_data.append(row)
            self.delay_queue.remove(snap)
            
    def _build_row(self, snap, future_price, change, label):
        row = {'timestamp': snap['timestamp'], 'symbol': snap['symbol'],
               'snapshot_price': snap['price'], 'future_price': future_price,
               'price_change_pct': change * 100, 'label': label}
        for i in range(N_LEVELS):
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
        self.status_label.setText(f"Snapshots: {self.snapshot_count} | Queued: {len(self.delay_queue)} | Labeled: {len(self.labeled_data)}")
        
    def closeEvent(self, event):
        self.fetcher.stop()
        self._save_dataset()
        event.accept()
        
    def _save_dataset(self):
        if not self.labeled_data:
            return
        df = pd.DataFrame(self.labeled_data)
        if os.path.exists(DATA_PATH):
            existing = pd.read_parquet(DATA_PATH)
            df = pd.concat([existing, df], ignore_index=True)
        os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
        df.to_parquet(DATA_PATH, index=False)
        df.to_excel(DATA_PATH.replace('.parquet', '.xlsx'), index=False)
        print(f"[SAVED] {len(self.labeled_data)} rows -> {DATA_PATH}")

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MirroringDashboard()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
