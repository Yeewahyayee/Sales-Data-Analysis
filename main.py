from pathlib import Path
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt


BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "sales_data.csv"
OUTPUT_DIR = BASE_DIR / "outputs"
DATABASE_FILE = OUTPUT_DIR / "sales_analysis.db"

REQUIRED_COLUMNS = [
    "sale_id",
    "order_date",
    "product",
    "category",
    "quantity",
    "unit_price",
    "region",
]

TEXT_COLUMNS = ["sale_id", "product", "category", "region"]
NUMERIC_COLUMNS = ["quantity", "unit_price"]


def load_data(file_path: Path) -> pd.DataFrame:
    """Load the source CSV and check that all required columns exist."""
    if not file_path.exists():
        raise FileNotFoundError(
            "Cannot find sales_data.csv. Make sure it is inside the data folder."
        )

    df = pd.read_csv(file_path)

    missing_columns = [
        column for column in REQUIRED_COLUMNS if column not in df.columns
    ]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    
    return df[REQUIRED_COLUMNS].copy()


def clean_data(df: pd.DataFrame):
    """Clean records and return clean data plus quality/rejection reports."""
    df = df.copy()
    raw_row_count = len(df)

    for column in TEXT_COLUMNS:
        df[column] = df[column].astype("string").str.strip()
        df[column] = df[column].replace("", pd.NA)

    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")

    for column in NUMERIC_COLUMNS:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    exact_duplicate_mask = df.duplicated(keep="first")

    missing_text_mask = df[TEXT_COLUMNS].isna().any(axis=1)
    invalid_date_mask = df["order_date"].isna()

    quantity = df["quantity"]
    invalid_quantity_mask = (
        quantity.isna()
        | quantity.isin([float("inf"), float("-inf")])
        | (quantity <= 0)
        | (quantity.notna() & ((quantity % 1) != 0))
    )

    unit_price = df["unit_price"]
    invalid_price_mask = (
        unit_price.isna()
        | unit_price.isin([float("inf"), float("-inf")])
        | (unit_price < 0)
    )

    rejection_reasons = pd.Series("", index=df.index, dtype="string")
    validation_rules = [
        (exact_duplicate_mask, "Exact duplicate row"),
        (missing_text_mask, "Missing required text field"),
        (invalid_date_mask, "Invalid or missing order_date"),
        (invalid_quantity_mask, "Invalid quantity (must be a positive whole number)"),
        (invalid_price_mask, "Invalid unit_price (must be zero or greater)"),
    ]

    for mask, reason in validation_rules:
        affected_indices = mask[mask].index
        rejection_reasons.loc[affected_indices] = rejection_reasons.loc[
            affected_indices
        ].apply(lambda current: f"{current}; {reason}" if current else reason)

    rejected_mask = rejection_reasons.ne("")
    rejected_rows = df.loc[rejected_mask].copy()
    rejected_rows["rejection_reason"] = rejection_reasons.loc[rejected_mask]

    clean_df = df.loc[~rejected_mask].copy()
    if clean_df.empty:
        raise ValueError("No valid sales data found after cleaning.")

    clean_df["quantity"] = clean_df["quantity"].astype(int)

    clean_df["revenue"] = clean_df["quantity"] * clean_df["unit_price"]
    clean_df["month"] = clean_df["order_date"].dt.strftime("%Y-%m")

    quality_report = pd.DataFrame(
        [
            {"metric": "Raw rows", "count": raw_row_count},
            {"metric": "Clean rows", "count": len(clean_df)},
            {"metric": "Rejected rows", "count": len(rejected_rows)},
            {
                "metric": "Exact duplicate rows",
                "count": int(exact_duplicate_mask.sum()),
            },
            {
                "metric": "Rows with missing required text",
                "count": int(missing_text_mask.sum()),
            },
            {
                "metric": "Rows with invalid order date",
                "count": int(invalid_date_mask.sum()),
            },
            {
                "metric": "Rows with invalid quantity",
                "count": int(invalid_quantity_mask.sum()),
            },
            {
                "metric": "Rows with invalid unit price",
                "count": int(invalid_price_mask.sum()),
            },
        ]
    )

    return clean_df, quality_report, rejected_rows


def group_sales(df: pd.DataFrame, group_column: str) -> pd.DataFrame:
    """Summarize revenue, units, and distinct orders by a chosen field."""
    result = (
        df.groupby(group_column, as_index=False)
        .agg(
            revenue=("revenue", "sum"),
            units_sold=("quantity", "sum"),
            total_orders=("sale_id", "nunique"),
        )
        .sort_values("revenue", ascending=False)
    )
    return result


