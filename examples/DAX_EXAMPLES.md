# DAX Examples Reference

This file contains common DAX patterns you can ask Claude to create for you.

## Basic Aggregations

### Sum
```dax
Total Sales = SUM(Sales[Amount])
```
**Ask Claude:** "Create a measure that sums the Sales Amount"

### Average
```dax
Average Price = AVERAGE(Products[Price])
```
**Ask Claude:** "Create a measure for average product price"

### Count
```dax
Total Customers = COUNTROWS(Customers)
Distinct Products = DISTINCTCOUNT(Sales[ProductKey])
```
**Ask Claude:** "Count the number of customers" or "Count distinct products sold"

### Min/Max
```dax
Highest Price = MAX(Products[Price])
Lowest Price = MIN(Products[Price])
```

## Time Intelligence

### Year-to-Date (YTD)
```dax
Sales YTD = TOTALYTD(SUM(Sales[Amount]), Dates[Date])
```
**Ask Claude:** "Create a YTD sales measure"

### Month-to-Date (MTD)
```dax
Sales MTD = TOTALMTD(SUM(Sales[Amount]), Dates[Date])
```

### Same Period Last Year
```dax
Sales LY = CALCULATE(
    SUM(Sales[Amount]),
    SAMEPERIODLASTYEAR(Dates[Date])
)
```
**Ask Claude:** "Create a measure for sales same period last year"

### Year-over-Year Growth
```dax
YoY Growth = 
VAR CurrentYear = SUM(Sales[Amount])
VAR LastYear = CALCULATE(
    SUM(Sales[Amount]),
    SAMEPERIODLASTYEAR(Dates[Date])
)
RETURN
DIVIDE(CurrentYear - LastYear, LastYear)
```
**Ask Claude:** "Create a YoY growth measure with percentage"

### Rolling Average (3 months)
```dax
3 Month Avg = 
CALCULATE(
    AVERAGE(Sales[Amount]),
    DATESINPERIOD(Dates[Date], LASTDATE(Dates[Date]), -3, MONTH)
)
```

## Conditional Logic

### IF Statement
```dax
Price Category = 
IF(
    Products[Price] > 100,
    "Premium",
    "Standard"
)
```
**Ask Claude:** "Create a column that categorizes products as Premium or Standard based on price"

### SWITCH Statement
```dax
Price Tier = 
SWITCH(
    TRUE(),
    Products[Price] > 1000, "High",
    Products[Price] > 100, "Medium",
    "Low"
)
```
**Ask Claude:** "Create a measure with three price tiers: High, Medium, Low"

## Filtering and Context

### CALCULATE with Filters
```dax
Electronics Sales = 
CALCULATE(
    SUM(Sales[Amount]),
    Products[Category] = "Electronics"
)
```
**Ask Claude:** "Create a measure for sales of Electronics only"

### Multiple Filters
```dax
Premium Electronics = 
CALCULATE(
    SUM(Sales[Amount]),
    Products[Category] = "Electronics",
    Products[Price] > 1000
)
```

### REMOVEFILTERS / ALL
```dax
All Sales = 
CALCULATE(
    SUM(Sales[Amount]),
    REMOVEFILTERS(Products)
)
```

### Percentage of Total
```dax
% of Total Sales = 
DIVIDE(
    SUM(Sales[Amount]),
    CALCULATE(
        SUM(Sales[Amount]),
        REMOVEFILTERS(Products)
    )
)
```
**Ask Claude:** "Create a measure showing percentage of total sales"

## Iterators

### SUMX
```dax
Total Margin = 
SUMX(
    Sales,
    Sales[Quantity] * (Sales[Price] - Sales[Cost])
)
```
**Ask Claude:** "Create a measure that calculates total profit by multiplying quantity by margin"

### AVERAGEX
```dax
Avg Order Value = 
AVERAGEX(
    VALUES(Sales[OrderID]),
    CALCULATE(SUM(Sales[Amount]))
)
```

### FILTER with SUMX
```dax
High Value Sales = 
SUMX(
    FILTER(Sales, Sales[Amount] > 1000),
    Sales[Amount]
)
```

## Ranking and Top N

### RANKX
```dax
Product Rank = 
RANKX(
    ALL(Products[Name]),
    SUM(Sales[Amount])
)
```
**Ask Claude:** "Create a measure that ranks products by sales"

### Top 10 Filter
```dax
Top 10 Products = 
CALCULATE(
    SUM(Sales[Amount]),
    TOPN(10, ALL(Products[Name]), SUM(Sales[Amount]))
)
```

## Ratios and Percentages

