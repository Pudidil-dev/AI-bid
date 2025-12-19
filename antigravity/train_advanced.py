"""
Advanced AI Trainer with Ensemble Models

Features:
1. Ensemble: XGBoost + LightGBM + Random Forest (voting)
2. GridSearch hyperparameter tuning
3. Class weighting for imbalanced data
4. Cross-validation
5. Feature importance analysis
"""
import os
import pickle
import pandas as pd
import numpy as np
from datetime import datetime

from sklearn.model_selection import train_test_split, GridSearchCV, cross_val_score
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report
)
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_class_weight

import xgboost as xgb

# Try to import LightGBM (optional)
try:
    import lightgbm as lgb
    HAS_LIGHTGBM = True
except ImportError:
    HAS_LIGHTGBM = False
    print("[Warning] LightGBM not installed. Using XGBoost + RF only.")

from backend.feature_engine import get_feature_names

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(SCRIPT_DIR, "data", "bidoffer_dataset.parquet")
MODEL_PATH = os.path.join(SCRIPT_DIR, "models", "ensemble_model.pkl")


def load_dataset():
    """Load and prepare dataset."""
    if not os.path.exists(DATA_PATH):
        # Try alternate paths
        alt_paths = [
            os.path.join(SCRIPT_DIR, "data", "multi_stock_dataset.parquet"),
            os.path.join(SCRIPT_DIR, "data", "full_orderbook_dataset.xlsx"),
        ]
        for path in alt_paths:
            if os.path.exists(path):
                if path.endswith('.xlsx'):
                    return pd.read_excel(path)
                return pd.read_parquet(path)
        raise FileNotFoundError("No dataset found!")
    return pd.read_parquet(DATA_PATH)


def compute_class_weights(y):
    """Compute class weights for imbalanced data."""
    classes = np.unique(y)
    weights = compute_class_weight('balanced', classes=classes, y=y)
    return dict(zip(classes, weights))


def create_xgboost(class_weights, n_classes):
    """Create XGBoost classifier with tuned params."""
    return xgb.XGBClassifier(
        n_estimators=150,
        max_depth=5,
        learning_rate=0.1,
        objective='multi:softmax',
        num_class=n_classes,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        use_label_encoder=False,
        eval_metric='mlogloss'
    )


def create_lightgbm(class_weights, n_classes):
    """Create LightGBM classifier."""
    if not HAS_LIGHTGBM:
        return None
    return lgb.LGBMClassifier(
        n_estimators=150,
        max_depth=5,
        learning_rate=0.1,
        objective='multiclass',
        num_class=n_classes,
        class_weight='balanced',
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        verbose=-1
    )


def create_random_forest(class_weights, n_classes):
    """Create Random Forest classifier."""
    return RandomForestClassifier(
        n_estimators=150,
        max_depth=8,
        min_samples_split=5,
        min_samples_leaf=2,
        class_weight='balanced',
        random_state=42,
        n_jobs=-1
    )


def create_ensemble(class_weights, n_classes):
    """Create ensemble voting classifier."""
    estimators = [
        ('xgb', create_xgboost(class_weights, n_classes)),
        ('rf', create_random_forest(class_weights, n_classes)),
    ]
    
    if HAS_LIGHTGBM:
        lgbm = create_lightgbm(class_weights, n_classes)
        if lgbm:
            estimators.append(('lgbm', lgbm))
    
    return VotingClassifier(
        estimators=estimators,
        voting='soft',  # Use probabilities for voting
        n_jobs=-1
    )


