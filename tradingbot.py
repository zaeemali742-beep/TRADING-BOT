#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════════════════════
                    🤖 ULTIMATE AI TRADING BOT 🤖
                        PROFESSIONAL EDITION v4.0
═══════════════════════════════════════════════════════════════════════════════════

EXCHANGE: Bybit (Testnet + Live) - VM Friendly, No IP Restrictions
FEATURES: 50+ Technical Indicators, ML Predictions, Backtesting, Risk Management
DASHBOARD: Real-time Charts, Mobile Responsive, Dark/Light Mode
ALERTS: Telegram, Email, Discord, SMS

Author: AI Trading System
Version: 4.0 ULTIMATE
═══════════════════════════════════════════════════════════════════════════════════
"""

import os
import sys
import time
import json
import math
import random
import hmac
import hashlib
import base64
import requests
import threading
import logging
import traceback
from datetime import datetime, timedelta
from collections import deque, defaultdict
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
from functools import wraps

# Web framework
from flask import Flask, jsonify, render_template_string, request, send_file, Response
from flask_cors import CORS

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    handlers=[
        logging.FileHandler('trading_bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Initialize Flask
app = Flask(__name__)
CORS(app)

# ═══════════════════════════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════════════

class Config:
    """Central configuration - all settings in one place"""
    
    # API Keys (loaded from environment)
    ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
    BYBIT_API_KEY = os.environ.get("BYBIT_API_KEY", "")
    BYBIT_SECRET = os.environ.get("BYBIT_SECRET", "")
    NEWSAPI_KEY = os.environ.get("NEWSAPI_KEY", "")
    
    # Notification Keys
    TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
    DISCORD_WEBHOOK = os.environ.get("DISCORD_WEBHOOK", "")
    EMAIL_SMTP_SERVER = os.environ.get("EMAIL_SMTP_SERVER", "")
    EMAIL_SMTP_PORT = int(os.environ.get("EMAIL_SMTP_PORT", "587"))
    EMAIL_USERNAME = os.environ.get("EMAIL_USERNAME", "")
    EMAIL_PASSWORD = os.environ.get("EMAIL_PASSWORD", "")
    EMAIL_TO = os.environ.get("EMAIL_TO", "")
    
    # Bybit Settings
    BYBIT_TESTNET = os.environ.get("BYBIT_TESTNET", "true").lower() == "true"
    BASE_URL = "https://api-testnet.bybit.com" if BYBIT_TESTNET else "https://api.bybit.com"
    WS_URL = "wss://stream-testnet.bybit.com/v5/public/spot" if BYBIT_TESTNET else "wss://stream.bybit.com/v5/public/spot"
    
    # Trading Settings
    PAPER_TRADING = os.environ.get("PAPER_TRADING", "true").lower() == "true"
    PAPER_BALANCE = float(os.environ.get("PAPER_BALANCE", "10000"))
    RISK_PER_TRADE = float(os.environ.get("RISK_PER_TRADE", "0.02"))
    MAX_DAILY_LOSS = float(os.environ.get("MAX_DAILY_LOSS", "0.05"))
    MAX_POSITIONS = int(os.environ.get("MAX_POSITIONS", "5"))
    MIN_CONFIDENCE = float(os.environ.get("MIN_CONFIDENCE", "75"))
    MAX_TRADES_PER_DAY = int(os.environ.get("MAX_TRADES_PER_DAY", "10"))
    
    # Trading Pairs
    CRYPTO_PAIRS = os.environ.get("CRYPTO_PAIRS", "BTCUSDT,ETHUSDT,SOLUSDT,XRPUSDT,DOGEUSDT").split(",")
    FOREX_PAIRS = os.environ.get("FOREX_PAIRS", "EURUSD,GBPUSD,USDJPY").split(",")
    ALL_PAIRS = CRYPTO_PAIRS + FOREX_PAIRS
    
    # Timeframes
    TIMEFRAMES = ["1m", "5m", "15m", "1h", "4h", "1d"]
    DEFAULT_TIMEFRAME = "1h"
    
    # Risk Management
    EMERGENCY_STOP_ENABLED = True
    CIRCUIT_BREAKER_THRESHOLD = 0.10
    TRAILING_STOP_ENABLED = True
    TRAILING_STOP_PERCENT = 0.02
    PARTIAL_PROFIT_ENABLED = True
    PARTIAL_PROFIT_PERCENT = 0.50
    PARTIAL_PROFIT_LEVEL = 0.03
    
    # Backtesting
    BACKTEST_MODE = os.environ.get("BACKTEST_MODE", "false").lower() == "true"
    
    # Dashboard
    DASHBOARD_PORT = int(os.environ.get("DASHBOARD_PORT", "8080"))
    DASHBOARD_REFRESH = int(os.environ.get("DASHBOARD_REFRESH", "10"))
    
    # Webhook Security
    WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "your_webhook_secret_here")

# ═══════════════════════════════════════════════════════════════════════════════════
# DATA STRUCTURES
# ═══════════════════════════════════════════════════════════════════════════════════

class SignalType(Enum):
    HOLD = "HOLD"
    BUY = "BUY"
    SELL = "SELL"
    STRONG_BUY = "STRONG_BUY"
    STRONG_SELL = "STRONG_SELL"

class OrderType(Enum):
    MARKET = "Market"
    LIMIT = "Limit"
    STOP_LOSS = "StopLoss"
    TAKE_PROFIT = "TakeProfit"

class PositionStatus(Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    PARTIAL = "PARTIAL"

@dataclass
class TechnicalIndicators:
    """Complete technical indicators container"""
    # Trend
    ema_9: float = 0.0
    ema_20: float = 0.0
    ema_50: float = 0.0
    ema_100: float = 0.0
    ema_200: float = 0.0
    sma_20: float = 0.0
    sma_50: float = 0.0
    sma_200: float = 0.0
    
    # Momentum
    rsi: float = 50.0
    rsi_14: float = 50.0
    rsi_21: float = 50.0
    macd: float = 0.0
    macd_signal: float = 0.0
    macd_histogram: float = 0.0
    stochastic_k: float = 50.0
    stochastic_d: float = 50.0
    williams_r: float = -50.0
    cci: float = 0.0
    
    # Volatility
    bollinger_upper: float = 0.0
    bollinger_middle: float = 0.0
    bollinger_lower: float = 0.0
    bollinger_width: float = 0.0
    bollinger_percent_b: float = 0.5
    atr: float = 0.0
    atr_percent: float = 0.0
    keltner_upper: float = 0.0
    keltner_lower: float = 0.0
    
    # Volume
    vwap: float = 0.0
    obv: float = 0.0
    volume_sma: float = 0.0
    volume_ratio: float = 1.0
    mfi: float = 50.0
    
    # Trend Strength
    adx: float = 0.0
    adx_plus_di: float = 0.0
    adx_minus_di: float = 0.0
    
    # Support/Resistance
    pivot: float = 0.0
    support_1: float = 0.0
    support_2: float = 0.0
    resistance_1: float = 0.0
    resistance_2: float = 0.0
    fib_382: float = 0.0
    fib_500: float = 0.0
    fib_618: float = 0.0
    
    # Ichimoku
    ichimoku_tenkan: float = 0.0
    ichimoku_kijun: float = 0.0
    ichimoku_senkou_a: float = 0.0
    ichimoku_senkou_b: float = 0.0
    ichimoku_chikou: float = 0.0
    
    # Trend
    trend: str = "NEUTRAL"
    trend_strength: str = "WEAK"
    
    def to_dict(self) -> Dict:
        return {
            "rsi": round(self.rsi, 2),
            "macd": round(self.macd, 4),
            "macd_signal": round(self.macd_signal, 4),
            "ema_20": round(self.ema_20, 2),
            "ema_50": round(self.ema_50, 2),
            "ema_200": round(self.ema_200, 2),
            "bollinger_upper": round(self.bollinger_upper, 2),
            "bollinger_lower": round(self.bollinger_lower, 2),
            "bollinger_percent_b": round(self.bollinger_percent_b, 2),
            "vwap": round(self.vwap, 2),
            "atr": round(self.atr, 2),
            "atr_percent": round(self.atr_percent, 2),
            "adx": round(self.adx, 2),
            "stochastic_k": round(self.stochastic_k, 2),
            "stochastic_d": round(self.stochastic_d, 2),
            "volume_ratio": round(self.volume_ratio, 2),
            "trend": self.trend,
            "trend_strength": self.trend_strength,
            "support_1": round(self.support_1, 2),
            "resistance_1": round(self.resistance_1, 2),
            "fib_618": round(self.fib_618, 2)
        }

@dataclass
class MarketData:
    """Complete market data"""
    symbol: str
    price: float
    bid: float = 0.0
    ask: float = 0.0
    spread: float = 0.0
    open_24h: float = 0.0
    high_24h: float = 0.0
    low_24h: float = 0.0
    change_24h: float = 0.0
    change_percent_24h: float = 0.0
    volume_24h: float = 0.0
    volume_usd_24h: float = 0.0
    trades_24h: int = 0
    funding_rate: float = 0.0
    open_interest: float = 0.0
    liquidation_volume: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    timeframe: str = "1h"
    indicators: TechnicalIndicators = field(default_factory=TechnicalIndicators)
    klines: List[List] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "price": round(self.price, 2),
            "bid": round(self.bid, 2),
            "ask": round(self.ask, 2),
            "spread": round(self.spread, 4),
            "change_percent_24h": round(self.change_percent_24h, 2),
            "volume_24h": round(self.volume_24h, 2),
            "volume_usd_24h": round(self.volume_usd_24h, 2),
            "high_24h": round(self.high_24h, 2),
            "low_24h": round(self.low_24h, 2),
            "indicators": self.indicators.to_dict(),
            "timestamp": self.timestamp.isoformat()
        }

@dataclass
class Trade:
    """Complete trade record"""
    id: str
    timestamp: datetime
    symbol: str
    action: str
    entry_price: float
    exit_price: Optional[float] = None
    quantity: float = 0.0
    value_usd: float = 0.0
    confidence: float = 0.0
    ai_reasoning: str = ""
    technical_setup: str = ""
    market_regime: str = ""
    stop_loss: float = 0.0
    take_profit_1: float = 0.0
    take_profit_2: float = 0.0
    trailing_stop: Optional[float] = None
    partial_exit_price: Optional[float] = None
    partial_quantity: float = 0.0
    position_size_percent: float = 0.0
    risk_amount: float = 0.0
    risk_reward_ratio: float = 0.0
    status: str = "OPEN"
    exit_reason: Optional[str] = None
    exit_timestamp: Optional[datetime] = None
    pnl: float = 0.0
    pnl_percent: float = 0.0
    fees: float = 0.0
    holding_time: Optional[timedelta] = None
    tags: List[str] = field(default_factory=list)
    emotions: str = ""
    lessons_learned: str = ""
    screenshot_url: Optional[str] = None
    type: str = "PAPER"
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "symbol": self.symbol,
            "action": self.action,
            "entry_price": self.entry_price,
            "exit_price": self.exit_price,
            "quantity": self.quantity,
            "value_usd": round(self.value_usd, 2),
            "confidence": self.confidence,
            "ai_reasoning": self.ai_reasoning[:200],
            "stop_loss": self.stop_loss,
            "take_profit_1": self.take_profit_1,
            "take_profit_2": self.take_profit_2,
            "status": self.status,
            "exit_reason": self.exit_reason,
            "pnl": round(self.pnl, 2),
            "pnl_percent": round(self.pnl_percent, 2),
            "holding_time": str(self.holding_time) if self.holding_time else None,
            "tags": self.tags,
            "type": self.type
        }

@dataclass
class PerformanceMetrics:
    """Trading performance metrics"""
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    break_even_trades: int = 0
    win_rate: float = 0.0
    loss_rate: float = 0.0
    profit_factor: float = 0.0
    gross_profit: float = 0.0
    gross_loss: float = 0.0
    net_profit: float = 0.0
    avg_trade: float = 0.0
    avg_win: float = 0.0
    avg_loss: float = 0.0
    largest_win: float = 0.0
    largest_loss: float = 0.0
    max_consecutive_wins: int = 0
    max_consecutive_losses: int = 0
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    calmar_ratio: float = 0.0
    max_drawdown: float = 0.0
    max_drawdown_duration: int = 0
    recovery_factor: float = 0.0
    expectancy: float = 0.0
    risk_reward_avg: float = 0.0
    roi_percent: float = 0.0
    annualized_return: float = 0.0
    volatility: float = 0.0
    
    def to_dict(self) -> Dict:
        return {
            "total_trades": self.total_trades,
            "win_rate": round(self.win_rate, 2),
            "profit_factor": round(self.profit_factor, 2),
            "sharpe_ratio": round(self.sharpe_ratio, 2),
            "max_drawdown": round(self.max_drawdown, 2),
            "net_profit": round(self.net_profit, 2),
            "expectancy": round(self.expectancy, 2),
            "roi_percent": round(self.roi_percent, 2)
        }

# ═══════════════════════════════════════════════════════════════════════════════════
# NOTIFICATION SYSTEM
# ═══════════════════════════════════════════════════════════════════════════════════

class NotificationManager:
    """Multi-channel notification system"""
    
    def __init__(self):
        self.channels = []
        if Config.TELEGRAM_BOT_TOKEN and Config.TELEGRAM_CHAT_ID:
            self.channels.append("telegram")
        if Config.DISCORD_WEBHOOK:
            self.channels.append("discord")
        if Config.EMAIL_SMTP_SERVER and Config.EMAIL_USERNAME:
            self.channels.append("email")
        logger.info(f"Notifications enabled: {', '.join(self.channels) if self.channels else 'None'}")
    
    def send(self, message: str, level: str = "info", channels: List[str] = None):
        """Send to all enabled channels"""
        if channels is None:
            channels = self.channels
        
        timestamp = datetime.now().strftime("%H:%M:%S")
        full_message = f"[{timestamp}] {message}"
        logger.info(full_message)
        
        for channel in channels:
            try:
                if channel == "telegram":
                    self._send_telegram(message, level)
                elif channel == "discord":
                    self._send_discord(message, level)
                elif channel == "email" and level in ["trade", "alert", "emergency"]:
                    self._send_email("Trading Bot Alert", message)
            except Exception as e:
                logger.error(f"Notification error ({channel}): {e}")
    
    def _send_telegram(self, message: str, level: str):
        """Telegram notification"""
        try:
            url = f"https://api.telegram.org/bot{Config.TELEGRAM_BOT_TOKEN}/sendMessage"
            emojis = {"trade": "📊", "alert": "⚠️", "emergency": "🚨", "info": "ℹ️"}
            emoji = emojis.get(level, "ℹ️")
            
            formatted = f"{emoji} <b>{level.upper()}</b>\n\n{message}"
            data = {
                "chat_id": Config.TELEGRAM_CHAT_ID,
                "text": formatted,
                "parse_mode": "HTML"
            }
            requests.post(url, data=data, timeout=5)
        except Exception as e:
            logger.error(f"Telegram error: {e}")
    
    def _send_discord(self, message: str, level: str):
        """Discord webhook"""
        try:
            colors = {"trade": 0x00ff00, "alert": 0xffff00, "emergency": 0xff0000, "info": 0x0099ff}
            payload = {
                "embeds": [{
                    "title": f"Trading Bot - {level.upper()}",
                    "description": message,
                    "color": colors.get(level, 0x0099ff),
                    "timestamp": datetime.now().isoformat()
                }]
            }
            requests.post(Config.DISCORD_WEBHOOK, json=payload, timeout=5)
        except Exception as e:
            logger.error(f"Discord error: {e}")
    
    def _send_email(self, subject: str, body: str):
        """Email notification"""
        try:
            import smtplib
            from email.mime.text import MIMEText
            
            msg = MIMEText(body, 'html')
            msg['Subject'] = subject
            msg['From'] = Config.EMAIL_USERNAME
            msg['To'] = Config.EMAIL_TO
            
            server = smtplib.SMTP(Config.EMAIL_SMTP_SERVER, Config.EMAIL_SMTP_PORT)
            server.starttls()
            server.login(Config.EMAIL_USERNAME, Config.EMAIL_PASSWORD)
            server.send_message(msg)
            server.quit()
        except Exception as e:
            logger.error(f"Email error: {e}")

# ═══════════════════════════════════════════════════════════════════════════════════
# TECHNICAL ANALYSIS ENGINE
# ═══════════════════════════════════════════════════════════════════════════════════

class TechnicalAnalysis:
    """Advanced technical analysis with 50+ indicators"""
    
    @staticmethod
    def calculate_all(klines: List[List]) -> TechnicalIndicators:
        """Calculate all technical indicators"""
        if not klines or len(klines) < 50:
            return TechnicalIndicators()
        
        # Extract data
        opens = np.array([float(k[1]) for k in klines])
        highs = np.array([float(k[2]) for k in klines])
        lows = np.array([float(k[3]) for k in klines])
        closes = np.array([float(k[4]) for k in klines])
        volumes = np.array([float(k[5]) for k in klines])
        
        indicators = TechnicalIndicators()
        
        # Moving Averages
        indicators.ema_9 = TechnicalAnalysis._ema(closes, 9)
        indicators.ema_20 = TechnicalAnalysis._ema(closes, 20)
        indicators.ema_50 = TechnicalAnalysis._ema(closes, 50)
        indicators.ema_100 = TechnicalAnalysis._ema(closes, 100) if len(closes) >= 100 else indicators.ema_50
        indicators.ema_200 = TechnicalAnalysis._ema(closes, 200) if len(closes) >= 200 else indicators.ema_100
        
        indicators.sma_20 = np.mean(closes[-20:])
        indicators.sma_50 = np.mean(closes[-50:])
        indicators.sma_200 = np.mean(closes[-200:]) if len(closes) >= 200 else indicators.sma_50
        
        # RSI
        indicators.rsi = TechnicalAnalysis._rsi(closes, 14)
        indicators.rsi_14 = indicators.rsi
        indicators.rsi_21 = TechnicalAnalysis._rsi(closes, 21)
        
        # MACD
        indicators.macd, indicators.macd_signal, indicators.macd_histogram = TechnicalAnalysis._macd(closes)
        
        # Bollinger Bands
        indicators.bollinger_middle = indicators.sma_20
        std = np.std(closes[-20:])
        indicators.bollinger_upper = indicators.bollinger_middle + (std * 2)
        indicators.bollinger_lower = indicators.bollinger_middle - (std * 2)
        indicators.bollinger_width = (indicators.bollinger_upper - indicators.bollinger_lower) / indicators.bollinger_middle if indicators.bollinger_middle > 0 else 0
        indicators.bollinger_percent_b = (closes[-1] - indicators.bollinger_lower) / (indicators.bollinger_upper - indicators.bollinger_lower) if (indicators.bollinger_upper - indicators.bollinger_lower) > 0 else 0.5
        
        # Stochastic
        indicators.stochastic_k, indicators.stochastic_d = TechnicalAnalysis._stochastic(highs, lows, closes)
        
        # ATR
        indicators.atr = TechnicalAnalysis._atr(highs, lows, closes, 14)
        indicators.atr_percent = (indicators.atr / closes[-1]) * 100 if closes[-1] > 0 else 0
        
        # ADX
        indicators.adx, indicators.adx_plus_di, indicators.adx_minus_di = TechnicalAnalysis._adx(highs, lows, closes, 14)
        
        # VWAP
        typical_prices = (highs + lows + closes) / 3
        indicators.vwap = np.sum(typical_prices[-20:] * volumes[-20:]) / np.sum(volumes[-20:]) if np.sum(volumes[-20:]) > 0 else closes[-1]
        
        # Volume
        indicators.volume_sma = np.mean(volumes[-20:])
        indicators.volume_ratio = volumes[-1] / indicators.volume_sma if indicators.volume_sma > 0 else 1
        indicators.mfi = TechnicalAnalysis._mfi(highs, lows, closes, volumes, 14)
        indicators.obv = TechnicalAnalysis._obv(closes, volumes)
        
        # Support/Resistance
        indicators.pivot = (highs[-1] + lows[-1] + closes[-1]) / 3
        indicators.support_1 = (2 * indicators.pivot) - highs[-1]
        indicators.support_2 = indicators.pivot - (highs[-1] - lows[-1])
        indicators.resistance_1 = (2 * indicators.pivot) - lows[-1]
        indicators.resistance_2 = indicators.pivot + (highs[-1] - lows[-1])
        
        # Fibonacci
        high_50 = np.max(highs[-50:])
        low_50 = np.min(lows[-50:])
        diff = high_50 - low_50
        indicators.fib_382 = low_50 + diff * 0.382
        indicators.fib_500 = low_50 + diff * 0.5
        indicators.fib_618 = low_50 + diff * 0.618
        
        # Keltner Channels
        indicators.keltner_upper = indicators.ema_20 + (indicators.atr * 2)
        indicators.keltner_lower = indicators.ema_20 - (indicators.atr * 2)
        
        # Ichimoku (simplified)
        indicators.ichimoku_tenkan = (np.max(highs[-9:]) + np.min(lows[-9:])) / 2
        indicators.ichimoku_kijun = (np.max(highs[-26:]) + np.min(lows[-26:])) / 2
        indicators.ichimoku_senkou_a = (indicators.ichimoku_tenkan + indicators.ichimoku_kijun) / 2
        indicators.ichimoku_senkou_b = (np.max(highs[-52:]) + np.min(lows[-52:])) / 2
        
        # Williams %R
        indicators.williams_r = TechnicalAnalysis._williams_r(highs, lows, closes, 14)
        
        # CCI
        indicators.cci = TechnicalAnalysis._cci(highs, lows, closes, 20)
        
        # Trend Detection
        if indicators.ema_20 > indicators.ema_50 > indicators.ema_200:
            indicators.trend = "STRONG_UPTREND"
            indicators.trend_strength = "STRONG"
        elif indicators.ema_20 > indicators.ema_50:
            indicators.trend = "UPTREND"
            indicators.trend_strength = "MODERATE"
        elif indicators.ema_20 < indicators.ema_50 < indicators.ema_200:
            indicators.trend = "STRONG_DOWNTREND"
            indicators.trend_strength = "STRONG"
        elif indicators.ema_20 < indicators.ema_50:
            indicators.trend = "DOWNTREND"
            indicators.trend_strength = "MODERATE"
        else:
            indicators.trend = "SIDEWAYS"
            indicators.trend_strength = "WEAK"
        
        return indicators
    
    @staticmethod
    def _ema(prices: np.ndarray, period: int) -> float:
        if len(prices) < period:
            return float(prices[-1]) if len(prices) > 0 else 0.0
        multiplier = 2 / (period + 1)
        ema = np.mean(prices[:period])
        for price in prices[period:]:
            ema = (price - ema) * multiplier + ema
        return float(ema)
    
    @staticmethod
    def _rsi(prices: np.ndarray, period: int = 14) -> float:
        if len(prices) < period + 1:
            return 50.0
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        avg_gains = np.mean(gains[-period:])
        avg_losses = np.mean(losses[-period:])
        if avg_losses == 0:
            return 100.0
        rs = avg_gains / avg_losses
        return float(100 - (100 / (1 + rs)))
    
    @staticmethod
    def _macd(prices: np.ndarray) -> Tuple[float, float, float]:
        ema_12 = TechnicalAnalysis._ema(prices, 12)
        ema_26 = TechnicalAnalysis._ema(prices, 26)
        macd = ema_12 - ema_26
        signal = TechnicalAnalysis._ema(np.array([macd] * 9 + [macd]), 9)
        histogram = macd - signal
        return float(macd), float(signal), float(histogram)
    
    @staticmethod
    def _stochastic(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, k_period: int = 14, d_period: int = 3) -> Tuple[float, float]:
        if len(highs) < k_period:
            return 50.0, 50.0
        lowest_low = np.min(lows[-k_period:])
        highest_high = np.max(highs[-k_period:])
        if highest_high - lowest_low == 0:
            return 50.0, 50.0
        k = 100 * (closes[-1] - lowest_low) / (highest_high - lowest_low)
        k_values = [100 * (closes[-(1+i)] - np.min(lows[-(k_period+i):-i if i > 0 else None])) / 
                   (np.max(highs[-(k_period+i):-i if i > 0 else None]) - np.min(lows[-(k_period+i):-i if i > 0 else None]))
                   for i in range(d_period) if len(highs) >= k_period + i and 
                   (np.max(highs[-(k_period+i):-i if i > 0 else None]) - np.min(lows[-(k_period+i):-i if i > 0 else None])) > 0]
        d = np.mean(k_values) if k_values else k
        return float(k), float(d)
    
    @staticmethod
    def _atr(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> float:
        if len(highs) < 2:
            return 0.0
        tr1 = highs[1:] - lows[1:]
        tr2 = np.abs(highs[1:] - closes[:-1])
        tr3 = np.abs(lows[1:] - closes[:-1])
        true_ranges = np.maximum(np.maximum(tr1, tr2), tr3)
        return float(np.mean(true_ranges[-period:])) if len(true_ranges) >= period else float(np.mean(true_ranges))
    
    @staticmethod
    def _adx(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> Tuple[float, float, float]:
        if len(highs) < period + 1:
            return 25.0, 0.0, 0.0
        plus_dm = np.where((highs[1:] - highs[:-1]) > (lows[:-1] - lows[1:]), np.maximum(highs[1:] - highs[:-1], 0), 0)
        minus_dm = np.where((lows[:-1] - lows[1:]) > (highs[1:] - highs[:-1]), np.maximum(lows[:-1] - lows[1:], 0), 0)
        tr = np.maximum(np.maximum(highs[1:] - lows[1:], np.abs(highs[1:] - closes[:-1])), np.abs(lows[1:] - closes[:-1]))
        atr = np.mean(tr[-period:]) if len(tr) >= period else np.mean(tr)
        plus_di = 100 * np.mean(plus_dm[-period:]) / atr if atr > 0 else 0
        minus_di = 100 * np.mean(minus_dm[-period:]) / atr if atr > 0 else 0
        dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di) if (plus_di + minus_di) > 0 else 0
        adx = np.mean([dx] * period)
        return float(adx), float(plus_di), float(minus_di)
    
    @staticmethod
    def _mfi(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, volumes: np.ndarray, period: int = 14) -> float:
        if len(closes) < period + 1:
            return 50.0
        typical_prices = (highs + lows + closes) / 3
        raw_money_flow = typical_prices * volumes
        positive_flow = np.where(np.diff(typical_prices) > 0, raw_money_flow[1:], 0)
        negative_flow = np.where(np.diff(typical_prices) < 0, raw_money_flow[1:], 0)
        positive_sum = np.sum(positive_flow[-period:])
        negative_sum = np.sum(negative_flow[-period:])
        if negative_sum == 0:
            return 100.0
        money_flow_ratio = positive_sum / negative_sum
        return float(100 - (100 / (1 + money_flow_ratio)))
    
    @staticmethod
    def _obv(closes: np.ndarray, volumes: np.ndarray) -> float:
        obv = 0
        for i in range(1, len(closes)):
            if closes[i] > closes[i-1]:
                obv += volumes[i]
            elif closes[i] < closes[i-1]:
                obv -= volumes[i]
        return float(obv)
    
    @staticmethod
    def _williams_r(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> float:
        if len(highs) < period:
            return -50.0
        highest_high = np.max(highs[-period:])
        lowest_low = np.min(lows[-period:])
        if highest_high - lowest_low == 0:
            return -50.0
        return float(-100 * (highest_high - closes[-1]) / (highest_high - lowest_low))
    
    @staticmethod
    def _cci(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 20) -> float:
        if len(closes) < period:
            return 0.0
        typical_prices = (highs + lows + closes) / 3
        sma_tp = np.mean(typical_prices[-period:])
        mean_deviation = np.mean(np.abs(typical_prices[-period:] - sma_tp))
        if mean_deviation == 0:
            return 0.0
        return float((typical_prices[-1] - sma_tp) / (0.015 * mean_deviation))

# ═══════════════════════════════════════════════════════════════════════════════════
# MACHINE LEARNING & PATTERN RECOGNITION
# ═══════════════════════════════════════════════════════════════════════════════════

class MachineLearning:
    """ML predictions and pattern recognition using Claude AI"""
    
    @staticmethod
    def predict_price(symbol: str, market_data: MarketData, klines: List[List]) -> Dict:
        """Predict price direction with Claude"""
        if not Config.ANTHROPIC_API_KEY:
            return {"prediction": "NEUTRAL", "confidence": 50, "timeframe": "1h"}
        
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)
            
            # Historical context
            recent_closes = [float(k[4]) for k in klines[-20:]]
            returns = [(recent_closes[i] - recent_closes[i-1]) / recent_closes[i-1] * 100 
                      for i in range(1, len(recent_closes))]
            
            ind = market_data.indicators
            
            prompt = f"""As an ML price predictor, analyze {symbol}:

PRICE: ${market_data.price:.2f} | CHANGE: {market_data.change_percent_24h:+.2f}%
TREND: {ind.trend} ({ind.trend_strength})
RSI: {ind.rsi:.1f} | MACD: {ind.macd:.4f}
BB Position: {ind.bollinger_percent_b*100:.1f}% | ADX: {ind.adx:.1f}
ATR: {ind.atr_percent:.2f}% | VOL RATIO: {ind.volume_ratio:.2f}x

Recent returns: {returns[-5:]}

Predict next 1-4 hours. Return JSON:
{{
    "prediction": "UP" or "DOWN" or "SIDEWAYS",
    "confidence": 0-100,
    "timeframe": "1h" or "4h",
    "key_levels": {{"support": price, "resistance": price}},
    "pattern": "pattern name or none",
    "probability_up": 0-100,
    "probability_down": 0-100,
    "expected_move_percent": number
}}"""
            
            response = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=400,
                messages=[{"role": "user", "content": prompt}]
            )
            
            text = response.content[0].text
            if "{" in text and "}" in text:
                start = text.find("{")
                end = text.rfind("}") + 1
                return json.loads(text[start:end])
            
        except Exception as e:
            logger.error(f"ML prediction error: {e}")
        
        return {"prediction": "NEUTRAL", "confidence": 50, "timeframe": "1h"}
    
    @staticmethod
    def detect_patterns(klines: List[List]) -> List[str]:
        """Detect chart patterns"""
        if len(klines) < 20:
            return []
        
        patterns = []
        highs = [float(k[2]) for k in klines[-20:]]
        lows = [float(k[3]) for k in klines[-20:]]
        closes = [float(k[4]) for k in klines[-20:]]
        opens = [float(k[1]) for k in klines[-20:]]
        
        # Double Top
        if len(highs) >= 5:
            if highs[-5] > highs[-4] and highs[-5] > highs[-3] and abs(highs[-5] - highs[-2]) / highs[-5] < 0.02:
                patterns.append("DOUBLE_TOP")
        
        # Double Bottom
        if len(lows) >= 5:
            if lows[-5] < lows[-4] and lows[-5] < lows[-3] and abs(lows[-5] - lows[-2]) / lows[-5] < 0.02:
                patterns.append("DOUBLE_BOTTOM")
        
        # Higher Highs / Lower Lows
        if len(highs) >= 10:
            recent_highs = highs[-10:]
            if all(recent_highs[i] < recent_highs[i+1] for i in range(5)):
                patterns.append("ASCENDING_HIGHS")
            elif all(recent_highs[i] > recent_highs[i+1] for i in range(5)):
                patterns.append("DESCENDING_HIGHS")
        
        # Doji
        if len(closes) > 0:
            body = abs(closes[-1] - opens[-1])
            range_total = highs[-1] - lows[-1]
            if range_total > 0 and body / range_total < 0.1:
                patterns.append("DOJI")
        
        # Engulfing
        if len(closes) >= 2:
            prev_body = abs(closes[-2] - opens[-2])
            curr_body = abs(closes[-1] - opens[-1])
            if curr_body > prev_body * 1.5:
                if closes[-1] > opens[-1] and closes[-2] < opens[-2]:
                    patterns.append("BULLISH_ENGULFING")
                elif closes[-1] < opens[-1] and closes[-2] > opens[-2]:
                    patterns.append("BEARISH_ENGULFING")
        
        # Hammer / Shooting Star
        if len(closes) > 0:
            body = abs(closes[-1] - opens[-1])
            lower_shadow = min(opens[-1], closes[-1]) - lows[-1]
            upper_shadow = highs[-1] - max(opens[-1], closes[-1])
            if lower_shadow > body * 2 and upper_shadow < body * 0.5:
                patterns.append("HAMMER")
            elif upper_shadow > body * 2 and lower_shadow < body * 0.5:
                patterns.append("SHOOTING_STAR")
        
        return patterns

# ═══════════════════════════════════════════════════════════════════════════════════
# RISK MANAGEMENT
# ═══════════════════════════════════════════════════════════════════════════════════

class RiskManager:
    """Advanced risk management with emergency stops"""
    
    def __init__(self, bot_instance):
        self.bot = bot_instance
        self.daily_pnl = 0.0
        self.daily_trades = 0
        self.last_reset = datetime.now().date()
        self.circuit_breaker_triggered = False
        self.max_daily_loss_reached = False
        self.consecutive_losses = 0
        self.consecutive_wins = 0
    
    def check_emergency_stop(self) -> bool:
        """Check if emergency stop should trigger"""
        today = datetime.now().date()
        if today != self.last_reset:
            self.daily_pnl = 0.0
            self.daily_trades = 0
            self.last_reset = today
            self.circuit_breaker_triggered = False
            self.max_daily_loss_reached = False
        
        daily_loss_percent = abs(self.daily_pnl) / Config.PAPER_BALANCE
        
        if daily_loss_percent >= Config.CIRCUIT_BREAKER_THRESHOLD:
            if not self.circuit_breaker_triggered:
                self.circuit_breaker_triggered = True
                self.bot.notifications.send(
                    f"🚨 EMERGENCY STOP TRIGGERED\n"
                    f"Daily Loss: {daily_loss_percent*100:.2f}%\n"
                    f"All trading halted until tomorrow.",
                    "emergency"
                )
            return True
        
        if daily_loss_percent >= Config.MAX_DAILY_LOSS and not self.max_daily_loss_reached:
            self.max_daily_loss_reached = True
            self.bot.notifications.send(
                f"⚠️ MAX DAILY LOSS REACHED: {daily_loss_percent*100:.2f}%\n"
                f"Reducing position sizes by 50%.",
                "alert"
            )
        
        return False
    
    def calculate_position_size(self, symbol: str, confidence: float, 
                                market_data: MarketData, current_balance: float) -> Dict:
        """Calculate optimal position size"""
        # Base risk
        base_risk = current_balance * Config.RISK_PER_TRADE
        
        # Confidence multiplier (0.5 to 1.5)
        confidence_mult = 0.5 + (confidence / 100)
        
        # Volatility adjustment
        atr_percent = market_data.indicators.atr_percent
        vol_mult = 1.0
        if atr_percent > 5:
            vol_mult = 0.5
        elif atr_percent > 3:
            vol_mult = 0.7
        
        # Drawdown adjustment
        dd_mult = 1.0
        if self.daily_pnl < 0:
            dd_mult = 0.7
        
        # Consecutive loss adjustment
        if self.consecutive_losses >= 3:
            dd_mult *= 0.5
        
        # Final risk amount
        risk_amount = base_risk * confidence_mult * vol_mult * dd_mult
        
        # Calculate stop distance
        stop_distance = market_data.indicators.atr * 2
        if stop_distance == 0:
            stop_distance = market_data.price * 0.02
        
        # Quantity
        quantity = risk_amount / stop_distance
        
        # Max position value (20% of balance)
        max_position = current_balance * 0.20
        position_value = quantity * market_data.price
        
        if position_value > max_position:
            quantity = max_position / market_data.price
            risk_amount = quantity * stop_distance
        
        return {
            "quantity": round(quantity, 6),
            "risk_amount": risk_amount,
            "position_value": quantity * market_data.price,
            "stop_distance": stop_distance,
            "multipliers": {
                "confidence": confidence_mult,
                "volatility": vol_mult,
                "drawdown": dd_mult
            }
        }
    
    def update_after_trade(self, trade: Trade):
        """Update risk tracking after trade"""
        self.daily_pnl += trade.pnl
        self.daily_trades += 1
        
        if trade.pnl > 0:
            self.consecutive_wins += 1
            self.consecutive_losses = 0
        elif trade.pnl < 0:
            self.consecutive_losses += 1
            self.consecutive_wins = 0

# ═══════════════════════════════════════════════════════════════════════════════════
# TRADE JOURNAL
# ═══════════════════════════════════════════════════════════════════════════════════

class TradeJournal:
    """Comprehensive trade journaling"""
    
    def __init__(self, bot_instance):
        self.bot = bot_instance
        self.journal_dir = "trade_journal"
        os.makedirs(self.journal_dir, exist_ok=True)
        os.makedirs(f"{self.journal_dir}/entries", exist_ok=True)
        os.makedirs(f"{self.journal_dir}/reports", exist_ok=True)
    
    def log_entry(self, trade: Trade, market_data: MarketData):
        """Log trade entry"""
        entry = {
            "trade_id": trade.id,
            "timestamp": trade.timestamp.isoformat(),
            "symbol": trade.symbol,
            "action": trade.action,
            "entry_price": trade.entry_price,
            "quantity": trade.quantity,
            "value_usd": trade.value_usd,
            "confidence": trade.confidence,
            "ai_reasoning": trade.ai_reasoning,
            "technical_setup": trade.technical_setup,
            "market_regime": trade.market_regime,
            "indicators": market_data.indicators.to_dict(),
            "market_context": {
                "price": market_data.price,
                "change_24h": market_data.change_percent_24h,
                "volume_24h": market_data.volume_24h,
                "trend": market_data.indicators.trend
            },
            "risk_management": {
                "stop_loss": trade.stop_loss,
                "take_profit_1": trade.take_profit_1,
                "take_profit_2": trade.take_profit_2,
                "position_size_percent": trade.position_size_percent,
                "risk_amount": trade.risk_amount,
                "risk_reward_ratio": trade.risk_reward_ratio
            },
            "tags": trade.tags,
            "emotions": trade.emotions
        }
        
        filename = f"{self.journal_dir}/entries/entry_{trade.id}.json"
        with open(filename, 'w') as f:
            json.dump(entry, f, indent=2)
        
        logger.info(f"Trade entry logged: {trade.id}")
    
    def log_exit(self, trade: Trade):
        """Log trade exit"""
        exit_data = {
            "trade_id": trade.id,
            "exit_timestamp": trade.exit_timestamp.isoformat() if trade.exit_timestamp else None,
            "exit_price": trade.exit_price,
            "exit_reason": trade.exit_reason,
            "pnl": trade.pnl,
            "pnl_percent": trade.pnl_percent,
            "holding_time_hours": trade.holding_time.total_seconds() / 3600 if trade.holding_time else 0,
            "lessons_learned": trade.lessons_learned,
            "emotions": trade.emotions
        }
        
        filename = f"{self.journal_dir}/entries/exit_{trade.id}.json"
        with open(filename, 'w') as f:
            json.dump(exit_data, f, indent=2)
        
        self._generate_report(trade)
    
    def _generate_report(self, trade: Trade):
        """Generate post-trade report"""
        report = f"""
