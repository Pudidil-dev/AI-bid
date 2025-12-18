"""
App: AI Training Studio (PyQt GUI)

Full-featured training dashboard with:
1. Dataset info & preview
2. Training progress
3. Feature importance chart
4. Confusion matrix
5. Model evaluation metrics
"""
import sys
import os
import pickle
import pandas as pd
import numpy as np
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox,
    QProgressBar, QPushButton, QTextEdit, QSplitter, QFrame, QMessageBox
)
from PySide6.QtCore import QTimer, Qt, QThread, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QBrush
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
import xgboost as xgb

from backend.feature_engine import get_feature_names

# Use absolute path based on script location
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(SCRIPT_DIR, "data", "bidoffer_dataset.parquet")
MODEL_PATH = os.path.join(SCRIPT_DIR, "models", "bidoffer_model.pkl")

# Modern Dark Theme
STYLE = """
QMainWindow {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, 
                                stop:0 #0f0f1a, stop:1 #1a1a2e);
}
QWidget { background: transparent; color: #e0e0e0; font-family: 'Segoe UI'; }
QGroupBox {
    background: rgba(30, 30, 50, 0.8);
    border: 1px solid rgba(100, 100, 150, 0.3);
    border-radius: 12px;
    margin-top: 20px;
    padding-top: 15px;
    font-weight: bold;
}
QGroupBox::title { subcontrol-origin: margin; left: 15px; padding: 0 10px; color: #00d4ff; }
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00d4ff, stop:1 #00ff88);
    color: #000;
    border: none;
    border-radius: 8px;
    padding: 12px 24px;
    font-weight: bold;
    font-size: 14px;
}
QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00ff88, stop:1 #00d4ff); }
QPushButton:disabled { background: #555; color: #888; }
QTableWidget {
    background: rgba(20, 20, 35, 0.9);
    border: 1px solid rgba(80, 80, 120, 0.4);
    border-radius: 8px;
}
QHeaderView::section { background: rgba(40, 40, 60, 0.9); color: #00d4ff; padding: 8px; border: none; }
QTextEdit { background: rgba(20, 20, 35, 0.9); border: 1px solid rgba(80, 80, 120, 0.4); border-radius: 8px; }
QProgressBar { background: rgba(40, 40, 60, 0.8); border: none; border-radius: 6px; height: 20px; }
QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00d4ff, stop:1 #00ff88); border-radius: 6px; }
"""


class FeatureImportanceWidget(QWidget):
    """Custom widget to draw feature importance bar chart."""
    def __init__(self):
        super().__init__()
        self.data = []  # [(name, value), ...]
        self.setMinimumHeight(200)
        
    def set_data(self, importance_dict):
        self.data = sorted(importance_dict.items(), key=lambda x: x[1], reverse=True)[:10]
        self.update()
        
    def paintEvent(self, event):
        if not self.data:
            return
            
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        w = self.width() - 20
        h = self.height() - 20
        max_val = max(v for _, v in self.data) if self.data else 1
        bar_height = h // len(self.data) - 5
        
        for i, (name, val) in enumerate(self.data):
            y = 10 + i * (bar_height + 5)
            bar_width = int((val / max_val) * (w - 150))
            
            # Bar
            gradient_color = QColor(0, 212, 255) if i % 2 == 0 else QColor(0, 255, 136)
            painter.setBrush(QBrush(gradient_color))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(150, y, bar_width, bar_height, 4, 4)
            
            # Label
            painter.setPen(QPen(QColor(200, 200, 200)))
            painter.drawText(5, y + bar_height - 5, name[:15])
            
            # Value
            painter.drawText(155 + bar_width + 5, y + bar_height - 5, f"{val:.4f}")


class ConfusionMatrixWidget(QWidget):
    """Custom widget to draw confusion matrix."""
    def __init__(self):
        super().__init__()
        self.matrix = None
        self.setMinimumSize(200, 200)
        
    def set_matrix(self, cm):
        self.matrix = cm
        self.update()
        
    def paintEvent(self, event):
        if self.matrix is None:
            return
            
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        size = min(self.width(), self.height()) - 60
        cell_size = size // 2
        x_off = (self.width() - size) // 2
        y_off = 30
        
        labels = ["Pred 0", "Pred 1"]
        
        for i in range(2):
            for j in range(2):
                x = x_off + j * cell_size
                y = y_off + i * cell_size
                val = self.matrix[i][j]
                
                # Color intensity
                max_val = self.matrix.max() if self.matrix.max() > 0 else 1
                intensity = int(255 * val / max_val)
                
                if i == j:  # Correct predictions
                    color = QColor(0, intensity, 100)
                else:  # Wrong predictions
                    color = QColor(intensity, 50, 50)
                    
                painter.setBrush(QBrush(color))
                painter.setPen(QPen(QColor(100, 100, 150), 2))
                painter.drawRect(x, y, cell_size, cell_size)
                
                # Value
                painter.setPen(QPen(QColor(255, 255, 255)))
                painter.setFont(QFont("Arial", 16, QFont.Bold))
                painter.drawText(x, y, cell_size, cell_size, Qt.AlignCenter, str(val))
        
        # Labels
        painter.setFont(QFont("Arial", 10))
        painter.drawText(x_off, y_off - 10, "Actual 0")
        painter.drawText(x_off + cell_size, y_off - 10, "Actual 1")