def analyze_data(df: pd.DataFrame):
    total_revenue = float(df["revenue"].sum())
    total_orders = int(df["sale_id"].nunique())
    total_units = int(df["quantity"].sum())

    average_order_value = (
        total_revenue / total_orders if total_orders > 0 else 0
    )

    product_sales = group_sales(df, "product")
    category_sales = group_sales(df, "category")
    region_sales = group_sales(df, "region")

    monthly_sales = (
        df.groupby("month", as_index=False)
        .agg(
            revenue=("revenue", "sum"),
            units_sold=("quantity", "sum"),
            total_orders=("sale_id", "nunique"),
        )
        .sort_values("month")
    )

    top_product = product_sales.iloc[0]
    top_category = category_sales.iloc[0]
    top_region = region_sales.iloc[0]
    top_month = monthly_sales.iloc[monthly_sales["revenue"].argmax()]

    summary = {
        "total_revenue": total_revenue,
        "total_orders": total_orders,
        "total_units": total_units,
        "average_order_value": average_order_value,
        "top_product": top_product["product"],
        "top_product_revenue": float(top_product["revenue"]),
        "top_category": top_category["category"],
        "top_category_revenue": float(top_category["revenue"]),
        "top_region": top_region["region"],
        "top_region_revenue": float(top_region["revenue"]),
        "top_month": top_month["month"],
        "top_month_revenue": float(top_month["revenue"]),
    }

    return (
        summary,
        product_sales,
        category_sales,
        monthly_sales,
        region_sales,
    )


def create_business_insights(
    df: pd.DataFrame,
    summary: dict,
    product_sales: pd.DataFrame,
    category_sales: pd.DataFrame,
    monthly_sales: pd.DataFrame,
    region_sales: pd.DataFrame,
) -> str:
    total_revenue = summary["total_revenue"]

    top_category = category_sales.iloc[0]
    top_product = product_sales.iloc[0]
    top_region = region_sales.iloc[0]
    highest_volume_product = product_sales.sort_values(
        "units_sold", ascending=False
    ).iloc[0]

    category_share = top_category["revenue"] / total_revenue * 100
    product_share = top_product["revenue"] / total_revenue * 100
    region_share = top_region["revenue"] / total_revenue * 100

    date_start = df["order_date"].min().strftime("%Y-%m-%d")
    date_end = df["order_date"].max().strftime("%Y-%m-%d")

    insights = [
        "BUSINESS INSIGHTS",
        "=================",
        "",
        "1. Category performance",
        (
            f"{top_category['category']} generated the highest revenue: "
            f"{top_category['revenue']:,.2f} THB "
            f"({category_share:.2f}% of total revenue)."
        ),
        (
            "Business consideration: Review stock availability and sales "
            "performance for this category. Check profit margin and inventory "
            "turnover before increasing purchasing budgets."
        ),
        "",
        "2. Product performance",
        (
            f"{top_product['product']} was the top product by revenue, "
            f"generating {top_product['revenue']:,.2f} THB "
            f"({product_share:.2f}% of total revenue) from "
            f"{int(top_product['units_sold'])} units."
        ),
        (
            f"{highest_volume_product['product']} had the highest unit volume "
            f"({int(highest_volume_product['units_sold'])} units), showing "
            "that the product with the most units sold is not necessarily "
            "the product with the highest revenue."
        ),
        (
            "Business consideration: Compare revenue, units sold, and product "
            "costs together. Consider testing bundles between high-revenue "
            "products and complementary accessories."
        ),
        "",
        "3. Regional performance",
        (
            f"{top_region['region']} contributed the most revenue: "
            f"{top_region['revenue']:,.2f} THB ({region_share:.2f}% of total)."
        ),
        (
            "Business consideration: Compare regions using customer count, "
            "store size, and marketing spend before deciding how to allocate "
            "regional resources."
        ),
        "",
        "4. Monthly performance",
        (
            f"{summary['top_month']} had the highest recorded monthly revenue "
            f"({summary['top_month_revenue']:,.2f} THB) among the months "
            "included in this dataset."
        ),
        (
            "Business consideration: Continue monitoring monthly results "
            "using complete and consistently collected months before making "
            "seasonality or growth conclusions."
        ),
        "",
        "5. Data limitations",
        f"The dataset contains {len(df)} valid rows from {date_start} to {date_end}.",
        "The dataset does not contain product costs or operating expenses, so "
        "this project calculates revenue, not profit.",
        "The dataset also lacks customer, discount, and inventory fields, so "
        "customer behavior, discount effectiveness, and stock turnover cannot "
        "be evaluated.",
        "",
        "Interpret these findings as observations from the supplied sample, "
        "not as proof of long-term business trends.",
    ]

    return "\n".join(insights) + "\n"


