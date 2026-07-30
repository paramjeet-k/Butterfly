"""
app.py
Main entry point for the Butterfly Trading Workstation.
"""

import streamlit as st
from utils.constants import (
    CONTRACTS, CALENDAR_SPREADS, BUTTERFLIES, DEFAULT_PRICE
)
from calculators.butterfly import Outright, CalendarSpread, Butterfly
from ui.inputs import render_outrights_panel, render_spreads_panel


def init_session_state():
    """Initializes the trading engine objects in session state."""
    if "initialized" not in st.session_state:
        # 1. Initialize Outrights
        st.session_state.outrights = {
            name: Outright(name=name, price=DEFAULT_PRICE)
            for name in CONTRACTS
        }

        # 2. Initialize Calendar Spreads (linking outright references)
        st.session_state.spreads = {}
        for front_name, back_name in CALENDAR_SPREADS:
            spread_name = f"{front_name.split(' ')[1]}-{back_name.split(' ')[1]}"
            st.session_state.spreads[spread_name] = CalendarSpread(
                name=spread_name,
                front=st.session_state.outrights[front_name],
                back=st.session_state.outrights[back_name]
            )

        # 3. Initialize Butterflies (linking outright and spread references)
        st.session_state.butterflies = {}
        for b_config in BUTTERFLIES:
            b_name = b_config["name"]
            
            # Reconstruct spread names matching the initialization above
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


def render_butterflies_panel():
    """Renders the right panel showing current butterfly pricing and verification."""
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


def main():
    st.set_page_config(
        page_title="Butterfly Workstation",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.title("🦋 Butterfly Trading Workstation")
    st.markdown("Australian ASX 90-Day Bank Bill Interest Rate (IR) Futures")
    st.divider()

    # Bootstrap the engine
    init_session_state()

    # Dashboard Layout: 3 Columns
    col_outrights, col_spreads, col_butterflies = st.columns(3)

    with col_outrights:
        render_outrights_panel()

    with col_spreads:
        render_spreads_panel()

    with col_butterflies:
        render_butterflies_panel()
        
    st.divider()
    
    st.info("Position Builder, Scenario Simulator, and Heatmap components will be rendered here.")

if __name__ == "__main__":
    main()