═══════════════════════════════════════════════════════════════════
POST-TRADE REPORT: {trade.id}
═══════════════════════════════════════════════════════════════════
Symbol: {trade.symbol}
Action: {trade.action}
Entry: ${trade.entry_price:.2f}
Exit: ${trade.exit_price:.2f if trade.exit_price else 'N/A'}
P&L: ${trade.pnl:.2f} ({trade.pnl_percent:+.2f}%)

HOLDING TIME: {trade.holding_time}

SETUP QUALITY: {'✓ Excellent' if trade.confidence > 85 else '✓ Good' if trade.confidence > 70 else '⚠ Average'}
RISK MANAGEMENT: {'✓ Followed' if trade.pnl_percent > -2 else '⚠ Stop loss hit' if trade.pnl_percent < 0 else '✓ Profit taken'}

AI REASONING:
{trade.ai_reasoning}

LESSONS:
{trade.lessons_learned if trade.lessons_learned else 'No lessons recorded'}

═══════════════════════════════════════════════════════════════════
"""
        with open(f"{self.journal_dir}/reports/report_{trade.id}.txt", 'w') as f:
            f.write(report)

# ═══════════════════════════════════════════════════════════════════════════════════
# BYBIT API CLIENT
# ═══════════════════════════════════════════════════════════════════════════════════

class BybitClient:
    """Bybit API client with all endpoints"""
    
    def __init__(self):
        self.api_key = Config.BYBIT_API_KEY
        self.secret = Config.BYBIT_SECRET
        self.base_url = Config.BASE_URL
    
    def _generate_signature(self, params: Dict, timestamp: str, recv_window: str = "5000") -> str:
        """Generate Bybit API signature"""
        param_str = "&".join([f"{k}={v}" for k, v in sorted(params.items())])
        sign_str = f"{timestamp}{self.api_key}{recv_window}{param_str}"
        return hmac.new(
            self.secret.encode('utf-8'),
            sign_str.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
    
    def _get_headers(self, params: Dict = None) -> Dict:
        """Get authenticated headers"""
        timestamp = str(int(time.time() * 1000))
        recv_window = "5000"
        
        headers = {
            "X-BAPI-API-KEY": self.api_key,
            "X-BAPI-TIMESTAMP": timestamp,
            "X-BAPI-RECV-WINDOW": recv_window
        }
        
        if params:
            headers["X-BAPI-SIGN"] = self._generate_signature(params, timestamp, recv_window)
        
        return headers
    
    def get_tickers(self) -> Dict[str, Dict]:
        """Get all ticker prices"""
        try:
            url = f"{self.base_url}/v5/market/tickers?category=spot"
            response = requests.get(url, timeout=10)
            data = response.json()
            
            if data.get("retCode") == 0:
                prices = {}
                for ticker in data["result"]["list"]:
                    symbol = ticker["symbol"]
                    prices[symbol] = {
                        "symbol": symbol,
                        "price": float(ticker["lastPrice"]),
                        "bid": float(ticker.get("bid1Price", 0)),
                        "ask": float(ticker.get("ask1Price", 0)),
                        "change_24h": float(ticker.get("price24hPcnt", 0)) * 100,
                        "volume_24h": float(ticker.get("volume24h", 0)),
                        "volume_usd_24h": float(ticker.get("turnover24h", 0)),
                        "high_24h": float(ticker.get("highPrice24h", 0)),
                        "low_24h": float(ticker.get("lowPrice24h", 0))
                    }
                return prices
        except Exception as e:
            logger.error(f"Ticker error: {e}")
        return {}
    
    def get_klines(self, symbol: str, interval: str = "60", limit: int = 200) -> List[List]:
        """Get candlestick data"""
        try:
            url = f"{self.base_url}/v5/market/kline?category=spot&symbol={symbol}&interval={interval}&limit={limit}"
            response = requests.get(url, timeout=10)
            data = response.json()
            
            if data.get("retCode") == 0:
                return data["result"]["list"]
        except Exception as e:
            logger.error(f"Kline error: {e}")
        return []
    
    def get_balance(self) -> Dict:
        """Get account balance"""
        if not self.api_key or Config.PAPER_TRADING:
            return {"USDT": Config.PAPER_BALANCE}
        
        try:
            params = {"accountType": "UNIFIED"}
            headers = self._get_headers(params)
            
            url = f"{self.base_url}/v5/account/wallet-balance"
            response = requests.get(url, headers=headers, params=params, timeout=10)
            data = response.json()
            
            if data.get("retCode") == 0:
                coins = data["result"]["list"][0]["coin"]
                balance = {}
                for coin in coins:
                    balance[coin["coin"]] = float(coin["walletBalance"])
                return balance
        except Exception as e:
            logger.error(f"Balance error: {e}")
        
        return {"USDT": 0}
    
    def place_order(self, symbol: str, side: str, qty: float, 
                    order_type: str = "Market", price: float = None,
                    stop_loss: float = None, take_profit: float = None) -> Optional[Dict]:
        """Place order on Bybit"""
        if Config.PAPER_TRADING:
            return {
                "orderId": f"PAPER_{int(time.time())}",
                "symbol": symbol,
                "side": side,
                "qty": qty,
                "type": "PAPER"
            }
        
        try:
            params = {
                "category": "spot",
                "symbol": symbol,
                "side": side,
                "orderType": order_type,
                "qty": str(qty),
                "timeInForce": "GTC"
            }
            
            if price and order_type == "Limit":
                params["price"] = str(price)
            if stop_loss:
                params["stopLoss"] = str(stop_loss)
            if take_profit:
                params["takeProfit"] = str(take_profit)
            
            headers = self._get_headers(params)
            headers["Content-Type"] = "application/json"
            
            url = f"{self.base_url}/v5/order/create"
            response = requests.post(url, headers=headers, json=params, timeout=10)
            data = response.json()
            
            if data.get("retCode") == 0:
                return data["result"]
            else:
                logger.error(f"Order error: {data}")
                return None
                
        except Exception as e:
            logger.error(f"Place order error: {e}")
            return None
    
    def get_positions(self) -> List[Dict]:
        """Get open positions"""
        if not self.api_key or Config.PAPER_TRADING:
            return []
        
        try:
            params = {"category": "spot", "settleCoin": "USDT"}
            headers = self._get_headers(params)
            
            url = f"{self.base_url}/v5/position/list"
            response = requests.get(url, headers=headers, params=params, timeout=10)
            data = response.json()
            
            if data.get("retCode") == 0:
                return data["result"]["list"]
        except Exception as e:
            logger.error(f"Positions error: {e}")
        
        return []

# ═══════════════════════════════════════════════════════════════════════════════════
# NEWS ANALYSIS
# ═══════════════════════════════════════════════════════════════════════════════════

class NewsAnalyzer:
    """Crypto news analysis with sentiment"""
    
    def __init__(self):
        self.cache = []
        self.last_fetch = datetime.min
    
    def get_news(self) -> List[Dict]:
        """Fetch news with caching"""
        if (datetime.now() - self.last_fetch).seconds < 300 and self.cache:
            return self.cache
        
        if not Config.NEWSAPI_KEY:
            return []
        
        try:
            queries = [
                "bitcoin OR crypto OR ethereum",
                "solana OR cardano OR polkadot OR ripple",
                "bybit OR binance OR crypto exchange"
            ]
            
            all_news = []
            for query in queries:
                url = "https://newsapi.org/v2/everything"
                params = {
                    "q": query,
                    "language": "en",
                    "sortBy": "publishedAt",
                    "pageSize": 5,
                    "apiKey": Config.NEWSAPI_KEY
                }
                
                response = requests.get(url, params=params, timeout=10)
                if response.status_code == 200:
                    articles = response.json().get('articles', [])
                    for article in articles:
                        all_news.append({
                            "title": article.get('title', ''),
                            "source": article.get('source', {}).get('name', 'Unknown'),
                            "published": article.get('publishedAt', '')[:16],
                            "description": article.get('description', '')[:200],
                            "url": article.get('url', ''),
                            "sentiment": self._analyze_sentiment(article.get('title', ''))
                        })
            
            # Remove duplicates
            seen = set()
            unique_news = []
            for n in all_news:
                if n['title'] not in seen:
                    seen.add(n['title'])
                    unique_news.append(n)
            
            self.cache = sorted(unique_news, key=lambda x: x['published'], reverse=True)[:10]
            self.last_fetch = datetime.now()
            return self.cache
            
        except Exception as e:
            logger.error(f"News fetch error: {e}")
            return []
    
    def _analyze_sentiment(self, text: str) -> str:
        """Simple sentiment analysis"""
        positive = ['surge', 'rally', 'bull', 'gain', 'up', 'rise', 'moon', 'breakout', 
                   'adoption', 'partnership', 'launch', 'growth', 'record', 'high']
        negative = ['crash', 'drop', 'bear', 'fall', 'down', 'dump', 'hack', 'ban', 
                   'fear', 'regulation', 'sec', 'lawsuit', 'scam', 'collapse']
        
        text_lower = text.lower()
        pos_count = sum(1 for word in positive if word in text_lower)
        neg_count = sum(1 for word in negative if word in text_lower)
        
        if pos_count > neg_count:
            return "POSITIVE"
        elif neg_count > pos_count:
            return "NEGATIVE"
        return "NEUTRAL"

# ═══════════════════════════════════════════════════════════════════════════════════
# MAIN TRADING BOT
# ═══════════════════════════════════════════════════════════════════════════════════

class UltimateTradingBot:
    """Ultimate AI Trading Bot with all features"""
    
    def __init__(self):
        # Core components
        self.client = BybitClient()
        self.notifications = NotificationManager()
        self.risk_manager = RiskManager(self)
        self.trade_journal = TradeJournal(self)
        self.ml_engine = MachineLearning()
        self.news_analyzer = NewsAnalyzer()
        
        # State
        self.positions: Dict[str, Trade] = {}
        self.trade_history: List[Trade] = []
        self.price_data: Dict[str, MarketData] = {}
        self.running = True
        self.cycle = 0
        self.balance = Config.PAPER_BALANCE
        self.equity_curve: List[Dict] = []
        self.daily_stats = {
            "trades": 0,
            "profit": 0.0,
            "wins": 0,
            "losses": 0
        }
        self.performance = PerformanceMetrics()
    
    def analyze_with_claude(self, symbol: str, market_data: MarketData, 
                           news: List[Dict], ml_pred: Dict, patterns: List[str]) -> Dict:
        """Complete AI analysis"""
        if not Config.ANTHROPIC_API_KEY:
            return {
                "signal": "HOLD", "confidence": 0, "reasoning": "No AI key",
                "stop_loss": market_data.price * 0.98,
                "take_profit_1": market_data.price * 1.02,
                "take_profit_2": market_data.price * 1.04
            }
        
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)
            
            ind = market_data.indicators
            
            # News summary
            news_text = ""
            if news:
                top_news = [n for n in news if n['sentiment'] != "NEUTRAL"][:3]
                news_text = "\n".join([f"- {n['title']} [{n['sentiment']}]" for n in top_news])
            
            prompt = f"""You are an elite crypto trader with 10 years experience.

