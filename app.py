import streamlit as st
import networkx as nx
import json
import matplotlib.pyplot as plt

# ==========================================
# 1. SETUP & CONFIGURATION
# ==========================================
st.set_page_config(page_title="ShopAI Assistant", layout="wide", page_icon="🛍️")

# Load Custom CSS
def load_css():
    try:
        with open('style.css') as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)
    except FileNotFoundError:
        pass

load_css()

# --- INITIALIZE SESSION STATE ---
# 1. Cart
if 'cart' not in st.session_state:
    st.session_state.cart = {}

# 2. Search Results (Fixing the disappearance issue)
if 'search_results' not in st.session_state:
    st.session_state.search_results = []
    st.session_state.search_status = ""

# ==========================================
# 2. KNOWLEDGE GRAPH BACKEND (LOGIC LAYER)
# ==========================================
class ProductKG:
    def __init__(self, data_file):
        self.graph = nx.Graph()
        self.load_data(data_file)

    def load_data(self, data_file):
        try:
            with open(data_file, 'r') as f:
                data = json.load(f)
            
            for p in data['products']:
                # Product Nodes
                self.graph.add_node(p['name'], type='product', 
                                    price=p['price'], 
                                    stock=p['stock'], 
                                    tags=set(p['tags']),
                                    id=p['id'])
                
                # Category Nodes & Edges
                self.graph.add_node(p['category'], type='category')
                self.graph.add_edge(p['name'], p['category'], relation='IS_A')
                
                # Brand Nodes & Edges
                self.graph.add_node(p['brand'], type='brand')
                self.graph.add_edge(p['name'], p['brand'], relation='HAS_BRAND')
                
        except FileNotFoundError:
            st.error("❌ Data file not found. Please ensure 'products_data.json' exists.")
            st.stop()

    def find_substitutes(self, product_name, max_price, required_tags, preferred_brand=None):
        if product_name not in self.graph:
            return [], f"Product '{product_name}' not found in the database."

        target_node = self.graph.nodes[product_name]
        
        # Get category and brand for the target product
        neighbors = list(self.graph.neighbors(product_name))
        category_node = next((n for n in neighbors if self.graph.nodes[n]['type'] == 'category'), None)
        target_brand_node = next((n for n in neighbors if self.graph.nodes[n]['type'] == 'brand'), None)
        
        if not category_node:
            return [], "Category data missing for the product."

        # Get all products in the same category
        potential_subs = [n for n in self.graph.neighbors(category_node) 
                         if n != product_name and self.graph.nodes[n].get('type') == 'product']
        
        candidates = []
        
        for sub_name in potential_subs:
            sub_node = self.graph.nodes[sub_name]
            
            # Skip if out of stock or over budget
            if sub_node['stock'] <= 0:
                continue
                
            if sub_node['price'] > max_price:
                continue
                
            # Check if all required tags are present
            if required_tags and not all(tag in sub_node['tags'] for tag in required_tags):
                continue
                
            # Calculate score
            score = 50  # Base score
            
            # Brand scoring
            sub_brand = next((n for n in self.graph.neighbors(sub_name) 
                             if self.graph.nodes[n]['type'] == 'brand'), None)
            
            reasons = [f"📂 {category_node}"]
            
            if preferred_brand and sub_brand == preferred_brand:
                score += 30
                reasons.append("⭐ Preferred Brand")
            elif sub_brand == target_brand_node:
                score += 15
                reasons.append("🏷️ Same Brand")
            else:
                reasons.append(f"🏢 {sub_brand}")
                
            # Price scoring
            if sub_node['price'] < target_node['price']:
                score += 10
                reasons.append(f"💰 Save ₹{target_node['price'] - sub_node['price']}")
                
            if required_tags:
                reasons.append("🎯 Specs Match")
                
            candidates.append({
                'name': sub_name,
                'price': sub_node['price'],
                'brand': sub_brand,
                'score': score,
                'explanation': " • ".join(reasons)
            })
            
        # Sort by score (descending) and price (ascending)
        candidates.sort(key=lambda x: (-x['score'], x['price']))
        
        return candidates[:3], "Substitutes Found" if candidates else "No substitutes found within the given constraints"

# ==========================================
# 3. UI RENDERING
# ==========================================

# Initialize Logic
@st.cache_resource
def get_kg():
    return ProductKG('products_data.json')

kg = get_kg()

