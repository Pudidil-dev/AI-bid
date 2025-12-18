import pandas as pd
import os

class DatasetLoader:
    """
    Loads and preprocesses the training dataset.
    """
    def __init__(self, data_path="antigravity/data/labeled_dataset.parquet"):
        self.data_path = data_path

    def load_data(self):
        """
        Returns X (features) and y (labels)
        """
        if not os.path.exists(self.data_path):
            raise FileNotFoundError(f"Dataset not found at {self.data_path}")
            
        df = pd.read_parquet(self.data_path)
        
        # Drop non-feature columns
        drop_cols = ['symbol', 'timestamp', 'label']
        X = df.drop(columns=[c for c in drop_cols if c in df.columns])
        y = df['label']
        
        return X, y
