# Shopkeeper Product Substitution Assistant

A Streamlit web application backed by a Knowledge Graph to suggest product substitutes based on logical rules (Category, Brand, Price, Attributes) without using Machine Learning.

## 🚀 Features
- **Knowledge Graph Backend:** Uses `NetworkX` to model Products, Categories, and Brands.
- **Rule-Based Reasoning:** No "black box" AI. Explanations are derived from graph traversal paths.
- **Smart Filters:** Handles Max Price, In-Stock status, and Attribute Tags.
- **Interactive Visualization:** Displays the graph connections for the selected product.

## 🛠 Installation
1. Clone the repository:
   ```bash
   git clone <your-repository-url>
   cd shopkeeper-assistant
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the application:
   ```bash
   streamlit run app.py
   ```

## 🧠 Knowledge Graph Design

### Nodes & Edges
- **Nodes:**
  - `Product` (Attributes: price, stock, tags)
  - `Category` 
  - `Brand` 

- **Edges:**
  - `IS_A`: Connects Product to Category
  - `HAS_BRAND`: Connects Product to Brand

### Search Algorithm
1. **Locate** the requested product
2. **Expand** to find its category
3. **Generate** candidate products from the same category
4. **Filter** based on stock, price, and tags
5. **Score** and rank results
6. **Explain** the reasoning behind each suggestion

## 📂 Project Structure
- `app.py`: Main application logic (UI + Graph Search)
- `products_data.json`: Sample product database
- `requirements.txt`: Python dependencies

## 📝 Usage
1. Select a product from the dropdown
2. Set your maximum budget
3. (Optional) Add required tags and preferred brand
4. Click "Find Alternatives" to see suggestions

## 📊 Visualization
- **Red Node**: Requested product
- **Orange Node**: Category
- **Blue Node**: Brand
- **Green Nodes**: Suggested alternatives
