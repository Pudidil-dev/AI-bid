import pandas as pd

df = pd.read_excel('d:/AI bid/antigravity/data/full_orderbook_dataset.xlsx')
row = df.iloc[0]

print('=== SNAPSHOT ROW DATA (ALL 10 LEVELS) ===')
print(f'Timestamp: {row["timestamp"]}')
print(f'Symbol: {row["symbol"]}')
print(f'Price: {row["snapshot_price"]}')
print(f'Label: {row["label"]}')
print()

print('BID LEVELS (1-10):')
print(f'{"Level":>5} | {"Price":>8} | {"Lot":>10} | {"Freq":>6}')
print('-' * 40)
for i in range(1, 11):
    p = row.get(f'bid_price_{i}', 0)
    l = row.get(f'bid_lot_{i}', 0)
    f = row.get(f'bid_freq_{i}', 0)
    print(f'{i:>5} | {p:>8.0f} | {l:>10.0f} | {f:>6.0f}')

print()
print('OFFER LEVELS (1-10):')
print(f'{"Level":>5} | {"Price":>8} | {"Lot":>10} | {"Freq":>6}')
print('-' * 40)
for i in range(1, 11):
    p = row.get(f'offer_price_{i}', 0)
    l = row.get(f'offer_lot_{i}', 0)
    f = row.get(f'offer_freq_{i}', 0)
    print(f'{i:>5} | {p:>8.0f} | {l:>10.0f} | {f:>6.0f}')