class TrainerThread(QThread):
    """Background thread for training."""
    progress = Signal(int)
    log = Signal(str)
    finished_training = Signal(dict)
    
    def __init__(self, X_train, X_test, y_train, y_test, features):
        super().__init__()
        self.X_train = X_train
        self.X_test = X_test
        self.y_train = y_train
        self.y_test = y_test
        self.features = features
        
    def run(self):
        self.log.emit("🚀 Starting 3-class training (SELL/HOLD/BUY)...")
        self.progress.emit(10)
        
        # Check unique classes
        n_classes = len(self.y_train.unique())
        self.log.emit(f"📊 Classes found: {n_classes}")
        self.progress.emit(20)
        
        # Train multi-class XGBoost
        model = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=4,
            learning_rate=0.1,
            objective='multi:softmax',
            num_class=3,
            random_state=42,
            use_label_encoder=False,
            eval_metric='mlogloss'
        )
        
        self.log.emit("🔄 Training XGBoost (multi-class)...")
        self.progress.emit(50)
        
        model.fit(self.X_train, self.y_train)
        
        self.log.emit("✅ Training complete!")
        self.progress.emit(80)
        
        # Evaluate
        y_pred = model.predict(self.X_test)
        
        acc = accuracy_score(self.y_test, y_pred)
        prec = precision_score(self.y_test, y_pred, average='weighted', zero_division=0)
        rec = recall_score(self.y_test, y_pred, average='weighted', zero_division=0)
        f1 = f1_score(self.y_test, y_pred, average='weighted', zero_division=0)
        cm = confusion_matrix(self.y_test, y_pred)
        
        importance = dict(zip(self.features, model.feature_importances_))
        
        self.log.emit(f"📈 Accuracy: {acc:.4f}")
        self.log.emit(f"📈 Precision (weighted): {prec:.4f}")
        self.log.emit(f"📈 Recall (weighted): {rec:.4f}")
        self.log.emit(f"📈 F1 Score (weighted): {f1:.4f}")
        self.log.emit(f"Labels: 0=SELL, 1=HOLD, 2=BUY")
        self.progress.emit(100)
        
        self.finished_training.emit({
            'model': model,
            'features': self.features,
            'accuracy': acc,
            'precision': prec,
            'recall': rec,
            'f1': f1,
            'confusion_matrix': cm,
            'importance': importance,
            'n_classes': 3
        })


