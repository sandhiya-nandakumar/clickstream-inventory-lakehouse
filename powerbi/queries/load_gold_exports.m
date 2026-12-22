let
    GoldFolder = "D:\\clickstream-inventory-lakehouse\\clickstream-inventory-lakehouse\\powerbi\\data",
    LoadCsv = (fileName as text) =>
        let
            Source = Csv.Document(
                File.Contents(GoldFolder & "\\" & fileName),
                [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
            ),
            Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true])
        in
            Headers,
    FactCustomerEvents = LoadCsv("fact_customer_events.csv"),
    FactSales = LoadCsv("fact_sales.csv"),
    FactInventory = LoadCsv("fact_inventory.csv"),
    DimProduct = LoadCsv("dim_product.csv"),
    DimCustomer = LoadCsv("dim_customer.csv"),
    DimDate = LoadCsv("dim_date.csv"),
    DimCategory = LoadCsv("dim_category.csv"),
    DailySalesPerformance = LoadCsv("daily_sales_performance.csv"),
    DataQualitySummary = LoadCsv("data_quality_summary.csv")
in
    [
        fact_customer_events = FactCustomerEvents,
        fact_sales = FactSales,
        fact_inventory = FactInventory,
        dim_product = DimProduct,
        dim_customer = DimCustomer,
        dim_date = DimDate,
        dim_category = DimCategory,
        daily_sales_performance = DailySalesPerformance,
        data_quality_summary = DataQualitySummary
    ]
