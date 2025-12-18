from PySide6.QtWidgets import QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView, QLabel
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

class OrderbookWidget(QWidget):
    """
    Displays full orderbook depth for a single symbol.
    Columns: Freq | Lot | Bid | Offer | Lot | Freq
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Header
        self.header = QLabel("Orderbook Depth")
        self.header.setStyleSheet("font-weight: bold; font-size: 14px; color: #00ff00;")
        layout.addWidget(self.header)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["Freq", "Lot", "Bid", "Offer", "Lot", "Freq"])
        
        # Style
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #1e1e1e;
                color: #cccccc;
                gridline-color: #333333;
            }
            QHeaderView::section {
                background-color: #2d2d2d;
                color: #ffffff;
                padding: 4px;
                border: 1px solid #333333;
            }
        """)
        
        layout.addWidget(self.table)
        
        # Color definitions
        self.bid_color = QColor(34, 197, 94)  # Green
        self.ask_color = QColor(239, 68, 68)  # Red
        
    def update_orderbook(self, bids, offers):
        """
        Update the table with bid/offer data.
        bids/offers: list of dicts with keys: price, que_num, volume
        """
        # Determine row count (max of bids/offers length)
        max_rows = max(len(bids), len(offers))
        self.table.setRowCount(max_rows)
        
        for i in range(max_rows):
            # Bid Side (left: Freq, Lot, Price)
            if i < len(bids):
                bid = bids[i]
                freq = bid.get('que_num', '0')
                vol = int(bid.get('volume', 0)) / 100  # Convert to Lot
                price = bid.get('price', '0')
                
                # Col 0: Bid Freq
                item0 = QTableWidgetItem(f"{int(freq):,}")
                item0.setTextAlignment(Qt.AlignCenter)
                item0.setForeground(self.bid_color)
                self.table.setItem(i, 0, item0)
                
                # Col 1: Bid Lot
                item1 = QTableWidgetItem(f"{vol:,.0f}")
                item1.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.table.setItem(i, 1, item1)
                
                # Col 2: Bid Price
                item2 = QTableWidgetItem(f"{int(price):,}")
                item2.setTextAlignment(Qt.AlignCenter)
                item2.setForeground(self.bid_color)
                self.table.setItem(i, 2, item2)
            else:
                self.table.setItem(i, 0, QTableWidgetItem(""))
                self.table.setItem(i, 1, QTableWidgetItem(""))
                self.table.setItem(i, 2, QTableWidgetItem(""))
            
            # Offer Side (right: Price, Lot, Freq)
            if i < len(offers):
                offer = offers[i]
                freq = offer.get('que_num', '0')
                vol = int(offer.get('volume', 0)) / 100  # Convert to Lot
                price = offer.get('price', '0')
                
                # Col 3: Offer Price
                item3 = QTableWidgetItem(f"{int(price):,}")
                item3.setTextAlignment(Qt.AlignCenter)
                item3.setForeground(self.ask_color)
                self.table.setItem(i, 3, item3)
                
                # Col 4: Offer Lot
                item4 = QTableWidgetItem(f"{vol:,.0f}")
                item4.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.table.setItem(i, 4, item4)
                
                # Col 5: Offer Freq
                item5 = QTableWidgetItem(f"{int(freq):,}")
                item5.setTextAlignment(Qt.AlignCenter)
                item5.setForeground(self.ask_color)
                self.table.setItem(i, 5, item5)
            else:
                self.table.setItem(i, 3, QTableWidgetItem(""))
                self.table.setItem(i, 4, QTableWidgetItem(""))
                self.table.setItem(i, 5, QTableWidgetItem(""))