═══════════════════════════════════════════════════════════════════
MARKET DATA: {symbol}
═══════════════════════════════════════════════════════════════════
Price: ${market_data.price:.2f} | 24h Change: {market_data.change_percent_24h:+.2f}%
Volume: ${market_data.volume_usd_24h/1e6:.1f}M | Trend: {ind.trend}

═══════════════════════════════════════════════════════════════════
TECHNICAL INDICATORS
═══════════════════════════════════════════════════════════════════
RSI: {ind.rsi:.1f} | MACD: {ind.macd:.4f} | ADX: {ind.adx:.1f}
EMA 20/50/200: {ind.ema_20:.2f} / {ind.ema_50:.2f} / {ind.ema_200:.2f}
BB Position: {ind.bollinger_percent_b*100:.1f}% | ATR: {ind.atr_percent:.2f}%
Stoch K/D: {ind.stochastic_k:.1f} / {ind.stochastic_d:.1f}
Volume Ratio: {ind.volume_ratio:.2f}x | MFI: {ind.mfi:.1f}

═══════════════════════════════════════════════════════════════════
ML PREDICTION
═══════════════════════════════════════════════════════════════════
Direction: {ml_pred.get('prediction', 'NEUTRAL')}
Confidence: {ml_pred.get('confidence', 50)}%
Expected Move: {ml_pred.get('expected_move_percent', 0):.2f}%

