import sys
import os
import time

# Setup path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from training.dataset_loader import DatasetLoader
from training.trainer import Trainer

def main():
    print("Initializing Training Pipeline...")
    
    loader = DatasetLoader()
    trainer = Trainer()
    
    # Wait for data if not exists
    attempts = 0
    while not os.path.exists(loader.data_path) and attempts < 10:
        print(f"Data not found at {loader.data_path}. Waiting...")
        time.sleep(2)
        attempts += 1
        
    if not os.path.exists(loader.data_path):
        print("Failed to find dataset. Exiting.")
        return

    print("Loading Data...")
    try:
        X, y = loader.load_data()
        print(f"Loaded {len(X)} samples.")
        
        if len(X) < 10:
            print("Not enough data to train. Need at least 10 samples.")
            return

        print("Training Model...")
        trainer.train(X, y)
        
        print("Saving Model...")
        trainer.save_model()
        
    except Exception as e:
        print(f"Error during training: {e}")

if __name__ == "__main__":
    main()
