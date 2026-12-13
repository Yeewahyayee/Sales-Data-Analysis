# Sales Data Analysis

## Overview
A beginner-friendly end-to-end sales analysis project. Python and Pandas clean and analyze the source data, SQLite supports SQL queries, Excel PivotTables summarize the cleaned dataset, and Power BI presents an interactive dashboard.

## Project workflow
1. Load the raw sales CSV with Python.
2. Validate required fields, dates, quantities, and prices.
3. Remove fully identical duplicate rows while allowing one order (`sale_id`) to contain multiple product rows.
4. Calculate revenue and summarize sales by product, category, month, and region.
5. Export cleaned data, analysis tables, charts, business insights, and an SQLite database.
6. Use the cleaned CSV in Excel and Power BI so all tools analyze the same records.

## Technologies

- Python
- Pandas
- Matplotlib
- SQLite (Python standard library)
- SQL
- Microsoft Excel (PivotTables and PivotCharts)
- Microsoft Power BI (DAX and dashboard visuals)

## Dataset
This project uses a sample sales dataset created for educational purposes.
**Note:** This project analyzes revenue, not profit, because product costs and operating expenses are not included in the dataset.

## Run the Python analysis

```bash
python -m venv .venv
```

Activate the virtual environment, then install requirements:

```bash
pip install -r requirements.txt
python main.py
```

The program reads `data/sales_data.csv` and creates these files in `outputs/`:

- `cleaned_sales_data.csv` - cleaned source data with calculated `revenue` and `month` fields. Use this file in SQL/Excel/Power BI.
- `product_sales.csv`
- `category_sales.csv`
- `monthly_sales.csv`
- `region_sales.csv`
- `data_quality_report.csv`
- `rejected_sales_data.csv`
- `summary_report.txt`
- `business_insights.txt`
- `sales_analysis.db` - SQLite database with a table named `sales`.
- `monthly_revenue.png`, `top_products.png`, and `category_revenue.png`

## SQL analysis

1. Run `python main.py` first so the SQLite database is created.
2. Open `outputs/sales_analysis.db` using a SQLite database viewer or a suitable VS Code SQLite extension.
3. Open `sql/analysis_queries.sql` and run the queries against the `sales` table.

The SQL script answers questions about overall KPIs, revenue by category, top products, monthly revenue, regional performance, units sold, and category-region combinations.

## Excel analysis

1. Open Excel and import `outputs/cleaned_sales_data.csv`.
2. Select the imported data and format it as a Table (`Ctrl+T`).
3. Choose **Insert > PivotTable** and create PivotTables on new worksheets.
4. Suggested PivotTables:

| Analysis | Rows | Values |
|---|---|---|
| Revenue by category | `category` | Sum of `revenue` |
| Revenue by product | `product` | Sum of `revenue`; Sum of `quantity` |
| Monthly revenue | `month` | Sum of `revenue` |
| Revenue by region | `region` | Sum of `revenue` |

5. Add PivotCharts and slicers for `month`, `region`, or `category` where useful.
6. Save the workbook as `sales_analysis.xlsx`.

Check that revenue and quantity are summarized using **Sum**, not Count. Refresh PivotTables after updating the source data.

## Power BI dashboard

1. Open Power BI Desktop.
2. Select **Home > Get data > Text/CSV** and choose `outputs/cleaned_sales_data.csv`.
3. Select **Transform Data** and verify the data types: `order_date` = Date, `quantity` = Whole number, `unit_price` and `revenue` = Decimal number, and the ID/product/category/region fields = Text.
4. Load the data and rename the table to `Sales`.
5. Create the measures in `docs/power_bi_measures.dax`.
6. Suggested dashboard layout:
   - KPI Cards: Total Revenue, Total Orders, Total Units Sold, Average Order Value.
   - Bar chart: Revenue by Category.
   - Bar chart: Revenue by Product.
   - Line chart: Monthly Revenue, using `month` on the X-axis.
   - Bar chart: Revenue by Region.
   - Slicers: Month, Category, Region.
7. Save the report as `sales_dashboard.pbix`.

## Visualizations
![Monthly Revenue](outputs/monthly_revenue.png)
![Top Products](outputs/top_products.png)

## Author
**Paphawarin Pattarapanusak**
Computer Engineering and Digital Technology Student | Year1
GitHub: [Yeewahyayee](https://github.com/Yeewahyayee)