def save_results(
    clean_df: pd.DataFrame,
    summary: dict,
    product_sales: pd.DataFrame,
    category_sales: pd.DataFrame,
    monthly_sales: pd.DataFrame,
    region_sales: pd.DataFrame,
    quality_report: pd.DataFrame,
    rejected_rows: pd.DataFrame,
):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    outputs = {
        "cleaned_sales_data.csv": clean_df,
        "product_sales.csv": product_sales,
        "category_sales.csv": category_sales,
        "monthly_sales.csv": monthly_sales,
        "region_sales.csv": region_sales,
        "data_quality_report.csv": quality_report,
        "rejected_sales_data.csv": rejected_rows,
    }

    for filename, data in outputs.items():
        data.to_csv(
            OUTPUT_DIR / filename,
            index=False,
            encoding="utf-8-sig",
        )

    summary_text = f"""SALES DATA ANALYSIS REPORT
==========================

Total Revenue: {summary['total_revenue']:,.2f} THB
Total Orders: {summary['total_orders']}
Total Units Sold: {summary['total_units']}
Average Order Value: {summary['average_order_value']:,.2f} THB

Top Product: {summary['top_product']}
Product Revenue: {summary['top_product_revenue']:,.2f} THB

Top Category: {summary['top_category']}
Category Revenue: {summary['top_category_revenue']:,.2f} THB

Top Region: {summary['top_region']}
Region Revenue: {summary['top_region_revenue']:,.2f} THB

Highest Revenue Month: {summary['top_month']}
Monthly Revenue: {summary['top_month_revenue']:,.2f} THB

Clean Rows: {len(clean_df)}
Rejected Rows: {len(rejected_rows)}
"""

    (OUTPUT_DIR / "summary_report.txt").write_text(
        summary_text,
        encoding="utf-8",
    )

    insights_text = create_business_insights(
        clean_df,
        summary,
        product_sales,
        category_sales,
        monthly_sales,
        region_sales,
    )
    (OUTPUT_DIR / "business_insights.txt").write_text(
        insights_text,
        encoding="utf-8",
    )


def create_sqlite_database(df: pd.DataFrame):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DATABASE_FILE) as connection:
        df.to_sql("sales", connection, if_exists="replace", index=False)


def create_charts(
    monthly_sales: pd.DataFrame,
    product_sales: pd.DataFrame,
    category_sales: pd.DataFrame,
):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Chart 1: Monthly revenue
    plt.figure(figsize=(9, 5))
    plt.plot(
        monthly_sales["month"],
        monthly_sales["revenue"],
        marker="o",
    )
    plt.title("Monthly Revenue")
    plt.xlabel("Month")
    plt.ylabel("Revenue (THB)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "monthly_revenue.png", dpi=150)
    plt.close()

    # Chart 2: Top 5 products by revenue
    top_5_products = product_sales.head(5).sort_values("revenue")
    plt.figure(figsize=(9, 5))
    plt.barh(top_5_products["product"], top_5_products["revenue"])
    plt.title("Top 5 Products by Revenue")
    plt.xlabel("Revenue (THB)")
    plt.ylabel("Product")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "top_products.png", dpi=150)
    plt.close()

    # Chart 3: Revenue by category
    category_chart = category_sales.sort_values("revenue")
    plt.figure(figsize=(9, 5))
    plt.barh(category_chart["category"], category_chart["revenue"])
    plt.title("Revenue by Category")
    plt.xlabel("Revenue (THB)")
    plt.ylabel("Category")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "category_revenue.png", dpi=150)
    plt.close()



def main():
    try:
        print("Loading sales data...")
        raw_data = load_data(DATA_FILE)

        print("Cleaning and validating data...")
        clean_sales, quality_report, rejected_rows = clean_data(raw_data)

        print("Analyzing sales data...")
        (
            summary,
            product_sales,
            category_sales,
            monthly_sales,
            region_sales,
        ) = analyze_data(clean_sales)

        print("Saving reports and CSV outputs...")
        save_results(
            clean_sales,
            summary,
            product_sales,
            category_sales,
            monthly_sales,
            region_sales,
            quality_report,
            rejected_rows,
        )

        print("Creating SQLite database...")
        create_sqlite_database(clean_sales)

        print("Creating charts...")
        create_charts(monthly_sales, product_sales, category_sales)

        print("\nSALES DATA ANALYSIS")
        print("===================")
        print(f"Total Revenue: {summary['total_revenue']:,.2f} THB")
        print(f"Total Orders: {summary['total_orders']}")
        print(f"Total Units Sold: {summary['total_units']}")
        print(
            f"Average Order Value: "
            f"{summary['average_order_value']:,.2f} THB"
        )
        print(f"Top Product: {summary['top_product']}")
        print(f"Top Category: {summary['top_category']}")
        print(f"Top Region: {summary['top_region']}")
        print(f"Rows Rejected: {len(rejected_rows)}")
        print("\nAnalysis completed successfully!")
        print(f"Check the outputs folder: {OUTPUT_DIR}")

    except (
        FileNotFoundError,
        ValueError,
        pd.errors.ParserError,
        pd.errors.EmptyDataError,
        sqlite3.Error,
    ) as error:
        print(f"\nError: {error}")


if __name__ == "__main__":
    main()