# --- SIDEBAR: CART & FILTERS ---
with st.sidebar:
    st.header("🛒 Your Cart")
    
    # ---------------- CART LOGIC ----------------
    if st.session_state.cart:
        total_val = 0
        cart_items = []
        
        # Calculate total and prepare cart items
        for product_name, qty in st.session_state.cart.items():
            if product_name in kg.graph:
                price = kg.graph.nodes[product_name]['price']
                total_val += price * qty
                cart_items.append((product_name, qty, price))
        
        # Display cart items
        for name, qty, price in cart_items:
            col1, col2, col3, col4 = st.columns([3,1,1,1])
            with col1:
                st.markdown(f"""
                <div style="background:#111; padding:10px; border-radius:5px; margin-bottom:5px; border:1px solid #333;">
                    <div style="color:white; font-weight:bold;">{name}</div>
                    <div style="color:#aaa; font-size:0.8em;">₹{price} each</div>
                </div>
                """, unsafe_allow_html=True)
            
            # Quantity adjustment buttons
            with col2:
                if st.button(" - ", key=f"dec_{name}"):
                    if st.session_state.cart[name] > 1:
                        st.session_state.cart[name] -= 1
                    else:
                        del st.session_state.cart[name]
                    st.rerun()
            
            with col3:
                st.markdown(f"<div style='text-align: center; padding: 8px;'>{qty}</div>", unsafe_allow_html=True)
            
            with col4:
                if st.button(" + ", key=f"inc_{name}"):
                    st.session_state.cart[name] += 1
                    st.rerun()
        
        st.markdown(f"### Total: ₹{total_val}")
        if st.button("Proceed to Checkout"):
            st.success("Order Placed! (Demo)")
            st.session_state.cart = {}
            st.rerun()
    else:
        st.info("Cart is empty.")
    # --------------------------------------------

    st.markdown("---")
    st.header("🔍 Search Filters")
    
    # Filter Logic
    all_products = [n for n, d in kg.graph.nodes(data=True) if d.get('type') == 'product']
    selected_product = st.selectbox("I am looking for:", all_products)
    
    # Dynamic Defaults based on selection
    curr_node = kg.graph.nodes[selected_product]
    default_price = int(curr_node['price'] * 1.5) # Default to 1.5x price
    
    max_price = st.number_input("Max Budget (₹)", min_value=0, value=default_price)
    
    all_tags = set()
    for n, d in kg.graph.nodes(data=True):
        if d.get('type') == 'product': all_tags.update(d['tags'])
    
    selected_tags = st.multiselect("Must have features:", list(all_tags))
    
    all_brands = [n for n, d in kg.graph.nodes(data=True) if d.get('type') == 'brand']
    pref_brand = st.selectbox("Preferred Brand:", ["No Preference"] + all_brands)
    real_pref_brand = None if pref_brand == "No Preference" else pref_brand

# --- MAIN CONTENT ---
st.title("🛍️ FindingFresh")
st.info("""Findingfresh is a smart retail assistant that instantly suggests relevant alternatives when a specific product is out of stock to prevent lost sales.

Powered by a Knowledge Graph, it finds substitutes based on matching categories, brands, and price limits with explainable recommendations.""")

# Add custom CSS for search results
st.markdown("""
<style>
.search-container {
    margin: 20px 0;
}
.product-card {
    padding: 15px;
    border-radius: 8px;
    margin: 10px 0;
    background-color: #1e1e1e;
    border: 1px solid #333;
}
.in-stock {
    color: #6bff6b;
    font-weight: bold;
}
.out-of-stock {
    color: #ff6b6b;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

# Search bar
st.markdown("### 🔍 Search Products")
search_query = st.text_input("", 
    placeholder="Search for products (e.g., Milk, Chips, Soda)...",
    label_visibility="collapsed",
    key="search_query"
)

# Show search results or default message
if search_query:
    st.markdown("### Search Results")
    
    # Search in product names, brands, and tags
    matching_products = []
    for node, data in kg.graph.nodes(data=True):
        if data.get('type') == 'product':
            node_lower = node.lower()
            query = search_query.lower()
            brand = next((n for n in kg.graph.neighbors(node) 
                        if kg.graph.nodes[n].get('type') == 'brand'), "").lower()
            
            # Check if search term is in product name, brand, or tags
            if (query in node_lower or 
                query in brand or
                any(query in tag.lower() for tag in data.get('tags', []))):
                matching_products.append((node, data, brand.capitalize() if brand else "Unknown Brand"))
    
    if matching_products:
        st.success(f"Found {len(matching_products)} matching product(s)")
        for product_name, product_data, brand in matching_products:
            with st.expander(f"{product_name} - ₹{product_data['price']}", expanded=False):
                st.markdown(f"""
                <div class="product-card">
                    <div><strong>Brand:</strong> {brand}</div>
                    <div><strong>Status:</strong> <span class="{"in-stock" if product_data['stock'] > 0 else "out-of-stock"}">
                        {"In Stock" if product_data['stock'] > 0 else "Out of Stock"}</span></div>
                    <div><strong>Tags:</strong> {', '.join(product_data['tags'])}</div>
                </div>
                """, unsafe_allow_html=True)
                
                if product_data['stock'] > 0:
                    if st.button(f"Add to Cart - {product_name}", key=f"add_{product_name}"):
                        if product_name in st.session_state.cart:
                            st.session_state.cart[product_name] += 1
                        else:
                            st.session_state.cart[product_name] = 1
                        st.success(f"Added {product_name} to cart!")
                        st.rerun()
                else:
                    st.warning("This item is currently out of stock")
    else:
        st.warning("""
        We couldn't find any products matching your search. Here are some suggestions:
        - Check for typos in your search
        - Try different keywords
        - Check back in a few days as we update our inventory regularly
        """)
else:
    # Show empty state with search instructions
    st.info("🔍 Enter a product name in the search bar above to get started")