def train_with_hyperparameter_tuning(X_train, y_train, quick=True):
    """Train with GridSearchCV for hyperparameter tuning."""
    print("\n🔧 Running Hyperparameter Tuning...")
    
    if quick:
        # Quick tuning (fewer combinations)
        param_grid = {
            'n_estimators': [100, 150],
            'max_depth': [4, 6],
            'learning_rate': [0.05, 0.1],
        }
    else:
        # Full tuning
        param_grid = {
            'n_estimators': [100, 150, 200],
            'max_depth': [3, 4, 5, 6],
            'learning_rate': [0.01, 0.05, 0.1],
            'subsample': [0.7, 0.8, 0.9],
        }
    
    n_classes = len(np.unique(y_train))
    base_model = xgb.XGBClassifier(
        objective='multi:softmax',
        num_class=n_classes,
        use_label_encoder=False,
        eval_metric='mlogloss',
        random_state=42
    )
    
    grid_search = GridSearchCV(
        base_model,
        param_grid,
        cv=3,
        scoring='f1_weighted',
        n_jobs=-1,
        verbose=1
    )
    
    grid_search.fit(X_train, y_train)
    
    print(f"✅ Best params: {grid_search.best_params_}")
    print(f"✅ Best CV score: {grid_search.best_score_:.4f}")
    
    return grid_search.best_estimator_, grid_search.best_params_


def evaluate_model(model, X_test, y_test, model_name="Model"):
    """Evaluate model and print metrics."""
    y_pred = model.predict(X_test)
    
    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred, average='weighted', zero_division=0)
    rec = recall_score(y_test, y_pred, average='weighted', zero_division=0)
    f1 = f1_score(y_test, y_pred, average='weighted', zero_division=0)
    
    print(f"\n📊 {model_name} Results:")
    print(f"   Accuracy:  {acc:.4f}")
    print(f"   Precision: {prec:.4f}")
    print(f"   Recall:    {rec:.4f}")
    print(f"   F1 Score:  {f1:.4f}")
    
    print(f"\n   Confusion Matrix:")
    cm = confusion_matrix(y_test, y_pred)
    print(f"   {cm}")
    
    print(f"\n   Classification Report:")
    print(classification_report(y_test, y_pred, target_names=['SELL', 'HOLD', 'BUY'], zero_division=0))
    
    return {
        'accuracy': acc,
        'precision': prec,
        'recall': rec,
        'f1': f1,
        'confusion_matrix': cm
    }


def get_feature_importance(model, feature_names):
    """Extract feature importance from model."""
    importance = {}
    
    if hasattr(model, 'feature_importances_'):
        # XGBoost or RF
        importance = dict(zip(feature_names, model.feature_importances_))
    elif hasattr(model, 'estimators_'):
        # Voting ensemble - average importance from all estimators
        importances = []
        for name, est in model.estimators_:
            if hasattr(est, 'feature_importances_'):
                importances.append(est.feature_importances_)
        if importances:
            avg_importance = np.mean(importances, axis=0)
            importance = dict(zip(feature_names, avg_importance))
    
    return importance


