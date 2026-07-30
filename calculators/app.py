"""
Butterfly Trading Workstation - Single File Version
Australian ASX 90-Day Bank Bill Interest Rate (IR) Futures
"""

import streamlit as st
import numpy as np
from dataclasses import dataclass
from typing import Optional

# ==========================================
# CONSTANTS & CONFIGURATION
# ==========================================
TICK_SIZE = 0.01
TICK_VALUE_USD = 16.90

CONTRACTS = [
    "IR Sep26",
    "IR Dec26",
    "IR Mar27",
    "IR Jun27"
]

CALENDAR_SPREADS = [
    ("IR Sep26", "IR Dec26"),
    ("IR Dec26", "IR Mar27"),
    ("IR Mar27", "IR Jun27"),
    ("IR Sep26", "IR Mar27"),
    ("IR Dec26", "IR Jun27")
]

BUTTERFLIES = [
    {
        "name": "Sep-Dec-Mar",
        "front": "IR Sep26",
        "middle": "IR Dec26",
        "back": "IR Mar27"
    },
    {
        "name": "Dec-Mar-Jun",
        "front": "IR Dec26",
        "middle": "IR Mar27",
        "back": "IR Jun27"
    }
]

DEFAULT_PRICE = 95.540

# ==========================================
# CALCULATION ENGINE
# ==========================================
@dataclass
class Outright:
    name: str
    price: float

    def change_price(self, ticks: int, tick_size: float = 0.01) -> None:
        self.price = round(self.price + (ticks * tick_size), 3)

@dataclass
class CalendarSpread:
    name: str
    front: Outright
    back: Outright
    manual_price: Optional[float] = None

    @property
    def calculated_price(self) -> float:
        return round(self.front.price - self.back.price, 3)

    @property
    def current_price(self) -> float:
        if self.manual_price is not None:
            return round(self.manual_price, 3)
        return self.calculated_price

@dataclass
class Butterfly:
    name: str
    front: Outright
    middle: Outright
    back: Outright
    front_spread: CalendarSpread
    back_spread: CalendarSpread

    def calc_from_outrights(self) -> float:
        price = self.front.price - (2 * self.middle.price) + self.back.price
        return round(price, 3)

    def calc_from_spreads(self) -> float:
        price = self.front_spread.current_price - self.back_spread.current_price
        return round(price, 3)

    def pricing_difference(self) -> float:
        return round(abs(self.calc_from_outrights() - self.calc_from_spreads()), 3)

    def is_verified(self) -> bool:
        return np.isclose(self.pricing_difference(), 0.0, atol=1e-4)

    def get_market_state(self) -> dict:
        return {
            "name": self.name,
            "outright_price": self.calc_from_outrights(),
            "spread_price": self.calc_from_spreads(),
            "verified": self.is_verified(),
            "mismatch_amount": self.pricing_difference()
        }

@dataclass
class Position:
    butterfly_name: str
    side: str
    quantity: int
    entry_price: float
    target_value: Optional[float] = None
    target_type: Optional[str] = None

    def current_profit_ticks(self, current_price: float) -> int:
        diff = current_price - self.entry_price
        if self.side == "Sell":
            diff = -diff
        return int(round(diff / TICK_SIZE))

    def current_profit_usd(self, current_price: float) -> float:
        ticks = self.current_profit_ticks(current_price)
        return round(ticks * TICK_VALUE_USD * self.quantity, 2)

    def remaining_to_target_ticks(self, current_price: float) -> Optional[int]:
        if not self.target_value or not self.target_type:
            return None
        current_ticks = self.current_profit_ticks(current_price)
        if self.target_type == "Ticks":
            return int(self.target_value) - current_ticks
        elif self.target_type == "Price":
            diff = self.target_value - self.entry_price
            if self.side == "Sell":
                diff = self.entry_price - self.target_value
            target_ticks = int(round(diff / TICK_SIZE))
            return target_ticks - current_ticks
        return None