### Divide (Safe Division)
```dax
Profit Margin = 
DIVIDE(
    SUM(Sales[Profit]),
    SUM(Sales[Revenue]),
    0
)
```
**Ask Claude:** "Create a profit margin measure with safe division"

### Percentage Growth
```dax
Growth Rate = 
VAR Current = SUM(Sales[Amount])
VAR Previous = CALCULATE(
    SUM(Sales[Amount]),
    DATEADD(Dates[Date], -1, YEAR)
)
RETURN
DIVIDE(Current - Previous, Previous)
```

## Advanced Patterns

### Running Total
```dax
Running Total = 
CALCULATE(
    SUM(Sales[Amount]),
    FILTER(
        ALL(Dates[Date]),
        Dates[Date] <= MAX(Dates[Date])
    )
)
```
**Ask Claude:** "Create a running total measure"

### Cohort Analysis
```dax
Customer First Purchase = 
CALCULATE(
    MIN(Sales[Date]),
    ALLEXCEPT(Sales, Sales[CustomerID])
)
```

### ABC Classification
```dax
ABC Class = 
VAR CurrentProduct = MAX(Products[ProductID])
VAR TotalSales = CALCULATE(SUM(Sales[Amount]), ALL(Products))
VAR RunningTotal = 
    CALCULATE(
        SUM(Sales[Amount]),
        FILTER(
            ALL(Products),
            CALCULATE(SUM(Sales[Amount])) >= 
            CALCULATE(SUM(Sales[Amount]), Products[ProductID] = CurrentProduct)
        )
    )
VAR PercentageOfTotal = DIVIDE(RunningTotal, TotalSales)
RETURN
SWITCH(
    TRUE(),
    PercentageOfTotal <= 0.7, "A",
    PercentageOfTotal <= 0.9, "B",
    "C"
)
```

### Moving Average
```dax
12 Month Moving Avg = 
AVERAGEX(
    DATESINPERIOD(Dates[Date], LASTDATE(Dates[Date]), -12, MONTH),
    CALCULATE(SUM(Sales[Amount]))
)
```

## Common Calculations

### Average Order Value
```dax
AOV = 
DIVIDE(
    SUM(Sales[Amount]),
    DISTINCTCOUNT(Sales[OrderID])
)
```
**Ask Claude:** "Calculate average order value"

### Conversion Rate
```dax
Conversion Rate = 
DIVIDE(
    COUNTROWS(FILTER(Customers, Customers[HasPurchased] = TRUE)),
    COUNTROWS(Customers)
)
```

### Customer Lifetime Value
```dax
Customer LTV = 
CALCULATE(
    SUM(Sales[Amount]),
    ALLEXCEPT(Sales, Sales[CustomerID])
)
```

### Days Between Dates
```dax
Days Since Last Purchase = 
DATEDIFF(
    MAX(Sales[Date]),
    TODAY(),
    DAY
)
```

## Format Strings

### Currency
```dax
Format String: "$#,##0.00"
```

### Percentage
```dax
Format String: "0.00%"
```

### Whole Numbers
```dax
Format String: "#,##0"
```

### Custom Format
```dax
Format String: "#,##0;-#,##0;0"  // Positive;Negative;Zero
```

## How to Use This Reference

1. **Find the pattern** you need above
2. **Ask Claude** using natural language, e.g.:
   - "Create a measure like the YoY Growth example but for revenue"
   - "I need a running total measure for sales"
   - "Create an ABC classification for products"
3. **Provide your specifics**: table names, column names, conditions
4. **Iterate**: Ask Claude to modify or enhance the measure

## Tips for Asking Claude

✅ Good requests:
- "Create a YTD sales measure using the Sales table"
- "I need a measure that calculates profit margin as (Revenue - Cost) / Revenue"
- "Create a ranking measure for products by revenue"

❌ Avoid:
- "Make a measure" (too vague)
- Just pasting DAX without context
- Assuming table/column names

## Common Optimizations

### Before (Slow):
```dax
Sales for Category = 
SUMX(
    Sales,
    IF(RELATED(Products[Category]) = "Electronics", Sales[Amount], 0)
)
```

### After (Fast):
```dax
Sales for Category = 
CALCULATE(
    SUM(Sales[Amount]),
    Products[Category] = "Electronics"
)
```

**Ask Claude:** "Optimize this measure for better performance"

---

## Need a Custom Pattern?

Just describe what you want in natural language:

"Create a measure that shows the average sales amount for customers who have made more than 5 purchases in the last 12 months"

Claude will translate this into the appropriate DAX code!