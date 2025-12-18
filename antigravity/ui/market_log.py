from PySide6.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QLabel
from PySide6.QtGui import QFont

class MarketLog(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        
        # Header
        self.header = QLabel("Market Stream (Live)")
        self.header.setStyleSheet("font-weight: bold; font-size: 14px; color: #00ff00;")
        layout.addWidget(self.header)
        
        # Log Area
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setStyleSheet("""
            background-color: #1e1e1e;
            color: #cccccc;
            font-family: Consolas, monospace;
            font-size: 12px;
        """)
        layout.addWidget(self.log_area)
        
        # CSV Header
        self.log_area.append("Time, Symbol, BidLot, Bid, Offer, OfferLot")
    
    def add_row(self, row_str):
        self.log_area.append(row_str)
        # Scroll to bottom
        sb = self.log_area.verticalScrollBar()
        sb.setValue(sb.maximum())
