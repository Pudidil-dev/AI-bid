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
        
        # 11-14. MARKET SESSION FEATURES
        session_features = self._calc_market_session()
        features.update(session_features)
        
        # 15-20. BIG PLAYER DETECTION FEATURES
        player_features = self._calc_player_detection()
        features.update(player_features)
        
        return features
    
    def _calc_player_detection(self):
        """
        Detect Big Player vs Retail activity + Position in depth.
        
        Logic:
        - Big Player: Low freq + High lot (few orders but large size)
        - Retail: High freq + Low lot (many orders but small size)
        - Position: Big player at bottom levels = manipulation signal
        
        Uses dynamic levels based on available data.
        """
        bids = self.orderbook.get('bids', [])
        offers = self.orderbook.get('offers', [])
        
        n_bids = len(bids)
        n_offers = len(offers)
        
        # ===== BASIC BIG PLAYER DETECTION =====
        # Use top 20% of levels (minimum 3, maximum 10)
        top_n_bid = max(3, min(10, n_bids // 5)) if n_bids > 0 else 0
        top_n_offer = max(3, min(10, n_offers // 5)) if n_offers > 0 else 0
        
        bid_lot_total = sum(float(b.get('volume', 0)) / 100 for b in bids[:top_n_bid]) if bids else 0
        bid_freq_total = sum(int(b.get('que_num', 0)) for b in bids[:top_n_bid]) if bids else 0
        
        offer_lot_total = sum(float(o.get('volume', 0)) / 100 for o in offers[:top_n_offer]) if offers else 0
        offer_freq_total = sum(int(o.get('que_num', 0)) for o in offers[:top_n_offer]) if offers else 0
        
        # Average order size (lot per order)
        bid_avg = bid_lot_total / bid_freq_total if bid_freq_total > 0 else 0
        offer_avg = offer_lot_total / offer_freq_total if offer_freq_total > 0 else 0
        
        # ===== NORMALIZED BIG PLAYER SCORE =====
        # Compare level 1 order size vs average of all levels
        bid1_lot = float(bids[0].get('volume', 0)) / 100 if bids else 0
        bid1_freq = int(bids[0].get('que_num', 0)) if bids else 0
        bid1_avg = bid1_lot / bid1_freq if bid1_freq > 0 else 0
        
        offer1_lot = float(offers[0].get('volume', 0)) / 100 if offers else 0
        offer1_freq = int(offers[0].get('que_num', 0)) if offers else 0
        offer1_avg = offer1_lot / offer1_freq if offer1_freq > 0 else 0
        
        big_player_bid = min(bid1_avg / bid_avg, 5.0) if bid_avg > 0 else 1.0
        big_player_offer = min(offer1_avg / offer_avg, 5.0) if offer_avg > 0 else 1.0
        
        # Net Big Player: +1 = big buyer, -1 = big seller
        total_player = big_player_bid + big_player_offer
        net_big_player = (big_player_bid - big_player_offer) / total_player if total_player > 0 else 0
        
        # Order concentration
        if bids and bid_lot_total > 0:
            max_bid = max(float(b.get('volume', 0)) / 100 for b in bids[:top_n_bid])
            bid_conc = max_bid / bid_lot_total
        else:
            bid_conc = 0
            
        if offers and offer_lot_total > 0:
            max_offer = max(float(o.get('volume', 0)) / 100 for o in offers[:top_n_offer])
            offer_conc = max_offer / offer_lot_total
        else:
            offer_conc = 0
        
        order_concentration = (bid_conc + offer_conc) / 2
        
        # ===== POSITION DETECTION (Dynamic) =====
        # Split into top 30% vs bottom 30% of available levels
        top_n = max(1, n_bids // 3) if n_bids > 0 else 0
        bottom_start = n_bids - top_n if n_bids > 0 else 0
        
        # Bid position
        top_bid = sum(float(b.get('volume', 0)) / 100 for b in bids[:top_n]) if n_bids >= 2 else 0
        bottom_bid = sum(float(b.get('volume', 0)) / 100 for b in bids[bottom_start:]) if n_bids >= 2 else 0
        total_bid = top_bid + bottom_bid
        bid_position_score = (top_bid - bottom_bid) / total_bid if total_bid > 0 else 0
        
        # Offer position
        top_n_o = max(1, n_offers // 3) if n_offers > 0 else 0
        bottom_start_o = n_offers - top_n_o if n_offers > 0 else 0
        
        top_offer = sum(float(o.get('volume', 0)) / 100 for o in offers[:top_n_o]) if n_offers >= 2 else 0
        bottom_offer = sum(float(o.get('volume', 0)) / 100 for o in offers[bottom_start_o:]) if n_offers >= 2 else 0
        total_offer = top_offer + bottom_offer
        offer_position_score = (top_offer - bottom_offer) / total_offer if total_offer > 0 else 0
        
        return {
            'big_player_bid': big_player_bid,
            'big_player_offer': big_player_offer,
            'net_big_player': net_big_player,
            'order_concentration': order_concentration,
            'bid_position_score': bid_position_score,
            'offer_position_score': offer_position_score,
            'n_orderbook_levels': max(n_bids, n_offers)  # Track dynamic level count
        }
    
    def _calc_market_session(self):
        """
        Calculate market session features.
        IDX Market Hours: 09:00 - 16:00 WIB
        Sessions:
        - Morning: 09:00 - 11:30 (High volatility, institutional activity)
        - Midday: 11:30 - 14:00 (Low volatility, lunch break)
        - Closing: 14:00 - 16:00 (High volatility, closing auctions)
        """
        from datetime import datetime
        now = datetime.now()
        hour = now.hour
        minute = now.minute
        current_minutes = hour * 60 + minute
        
        # Market open at 09:00 = 540 minutes
        market_open = 9 * 60  # 540
        minutes_since_open = max(0, current_minutes - market_open)
        
        # Session flags (one-hot encoded)
        is_morning = 1.0 if (9 <= hour < 11) or (hour == 11 and minute < 30) else 0.0
        is_midday = 1.0 if (hour == 11 and minute >= 30) or (12 <= hour < 14) else 0.0
        is_closing = 1.0 if 14 <= hour < 16 else 0.0
        is_premarket = 1.0 if hour < 9 else 0.0
        is_aftermarket = 1.0 if hour >= 16 else 0.0
        
        return {
            'is_morning': is_morning,
            'is_midday': is_midday,
            'is_closing': is_closing,
            'minutes_since_open': minutes_since_open / 60.0,  # Normalize to hours
        }
    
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
        # Behavioral features (10)
        'bid_offer_ratio',
        'delta_volume', 
        'absorption_rate',
        'execution_bias',
        'avg_lot',
        'trade_frequency',
        'vwap_distance',
        'vwap_slope',
        'price_acceptance',
        'rvol',
        # Market session features (4)
        'is_morning',
        'is_midday',
        'is_closing',
        'minutes_since_open',
        # Big Player Detection features (6)
        'big_player_bid',       # >1 = institusi di bid
        'big_player_offer',     # >1 = institusi di offer
        'net_big_player',       # +1 = big buyer, -1 = big seller
        'order_concentration',  # 0-1, tinggi = terkonsentrasi
        'bid_position_score',   # +1 = support atas, -1 = akumulasi bawah
        'offer_position_score', # +1 = resistance atas, -1 = kejar bawah
        'n_orderbook_levels',   # Dynamic level count from API
    ]
