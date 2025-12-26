import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database import Database
from src.models import Product
from src.scraper import ScraperFactory
from src.utils import get_platform_from_url, format_currency
from src.config import config

# Page config
st.set_page_config(
    page_title="Price Tracker Dashboard",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded",  # Starts expanded
    menu_items=None
)

# === Completely Remove Streamlit Branding & Ads ===
hide_streamlit_style = """
<style>
    /* Hide main menu, footer, and header */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Hide deployment button and other ads */
    .stAppDeployButton {display: none !important;}
    .css-1d391kg {display: none !important;}
    
    /* Ensure sidebar toggle (hamburger) is always visible and functional */
    section[data-testid="stSidebar"] > div:first-child {
        padding-top: 1rem;
    }
    /* Prevent sidebar from disappearing completely */
    [data-testid="collapsedControl"] {
        display: block !important;
    }
</style>
"""
st.markdown(hide_streamlit_style, unsafe_allow_html=True)

# Initialize components
@st.cache_resource
def init_components():
    db = Database(config.database_path)
    scraper_config = config.get('scraper') or {}
    scraper_factory = ScraperFactory(scraper_config)
    return db, scraper_factory

db, scraper_factory = init_components()

# Custom CSS for better look
st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        margin-bottom: 2rem;
        color: #1e3d59;
    }
    .price-drop { color: #28a745; font-weight: bold; }
    .price-increase { color: #dc3545; font-weight: bold; }
    </style>
""", unsafe_allow_html=True)

# Main Header
st.markdown('<div class="main-header">🛍️ Product Price Tracker</div>', unsafe_allow_html=True)

# === Sidebar (Now Stable & Always Accessible) ===
with st.sidebar:
    st.image("https://via.placeholder.com/150x50.png?text=Price+Tracker", use_column_width=True)
    st.header("Navigation")
    
    page = st.radio(
        "Go to",
        ["📊 Dashboard", "📦 Products", "➕ Add Product", "⚙️ Settings"],
        label_visibility="collapsed"
    )
    
    st.divider()
    
    # Stats
    stats = db.get_statistics()
    st.metric("Active Products", stats['active_products'])
    st.metric("Total Products", stats['total_products'])
    st.metric("Price Records", stats['price_records'])

    st.divider()
    st.caption("Created by **Abhishek**")

# === Main Content ===
if page == "📊 Dashboard":
    st.header("Dashboard Overview")
    
    products = db.get_all_products(active_only=True)
    
    if not products:
        st.info("No products tracked yet. Add a product to get started!")
    else:
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Tracked Products", len(products))
        with col2:
            priced = len([p for p in products if p.current_price])
            st.metric("With Price", priced)
        with col3:
            targeted = len([p for p in products if p.target_price])
            st.metric("With Target", targeted)
        with col4:
            deals = len([p for p in products if p.current_price and p.target_price and p.current_price <= p.target_price])
            st.metric("Below Target", deals, delta=f"{deals} deals!" if deals > 0 else None)

        st.divider()
        st.subheader("Recent Price Changes")
        
        changes = []
        for p in products:
            hist = db.get_price_history(p.id, limit=2)
            if len(hist) >= 2:
                old, new = hist[-2].price, hist[-1].price
                pct = ((new - old) / old) * 100
                changes.append({
                    'Product': p.name[:40] + ("..." if len(p.name) > 40 else ""),
                    'Current': format_currency(new),
                    'Change': f"{pct:+.2f}%"
                })
        
        if changes:
            df = pd.DataFrame(changes)
            def color_change(val):
                if '%' in val:
                    return 'color: green; font-weight: bold' if val.startswith('-') else 'color: red; font-weight: bold'
                return ''
            st.dataframe(df.style.map(color_change, subset=['Change']), width='stretch', hide_index=True)
        else:
            st.info("Run a few price checks to see changes.")

        st.divider()
        st.subheader("Price Trend")
        selected = st.selectbox("Select product", options=[p.id for p in products],
                                format_func=lambda x: next(p.name for p in products if p.id == x))
        
        history = db.get_price_history(selected, limit=50)
        if len(history) > 1:
            df_hist = pd.DataFrame([{'Date': h.timestamp, 'Price': h.price} for h in history])
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=df_hist['Date'], y=df_hist['Price'], mode='lines+markers', name='Price'))
            product = next(p for p in products if p.id == selected)
            if product.target_price:
                fig.add_hline(y=product.target_price, line_dash="dash", line_color="red", annotation_text="Target")
            fig.update_layout(title=f"Price History: {product.name[:50]}", template="plotly_white", height=400)
            st.plotly_chart(fig, width='stretch')

elif page == "📦 Products":
    st.header("Manage Products")
    products = db.get_all_products(active_only=False)
    if not products:
        st.info("No products yet.")
    else:
        for p in products:
            with st.expander(f"{'✅' if p.active else '❌'} {p.name}"):
                col1, col2 = st.columns([3,1])
                with col1:
                    st.write(f"**Platform:** {p.platform.title()}")
                    st.write(f"**URL:** {p.url}")
                    st.write(f"**Current:** {format_currency(p.current_price) or 'N/A'}")
                    st.write(f"**Target:** {format_currency(p.target_price) or 'Not set'}")
                    st.write(f"**Last Checked:** {p.last_checked or 'Never'}")
                with col2:
                    if st.button("Check Now", key=f"chk_{p.id}"):
                        with st.spinner("Scraping..."):
                            res = scraper_factory.scrape_url(str(p.url))
                            st.write(f"Price: {format_currency(res.price) if res.success else 'Failed'}")
                    if st.button("Delete", key=f"del_{p.id}"):
                        db.delete_product(p.id)
                        st.success("Deleted!")
                        st.rerun()

elif page == "➕ Add Product":
    st.header("Add New Product")
    with st.form("add_form"):
        url = st.text_input("Product URL*", placeholder="https://www.amazon.in/...")
        name = st.text_input("Name (optional)")
        target = st.number_input("Target Price (optional)", min_value=0.0, step=100.0)
        submit = st.form_submit_button("Add Product")
        if submit:
            if not url:
                st.error("URL required")
            else:
                try:
                    if db.get_product_by_url(url):
                        st.error("Already tracked!")
                    else:
                        platform = get_platform_from_url(url)
                        auto_name = name
                        if not name:
                            with st.spinner("Fetching name..."):
                                res = scraper_factory.scrape_url(url)
                                auto_name = res.name or "Unknown"
                        prod = Product(name=auto_name or name, url=url, platform=platform, target_price=target or None)
                        pid = db.add_product(prod)
                        st.success(f"Added! ID: {pid}")
                        with st.spinner("Checking price..."):
                            res = scraper_factory.scrape_url(url)
                            if res.success:
                                st.info(f"Current: {format_currency(res.price)}")
                except Exception as e:
                    st.error(f"Error: {e}")

elif page == "⚙️ Settings":
    st.header("Settings")
    st.info("Edit `config.yaml` for scheduler, alerts, and notifications.")
    col1, col2 = st.columns(2)
    with col1:
        st.write("**Scheduler**")
        st.write(f"Check every {config.get('scheduler.check_interval_hours', 6)} hours")
    with col2:
        st.write("**Notifications**")
        st.write(f"Email: {'✅' if config.email_enabled else '❌'}")
        st.write(f"Telegram: {'✅' if config.telegram_enabled else '❌'}")
        st.write(f"Pushbullet: {'✅' if config.pushbullet_enabled else '❌'}")

# === Custom Footer - Your Branding Only ===
st.markdown("---")
st.markdown(
    """
    <div style="text-align: center; padding: 2rem; color: #666;">
        <p style="font-size: 1.2rem; margin: 0.5rem 0;"><strong>Product Price Tracker v1.0.0</strong></p>
        <p style="margin: 0.5rem 0;">Created by <strong>Abhishek</strong></p>
        <p style="font-size: 0.9rem; margin: 0.5rem 0;">
            Powered by Python • Playwright • Streamlit • SQLAlchemy
        </p>
    </div>
    """,
    unsafe_allow_html=True
)