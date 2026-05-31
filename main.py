import sys
import pandas as pd
from sqlalchemy import create_engine, text
import re
from datetime import datetime
import logging


DB_HOST     = "127.0.0.1"
DB_PORT     = 3306
DB_USER     = "root"
DB_PASSWORD = "root1234"
DB_NAME     = "superstore"
CSV_PATH    = "/Users/ahmededrik/Desktop/ETL Pipeline Project/sample_-_superstore.csv"
CSV_OUTPUT  = "/Users/ahmededrik/Desktop/ETL Pipeline Project/Superstore_clean.csv"
df = pd.read_csv(CSV_PATH)

df_snakecase = pd.DataFrame(columns=[
     "Row ID",
     "Order ID",
    "Order Date",
    "Ship Date",
    "Ship Mode",
    "Customer ID",
    "Customer Name",
    "Segment",
    "Country/Region",
    "City",
    "State/Province",
    "Postal Code",
    "Region",
    "Product ID",
    "Category",
    "Sub-Category",
    "Product Name",
    "Sales",
    "Quantity",
    "Discount",
    "Profit"
])



print(f" CSV loaded. {len(df):,} rows × {len(df.columns)} columns")



print("\n[1] Connecting to MySQL to create database...")
try:
    temp_engine = create_engine(
        f"mysql+mysqlconnector://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}"
    )
    with temp_engine.connect() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}"))
        conn.commit()
    print(f"    ✓  Database '{DB_NAME}' is ready.")
except Exception as e:
    print(f"    ✗  Could not connect: {e}")
    sys.exit(1)

