
# ISM2411 Capstone — Shipment Analysis
# Author: William Baker
# Date:   12/6/2026

# Business Questions:
 # 1. Which carriers have the highest on-time delivery rate?
 # 2. Which warehouses have the longest average delivery delay?
 # 3. Which product categories have the highest freight cost as a share of order value?

# AI Disclosure: AI was utilized to help create the structure for this script and to
# identify certain functions of python and to also help debug


#  ────────────────────────────────────────────────────────────────────

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

# Establish the location of the DATA_FILE
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA_FILE = BASE_DIR / "data" / "capstone_shipments.csv"
DATA_FILE = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else DEFAULT_DATA_FILE
if not DATA_FILE.is_absolute():
    DATA_FILE = (Path.cwd() / DATA_FILE).resolve()
OUTPUT_DIR = BASE_DIR / "data"
CHART_DIR = BASE_DIR / "charts" 

# Define money_to_nurmeric to be used later in the script
def money_to_numeric(series: pd.Series) -> pd.Series:
    """Remove currency formatting and parse values; bad values become missing."""
    cleaned = series.astype("string").str.replace(r"[$,]", "", regex=True).str.strip()
    return pd.to_numeric(cleaned, errors="coerce")
 
# Define main to encompass the entire rest of the script
def main() -> None:
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Could not find input CSV: {DATA_FILE}\n"
            "Pass its path as the first command-line argument."
        )
     # Check that the directories for the charts exist
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")


    # ── 1. LOAD ───────────────────────────────────────────────────
    
    # Load raw data from the dataset
    df = pd.read_csv(DATA_FILE) 
    
    # Check shape (rows, columns)
    print("Shape:", df.shape)
    
    # Inspect the first 5 rows
    print(df.head())
    
    # Summary of data types and missing values
    print("\nRaw column types and non-null counts:")
    df.info()
    
    # Check missing values for each column
    print("\nMissing values before cleaning:")
    print(df.isnull().sum())

    # Raw data overview
    print(df.describe(include="all"))

    # ── 2. DATA CLEANING ──────────────────────────────────────────────────
    # The columns in the dataset need to be standardized 
    
    # Lowercase/underscore column names make field references consistent
    df.columns = (
            df.columns.astype(str).str.strip().str.lower()
            .str.replace(r"[^a-z0-9]+", "_", regex=True).str.strip("_")
        )
    
    # Standardize whitespace and capitalization in every text field
    for column in df.select_dtypes(include=["object", "string"]).columns:
            df[column] = (df[column].astype("string").str.strip().str.lower()
                          .str.replace(r"\s+", " ", regex=True))
            df[column] = df[column].replace("", pd.NA)
     
    # Correct spelling errors in 'carrier'
    if "carrier" in df:
            df["carrier"] = df["carrier"].replace({"costal express": "coastal express"})
      
    # Stops with an error if the expected shipment ID or ship date column is missing
    # removes rows without an ID or date, then converts dates to a proper date type
    if "shipment_id" not in df or "ship_date" not in df:
            raise ValueError("Input must include Shipment ID and Ship Date columns.")
     
    df = df.dropna(subset=["shipment_id", "ship_date"]) # Removes rows where the shipment ID or ship date is missing
    df["ship_date"] = pd.to_datetime(df["ship_date"], errors="coerce") # Converts the ship-date column from text into date values and turns values that aren’t valid dates into missing values
    df = df.dropna(subset=["ship_date"]) # Removes those invalid dates
    
    # Checks that both financial columns exist, then calls the helper function to remove dollar signs and commas, while also converting to numbers
    for column in ("order_value", "freight_cost"): # Processes order_value and freight_cost one at a time
            if column not in df: # Checks whether the current column exists 
                raise ValueError(f"Input is missing required column: {column}") # If it doesn’t, the script stops and names the missing column
            df[column] = money_to_numeric(df[column]) # Removes currency formatting and converts the values into numbers
    
    # Units and delivery-day fields are converted to numeric values, invalid text becomes missing 
    # and the script checks that each expected column exists and stops with a useful error if one is absent
    required_numeric = ["units", "promised_days", "actual_days"] # A list of the numeric columns needed for the analysis
    for column in required_numeric: # Processes units, promised days, and actual days one at a time
            if column not in df: # Checks whether the current column exists
                raise ValueError(f"Input is missing required column: {column}") # If it doesn’t, the script stops and names the missing column 
            df[column] = pd.to_numeric(df[column], errors="coerce") # Converts its values to numbers and makes invalid values missing, so they can be removed
    
    # Drops incomplete rows that contain missing data in any of these categories
    analysis_fields = ["warehouse", "carrier", "product_category", "units",
                           "order_value", "freight_cost", "promised_days", "actual_days"] # List of fields needed for the questions
    df = df.dropna(subset=analysis_fields) # Drops the incomplete rows
    
    # Negative units, costs, or delivery durations are excluded because they don’t make sense for the questions
    df = df[(df["units"] >= 0) & (df["order_value"] >= 0) # Keeps only rows where every listed measurement is zero or greater
                & (df["freight_cost"] >= 0) & (df["promised_days"] >= 0) # Negative units, order values, freight costs, or delivery durations are removed as they don't belong in this analysis
                & (df["actual_days"] >= 0)] # Zero values though, are allowed
    
    # Removes duplicate rows from every column
    df = df.drop_duplicates()
    
    # Keeps a record of any shipments that are repeated, this is to avoid double-counting
    print("\nClean shape:", df.shape) # Reports the number of rows and columns remaining
    print("\nMissing values after cleaning:")  
    print(df.isnull().sum()) # Counts missing values in each column after cleaning
    
    # ── 3. DERIVED COLUMNS ────────────────────────────────────────
    # Subtracts the promised delivery time from the actual delivery time
    df["delivery_delay_days"] = (df["actual_days"] - df["promised_days"]).clip(lower=0)
    
    # Creates a True/False value for each shipment, where a shipment is considered on time if it arrived in the promised number of days or sooner
    df["is_on_time"] = df["actual_days"] <= df["promised_days"]
    
    # Divides freight cost by order value and multiplies by 100
    df["freight_pct_order_value"] = (
            df["freight_cost"].div(df["order_value"].where(df["order_value"] != 0)) * 100
        )
    
    # Creates a number from 1 to 12 based on the shipment date (January being 1, February being 2, etc) 
    df["month"] = df["ship_date"].dt.month
    
    # Creates a number from 1 to 4 based on the shipment date
    # with quarter 1 as January–March, quarter 2 as April–June, quarter 3 as July–September, and quarter 4 as October–December
    df["quarter"] = df["ship_date"].dt.quarter
    
    # ── 4. DESCRIPTIVE SUMMARY ───────────────────────────────────
    print("\nDescriptive stats (clean):")
    # Calculates summary statistics for the DataFrame, and also summarizes text and other column types
    print(df.describe(include="all").to_string())
    
    print("\nShipment count by warehouse:")
    # groupby("warehouse") organizes the rows by warehouse, .size() counts the shipments in each group, and sort_values(ascending=False) lists the busiest warehouses first
    print(df.groupby("warehouse").size().sort_values(ascending=False))
    
    print("\nOrder value by product category:")
    # Groups shipments by product category, adds up their order values, and sorts the categories from highest total to lowest
    print(df.groupby("product_category")["order_value"].sum().sort_values(ascending=False))
    
    
    # ── 5. BUSINESS QUESTION 1 ────────────────────────────────────
    # Which carriers have the highest on-time delivery rate?
    
    carrier_perf = (df.groupby("carrier", as_index=False) # The carrier column identifies the group for each shipment and as_index=False keeps carrier as a regular column in the result, rather than making it the row index
                    .agg(shipments=("shipment_id", "count"), # Creates a column named shipments by counting the shipment IDs in each group
                         on_time_rate=("is_on_time", "mean")) # Creates a column named on_time_rate by averaging the is_on_time values for that carrier
                    .sort_values("on_time_rate", ascending=False)) # Puts the highest on-time rate first
    
    # Creates a new column named on_time_pct and multiplies each rate by 100 so that its easier to read
    carrier_perf["on_time_pct"] = carrier_perf["on_time_rate"] * 100
    
    # Prints the heading (\n adds a blank line before it)
    print("\nQ1 — On-time rate by carrier:")
    
    print(carrier_perf[["carrier", "shipments", "on_time_pct"]].to_string( # Selects only those three columns, in that order and then turns the selected data into printable text
        index=False, # Hides the default row numbers
        formatters={"on_time_pct": "{:.1f}%".format} # Formats each percentage with one digit after the decimal point and adds a percent sign
    ))
    
    # Creates a horizontal bar chart from carrier_perf
    ax = sns.barplot( # Calls Seaborn’s bar-chart function
        data=carrier_perf, # Tells it to use the carrier_perf DataFrame, which contains one row per carrier and its calculated on-time percentage
        x="on_time_pct", # Uses each carrier’s on-time percentage to determine the bar’s length
        y="carrier", # Places carrier names along the vertical axis, with one bar per carrier
        color="#3977a8" # Sets the bars to a blue shade
    )
    
    # Sets the chart title, the horizontal-axis label, and the vertical-axis label
    ax.set(
        title="On-Time Delivery Rate by Carrier",
        xlabel="On-time shipments (%)",
        ylabel="Carrier"
    )
    
    # Adjusts spacing around the chart so labels and titles are less likely to overlap or be cut off
    plt.tight_layout()
    
    # Saves the chart as a PNG file inside the charts folder
    plt.savefig(CHART_DIR / "q1_on_time_by_carrier.png", dpi=160)
    
    # Displays the chart
    plt.show()
    
    # .iloc[0] selects its first row—the carrier with the highest rate, that row is stored in best
    best = carrier_perf.iloc[0]
    
    # Finding: identify the leading carrier and its on-time rate from the cleaned shipments.
    print(f"Finding: {best['carrier']} has the highest on-time rate at {best['on_time_pct']:.1f}% ({int(best['shipments'])} shipments).")
    
    # ── 6. BUSINESS QUESTION 2 ────────────────────────────────────
    # Which warehouses have the longest average delivery delay?
    
    warehouse_delay = (df.groupby("warehouse", as_index=False) # Groups the rows by warehouse. as_index=False keeps warehouse as a regular column in the result
                       .agg(avg_delay_days=("delivery_delay_days", "mean"), # Calculates two values for each warehouse and creates an avg_delay_days column by averaging each warehouse’s delivery_delay_days
                            shipments=("shipment_id", "count")) # Creates a shipments column by counting the shipment IDs for that warehouse
                       .sort_values("avg_delay_days", ascending=False)) # Sorts the warehouses from the greatest average delay to the least
    
    print("\nQ2 — Average delay by warehouse:") # Header for the table
    print(warehouse_delay.to_string( # Converts the DataFrame into text for printing
        index=False, # hides pandas’ default row numbers
        formatters={"avg_delay_days": "{:.2f}".format} # displays average delays with two digits after the decimal point
    ))
    
    ax = sns.barplot( 
        data=warehouse_delay, # Tells seaborn which table to plot
        x="avg_delay_days", # Sets each bar’s length to the warehouse’s average delay
        y="warehouse", # Gives each warehouse its own row
        color="#d17a36" # Colors the bars orange
    )
    
    ax.set( # Is the chart’s axes object, saved earlier, and changes properties of that chart
        title="Average Delivery Delay by Warehouse", # Sets the text shown above the chart
        xlabel="Average days late (early/on-time = 0)", # Labels the horizontal axis, which shows the average number of days late
        ylabel="Warehouse" # Labels the vertical axis, which lists the warehouses
    )
    
    # Adjusts spacing so the chart title and labels are less likely to overlap or be cut off
    plt.tight_layout()
    
    # Saves the chart as a PNG file in the charts folder, with dpi=160 being the image resolution
    plt.savefig(CHART_DIR / "q2_delay_by_warehouse.png", dpi=160)
    
    # Displays the chart
    plt.show()
    
    # .iloc[0] selects the first row—the warehouse with the longest average delay, with that row being stored in slowest
    slowest = warehouse_delay.iloc[0]
    
    # Finding: report the warehouse with the greatest average number of days late.
    print(
        f"Finding: {slowest['warehouse']} has the longest average delay at " # Inserts the warehouse name
        f"{slowest['avg_delay_days']:.2f} days " # Inserts its average delay, rounded to two decimal places
        f"({int(slowest['shipments'])} shipments)." # Inserts its shipment count as a whole number
    )
    
    # ── 7. BUSINESS QUESTION 3 ────────────────────────────────────
    # Which categories incur the highest freight cost relative to order value?
    
    category_cost = (df.groupby("product_category", as_index=False) # Groups shipments by product category and keeps the category as a regular column
                     .agg(order_value=("order_value", "sum"), # Calculates three values for each category and totals the order values in the category
                          freight_cost=("freight_cost", "sum"), # Totals the freight costs in the category
                          shipments=("shipment_id", "count"))) # Counts the shipments in the category
    
    category_cost["freight_pct"] = category_cost["freight_cost"].div( # Selects each category’s total freight cost and divides total freight cost by total order value
        category_cost["order_value"].where(category_cost["order_value"] != 0) # Keeps the order value when it is not zero. When it is zero, pandas replaces it with a missing value so the script does not divide by zero
    ) * 100 # Converts the ratio to a percentage
    
    # Sorts the categories from the highest freight percentage to the lowest
    category_cost = category_cost.sort_values("freight_pct", ascending=False)
    
    print("\nQ3 — Freight cost as share of order value by category:") # Header for results
    print(
        category_cost[
            ["product_category", "shipments", "order_value", "freight_cost", "freight_pct"] # Selects which columns to show and in what order
        ].to_string( # converts the selected data into printable text
            index=False, # Hides pandas’ default row numbers
            formatters={"freight_pct": "{:.2f}%".format} # Displays the percentage with two decimal places and a percent sign
        )
    )
    
    # Creating the chart
    ax = sns.barplot( 
        data=category_cost, # Supplies the results table
        x="freight_pct", # Makes bar length represent freight cost as a percentage of order value
        y="product_category", # Gives each category its own row
        color="#548b62" # Colors the bars green
    )
    
    ax.set(
        title="Freight Cost as a Share of Order Value", # Sets the chart title
        xlabel="Freight cost / order value (%)", # x-axis label: describes the percentage
        ylabel="Product category" # y-axis labels: names the percentage
    )
    
    # Adjusts the chart spacing so text is less likely to overlap or be clipped
    plt.tight_layout()
    
    # Saves the chart as a PNG file in the charts folder, at a resolution of 160
    plt.savefig(CHART_DIR / "q3_freight_share_by_category.png", dpi=160)
    
    # Displays the chart
    plt.show()
    
    # Removes rows where the freight percentage could not be calculated and selects the first remaining row
    most_costly = category_cost.dropna(subset=["freight_pct"]).iloc[0]
    
    # Finding: identify the category with the greatest freight-to-order-value ratio
    print(
        f"Finding: {most_costly['product_category']} has the highest freight share " # Inserts the category name
        f"at {most_costly['freight_pct']:.2f}% of order value." # Inserts its freight percentage, rounded to two decimal places
    )
    
    # ── 8. SAVE CLEAN DATA ────────────────────────────────────────
    clean_file = OUTPUT_DIR / "clean_data.csv"
    df.to_csv(clean_file, index=False)
    print(f"\nCapstone complete. Clean data saved to {clean_file}")
    print(f"Charts saved in {CHART_DIR}")
    
if __name__ == "__main__":
    main()



