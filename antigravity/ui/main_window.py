import os
import time
from PySide6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTableView, QFrame, QLabel
from PySide6.QtCore import QTimer
# from .styles import * # Removed: Styles are loaded from .qss file
from .stock_table_model import StockTableModel
from .signal_panel import SignalPanel
from .market_log import MarketLog

class MainWindow(QMainWindow):
    def __init__(self, state_manager, decision_engine):
        super().__init__()
        self.setWindowTitle("Antigravity - Quantitative Trading System")
        self.resize(1000, 600)
        
        self.state_manager = state_manager
        self.decision_engine = decision_engine
        
        # Load Styles
        qss_path = os.path.join(os.path.dirname(__file__), 'styles.qss')
        if os.path.exists(qss_path):
            with open(qss_path, 'r') as f:
                self.setStyleSheet(f.read())
        
        # Central Widget
        central = QWidget()
        self.setCentralWidget(central)
        
        main_layout = QHBoxLayout(central)
        
        # Left Panel - Market Data
        left_panel = QFrame()
        left_panel.setObjectName("Panel")
        left_layout = QVBoxLayout(left_panel)
        
        table_label = QLabel("Market Watch")
        table_label.setObjectName("HeaderLabel")
        left_layout.addWidget(table_label)
        
        self.table_view = QTableView()
        self.table_model = StockTableModel(state_manager)
        self.table_view.setModel(self.table_model)
        self.table_view.verticalHeader().setVisible(False)
        left_layout.addWidget(self.table_view, stretch=1)
        
        # Market Log (Stream)
        log_label = QLabel("Market Stream (BBCA)")
        log_label.setObjectName("HeaderLabel")
        left_layout.addWidget(log_label)
        
        self.market_log = MarketLog()
        left_layout.addWidget(self.market_log, stretch=1)
        
        main_layout.addWidget(left_panel, stretch=2)
        
        # Right Panel - Signals & Info
        right_panel = QFrame()
        right_panel.setObjectName("Panel")
        right_layout = QVBoxLayout(right_panel)
        
        self.signal_panel = SignalPanel()
        right_layout.addWidget(self.signal_panel)
        
        main_layout.addWidget(right_panel, stretch=1)
        
        # Timer to update UI
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_ui)
        self.timer.start(100) # 10fps update


    def update_ui(self):
        # Refresh Table
        self.table_view.viewport().update()
        
        # Update Market Log (1 per second stream for BBCA)
        current_time_sec = int(time.time())
        if not hasattr(self, '_last_log_time'):
            self._last_log_time = 0
            
        if current_time_sec > self._last_log_time:
            self._last_log_time = current_time_sec
            
            # Capture BBCA state
            state = self.state_manager.get_state("BBCA")
            if state:
                ts = time.strftime("%H:%M:%S")
                ob = state.get('orderbook', {})
                bids = ob.get('bids', [])
                offers = ob.get('offers', [])
                
                bid_p = bids[0][0] if bids else 0
                bid_l = (bids[0][1]/100) if bids else 0
                ask_p = offers[0][0] if offers else 0
                ask_l = (offers[0][1]/100) if offers else 0
                
                # Format: Time, Symbol, BidLot, Bid, Ask, AskLot
                row = f"{ts}, BBCA, {bid_l:,.0f}, {bid_p:,.0f}, {ask_p:,.0f}, {ask_l:,.0f}"
                self.market_log.add_row(row)
        
        # Check Signals
        with self.decision_engine.lock:
            # Check if new signals since last check
            # For simplicity, we just check if list grew?
            # Or DecisionEngine emits signal.
            # Let's just peer into last items.
            pass
            
        # Hooking DecisionEngine to SignalPanel
        # Ideally DecisionEngine emits a callback. 
        # For now, let's poll or rely on DecisionEngine printing?
        # Let's monkey-patch DecisionEngine in app.py to call SignalPanel.