def main():
    print("=" * 60)
    print("   ADVANCED AI TRAINER - ENSEMBLE MODELS")
    print("=" * 60)
    
    # 1. Load data
    print("\n📁 Loading dataset...")
    df = load_dataset()
    print(f"   Rows: {len(df)}, Columns: {len(df.columns)}")
    
    # 2. Prepare features
    feature_cols = get_feature_names()
    available = [f for f in feature_cols if f in df.columns]
    print(f"   Features: {len(available)}/{len(feature_cols)}")
    
    X = df[available].fillna(0)
    y = df['label']
    
    # Label distribution
    print(f"\n🎯 Label Distribution:")
    for label in sorted(y.unique()):
        count = (y == label).sum()
        pct = count / len(y) * 100
        name = ['SELL', 'HOLD', 'BUY'][int(label)]
        print(f"   Label {int(label)} ({name}): {count} ({pct:.1f}%)")
    
    n_classes = len(y.unique())
    if n_classes < 2:
        print("❌ Error: Need at least 2 classes!")
        return
    
    # 3. Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"\n📊 Train: {len(X_train)}, Test: {len(X_test)}")
    
    # 4. Compute class weights
    class_weights = compute_class_weights(y_train)
    print(f"\n⚖️ Class Weights: {class_weights}")
    
    # 5. Train individual models
    results = {}
    
    # XGBoost
    print("\n" + "=" * 40)
    print("🚀 Training XGBoost...")
    xgb_model = create_xgboost(class_weights, n_classes)
    xgb_model.fit(X_train, y_train)
    results['XGBoost'] = evaluate_model(xgb_model, X_test, y_test, "XGBoost")
    
    # Random Forest
    print("\n" + "=" * 40)
    print("🌲 Training Random Forest...")
    rf_model = create_random_forest(class_weights, n_classes)
    rf_model.fit(X_train, y_train)
    results['RandomForest'] = evaluate_model(rf_model, X_test, y_test, "Random Forest")
    
    # LightGBM
    if HAS_LIGHTGBM:
        print("\n" + "=" * 40)
        print("⚡ Training LightGBM...")
        lgbm_model = create_lightgbm(class_weights, n_classes)
        lgbm_model.fit(X_train, y_train)
        results['LightGBM'] = evaluate_model(lgbm_model, X_test, y_test, "LightGBM")
    
    # 6. Train Ensemble
    print("\n" + "=" * 40)
    print("🎯 Training Ensemble (Voting)...")
    ensemble = create_ensemble(class_weights, n_classes)
    ensemble.fit(X_train, y_train)
    results['Ensemble'] = evaluate_model(ensemble, X_test, y_test, "Ensemble")
    
    # 7. Hyperparameter tuning (optional)
    print("\n" + "=" * 40)
    tuned_model, best_params = train_with_hyperparameter_tuning(X_train, y_train, quick=True)
    results['XGBoost_Tuned'] = evaluate_model(tuned_model, X_test, y_test, "XGBoost (Tuned)")
    
    # 8. Find best model
    print("\n" + "=" * 60)
    print("📈 SUMMARY")
    print("=" * 60)
    best_name = max(results, key=lambda k: results[k]['f1'])
    for name, r in results.items():
        marker = "✅" if name == best_name else "  "
        print(f"{marker} {name:20s}: F1={r['f1']:.4f}, Acc={r['accuracy']:.4f}")
    
    # 9. Select best model
    if best_name == 'Ensemble':
        final_model = ensemble
    elif best_name == 'XGBoost_Tuned':
        final_model = tuned_model
    elif best_name == 'XGBoost':
        final_model = xgb_model
    elif best_name == 'LightGBM' and HAS_LIGHTGBM:
        final_model = lgbm_model
    else:
        final_model = rf_model
    
    # 10. Get feature importance
    importance = get_feature_importance(final_model, available)
    print(f"\n📊 Feature Importance (Top 10):")
    sorted_imp = sorted(importance.items(), key=lambda x: x[1], reverse=True)[:10]
    for name, val in sorted_imp:
        bar = "█" * int(val * 50)
        print(f"   {name:20s}: {val:.4f} {bar}")
    
    # 11. Save model
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    with open(MODEL_PATH, 'wb') as f:
        pickle.dump({
            'model': final_model,
            'features': available,
            'n_classes': n_classes,
            'best_model_name': best_name,
            'results': results,
            'importance': importance,
            'best_params': best_params if best_name == 'XGBoost_Tuned' else {},
            'trained_at': datetime.now().isoformat()
        }, f)
    
    print(f"\n💾 Model saved to: {MODEL_PATH}")
    print(f"   Best model: {best_name}")
    print(f"   F1 Score: {results[best_name]['f1']:.4f}")
    
    # Also save to default model path for compatibility
    default_path = os.path.join(SCRIPT_DIR, "models", "bidoffer_model.pkl")
    with open(default_path, 'wb') as f:
        pickle.dump({
            'model': final_model,
            'features': available,
            'n_classes': n_classes,
        }, f)
    print(f"   Also saved to: {default_path}")


if __name__ == "__main__":
    main()
