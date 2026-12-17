import pandas as pd
from sqlalchemy import create_engine

# Load the sales, calendar and selling price datasets
sales = pd.read_csv("./dataset/sales_train_evaluation.csv")
calendar = pd.read_csv("./dataset/calendar.csv")
prices = pd.read_csv("./dataset/sell_prices.csv")

#Checking data quality (Duplicates, Dimension)
def data_quality_assessment(sales, calendar, prices):
    datasets = {
        "Sales": sales,
        "Calendar": calendar,
        "Prices": prices
    }

    for name, df in datasets.items():
        print(f"\n{name} Dataset")
        print("-" * 40)

        print("Shape:", df.shape)
        print("Missing values:", df.isna().sum().sum())
        print("Duplicate rows:", df.duplicated().sum())

        memory = df.memory_usage(deep=True).sum()
        print(f"Memory (MB): {memory / 1024**2:.2f}")
        
data_quality_assessment(sales, calendar, prices)

#Inspect Categorical classes
def data_inspection(sales):
    print("\nSales Dataset Inspection")
    print("-" * 40)

    print("\nStores:", sales["store_id"].unique())
    print("\nStates:", sales["state_id"].unique())
    print("\nCategories:", sales["cat_id"].unique())
    print("\nUnique products:", sales["item_id"].nunique())

data_inspection(sales)

# Examine column names and data types
def column_inspection(sales, calendar, prices):

    print("\nSales Dataset Columns")
    print("-" * 40)
    print(sales.columns[:15].tolist())

    print("\nCalendar Dataset Columns")
    print("-" * 40)
    print(calendar.dtypes)

    print("\nPrices Dataset Columns")
    print("-" * 40)
    print(prices.dtypes)

    print("\nSales Dataset Data Types")
    print("-" * 40)
    print(sales.dtypes.value_counts())
    
column_inspection(sales, calendar, prices)

# Validate the uniqueness of potential primary and composite keys across the datasets.
def key_validation(sales, calendar, prices):

    print("\nKey Validation")
    print("-" * 40)

    # Check unique sales record identifiers
    print("Duplicate sales IDs:",
          sales.duplicated(subset=["id"]).sum())

    # Check unique product-store combinations
    print("Duplicate product-store combinations:",
          sales.duplicated(
              subset=["item_id", "store_id"]
          ).sum())

    # Check unique day identifiers
    print("Duplicate calendar days:",
          calendar.duplicated(subset=["d"]).sum())

    # Check unique dates
    print("Duplicate calendar dates:",
          calendar.duplicated(subset=["date"]).sum())

    # Check unique weekly product prices per store
    print("Duplicate price keys:",
          prices.duplicated(
              subset=["store_id", "item_id", "wm_yr_wk"]
          ).sum())

key_validation(sales, calendar, prices)

# Analyze the count and percentage of missing values
def missing_value_analysis(calendar):
    print("\nCalendar Missing Value Analysis")
    print("-" * 40)

    missing = calendar.isna().sum()

    percentage = (missing / len(calendar)) * 100

    missing_report = pd.DataFrame({
        "Missing Values": missing,
        "Percentage": percentage.round(2)
    })

    print(missing_report)

missing_value_analysis(calendar)

# Handle missing event-related values
def calendar_cleaning(calendar):
    
    print("\nCalendar Missing Value Handling")
    print("-" * 40)
    
    event_columns = [
        "event_name_1",
        "event_type_1",
        "event_name_2",
        "event_type_2"
    ]

    print("Missing values before cleaning:",
          calendar.isna().sum().sum())

    calendar[event_columns] = (
        calendar[event_columns].fillna("No_Event")
    )

    print("Missing values after cleaning:",
          calendar.isna().sum().sum())
    
    #Convert date column to datetime format
    calendar["date"] = pd.to_datetime(calendar["date"],format="%Y-%m-%d")
    
    return calendar


calendar = calendar_cleaning(calendar)


def numerical_validation(sales, prices):

    day_columns = [
        col for col in sales.columns
        if col.startswith("d_")
    ]

    print("\nNumerical Validation")
    print("-" * 40)

    print("Minimum sales:",sales[day_columns].min().min())

    print("Maximum sales:",sales[day_columns].max().max())

    print("Minimum price:",prices["sell_price"].min())

    print("Maximum price:",prices["sell_price"].max())
    
numerical_validation(sales, prices)

# Extract separate product and store entities
def extract_entities(sales):
    
    # Reduce data redundancy and data normalization.
    products = sales[
        ["item_id", "dept_id", "cat_id"]
    ].drop_duplicates().reset_index(drop=True)

    stores = sales[
        ["store_id", "state_id"]
    ].drop_duplicates().reset_index(drop=True)

    print("\nEntity Extraction")
    print("-" * 40)

    print("Products:", products.shape)
    print("Stores:", stores.shape)

    return products, stores

products, stores = extract_entities(sales)

#Transform sales dataset (Wide Format -> Long Format)
def sales_transformation(sales):

    #BEFORE TRANSFORM: SALES RECORDS
    expected_rows = len(sales) * 1941

    original_total_sales = sales.loc[
        :, "d_1":"d_1941"
    ].sum().sum()

    day_columns = [
        col for col in sales.columns
        if col.startswith("d_")
    ]

    #TRANSFORM
    sales = sales.melt(
        id_vars=[
            "item_id",
            "dept_id",
            "cat_id",
            "store_id",
            "state_id"
        ],
        value_vars=day_columns,
        var_name="d",
        value_name="units_sold"
    )

    #AFTER TRANSFORMATION: VALIDATE
    print("\nTransformation Validation")
    print("-" * 40)

    print("Row count preserved:",
          len(sales) == expected_rows)

    print("Total sales preserved:",
          sales["units_sold"].sum() == original_total_sales)

    print("Missing values:",
          sales.isna().sum().sum())
    
    return sales

sales = sales_transformation(sales)

#Moving cleaned data to database
def database_insertion(sales, calendar, prices):

    print("\nConnecting To Database")
    print("-"*40)
    
    engine = create_engine("mysql+mysqlconnector://root:1234@localhost/demand_forecasting")
    
    calendar.to_sql(
        "calendar", engine,
        if_exists="append",
        index=False,
        chunksize=10000
    )

    prices.to_sql(
        "prices", engine,
        if_exists="append",
        index=False,
        chunksize=10000
    )

    sales.to_csv(
        "E:/MySQL/Uploads/sales_processed.csv",
        index=False,
        lineterminator="\n"
    )

    print("Data Inserted Successfully.")
    engine.dispose()

database_insertion(sales, calendar, prices)