# ==========================================
# USER INTERFACE COMPONENTS
# ==========================================
def render_outrights_panel():
    st.subheader("Outrights")
    for name, outright in st.session_state.outrights.items():
        col1, col2, col3, col4 = st.columns([3, 1, 3, 1])
        with col1:
            st.markdown(f"**{name}**")
        with col2:
            if st.button("➖", key=f"minus_{name}", help="Minus one tick"):
                outright.change_price(-1, TICK_SIZE)
        with col3:
            st.code(f"{outright.price:.3f}")
        with col4:
            if st.button("➕", key=f"plus_{name}", help="Plus one tick"):
                outright.change_price(1, TICK_SIZE)

def render_spreads_panel():
    st.subheader("Calendar Spreads")
    for name, spread in st.session_state.spreads.items():
        with st.expander(f"{name} | Auto: {spread.calculated_price:.3f}"):
            override_val = st.number_input(
                "Manual Override",
                value=float(spread.calculated_price),
                step=TICK_SIZE,
                format="%.3f",
                key=f"override_{name}"
            )
            if override_val != spread.calculated_price:
                spread.manual_price = round(override_val, 3)
            else:
                spread.manual_price = None

def render_butterflies_panel():
    st.subheader("Butterflies")
    for name, butterfly in st.session_state.butterflies.items():
        state = butterfly.get_market_state()
        with st.container():
            st.markdown(f"**{name}**")
            col1, col2 = st.columns(2)
            col1.metric("Method 1 (Outrights)", f"{state['outright_price']:.3f}")
            col2.metric("Method 2 (Spreads)", f"{state['spread_price']:.3f}")
            
            if not state['verified']:
                st.error(f"Mismatch Detected: {state['mismatch_amount']:.3f}")
            else:
                st.success("Pricing Verified")
            st.divider()

# ==========================================
# MAIN APPLICATION LOGIC
# ==========================================
def init_session_state():
    if "initialized" not in st.session_state:
        st.session_state.outrights = {
            name: Outright(name=name, price=DEFAULT_PRICE)
            for name in CONTRACTS
        }
        st.session_state.spreads = {}
        for front_name, back_name in CALENDAR_SPREADS:
            spread_name = f"{front_name.split(' ')[1]}-{back_name.split(' ')[1]}"
            st.session_state.spreads[spread_name] = CalendarSpread(
                name=spread_name,
                front=st.session_state.outrights[front_name],
                back=st.session_state.outrights[back_name]
            )
        st.session_state.butterflies = {}
        for b_config in BUTTERFLIES:
            b_name = b_config["name"]
            front_spread_name = f"{b_config['front'].split(' ')[1]}-{b_config['middle'].split(' ')[1]}"
            back_spread_name = f"{b_config['middle'].split(' ')[1]}-{b_config['back'].split(' ')[1]}"
            
            st.session_state.butterflies[b_name] = Butterfly(
                name=b_name,
                front=st.session_state.outrights[b_config['front']],
                middle=st.session_state.outrights[b_config['middle']],
                back=st.session_state.outrights[b_config['back']],
                front_spread=st.session_state.spreads[front_spread_name],
                back_spread=st.session_state.spreads[back_spread_name]
            )
        st.session_state.active_position = None
        st.session_state.initialized = True

def main():
    st.set_page_config(
        page_title="Butterfly Workstation",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.title("🦋 Butterfly Trading Workstation")
    st.markdown("Australian ASX 90-Day Bank Bill Interest Rate (IR) Futures")
    st.divider()

    init_session_state()

    col_outrights, col_spreads, col_butterflies = st.columns(3)

    with col_outrights:
        render_outrights_panel()

    with col_spreads:
        render_spreads_panel()

    with col_butterflies:
        render_butterflies_panel()
        
    st.divider()
    st.info("Phase 2: Position Builder, Scenario Simulator, and Heatmap components will be appended here.")

if __name__ == "__main__":
    main()
