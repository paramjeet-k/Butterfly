"""
calculators/pnl.py
Handles position tracking, profit/loss calculations, and target tracking.
"""

from dataclasses import dataclass
from typing import Optional
from utils.constants import TICK_SIZE, TICK_VALUE_USD

@dataclass
class Position:
    """Represents an active trade position on a Butterfly spread."""
    butterfly_name: str
    side: str  # "Buy" or "Sell"
    quantity: int
    entry_price: float
    target_value: Optional[float] = None
    target_type: Optional[str] = None  # "Ticks" or "Price"

    def current_profit_ticks(self, current_price: float) -> int:
        """Calculates the current profit in ticks based on position side."""
        diff = current_price - self.entry_price
        if self.side == "Sell":
            diff = -diff
            
        # Use round() to avoid floating point division issues
        return int(round(diff / TICK_SIZE))

    def current_profit_usd(self, current_price: float) -> float:
        """Calculates the current profit in USD."""
        ticks = self.current_profit_ticks(current_price)
        return round(ticks * TICK_VALUE_USD * self.quantity, 2)

    def remaining_to_target_ticks(self, current_price: float) -> Optional[int]:
        """Calculates how many ticks remain until the profit target is hit."""
        if not self.target_value or not self.target_type:
            return None

        current_ticks = self.current_profit_ticks(current_price)

        if self.target_type == "Ticks":
            return int(self.target_value) - current_ticks
            
        elif self.target_type == "Price":
            # Convert target price difference to ticks
            diff = self.target_value - self.entry_price
            if self.side == "Sell":
                diff = self.entry_price - self.target_value
                
            target_ticks = int(round(diff / TICK_SIZE))
            return target_ticks - current_ticks
            
        return None
