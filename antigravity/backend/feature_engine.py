"""
Feature Engine - Bid-Offer Behavior Features for AI Training

Extracts behavioral features from market state (NOT raw data).
AI learns from these computed features, not raw bid-offer.

Features:
- bid_offer_ratio: Demand vs Supply strength
- delta_volume: Buy pressure - Sell pressure
- absorption_rate: How much offer is absorbed
- execution_bias: Buys at offer vs at bid
- avg_lot: Transaction size (institutional vs retail)
- trade_frequency: Trading intensity
- vwap_distance: Price position vs VWAP
- vwap_slope: VWAP direction
- price_acceptance: Price accepted or rejected
- rvol: Relative volume
"""
from collections import deque
import time

class FeatureEngine:
    """
    Computes behavioral features from rolling 30-second market state.
    """
    def __init__(self):
        # Rolling state (30 seconds)
        self.trades = deque(maxlen=1000)  # (timestamp, price, volume, side)
        self.orderbook = {'bids': [], 'offers': []}
        self.last_price = 0
        self.vwap_history = deque(maxlen=60)  # 1 minute of VWAP
        self.volume_baseline = 0  # For RVOL calculation
        
    def on_orderbook(self, bids, offers):
        """Update orderbook state (top N levels)."""
        self.orderbook['bids'] = bids[:10] if bids else []
        self.orderbook['offers'] = offers[:10] if offers else []
        
    def on_trade(self, price, volume, side, timestamp=None):
        """Record a trade event."""
        ts = timestamp or time.time()
        self.trades.append({
            'timestamp': ts,
            'price': price,
            'volume': volume,
            'side': side  # 'buy' or 'sell'
        })
        self.last_price = price
        
    def compute_features(self):
        """
        Compute all behavioral features from current state.
        Returns dict of features for 1 snapshot row.
        """
        now = time.time()
        window = 30  # 30-second rolling window
        
        # Filter trades in window
        recent_trades = [t for t in self.trades if now - t['timestamp'] <= window]
        
        features = {}
        
        # 1. BID_OFFER_RATIO (demand vs supply)
        features['bid_offer_ratio'] = self._calc_bid_offer_ratio()
        
        # 2. DELTA_VOLUME (buy pressure - sell pressure)
        features['delta_volume'] = self._calc_delta_volume(recent_trades)
        
        # 3. ABSORPTION_RATE (how much offer is being consumed)
        features['absorption_rate'] = self._calc_absorption_rate(recent_trades)
        
        # 4. EXECUTION_BIAS (trades at offer vs at bid)
        features['execution_bias'] = self._calc_execution_bias(recent_trades)
        
        # 5. AVG_LOT (average transaction size)
        features['avg_lot'] = self._calc_avg_lot(recent_trades)
        
        # 6. TRADE_FREQUENCY (trades per second)
        features['trade_frequency'] = len(recent_trades) / window if window > 0 else 0
        
        # 7. VWAP_DISTANCE (price vs VWAP)
        vwap = self._calc_vwap(recent_trades)
        if vwap > 0:
            features['vwap_distance'] = (self.last_price - vwap) / vwap
        else:
            features['vwap_distance'] = 0
            
        # 8. VWAP_SLOPE (VWAP direction)
        features['vwap_slope'] = self._calc_vwap_slope(vwap)
        
        # 9. PRICE_ACCEPTANCE (price stability)
        features['price_acceptance'] = self._calc_price_acceptance(recent_trades)
        
        # 10. RVOL (relative volume)
        features['rvol'] = self._calc_rvol(recent_trades)
        
        return features
    
    def _calc_bid_offer_ratio(self):
        """Total bid volume / Total offer volume."""
        bids = self.orderbook.get('bids', [])
        offers = self.orderbook.get('offers', [])
        
        bid_vol = sum(float(b.get('volume', 0)) for b in bids) if bids else 0
        ask_vol = sum(float(o.get('volume', 0)) for o in offers) if offers else 0
        
        if ask_vol > 0:
            return bid_vol / ask_vol
        return 1.0
    
    def _calc_delta_volume(self, trades):
        """Buy volume - Sell volume."""
        buy_vol = sum(t['volume'] for t in trades if t['side'] == 'buy')
        sell_vol = sum(t['volume'] for t in trades if t['side'] == 'sell')
        return buy_vol - sell_vol
    
    def _calc_absorption_rate(self, trades):
        """Ratio of buy trades at offer price (aggressive buys)."""
        if not trades:
            return 0.5
            
        # Simplified: ratio of buy trades to total
        buy_count = sum(1 for t in trades if t['side'] == 'buy')
        return buy_count / len(trades) if trades else 0.5
    
    def _calc_execution_bias(self, trades):
        """
        +1 = all executions at offer (bullish)
        -1 = all executions at bid (bearish)
        """
        if not trades:
            return 0
            
        buy_vol = sum(t['volume'] for t in trades if t['side'] == 'buy')
        sell_vol = sum(t['volume'] for t in trades if t['side'] == 'sell')
        total = buy_vol + sell_vol
        
        if total > 0:
            return (buy_vol - sell_vol) / total
        return 0
    
    def _calc_avg_lot(self, trades):
        """Average lot size per trade (in lots, not shares)."""
        if not trades:
            return 0
        total_vol = sum(t['volume'] for t in trades)
        return (total_vol / len(trades)) / 100  # Convert to lots
    
    def _calc_vwap(self, trades):
        """Volume-Weighted Average Price."""
        if not trades:
            return self.last_price
            
        total_pv = sum(t['price'] * t['volume'] for t in trades)
        total_vol = sum(t['volume'] for t in trades)
        
        if total_vol > 0:
            return total_pv / total_vol
        return self.last_price
    
    def _calc_vwap_slope(self, current_vwap):
        """VWAP trend direction."""
        self.vwap_history.append(current_vwap)
        
        if len(self.vwap_history) < 2:
            return 0
            
        # Simple: compare current to oldest
        oldest = self.vwap_history[0]
        if oldest > 0:
            return (current_vwap - oldest) / oldest
        return 0
    
    def _calc_price_acceptance(self, trades):
        """
        How well price is accepted.
        High = price stable, Low = price rejected (reversals).
        """
        if len(trades) < 2:
            return 1.0
            
        prices = [t['price'] for t in trades]
        avg_price = sum(prices) / len(prices)
        
        # Standard deviation as rejection metric
        variance = sum((p - avg_price) ** 2 for p in prices) / len(prices)
        std = variance ** 0.5
        
        # Normalize: low std = high acceptance
        if avg_price > 0:
            return max(0, 1 - (std / avg_price) * 100)
        return 1.0
    
    def _calc_rvol(self, trades):
        """
        Relative Volume: current volume vs baseline.
        > 1 = above average, < 1 = below average.
        """
        current_vol = sum(t['volume'] for t in trades)
        
        # Update baseline (running average)
        if self.volume_baseline == 0:
            self.volume_baseline = current_vol or 1
        else:
            self.volume_baseline = 0.9 * self.volume_baseline + 0.1 * current_vol
            
        if self.volume_baseline > 0:
            return current_vol / self.volume_baseline
        return 1.0

def get_feature_names():
    """Return list of feature names for dataset columns."""
    return [
        'bid_offer_ratio',
        'delta_volume', 
        'absorption_rate',
        'execution_bias',
        'avg_lot',
        'trade_frequency',
        'vwap_distance',
        'vwap_slope',
        'price_acceptance',
        'rvol'
    ]
