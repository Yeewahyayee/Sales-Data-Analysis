from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "sales_data.csv"
OUTPUT_DIR = BASE_DIR / "outputs"


REQUIRED_COLUMNS = [
    "sale_id",
    "order_date",
    "product",
    "category",
    "quantity",
    "unit_price",
    "region"
]

def load_data(file_path):

    if not file_path.exists():
        raise FileNotFoundError(
            "Cannot find sales_data.csv in the data folder."
        )

    df = pd.read_csv(file_path)
    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )
    df = df[REQUIRED_COLUMNS].copy() 
    return df

def clean_data(df):
    original_count = len(df)
    df = df.copy()

    text_columns = [
        "sale_id",
        "product",
        "category",
        "region"
    ]
    for column in text_columns:
        df[column] = df[column].astype("string").str.strip()
        df[column] = df[column].replace("", pd.NA)

    df["order_date"] = pd.to_datetime(
        df["order_date"],
        errors="coerce"
    )

    numeric_columns = ["quantity", "unit_price"]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    df = df.dropna(subset=REQUIRED_COLUMNS)
    df = df[df["quantity"] > 0]
    df = df[df["unit_price"] >= 0]
    df = df.drop_duplicates(
        subset=["sale_id"],
        keep="first"
    )
    df = df.copy()

    if df.empty:
        raise ValueError(
            "No valid sales data found."
        )

    df["revenue"] = df["quantity"] * df["unit_price"]
    df["month"] = df["order_date"].dt.to_period("M").astype(str)
    removed_count = original_count - len(df)
    return df, removed_count 

def analyze_data(df):
    total_revenue = df["revenue"].sum()
    total_orders = df["sale_id"].nunique()
    total_units = df["quantity"].sum()

    average_order_value = (
        total_revenue / total_orders
        if total_orders > 0
        else 0
    )
    product_sales = (
        df.groupby("product", as_index=False)["revenue"]
        .sum()
        .sort_values("revenue", ascending=False)
    )

    category_sales = (
        df.groupby("category", as_index=False)["revenue"]
        .sum()
        .sort_values("revenue", ascending=False)
    )

    monthly_sales = (
        df.groupby("month", as_index=False)["revenue"]
        .sum()
        .sort_values("month")
    )

    region_sales = (
        df.groupby("region", as_index=False)["revenue"]
        .sum()
        .sort_values("revenue", ascending=False)
    )
    top_product = product_sales.iloc[0]
    top_category = category_sales.iloc[0]

    summary = {
        "total_revenue": total_revenue,
        "total_orders": total_orders,
        "total_units": total_units,
        "average_order_value": average_order_value,
        "top_product": top_product["product"],
        "top_product_revenue": top_product["revenue"],
        "top_category": top_category["category"],
        "top_category_revenue": top_category["revenue"]
    }

    return (
        summary,
        product_sales,
        category_sales,
        monthly_sales,
        region_sales
    )

def save_results(
    df,
    summary,
    product_sales,
    category_sales,
    monthly_sales,
    region_sales,
    removed_rows
):

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(
        OUTPUT_DIR / "cleaned_sales_data.csv",
        index=False,
        encoding="utf-8-sig"
    )

    product_sales.to_csv(
        OUTPUT_DIR / "product_sales.csv",
        index=False,
        encoding="utf-8-sig"
    )

    category_sales.to_csv(
        OUTPUT_DIR / "category_sales.csv",
        index=False,
        encoding="utf-8-sig"
    )

    monthly_sales.to_csv(
        OUTPUT_DIR / "monthly_sales.csv",
        index=False,
        encoding="utf-8-sig"
    )

    region_sales.to_csv(
        OUTPUT_DIR / "region_sales.csv",
        index=False,
        encoding="utf-8-sig"
    )

# Create text report
    report = f"""
SALES DATA ANALYSIS REPORT
==========================

Total Revenue: {summary['total_revenue']:,.2f} THB
Total Orders: {summary['total_orders']}
Total Units Sold: {summary['total_units']}
Average Order Value: {summary['average_order_value']:,.2f} THB

Top Product: {summary['top_product']}
Product Revenue: {summary['top_product_revenue']:,.2f} THB

Top Category: {summary['top_category']}
Category Revenue: {summary['top_category_revenue']:,.2f} THB

Rows Removed During Cleaning: {removed_rows}
"""

    report_file = OUTPUT_DIR / "summary_report.txt"

    report_file.write_text(
        report,
        encoding="utf-8"
    )

def create_charts(monthly_sales, product_sales):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    #Chart1 - Monthly Revenue
    plt.figure(figsize=(9, 5))

    plt.plot(
        monthly_sales["month"],
        monthly_sales["revenue"],
        marker="o"
    )

    plt.title("Monthly Revenue")
    plt.xlabel("Month")
    plt.ylabel("Revenue (THB)")
    plt.xticks(rotation=45)

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "monthly_revenue.png"
    )

    plt.close()

    #Chart2 - Top 5 Products
    top_5_products = (
        product_sales.head(5)
        .sort_values("revenue")
    )

    plt.figure(figsize=(9, 5))

    plt.barh(
        top_5_products["product"],
        top_5_products["revenue"]
    )

    plt.title("Top 5 Products by Revenue")
    plt.xlabel("Revenue (THB)")
    plt.ylabel("Product")

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "top_products.png"
    )

    plt.close()

def main():

    try:
        #Load
        raw_data = load_data(DATA_FILE)

        #Clean data
        clean_sales, removed_rows = clean_data(raw_data)

        #Analyze data
        (
            summary,
            product_sales,
            category_sales,
            monthly_sales,
            region_sales
        ) = analyze_data(clean_sales)

        save_results(
            clean_sales,
            summary,
            product_sales,
            category_sales,
            monthly_sales,
            region_sales,
            removed_rows
        )

        create_charts(
            monthly_sales,
            product_sales
        )

        # Display summary
        print("\nSALES DATA ANALYSIS")
        print("===================")

        print(f"Total Revenue: {summary['total_revenue']:,.2f} THB")
        print(f"Total Orders: {summary['total_orders']}")
        print(f"Total Units: {summary['total_units']}")

        print(
            f"Average Order Value: "
            f"{summary['average_order_value']:,.2f} THB"
        )

        print(f"Top Product: {summary['top_product']}")
        print(f"Top Category: {summary['top_category']}")

        print(f"Rows Removed: {removed_rows}")

        print("\nAnalysis completed successfully!")
        print("Check the outputs folder for results.")

    except (FileNotFoundError, ValueError, pd.errors.ParserError) as error:
        print(f"\nError: {error}")


if __name__ == "__main__":
    main()