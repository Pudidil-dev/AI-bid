"""Check and export dataset"""
import pandas as pd
import os

# Load dataset
df = pd.read_parquet('data/multi_stock_dataset.parquet')

# Export to Excel for review
excel_path = 'data/dataset_review.xlsx'
df.to_excel(excel_path, index=False)
print(f'Exported to: {excel_path}')
print()

# Dataset overview
print('='*60)
print('DATASET OVERVIEW')
print('='*60)
print(f'Total Rows: {len(df)}')
print(f'Total Columns: {len(df.columns)}')
print()

# Symbols
print('SYMBOLS:')
for sym in df['symbol'].unique():
    count = len(df[df['symbol']==sym])
    print(f'  {sym}: {count} rows')
print()

# Labels
print('LABELS:')
for label in sorted(df['label'].unique()):
    name = ['SELL', 'HOLD', 'BUY'][int(label)]
    count = len(df[df['label']==label])
    pct = count/len(df)*100
    print(f'  {int(label)} ({name}): {count} ({pct:.1f}%)')
print()

# Price change stats
pct_col = 'price_change_pct'
print('PRICE CHANGE PCT:')
print(f'  Min: {df[pct_col].min():.2f}%')
print(f'  Max: {df[pct_col].max():.2f}%')
print(f'  Mean: {df[pct_col].mean():.2f}%')
print()

# Orderbook levels
bid_cols = [c for c in df.columns if c.startswith('bid_price_')]
offer_cols = [c for c in df.columns if c.startswith('offer_price_')]
print(f'ORDERBOOK LEVELS:')
print(f'  Bid columns: {len(bid_cols)}')
print(f'  Offer columns: {len(offer_cols)}')
print()

# Features check
print('FEATURES CHECK (21 expected):')
features = [
    'bid_offer_ratio','delta_volume','absorption_rate','execution_bias',
    'avg_lot','trade_frequency','vwap_distance','vwap_slope',
    'price_acceptance','rvol','is_morning','is_midday','is_closing',
    'minutes_since_open','big_player_bid','big_player_offer',
    'net_big_player','order_concentration','bid_position_score',
    'offer_position_score','n_orderbook_levels'
]
found = [f for f in features if f in df.columns]
missing = [f for f in features if f not in df.columns]
print(f'  Found: {len(found)}/{len(features)}')
if missing:
    print(f'  Missing: {missing}')
print()

# N levels check
if 'n_bid_levels' in df.columns:
    print(f'N_BID_LEVELS: min={df["n_bid_levels"].min()}, max={df["n_bid_levels"].max()}')
if 'n_offer_levels' in df.columns:
    print(f'N_OFFER_LEVELS: min={df["n_offer_levels"].min()}, max={df["n_offer_levels"].max()}')

# Sample columns
print()
print('ALL COLUMNS:')
for i, c in enumerate(df.columns):
    print(f'  {i+1}. {c}')
