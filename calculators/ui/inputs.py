"""
ui/inputs.py
Streamlit UI components for manipulating outrights and calendar spreads.
"""

import streamlit as st
from utils.constants import TICK_SIZE

def render_outrights_panel():
    """Renders the outright price controls."""
    st.subheader("Outrights")
    
    for name, outright in st.session_state.outrights.items():
        col1, col2, col3, col4 = st.columns([3, 1, 3, 1])
        
        with col1:
            st.markdown(f"**{name}**")
            
        with col2:
            if st.button("➖", key=f"minus_{name}", help="Minus one tick"):
                outright.change_price(-1, TICK_SIZE)
                
        with col3:
            # Format to exactly 3 decimal places
            st.code(f"{outright.price:.3f}")
            
        with col4:
            if st.button("➕", key=f"plus_{name}", help="Plus one tick"):
                outright.change_price(1, TICK_SIZE)


def render_spreads_panel():
    """Renders the calendar spread pricing and override controls."""
    st.subheader("Calendar Spreads")
    
    for name, spread in st.session_state.spreads.items():
        with st.expander(f"{name} | Auto: {spread.calculated_price:.3f}"):
            # Provide an input for manual override
            override_val = st.number_input(
                "Manual Override",
                value=float(spread.calculated_price),
                step=TICK_SIZE,
                format="%.3f",
                key=f"override_{name}"
            )
            
            # If the user explicitly changes the input from the auto-calculated value, set it
            if override_val != spread.calculated_price:
                spread.manual_price = round(override_val, 3)
            else:
                spread.manual_price = None  # Revert to automatic
