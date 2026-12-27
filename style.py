from html import escape

import streamlit as st

# CSS controls the look: cards, menu, buttons and phone spacing
CSS = """
<style>
.cards {display: grid; gap: 12px; margin-bottom: 1rem;
        grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));}
.card {background: linear-gradient(135deg, #10254D, #0A1530);
       border: 1px solid #1B3566; border-radius: 16px; padding: 16px;}
.card span {color: #9DB0D0; font-size: 0.85rem;}
.card b {display: block; color: #F2F6FF; font-size: 1.5rem;}
[data-testid="stSidebar"] [role="radiogroup"] label {
    width: 100%; padding: 10px; border-radius: 10px;}
[data-testid="stSidebar"] label:has(input:checked) {background: #1677FF;}
.stButton button {border-radius: 10px; min-height: 44px;}
@media (max-width: 640px) {
    .block-container {padding-left: 1rem; padding-right: 1rem;}
    h1 {font-size: 1.7rem;}
}
</style>
"""


def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)


def stat_cards(cards):
    """Show a list of (label, value) tuples as cards."""
    html = "".join(
        f'<div class="card"><span>{escape(label)}</span>'
        f"<b>{escape(str(value))}</b></div>"
        for label, value in cards
    )
    st.markdown(f'<div class="cards">{html}</div>', unsafe_allow_html=True)