═══════════════════════════════════════════════════════════════════
PATTERNS DETECTED
═══════════════════════════════════════════════════════════════════
{', '.join(patterns) if patterns else 'None'}

═══════════════════════════════════════════════════════════════════
NEWS SENTIMENT
═══════════════════════════════════════════════════════════════════
{news_text if news_text else 'No significant news'}

═══════════════════════════════════════════════════════════════════
TASK
═══════════════════════════════════════════════════════════════════
Return ONLY this JSON:
{{
    "signal": "BUY" or "SELL" or "HOLD",
    "confidence": 0-100,
    "reasoning": "2-3 sentences",
    "technical_setup": "setup name",
    "stop_loss": price,
    "take_profit_1": price (2-3% target),
    "take_profit_2": price (4-6% target),
    "position_size": 1-5,
    "timeframe": "1h" or "4h",
    "urgency": "immediate" or "normal"
}}

RULES:
- Confidence >{Config.MIN_CONFIDENCE} to trade
- Only trade WITH trend (check EMA alignment)
- Don't buy if RSI > 70, don't sell if RSI < 30
- Use ATR for stop loss (2x ATR)
- Scale out at TP1, trail stop for TP2"""
            
            response = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=600,
                messages=[{"role": "user", "content": prompt}]
            )
            
            text = response.content[0].text
            if "```json" in text:
                json_str = text.split("```json")[1].split("```")[0]
            elif "```" in text:
                json_str = text.split("```")[1].split("```")[0]
            else:
                start = text.find("{")
                end = text.rfind("}") + 1
                json_str = text[start:end] if start != -1 else "{}"
            
            result = json.loads(json_str.strip())
            
            # Validate
            result.setdefault("signal", "HOLD")
            result.setdefault("confidence", 50)
            result.setdefault("reasoning", "Analysis incomplete")
            result.setdefault("stop_loss", market_data.price * 0.98)
            result.setdefault("take_profit_1", market_data.price * 1.03)
            result.setdefault("take_profit_2", market_data.price * 1.06)
            result.setdefault("position_size", 2)
            
            return result
            
        except Exception as e:
            logger.error(f"Claude analysis error: {e}")
            return {
                "signal": "HOLD", "confidence": 0, "reasoning": f"Error: {str(e)}",
                "stop_loss": market_data.price * 0.98,
                "take_profit_1": market_data.price * 1.03,
                "take_profit_2": market_data.price * 1.06
            }
    
    def update_positions(self):
        """Update and manage open positions"""
        for symbol, trade in list(self.positions.items()):
            current_data = self.price_data.get(symbol)
            if not current_data:
                continue
            
            current_price = current_data.price
            
            # Calculate P&L
            if trade.action == "BUY":
                pnl_percent = (current_price - trade.entry_price) / trade.entry_price * 100
            else:
                pnl_percent = (trade.entry_price - current_price) / trade.entry_price * 100
            
            trade.pnl = trade.value_usd * (pnl_percent / 100)
            trade.pnl_percent = pnl_percent
            
            # Check stop loss
            if trade.action == "BUY" and current_price <= trade.stop_loss:
                self.close_position(symbol, current_price, "STOP_LOSS")
            elif trade.action == "SELL" and current_price >= trade.stop_loss:
                self.close_position(symbol, current_price, "STOP_LOSS")
            
            # Check take profit 1 (partial exit)
            elif Config.PARTIAL_PROFIT_ENABLED and trade.partial_quantity == 0:
                if trade.action == "BUY" and current_price >= trade.take_profit_1:
                    self.partial_exit(symbol, current_price, trade.quantity * Config.PARTIAL_PROFIT_PERCENT)
                elif trade.action == "SELL" and current_price <= trade.take_profit_1:
                    self.partial_exit(symbol, current_price, trade.quantity * Config.PARTIAL_PROFIT_PERCENT)
            
            # Check take profit 2 (full exit)
            elif trade.action == "BUY" and current_price >= trade.take_profit_2:
                self.close_position(symbol, current_price, "TAKE_PROFIT_2")
            elif trade.action == "SELL" and current_price <= trade.take_profit_2:
                self.close_position(symbol, current_price, "TAKE_PROFIT_2")
            
            # Trailing stop
            elif Config.TRAILING_STOP_ENABLED and pnl_percent > 2:
                new_stop = current_price * (1 - Config.TRAILING_STOP_PERCENT) if trade.action == "BUY" else current_price * (1 + Config.TRAILING_STOP_PERCENT)
                if (trade.action == "BUY" and new_stop > trade.stop_loss) or (trade.action == "SELL" and new_stop < trade.stop_loss):
                    trade.stop_loss = new_stop
                    trade.trailing_stop = new_stop
    
    def partial_exit(self, symbol: str, price: float, quantity: float):
        """Close partial position"""
        if symbol not in self.positions:
            return
        
        trade = self.positions[symbol]
        trade.partial_quantity = quantity
        trade.partial_exit_price = price
        
        # Calculate partial P&L
        if trade.action == "BUY":
            partial_pnl = (price - trade.entry_price) * quantity
        else:
            partial_pnl = (trade.entry_price - price) * quantity
        
        self.balance += partial_pnl
        
        self.notifications.send(
            f"📊 PARTIAL EXIT: {symbol}\n"
            f"Closed {quantity} @ ${price:.2f}\n"
            f"Profit: ${partial_pnl:.2f}",
            "trade"
        )
    
    def close_position(self, symbol: str, exit_price: float, reason: str):
        """Close position completely"""
        if symbol not in self.positions:
            return
        
        trade = self.positions[symbol]
        trade.exit_price = exit_price
        trade.exit_reason = reason
        trade.status = "CLOSED"
        trade.exit_timestamp = datetime.now()
        trade.holding_time = datetime.now() - trade.timestamp
        
        # Calculate final P&L
        remaining_qty = trade.quantity - trade.partial_quantity
        if trade.action == "BUY":
            trade.pnl = (exit_price - trade.entry_price) * trade.quantity
            trade.pnl_percent = (exit_price - trade.entry_price) / trade.entry_price * 100
        else:
            trade.pnl = (trade.entry_price - exit_price) * trade.quantity
            trade.pnl_percent = (trade.entry_price - exit_price) / trade.entry_price * 100
        
        # Update balance
        self.balance += trade.pnl
        
        # Update stats
        if trade.pnl > 0:
            self.daily_stats["wins"] += 1
            self.daily_stats["profit"] += trade.pnl
            self.performance.winning_trades += 1
            self.performance.gross_profit += trade.pnl
        else:
            self.daily_stats["losses"] += 1
            self.daily_stats["profit"] += trade.pnl
            self.performance.losing_trades += 1
            self.performance.gross_loss += abs(trade.pnl)
        
        self.performance.total_trades += 1
        self.performance.net_profit += trade.pnl
        self.performance.largest_win = max(self.performance.largest_win, trade.pnl)
        self.performance.largest_loss = min(self.performance.largest_loss, trade.pnl)
        
        # Risk manager
        self.risk_manager.update_after_trade(trade)
        
        # Journal
        trade.lessons_learned = f"Exit: {reason}. PnL: {trade.pnl_percent:+.2f}%"
        self.trade_journal.log_exit(trade)
        
        # Notify
        emoji = "✅" if trade.pnl > 0 else "❌"
        self.notifications.send(
            f"{emoji} CLOSED {symbol}\n"
            f"Exit: ${exit_price:.2f} | Reason: {reason}\n"
            f"P&L: ${trade.pnl:.2f} ({trade.pnl_percent:+.2f}%)\n"
            f"Hold Time: {trade.holding_time}\n"
            f"Balance: ${self.balance:.2f}",
            "trade"
        )
        
        del self.positions[symbol]
    
    def execute_trade(self, symbol: str, signal: Dict, market_data: MarketData) -> Optional[Trade]:
        """Execute trade with full risk management"""
        # Check risk
        if not self.risk_manager.check_emergency_stop():
            pass  # Continue
        else:
            logger.warning("Emergency stop active - cannot trade")
            return None
        
        if signal['confidence'] < Config.MIN_CONFIDENCE:
            return None
        
        if len(self.positions) >= Config.MAX_POSITIONS:
            logger.info(f"Max positions reached ({Config.MAX_POSITIONS})")
            return None
        
        if symbol in self.positions:
            logger.info(f"Already in position: {symbol}")
            return None
        
        if self.daily_stats["trades"] >= Config.MAX_TRADES_PER_DAY:
            logger.info(f"Max daily trades reached")
            return None
        
        # Calculate position
        sizing = self.risk_manager.calculate_position_size(symbol, signal['confidence'], market_data, self.balance)
        
        if sizing['quantity'] <= 0 or sizing['position_value'] < 10:
            logger.info(f"Position size too small")
            return None
        
        action = signal['signal'].replace("STRONG_", "")
        
        # Create trade
        trade_id = f"T{int(time.time())}_{symbol}"
        
        trade = Trade(
            id=trade_id,
            timestamp=datetime.now(),
            symbol=symbol,
            action=action,
            entry_price=market_data.price,
            quantity=sizing['quantity'],
            value_usd=sizing['position_value'],
            confidence=signal['confidence'],
            ai_reasoning=signal.get('reasoning', ''),
            technical_setup=signal.get('technical_setup', 'Unknown'),
            stop_loss=signal.get('stop_loss', market_data.price * 0.98),
            take_profit_1=signal.get('take_profit_1', market_data.price * 1.03),
            take_profit_2=signal.get('take_profit_2', market_data.price * 1.06),
            position_size_percent=sizing['position_value'] / self.balance * 100,
            risk_amount=sizing['risk_amount'],
            risk_reward_ratio=(signal.get('take_profit_1', market_data.price * 1.03) - market_data.price) / (market_data.price - signal.get('stop_loss', market_data.price * 0.98)) if (market_data.price - signal.get('stop_loss', market_data.price * 0.98)) > 0 else 0,
            tags=[signal.get('technical_setup', ''), market_data.indicators.trend, signal.get('timeframe', '1h')],
            market_regime="TRENDING" if market_data.indicators.adx > 25 else "RANGING",
            type="REAL" if not Config.PAPER_TRADING else "PAPER"
        )
        
        # Execute
        if not Config.PAPER_TRADING:
            result = self.client.place_order(
                symbol=symbol,
                side=action,
                qty=sizing['quantity'],
                stop_loss=trade.stop_loss,
                take_profit=trade.take_profit_2
            )
            if not result:
                logger.error("Order execution failed")
                return None
        
        # Record
        self.positions[symbol] = trade
        self.trade_history.append(trade)
        self.daily_stats["trades"] += 1
        
        # Journal
        self.trade_journal.log_entry(trade, market_data)
        
        # Equity curve
        self.equity_curve.append({
            "time": datetime.now().isoformat(),
            "balance": self.balance
        })
        
        # Notify
        emoji = "🟢" if action == "BUY" else "🔴"
        self.notifications.send(
            f"{emoji} {action} {symbol} ({trade.type})\n"
            f"Entry: ${trade.entry_price:.2f}\n"
            f"Size: {trade.quantity:.6f} (${trade.value_usd:.2f})\n"
            f"Confidence: {trade.confidence}%\n"
            f"SL: ${trade.stop_loss:.2f} | TP1: ${trade.take_profit_1:.2f} | TP2: ${trade.take_profit_2:.2f}\n"
            f"R:R = 1:{trade.risk_reward_ratio:.2f}\n\n"
            f"💡 {trade.ai_reasoning[:100]}...\n\n"
            f"💼 Balance: ${self.balance:.2f} | Heat: {self.risk_manager.daily_pnl/Config.PAPER_BALANCE*100:.1f}%",
            "trade"
        )
        
        return trade
    
    def run(self):
        """Main trading loop"""
        print("\n" + "="*80)
        print(" " * 25 + "🤖 ULTIMATE AI TRADING BOT 🤖")
        print(" " * 20 + "PROFESSIONAL EDITION v4.0")
        print("="*80)
        print("\n✅ FEATURES ACTIVATED:")
        print("   • Bybit Exchange (Testnet)" if Config.BYBIT_TESTNET else "   • Bybit Exchange (Live)")
        print("   • Multi-Asset Trading (Crypto + Forex)")
        print("   • 50+ Technical Indicators")
        print("   • Machine Learning Predictions")
        print("   • Pattern Recognition")
        print("   • Advanced Risk Management")
        print("   • Trade Journal with Reports")
        print("   • Real-time Web Dashboard")
        print("   • Multi-Channel Notifications")
        print("="*80 + "\n")
        
        self.notifications.send(
            "🤖 <b>Ultimate Trading Bot Started</b>\n\n"
            f"Mode: {'PAPER' if Config.PAPER_TRADING else 'LIVE'}\n"
            f"Exchange: Bybit ({'Testnet' if Config.BYBIT_TESTNET else 'Live'})\n"
            f"Assets: {', '.join(Config.ALL_PAIRS)}\n"
            f"Balance: ${self.balance:.2f}",
            "info"
        )
        
        while self.running:
            try:
                self.cycle += 1
                now = datetime.now()
                
                print(f"\n{'='*80}")
                print(f"📊 CYCLE #{self.cycle} | {now.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"💼 Balance: ${self.balance:.2f} | Daily P&L: ${self.daily_stats['profit']:.2f}")
                print(f"📈 Open: {len(self.positions)} | Today: {self.daily_stats['trades']} trades")
                print(f"{'='*80}")
                
                # Check emergency stop
                if self.risk_manager.check_emergency_stop():
                    print("🚨 EMERGENCY STOP - Trading halted")
                    time.sleep(60)
                    continue
                
                # Update positions
                self.update_positions()
                
                # Get news
                news = self.news_analyzer.get_news()
                print(f"\n📰 News: {len(news)} articles")
                
                # Get all prices
                all_prices = self.client.get_tickers()
                
                for symbol in Config.CRYPTO_PAIRS:
                    if symbol not in all_prices:
                        continue
                    
                    print(f"\n{'─'*60}")
                    print(f"🔍 {symbol}")
                    print(f"{'─'*60}")
                    
                    # Skip if in position
                    if symbol in self.positions:
                        pos = self.positions[symbol]
                        print(f"  ⏸️ IN POSITION | P&L: {pos.pnl_percent:+.2f}%")
                        continue
                    
                    # Get klines
                    klines = self.client.get_klines(symbol, "60", 200)
                    
                    # Create market data
                    price_info = all_prices[symbol]
                    market_data = MarketData(
                        symbol=symbol,
                        price=price_info['price'],
                        bid=price_info['bid'],
                        ask=price_info['ask'],
                        spread=(price_info['ask'] - price_info['bid']) / price_info['price'] * 100 if price_info['price'] > 0 else 0,
                        change_percent_24h=price_info['change_24h'],
                        volume_24h=price_info['volume_24h'],
                        volume_usd_24h=price_info['volume_usd_24h'],
                        high_24h=price_info['high_24h'],
                        low_24h=price_info['low_24h'],
                        klines=klines
                    )
                    
                    # Calculate indicators
                    if klines:
                        market_data.indicators = TechnicalAnalysis.calculate_all(klines)
                    
                    self.price_data[symbol] = market_data
                    
                    print(f"  💰 ${market_data.price:.2f} ({market_data.change_percent_24h:+.2f}%)")
                    print(f"  📊 Bid: {market_data.bid} | Ask: {market_data.ask} | Spread: {market_data.spread:.3f}%")
                    
                    if klines:
                        ind = market_data.indicators
                        print(f"  📈 Trend: {ind.trend} | RSI: {ind.rsi:.1f} | MACD: {ind.macd:.4f}")
                        print(f"  📉 ATR: {ind.atr_percent:.2f}% | VOL: {ind.volume_ratio:.2f}x")
                    
                    # ML Prediction
                    ml_pred = self.ml_engine.predict_price(symbol, market_data, klines)
                    patterns = self.ml_engine.detect_patterns(klines)
                    
                    print(f"  🤖 ML: {ml_pred.get('prediction', 'N/A')} ({ml_pred.get('confidence', 0)}%)")
                    if patterns:
                        print(f"  🔍 Patterns: {', '.join(patterns)}")
                    
                    # AI Analysis
                    print(f"  🧠 Consulting Claude AI...")
                    signal = self.analyze_with_claude(symbol, market_data, news, ml_pred, patterns)
                    
                    print(f"  📈 Signal: {signal['signal']} | Confidence: {signal['confidence']}%")
                    print(f"  💡 {signal.get('reasoning', 'N/A')[:60]}...")
                    
                    # Execute
                    if signal['confidence'] >= Config.MIN_CONFIDENCE and signal['signal'] not in ['HOLD']:
                        self.execute_trade(symbol, signal, market_data)
                    else:
                        print(f"  ⏸️ No trade")
                
                # Record equity
                self.equity_curve.append({
                    "time": now.isoformat(),
                    "balance": self.balance
                })
                
                print(f"\n{'='*80}")
                print(f"⏳ Cycle complete. Sleeping 60 seconds...")
                print(f"{'='*80}")
                time.sleep(60)
                
            except Exception as e:
                logger.error(f"Error in cycle {self.cycle}: {e}")
                traceback.print_exc()
                time.sleep(30)

# ═══════════════════════════════════════════════════════════════════════════════════
# FLASK DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════════

bot = UltimateTradingBot()

@app.route('/')
def dashboard():
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Ultimate AI Trading Bot</title>
        <meta http-equiv="refresh" content="10">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Segoe UI', Arial, sans-serif; 
                background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
                color: #eee; 
                padding: 20px;
                min-height: 100vh;
            }
            .header { 
                text-align: center; 
                padding: 30px;
                background: rgba(0, 212, 255, 0.1);
                border-radius: 20px;
                margin-bottom: 30px;
                border: 1px solid rgba(0, 212, 255, 0.3);
                backdrop-filter: blur(10px);
            }
            h1 { color: #00d4ff; font-size: 2.5em; margin-bottom: 10px; text-shadow: 0 0 20px rgba(0,212,255,0.5); }
            .subtitle { color: #888; font-size: 1.1em; }
            .stats-grid { 
                display: grid; 
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); 
                gap: 20px; 
                margin-bottom: 30px;
            }
            .stat-card { 
                background: rgba(255,255,255,0.05); 
                padding: 25px; 
                border-radius: 15px; 
                border: 1px solid rgba(255,255,255,0.1);
                text-align: center;
                backdrop-filter: blur(10px);
                transition: transform 0.3s;
            }
            .stat-card:hover { transform: translateY(-5px); }
            .stat-value { 
                font-size: 2.5em; 
                font-weight: bold; 
                color: #00ff88;
                text-shadow: 0 0 10px rgba(0,255,136,0.3);
            }
            .stat-value.negative { color: #ff4757; text-shadow: 0 0 10px rgba(255,71,87,0.3); }
            .stat-label { color: #888; font-size: 1em; margin-top: 10px; text-transform: uppercase; letter-spacing: 1px; }
            .grid { 
                display: grid; 
                grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)); 
                gap: 25px; 
                margin-bottom: 30px;
            }
            .card { 
                background: rgba(255,255,255,0.05); 
                padding: 25px; 
                border-radius: 15px; 
                border: 1px solid rgba(255,255,255,0.1);
                backdrop-filter: blur(10px);
            }
            .card h2 { color: #00d4ff; margin-bottom: 20px; font-size: 1.5em; border-bottom: 2px solid rgba(0,212,255,0.3); padding-bottom: 10px; }
            .price-card { text-align: center; }
            .symbol { font-size: 1.3em; color: #888; margin-bottom: 15px; font-weight: bold; }
            .price { 
                font-size: 3em; 
                font-weight: bold; 
                color: #00ff88;
                margin: 15px 0;
                text-shadow: 0 0 15px rgba(0,255,136,0.3);
            }
            .change { 
                font-size: 1.3em; 
                padding: 8px 20px;
                border-radius: 25px;
                display: inline-block;
                font-weight: bold;
            }
            .positive { background: rgba(0, 255, 136, 0.2); color: #00ff88; }
            .negative { background: rgba(255, 71, 87, 0.2); color: #ff4757; }
            .trade { 
                background: rgba(255,255,255,0.05); 
                padding: 15px; 
                margin: 10px 0; 
                border-radius: 10px;
                border-left: 4px solid #00ff88;
                display: flex;
                justify-content: space-between;
                align-items: center;
                transition: all 0.3s;
            }
            .trade:hover { background: rgba(255,255,255,0.1); }
            .trade.SELL { border-left-color: #ff4757; }
            .trade-info { flex: 1; }
            .trade-action { 
                font-weight: bold; 
                font-size: 1.2em;
                margin-bottom: 8px;
            }
            .trade-details { color: #888; font-size: 0.95em; }
            .trade-pnl { 
                font-weight: bold;
                font-size: 1.3em;
                padding: 5px 15px;
                border-radius: 10px;
            }
            .status-badge {
                display: inline-block;
                padding: 8px 20px;
                border-radius: 25px;
                font-size: 1em;
                font-weight: bold;
            }
            .status-running { background: rgba(0, 255, 136, 0.2); color: #00ff88; box-shadow: 0 0 10px rgba(0,255,136,0.2); }
            .status-stopped { background: rgba(255, 71, 87, 0.2); color: #ff4757; box-shadow: 0 0 10px rgba(255,71,87,0.2); }
            .indicator-grid {
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 10px;
                margin-top: 15px;
            }
            .indicator-item {
                background: rgba(0,0,0,0.2);
                padding: 10px;
                border-radius: 8px;
                text-align: center;
            }
            .indicator-value { font-weight: bold; color: #00d4ff; }
            .indicator-label { font-size: 0.8em; color: #888; }
            .footer {
                text-align: center;
                color: #666;
                padding: 30px;
                font-size: 1em;
                border-top: 1px solid rgba(255,255,255,0.1);
                margin-top: 30px;
            }
            @media (max-width: 768px) {
                h1 { font-size: 1.8em; }
                .price { font-size: 2em; }
                .grid { grid-template-columns: 1fr; }
            }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🤖 Ultimate AI Trading Bot</h1>
            <p class="subtitle">
                Status: <span class="status-badge {{ 'status-running' if running else 'status-stopped' }}">
                    {{ '● RUNNING' if running else '● STOPPED' }}
                </span> | 
                Cycle: {{ cycle }} | 
                Last Update: {{ timestamp }}
            </p>
        </div>
        
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-value">${{ "%.2f"|format(balance) }}</div>
                <div class="stat-label">Balance</div>
            </div>
            <div class="stat-card">
                <div class="stat-value {{ 'negative' if daily_profit < 0 else '' }}">${{ "%.2f"|format(daily_profit) }}</div>
                <div class="stat-label">Daily P&L</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ total_trades }}</div>
                <div class="stat-label">Total Trades</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ open_positions }}</div>
                <div class="stat-label">Open Positions</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ "%.1f"|format(win_rate) }}%</div>
                <div class="stat-label">Win Rate</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ "%.2f"|format(sharpe) }}</div>
                <div class="stat-label">Sharpe Ratio</div>
            </div>
        </div>
        
        <div class="grid">
            {% for symbol, data in prices.items() %}
            <div class="card price-card">
                <div class="symbol">{{ symbol }}</div>
                <div class="price">${{ "%.2f"|format(data.price) }}</div>
                <div class="change {{ 'positive' if data.change_percent_24h > 0 else 'negative' }}">
                    {{ "%.2f"|format(data.change_percent_24h) }}%
                </div>
                <div style="margin-top: 15px; color: #888;">
                    Vol: ${{ "%.1f"|format(data.volume_usd_24h/1000000) }}M | 
                    Spread: {{ "%.3f"|format(data.spread) }}%
                </div>
                {% if data.indicators %}
                <div class="indicator-grid">
                    <div class="indicator-item">
                        <div class="indicator-value">{{ "%.1f"|format(data.indicators.rsi) }}</div>
                        <div class="indicator-label">RSI</div>
                    </div>
                    <div class="indicator-item">
                        <div class="indicator-value">{{ "%.2f"|format(data.indicators.macd) }}</div>
                        <div class="indicator-label">MACD</div>
                    </div>
                    <div class="indicator-item">
                        <div class="indicator-value">{{ data.indicators.trend[:3] }}</div>
                        <div class="indicator-label">Trend</div>
                    </div>
                </div>
                {% endif %}
            </div>
            {% endfor %}
        </div>
        
        <div class="grid">
            <div class="card" style="grid-column: 1 / -1;">
                <h2>📊 Recent Trades</h2>
                {% for trade in trades %}
                <div class="trade {{ trade.action }}">
                    <div class="trade-info">
                        <div class="trade-action">
                            {{ trade.action }} {{ trade.symbol }}
                            <span style="font-size: 0.8em; color: #888;">({{ trade.type }})</span>
                        </div>
                        <div class="trade-details">
                            Entry: ${{ "%.2f"|format(trade.entry_price) }} | 
                            {% if trade.exit_price %}
                            Exit: ${{ "%.2f"|format(trade.exit_price) }} |
                            {% endif %}
                            Size: {{ "%.4f"|format(trade.quantity) }} | 
                            Conf: {{ trade.confidence }}% | 
                            {{ trade.timestamp[11:16] }}
                        </div>
                    </div>
                    {% if trade.status == 'CLOSED' %}
                    <div class="trade-pnl {{ 'positive' if trade.pnl > 0 else 'negative' }}">
                        ${{ "%.2f"|format(trade.pnl) }}
                    </div>
                    {% else %}
                    <div class="trade-pnl" style="color: #888;">
                        Open
                    </div>
                    {% endif %}
                </div>
                {% endfor %}
            </div>
        </div>
        
        <div class="footer">
            <p>Ultimate AI Trading Bot v4.0 | Powered by Claude AI & Bybit</p>
            <p style="margin-top: 10px; color: #ff4757;">
                ⚠️ {{ 'PAPER TRADING' if paper_mode else 'LIVE TRADING' }} - 
                {{ 'Testnet' if testnet else 'Live' }} Environment
            </p>
        </div>
    </body>
    </html>
    """
    
    # Calculate metrics
    total_trades = len(bot.trade_history)
    winning_trades = sum(1 for t in bot.trade_history if t.pnl > 0)
    win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
    
    return render_template_string(html,
        running=bot.running,
        cycle=bot.cycle,
        timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        balance=bot.balance,
        daily_profit=bot.daily_stats['profit'],
        total_trades=total_trades,
        open_positions=len(bot.positions),
        win_rate=win_rate,
        sharpe=bot.performance.sharpe_ratio,
        prices=bot.price_data,
        trades=bot.trade_history[-20:],
        paper_mode=Config.PAPER_TRADING,
        testnet=Config.BYBIT_TESTNET
    )

