import sys
import re
import logging
import pandas as pd
from datetime import datetime
from sqlalchemy import create_engine, text


DB_HOST     = "127.0.0.1"
DB_PORT     = 3306
DB_USER     = "root"
DB_PASSWORD = "root1234"
DB_NAME     = "superstore"
CSV_PATH    = "/Users/ahmededrik/Desktop/ETL Pipeline Project/sample_-_superstore.csv"
 


##SETTING UP LOGGING
logging.basicConfig(
    level = logging.INFO,
    format = "%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
log = logging.getLogger(__name__)

##TRANSFORMING INTO SNAKECASE
def to_snakecase(col_name):
    """Convert column name to snake_case for MySQL compatibility."""
    s1 = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", col_name)
    s2 = re.sub("([a-z0-9])([A-Z])", r"\1_\2", s1).lower()
    s3 = re.sub(r"[ /\-]+", "_", s2)
    s4 = re.sub(r"_+", "_", s3)
    return s4.strip("_")


##EXTRACTING CSV
def extract(CSV_PATH):
    log.info("Extract - LOADING CSV..")
    try:
        df=pd.read_csv(CSV_PATH)
        log.info(f"EXTRACT — Loaded {len(df):,} rows × {len(df.columns)} columns")
        return df
    except FileNotFoundError:
        log.error(f"EXTRACT — File not found: {CSV_PATH}")
        sys.exit(1)

##TRANSFORMATION
def transform(df):
#CONVERT DATE
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%m/%d/%Y")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%m/%d/%Y")
    log.info("TRANSFORM — Dates converted to datetime")


#CALCULTAING SHIPPING DATE
    df["shipping_days"] = (df["Ship Date"]-df["Order Date"]).dt.days
    log.info(f"TRANSFORM — Shipping days: min={df['shipping_days'].min()}, max={df['shipping_days'].max()}, mean={df['shipping_days'].mean():.1f}")

#RENAME COLUMN INTO SNAKECASE
    df.columns = [to_snakecase(col) for col in df.column]
    log.info("TRANSFORM — Columns renamed to snake_case")

#ADD CALCULATED FIELDS
    df["profit_margin"] = (df["profit"]/df["sales"]).where(df["sales"] != 0,0 ).round(4)
    df["is_profitable"] = (df["profit"] > 0).astype(int)
    df["is_high_discount"] = (df["discount"] >= 0.5).astype(int)

    log.info(f"TRANSFORM — Profitable rows: {df['is_profitable'].sum():,} / {len(df):,}")
    log.info(f"TRANSFORM — High discount rows: {df['is_high_discount'].sum():,}")
    log.info("TRANSFORM — Complete")

    return df


##LOADING SQL
def load(df, engine):
    #CLEARING DATA
    log.info("LOAD — Clearing existing table data...")
    with engine.connect() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        conn.execute(text("TRUNCATE TABLE order_items"))
        conn.execute(text("TRUNCATE TABLE orders"))
        conn.execute(text("TRUNCATE TABLE products"))
        conn.execute(text("TRUNCATE TABLE customers"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
        conn.commit()
    log.info("LOAD — Tables cleared")
    #1. CUSTOMER DATA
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
    customers_df.to_sql("customers", con=engine, if_exists="append", index=False)
    log.info(f"LOAD — customers: {len(customers_df):,} rows inserted")
    # 2. products
    products_df = df[[
        "product_id", "product_name", "category", "sub_category"
    ]].drop_duplicates(subset=["product_id"]).copy()
    products_df.to_sql("products", con=engine, if_exists="append", index=False)
    log.info(f"LOAD — products: {len(products_df):,} rows inserted")
 
    # 3. orders
    orders_df = df[[
        "order_id", "customer_id", "order_date",
        "ship_date", "ship_mode", "shipping_days"
    ]].drop_duplicates(subset=["order_id"]).copy()
    orders_df.to_sql("orders", con=engine, if_exists="append", index=False)
    log.info(f"LOAD — orders: {len(orders_df):,} rows inserted")
 
    # 4. order_items
    order_items_df = df[[
        "order_id", "product_id", "sales", "quantity",
        "discount", "profit", "profit_margin",
        "is_profitable", "is_high_discount"
    ]].copy()
    order_items_df.to_sql("order_items", con=engine, if_exists="append", index=False)
    log.info(f"LOAD — order_items: {len(order_items_df):,} rows inserted")
 
    log.info("LOAD — Complete")

##VALIDATION
def validate(engine):
    """Confirm row counts and run a sample business query."""
    log.info("VALIDATE — Checking row counts...")
 
    with engine.connect() as conn:
        tables = ["customers", "products", "orders", "order_items"]
        print(f"\n    {'Table':<20} {'Rows':>10}")
        print("    " + "-" * 32)
        for table in tables:
            count = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).fetchone()[0]
            print(f"    {table:<20} {count:>10,}")
 
        # Sample business query
        print("\n    Top 5 orders by revenue:")
        print(f"\n    {'Order ID':<22} {'Customer':<22} {'Items':>5} {'Sales':>10} {'Profit':>10}")
        print("    " + "-" * 75)
 
        result = conn.execute(text("""
            SELECT
                o.order_id,
                c.customer_name,
                COUNT(oi.order_item_id)  AS items,
                ROUND(SUM(oi.sales), 2)  AS total_sales,
                ROUND(SUM(oi.profit), 2) AS total_profit
            FROM orders o
            JOIN customers c   ON o.customer_id = c.customer_id
            JOIN order_items oi ON o.order_id   = oi.order_id
            GROUP BY o.order_id, c.customer_name
            ORDER BY total_sales DESC
            LIMIT 5
        """))
 
        for row in result.fetchall():
            print(f"    {row[0]:<22} {row[1]:<22} {row[2]:>5} {row[3]:>10} {row[4]:>10}")
 
    log.info("VALIDATE — Complete")

##PIPELINE
def main():
    start_time = datetime.now()
 
    print("=" * 60)
    print("  Superstore ETL Pipeline")
    print(f"  Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
 
    # Connect to MySQL
    log.info("Connecting to MySQL...")
    try:
        engine = create_engine(
            f"mysql+mysqlconnector://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}",
            echo=False
        )
        with engine.connect() as conn:
            version = conn.execute(text("SELECT VERSION()")).fetchone()[0]
        log.info(f"Connected to MySQL {version}")
    except Exception as e:
        log.error(f"Could not connect to MySQL: {e}")
        sys.exit(1)
 
    # Run pipeline
    try:
        df = extract(CSV_PATH)
        df = transform(df)
        load(df, engine)
        validate(engine)
    except Exception as e:
        log.error(f"Pipeline failed: {e}")
        sys.exit(1)
 
    # Done
    end_time  = datetime.now()
    duration  = (end_time - start_time).seconds
    print("\n" + "=" * 60)
    print("  ✓ Pipeline completed successfully!")
    print(f"  Finished: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Duration: {duration} seconds")
    print("=" * 60)
 
 
if __name__ == "__main__":
    main()
