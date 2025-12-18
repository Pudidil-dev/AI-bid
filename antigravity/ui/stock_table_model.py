from PySide6.QtCore import QAbstractTableModel, Qt, QTimer
from backend.config import ACTIVE_SYMBOLS

class StockTableModel(QAbstractTableModel):
    def __init__(self, state_manager, parent=None):
        super().__init__(parent)
        self.state_manager = state_manager
        self.symbols = ACTIVE_SYMBOLS
        self.columns = ["Symbol", "Price", "Bid Lot", "Bid", "Offer", "Offer Lot", "VWAP"]

    def rowCount(self, parent=None):
        return len(self.symbols)

    def columnCount(self, parent=None):
        return len(self.columns)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None

        symbol = self.symbols[index.row()]
        state = self.state_manager.get_state(symbol)
        metrics = state.get('metrics', {})
        ob = state.get('orderbook', {})

        if role == Qt.DisplayRole:
            col = index.column()
            # 0: Symbol
            if col == 0:
                return symbol
            
            # 1: Price
            elif col == 1:
                return f"{metrics.get('last_price', 0):,.0f}"
                
            # Orderbook Data
            bids = ob.get('bids', [])
            offers = ob.get('offers', [])
            bid_price = bids[0][0] if bids else 0
            bid_vol = bids[0][1] if bids else 0
            ask_price = offers[0][0] if offers else 0
            ask_vol = offers[0][1] if offers else 0
            
            # 2: Bid Lot
            if col == 2:
                return f"{bid_vol/100:,.0f}"
            
            # 3: Bid Price
            elif col == 3:
                return f"{bid_price:,.0f}"
                
            # 4: Offer Price
            elif col == 4:
                return f"{ask_price:,.0f}"
                
            # 5: Offer Lot
            elif col == 5:
                return f"{ask_vol/100:,.0f}"
            
            # 6: VWAP
            elif col == 6:
                return f"{metrics.get('vwap', 0):,.2f}"
        
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.columns[section]
        return None