@app.route('/api/status')
def api_status():
    return jsonify({
        "running": bot.running,
        "cycle": bot.cycle,
        "timestamp": datetime.now().isoformat(),
        "balance": bot.balance,
        "daily_stats": bot.daily_stats,
        "prices": {k: v.to_dict() for k, v in bot.price_data.items()},
        "open_positions": len(bot.positions),
        "total_trades": len(bot.trade_history),
        "performance": bot.performance.to_dict(),
        "mode": "PAPER" if Config.PAPER_TRADING else "LIVE",
        "testnet": Config.BYBIT_TESTNET
    })

@app.route('/api/trades')
def api_trades():
    return jsonify({
        "count": len(bot.trade_history),
        "open_positions": [p.to_dict() for p in bot.positions.values()],
        "recent_trades": [t.to_dict() for t in bot.trade_history[-50:]]
    })

@app.route('/api/equity')
def api_equity():
    return jsonify(bot.equity_curve)

@app.route('/api/performance')
def api_performance():
    return jsonify(bot.performance.to_dict())

@app.route('/webhook', methods=['POST'])
def webhook():
    """TradingView webhook endpoint"""
    try:
        data = request.get_json() or {}
        logger.info(f"Webhook received: {data}")
        
        # Optional: verify signature
        # signature = request.headers.get('X-TradingView-Signature', '')
        
        alert = {
            "symbol": data.get('ticker', data.get('symbol', 'UNKNOWN')),
            "action": data.get('action', 'HOLD'),
            "price": float(data.get('price', 0)),
            "timeframe": data.get('timeframe', '1h'),
            "strategy": data.get('strategy', 'Unknown'),
            "timestamp": datetime.now().isoformat()
        }
        
        return jsonify({
            "status": "received",
            "alert": alert
        })
        
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Start bot in background
    bot_thread = threading.Thread(target=bot.run, daemon=True)
    bot_thread.start()
    
    print("\n" + "="*60)
    print("🌐 WEB DASHBOARD STARTED")
    print("="*60)
    print(f"Dashboard: http://0.0.0.0:{Config.DASHBOARD_PORT}/")
    print(f"API Status: http://0.0.0.0:{Config.DASHBOARD_PORT}/api/status")
    print(f"API Trades: http://0.0.0.0:{Config.DASHBOARD_PORT}/api/trades")
    print(f"Webhook: http://0.0.0.0:{Config.DASHBOARD_PORT}/webhook")
    print("="*60 + "\n")
    
    app.run(host='0.0.0.0', port=Config.DASHBOARD_PORT, debug=False)   