class TrainingStudio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Antigravity - AI Training Studio")
        self.resize(1200, 800)
        self.setStyleSheet(STYLE)
        
        self.df = None
        self.model = None
        
        self._build_ui()
        self._load_dataset()
        
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main = QHBoxLayout(central)
        
        # Left Panel
        left = QVBoxLayout()
        
        # Dataset Info
        info_group = QGroupBox("📁 Dataset Info")
        info_layout = QVBoxLayout(info_group)
        self.info_label = QLabel("Loading...")
        self.info_label.setWordWrap(True)
        info_layout.addWidget(self.info_label)
        left.addWidget(info_group)
        
        # Train Button
        self.train_btn = QPushButton("🚀 Train Model")
        self.train_btn.clicked.connect(self.start_training)
        left.addWidget(self.train_btn)
        
        # Progress
        self.progress = QProgressBar()
        self.progress.setValue(0)
        left.addWidget(self.progress)
        
        # Log
        log_group = QGroupBox("📋 Training Log")
        log_layout = QVBoxLayout(log_group)
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(200)
        log_layout.addWidget(self.log_text)
        left.addWidget(log_group)
        
        main.addLayout(left, 1)
        
        # Right Panel
        right = QVBoxLayout()
        
        # Metrics
        metrics_group = QGroupBox("📊 Model Metrics")
        metrics_layout = QHBoxLayout(metrics_group)
        
        self.metric_labels = {}
        for name in ['Accuracy', 'Precision', 'Recall', 'F1']:
            frame = QFrame()
            frame.setStyleSheet("background: rgba(0,212,255,0.1); border-radius: 8px; padding: 10px;")
            fl = QVBoxLayout(frame)
            lbl = QLabel(name)
            lbl.setAlignment(Qt.AlignCenter)
            val = QLabel("--")
            val.setFont(QFont("Arial", 24, QFont.Bold))
            val.setAlignment(Qt.AlignCenter)
            val.setStyleSheet("color: #00ff88;")
            fl.addWidget(lbl)
            fl.addWidget(val)
            metrics_layout.addWidget(frame)
            self.metric_labels[name] = val
            
        right.addWidget(metrics_group)
        
        # Charts row
        charts = QHBoxLayout()
        
        # Feature Importance
        fi_group = QGroupBox("📈 Feature Importance")
        fi_layout = QVBoxLayout(fi_group)
        self.fi_widget = FeatureImportanceWidget()
        fi_layout.addWidget(self.fi_widget)
        charts.addWidget(fi_group)
        
        # Confusion Matrix
        cm_group = QGroupBox("🔲 Confusion Matrix")
        cm_layout = QVBoxLayout(cm_group)
        self.cm_widget = ConfusionMatrixWidget()
        cm_layout.addWidget(self.cm_widget)
        charts.addWidget(cm_group)
        
        right.addLayout(charts)
        
        # Save Button
        self.save_btn = QPushButton("💾 Save Model")
        self.save_btn.setEnabled(False)
        self.save_btn.clicked.connect(self.save_model)
        right.addWidget(self.save_btn)
        
        main.addLayout(right, 2)
        
    def _load_dataset(self):
        if not os.path.exists(DATA_PATH):
            self.info_label.setText("❌ Dataset not found!\n\nRun app_mirroring_gui.py first.")
            self.train_btn.setEnabled(False)
            return
            
        self.df = pd.read_parquet(DATA_PATH)
        
        label_counts = self.df['label'].value_counts()
        info = f"""✅ Dataset Loaded
        
📊 Rows: {len(self.df):,}
📋 Columns: {len(self.df.columns)}

🎯 Label Distribution:
  • Label 0: {label_counts.get(0, 0):,}
  • Label 1: {label_counts.get(1, 0):,}

📁 Path: {DATA_PATH}"""
        
        self.info_label.setText(info)
        self.log("Dataset loaded successfully.")
        
    def log(self, msg):
        self.log_text.append(msg)
        
    def start_training(self):
        if self.df is None or len(self.df) < 20:
            QMessageBox.warning(self, "Error", "Not enough data for training!")
            return
            
        self.train_btn.setEnabled(False)
        self.progress.setValue(0)
        
        # Prepare data
        feature_cols = get_feature_names()
        available = [f for f in feature_cols if f in self.df.columns]
        
        X = self.df[available].fillna(0)
        y = self.df['label']
        
        n_classes = len(y.unique())
        if n_classes < 2:
            QMessageBox.warning(self, "Error", f"Need at least 2 classes! Found: {n_classes}")
            self.train_btn.setEnabled(True)
            return
        
        # Split (with stratify if more than 1 class)
        try:
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
        except:
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
        
        self.log(f"📊 Features: {len(available)}")
        self.log(f"📊 Train: {len(X_train)}, Test: {len(X_test)}")
        self.log(f"📊 Classes: {n_classes} (0=SELL, 1=HOLD, 2=BUY)")
        
        # Start training thread
        self.trainer = TrainerThread(X_train, X_test, y_train, y_test, available)
        self.trainer.progress.connect(self.progress.setValue)
        self.trainer.log.connect(self.log)
        self.trainer.finished_training.connect(self.on_training_done)
        self.trainer.start()
        
    def on_training_done(self, results):
        self.model = results['model']
        self.model_features = results['features']
        
        # Update metrics
        self.metric_labels['Accuracy'].setText(f"{results['accuracy']:.2%}")
        self.metric_labels['Precision'].setText(f"{results['precision']:.2%}")
        self.metric_labels['Recall'].setText(f"{results['recall']:.2%}")
        self.metric_labels['F1'].setText(f"{results['f1']:.2%}")
        
        # Update charts
        self.fi_widget.set_data(results['importance'])
        self.cm_widget.set_matrix(results['confusion_matrix'])
        
        self.train_btn.setEnabled(True)
        self.save_btn.setEnabled(True)
        self.log("✅ Training complete! Ready to save.")
        
    def save_model(self):
        os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
        with open(MODEL_PATH, 'wb') as f:
            pickle.dump({
                'model': self.model,
                'features': self.model_features,
                'threshold': 0.5
            }, f)
        self.log(f"💾 Model saved to {MODEL_PATH}")
        QMessageBox.information(self, "Saved", f"Model saved to:\n{MODEL_PATH}")


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = TrainingStudio()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
