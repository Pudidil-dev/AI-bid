from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QListWidget, QListWidgetItem
from PySide6.QtCore import Qt, Signal

class SignalPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        header = QLabel("Active Signals")
        header.setObjectName("HeaderLabel")
        layout.addWidget(header)
        
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet("background-color: #252526; border: none;")
        layout.addWidget(self.list_widget)
        
    def add_signal(self, signal_data):
        # signal_data: {'symbol', 'action', 'price', 'timestamp', ...}
        timestamp = signal_data.get('timestamp', 0)
        symbol = signal_data.get('symbol')
        price = signal_data.get('price')
        score = signal_data.get('score')
        conf = signal_data.get('ai_confidence')
        
        text = f"[{symbol}] BUY @ {price} | Sc: {score} | AI: {conf:.2f}"
        
        item = QListWidgetItem(text)
        item.setForeground(Qt.green)
        self.list_widget.insertItem(0, item) # Add to top
        
        # Limit list size
        if self.list_widget.count() > 50:
            self.list_widget.takeItem(self.list_widget.count() - 1)