print("\n[2] Connecting to 'superstore' database...")
try:
    engine = create_engine(
        f"mysql+mysqlconnector://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
    with engine.connect() as conn:
        result = conn.execute(text("SELECT VERSION()"))
        version = result.fetchone()[0]
    print(f"    ✓  Connected. MySQL version: {version}")
except Exception as e:
    print(f"    ✗  Failed: {e}")
    sys.exit(1)

print("\n[3] Loading Superstore CSV...")
try:
    df = pd.read_csv(CSV_PATH)
    print(f"    ✓  CSV loaded. Shape: {df.shape}")
    print(f"    ✓  Columns: {list(df.columns)}")
except FileNotFoundError:
    print(f"    ✗  CSV not found at: {CSV_PATH}")
    sys.exit(1)

print("\n[4] Writing 5 test rows to MySQL...")
try:
    df.to_sql("raw_test", con=engine, if_exists="replace", index=False)
    print("    ✓  Test rows written successfully.")
except Exception as e:
    print(f"    ✗  Write failed: {e}")
    sys.exit(1)

print("\n[5] Reading back from MySQL...")
try:
    with engine.connect() as conn:
        result = conn.execute(text("SELECT `Order ID`, `Customer Name`, Sales FROM raw_test"))
        rows = result.fetchall()
    print("    ✓  Read back OK. Sample rows:")
    print(f"\n    {'Order ID':<22} {'Customer Name':<20} {'Sales':>8}")
    print("    " + "-" * 52)
    for row in rows:
        print(f"    {row[0]:<22} {row[1]:<20} {row[2]:>8.2f}")
except Exception as e:
    print(f"    ✗  Read failed: {e}")
    sys.exit(1)





type_map = {
    "Row ID": ("int64", "int - OK"),
    "Order ID": ("object", "str - OK"),
    "Order Date": ("object", "Datetime - Need Converstion"),
    "Ship Date": ("object", "Datetime - Need Converstion"),
    "Ship Mode": ("object", "str - OK"),
    "Customer ID": ("object", "str - OK"),
    "Customer Name": ("object", "str - OK"),
    "Segment": ("object", "str - OK"),
    "Country/Region": ("object", "str - OK"),
    "City": ("object", "str - OK"),
    "State/Province": ("object", "str - OK"),
    "Postal Code": ("object", "str - Has leading zero"),
    "Region": ("object", "str - OK"),
    "Product ID": ("object", "str - OK"),
    "Category": ("object", "str - OK"),
    "Sub-Category": ("object", "str - OK"),
    "Product Name": ("object", "str - OK"),
    "Sales": ("float64","float - OK"),
    "Quantity": ("int64", "int - OK"),
    "Discount": ("float64","float - OK"),
    "Profit": ("float64","float - OK")
}

for col, (expected, note) in type_map.items():
    actual = str(df[col].dtype)
    print(f"{col:<20} {actual:<15} {note}")

##CHECKING IS THERE ANY NULL IN ROWS
nulls       = df.isnull().sum()
has_nulls   = nulls[nulls>0] 
if has_nulls.empty:
    print("No null values found in column")
else:
    print("Columns with nulls")
    for col, count in has_nulls.items():
        print(f"{col}: {count} nulls")


##CHECKING IS THERE ANY DUPLICATION IN ROWS
full_dupes = df.duplicated().sum()
if full_dupes == 0:
    print("None of rows duplicated")
else:
    print(f"{full_dupes} fully duplicated rows found ")


##CHECKING IS THERE ANY DUPLICATION IN ORDER ID
dupe_orders = df["Order ID"].duplicated().sum()
unique_orders = df["Order ID"].nunique()

print(f"{dupe_orders}: Row share an order ID with another row")
print(f"{unique_orders}: unique orders in total")

#one orders with multiple rows
sample_orders = df[df["Order ID"]==df["Order ID"].value_counts().index[0]]
print(f"\n example-order '{sample_orders['Order ID'].iloc[0]}' has {len(sample_orders)} line item: ")
print(f"{'Product Name': <45} {'Sales': >8}")

for _, row in sample_orders.head(4).iterrows():
    name = row["Product Name"][:43]
    print(f"{name:<45}{row['Sales']:>8.2f}")


##NUMERIC COLUMN
#SALES
print(f"SALES:")
print(f"Min: ${df["Sales"].min():>10.2f}")
print(f"Max: ${df["Sales"].max():>10.2f}")
print(f"Mean: ${df["Sales"].mean():>10.2f}")
negative_sales= (df["Sales"]<0).sum()
print(f"Negative Sales: {negative_sales} {"If negative_sales == 0 else 'needs review'"}")

#PROFIT
print(f"PROFIT")
print(f"min: ${df["Profit"].min():>10.2f}")
print(f"max: ${df["Profit"].max():>10.2f}")
print(f"Mean: ${df["Profit"].mean():>10.2f}")
negative_profit = (df["Profit"]<0).sum()
print(f"Loss: {negative_profit: } ({negative_profit/len(df)*100:.1f}% of orders)")

#Discount
print(f"DISCOUNT")
print(f"min{df["Discount"].min():.0%}")
print(f"max: {df["Discount"].max():.0%}")
print(f"mean: {df["Discount"].mean():.1%}")
high_discount= (df["Discount"] >= 0.5).sum()
print(f"High Discount (>= 50%): {high_discount} rows - likely causing losses")


##CATEGORICAL COL
cats = {
    "Segment": df["Segment"].unique(),
    "Ship Mode": df["Ship Mode"].unique(),
    "Region": df["Region"].unique(),
    "Category": df["Category"].unique(),
    "Sub-Category": df["Sub-Category"].unique()
}

for col,vals in cats.items():
    print(f"{col} ({len(vals)} unique):")
    print(f"{' '.join(sorted(vals))}")


##DATECOLUMN PREVIEW
print(f"DATE COLUMN PREVIEW (STORED AS TEXT)")

print(f"Order date sample: {list(df['Order Date'].head(3))}")
print(f"ship date sample: {list(df["Ship Date"].head(3))}")


##CONVERTING DATE
df["Order Date"] = pd.to_datetime(df["Order Date"], format="%m/%d/%Y")
df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%m/%d/%Y")

print(f"After order date type:{df['Order Date'].dtype}")
print(f"Sample: {df["Order Date"].iloc[0]}")
print(f"Both date converted into datetime")

##CALCULATING SHIPPING
df["shipping_days"] = (df["Ship Date"]-df["Order Date"]).dt.days

print(f"min shipping days: {df['shipping_days'].min()}")
print(f"max shipping days: {df['shipping_days'].max()}")
print(f"mean shipping days: {df['shipping_days'].mean():.1f}")



##CONVERTING TO SNAKECASE
def to_snakecase(col_name):
        s1 = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", col_name)
        s2 = re.sub("([a-z0-9])([A-Z])", r"\1_\2", s1).lower()
        s3 = re.sub(r"[ /\-]+", "_", s2)
        s4 = re.sub(r"_+", "_", s3)
        return s4.strip("_")


df.columns = [to_snakecase(col) for col in df.columns]


##CHECKING PROFIT
df["profit_margin"] = (df["profit"]/df["sales"]).where(df["sales"] != 0,0).round(4)

print(f"min profit: {df["profit_margin"].min(): .1%}")
print(f"max profit: {df["profit_margin"].max(): .1%}")
print(f"mean profit: {df["profit_margin"].mean(): .1%}")

##CHECKING WHETHER PROFITABLE OR NOT
df["is_profitable"] = df["profit"] > 0

profitable_count = df["is_profitable"].sum()
unprofitable_count = (~df["is_profitable"]).sum()
print(f"Profitable rows: {profitable_count}, ({profitable_count/len(df)*100:.1f}%)")
print(f"Unprofitable rows: {unprofitable_count}, ({unprofitable_count/len(df)*100:.1f}%)")


##CHECKING WHETHER DISCOUNTED OR NOT
df["is_high_discount"] = df["discount"] > 0.5
high_disc =df["is_high_discount"].sum()

print(f"the discounted rows (>50%): {high_disc}")
print(f"Avg profit on high discount: ${df[df["is_high_discount"]]["profit"].mean():.2f}")


##SAMPLE COMPARISON
preview_cols = ["order_id", "order_date", "ship_date", "shipping_days",
                "customer_name", "sales", "profit", "profit_margin",
                "is_profitable", "is_high_discount"]
print(df[preview_cols].head(3).to_string(index=False))


##CLEANED DOCUMENTS
df.to_csv(CSV_OUTPUT, index=False)


##CONNECTING WITH SQL
engine = create_engine(
    f"mysql+mysqlconnector://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)
with engine.connect() as conn:
    version = conn.execute(text("SELECT VERSION()")).fetchone()[0]
print(f"connected to mySQL {version}")

## CLEAR TABLES BEFORE LOADING
print("Clearing existing data...")
with engine.connect() as conn:
    conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
    conn.execute(text("TRUNCATE TABLE order_items"))
    conn.execute(text("TRUNCATE TABLE orders"))
    conn.execute(text("TRUNCATE TABLE products"))
    conn.execute(text("TRUNCATE TABLE customers"))
    conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
    conn.commit()
print("✓ Tables cleared")

##LOADING CUSTOMER INTO SQL
customers_df = df[[
    "customer_id", "customer_name", "segment",
    "region", "country_region", "state_province",
    "city", "postal_code"
]].drop_duplicates(subset=["customer_id"]).copy()

customers_df = customers_df.rename(columns={
    "country_region": "country",
    "state_province": "state"
})


customers_df["postal_code"] = customers_df["postal_code"].astype(str)

customers_df.to_sql(
    name = "customers",
    con = engine,
    if_exists= "append",
    index= False
)

print(f"{len(customers_df):,} customers loaded")


##LOADING PRODUCT INTO SQL
products_df = df[[
    "product_id", "product_name", "category", "sub_category"
]].drop_duplicates(subset=["product_id"]).copy()

products_df.to_sql(
    name= "products",
    con = engine,
    if_exists="append",
    index= False
)

print(f"{len(products_df):,} product loaded")

##LOADING ORDERS INTO SQL
orders_df = df[[
    "order_id", "customer_id", "order_date",
    "ship_date", "ship_mode", "shipping_days"
]].drop_duplicates(subset=["order_id"]).copy()

orders_df.to_sql(
    name="orders",
    con = engine,
    if_exists="append",
    index=False
)

print(f"{len(orders_df):,} orders loaded")

##LOADING ORDER ITEMS INTO SQL

order_items_df = df[[
    "order_id", "product_id", "sales", "quantity",
    "discount", "profit", "profit_margin",
    "is_profitable", "is_high_discount"
]].copy()

order_items_df.to_sql(
    name="order_items",
    con = engine,
    if_exists="append",
    index=False
)

print(f"{len(order_items_df):,} order items loaded")

##VERIFYING ROWS
with engine.connect() as conn:
    tables = ["customers", "products", "orders", "order_items"]
    print(f"{"tables":<20} {"rows": >10}")
    print(f"    "+"-"*32)
    for table in tables:
        count = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).fetchone()[0]
        print(f"{table:<20} {count:>10,}")


##QUICKY QUERY
query = """
    SELECT
        o.order_id,
        c.customer_id,
        c.segment,
        COUNT(oi.order_item_id) AS items,
        ROUND(SUM(oi.sales)) AS total_sales,
        ROUND(SUM(oi.profit)) AS total_profit
    FROM orders o
    JOIN customers c on o.customer_id = c.customer_id
    JOIN order_items oi ON o.order_id = oi.order_id
    GROUP BY o.order_id, c.customer_id, c.segment
    ORDER BY total_sales DESC
    LIMIT 5
"""

with engine.connect() as conn:
    result = conn.execute(text(query))
    rows = result.fetchall()

print(f"\n    Top 5 orders by sales:")
print(f"\n    {'Order ID':<22} {'Customer':<22} {'Segment':<15} {'Items':>5} {'Sales':>10} {'Profit':>10}")
print("    " + "-" * 88)
for row in rows:
    print(f"    {row[0]:<22} {row[1]:<22} {row[2]:<15} {row[3]:>5} {row[4]:>10} {row[5]:>10}")


