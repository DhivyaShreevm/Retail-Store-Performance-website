from pathlib import Path

import pandas as pd
from flask import Flask, render_template

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "retail_store_performance_dataset.csv"


def load_dataset() -> pd.DataFrame:
    """Load and normalize the retail dataset for dashboard use."""
    df = pd.read_csv(DATA_FILE)
    df["Date"] = pd.to_datetime(df["Date"])
    for col in ["Sales", "Profit", "Quantity_Sold"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    return df


def build_dashboard_context(df: pd.DataFrame) -> dict:
    """Prepare metrics and grouped series for the dashboard UI."""
    sales_by_category = (
        df.groupby("Product_Category", as_index=False)["Sales"]
        .sum()
        .sort_values("Sales", ascending=False)
    )

    profit_by_store = (
        df.groupby("Store_Name", as_index=False)["Profit"]
        .sum()
        .sort_values("Profit", ascending=False)
    )

    monthly_sales = (
        df.assign(Month=df["Date"].dt.to_period("M").astype(str))
        .groupby("Month", as_index=False)["Sales"]
        .sum()
        .sort_values("Month")
    )

    top_store = profit_by_store.iloc[0]["Store_Name"] if not profit_by_store.empty else "N/A"
    top_category = (
        sales_by_category.iloc[0]["Product_Category"] if not sales_by_category.empty else "N/A"
    )

    table_rows = (
        df.sort_values("Date", ascending=False)
        .head(200)
        .assign(Date=lambda x: x["Date"].dt.strftime("%Y-%m-%d"))
        .to_dict(orient="records")
    )

    return {
        "kpis": {
            "total_sales": float(df["Sales"].sum()),
            "total_profit": float(df["Profit"].sum()),
            "total_units": int(df["Quantity_Sold"].sum()),
            "record_count": int(len(df)),
            "top_store": top_store,
            "top_category": top_category,
        },
        "charts": {
            "sales_by_category": {
                "labels": sales_by_category["Product_Category"].tolist(),
                "values": sales_by_category["Sales"].round(2).tolist(),
            },
            "profit_by_store": {
                "labels": profit_by_store["Store_Name"].tolist(),
                "values": profit_by_store["Profit"].round(2).tolist(),
            },
            "monthly_sales": {
                "labels": monthly_sales["Month"].tolist(),
                "values": monthly_sales["Sales"].round(2).tolist(),
            },
        },
        "locations": sorted(df["Location"].dropna().unique().tolist()),
        "table_rows": table_rows,
        "last_updated": df["Date"].max().strftime("%Y-%m-%d"),
    }

@app.route('/')
def home():
    df = load_dataset()
    context = build_dashboard_context(df)
    return render_template("index.html", **context)

if __name__ == '__main__':
    app.run(debug=True, host="127.0.0.1", port=5000)