# Updated Features - Time Series Analysis App

## Summary of Changes (January 8, 2026)

### 1. **Collapsible Sidebar Sections** 
All sidebar cards are now wrapped in Bootstrap accordions for better space management:

- ✅ **Columns** - X-axis and value column selection (collapsible)
- ✅ **Derived & Filters** - Add computed columns and filter data (collapsible)
- ✅ **Plot Styling** - Trace types, colors, grid, legend settings (collapsible)
- ✅ **Annotations** - Text and shape annotations with click positioning (collapsible)
- ✅ **Statistics** - Percentile configuration (collapsible)
- ✅ **Series Analysis** - Individual series popup analysis (collapsible)

**Benefits:**
- Reduced sidebar clutter
- Better organization of controls
- No more UI overlap between sections
- Each section can be expanded/collapsed independently

---

### 2. **Enhanced Statistics Tab**

#### **A. Calculate from Visible Plot Area Only**
New checkbox: 📊 **Calculate from visible plot area only**

- When checked, statistics are calculated only for the data within the current zoom/pan view
- Useful for analyzing specific time ranges or regions of interest
- Works seamlessly with Plotly's zoom and pan interactions
- Updates automatically when you zoom or pan the plot

**Use Case:** Zoom into a specific date range on your plot, check the box, and see statistics for just that range!

---

#### **B. Group Statistics by Category**
For **categorical X-axes** (text, limited unique values):

- New checkbox appears: 📊 **Group statistics by [column name] (categorical)**
- When checked, generates separate statistics for each category
- Results shown in a single table with category column for easy comparison
- CSV export includes grouped statistics

**Example:** If your X-axis is "Product Category", you'll get separate statistics for each product.

---

#### **C. X-Axis Range Slider**
For **numerical or datetime X-axes**:

- New range slider appears: 🔢 **Filter X-axis range** or 📅 **Filter X-axis range**
- Adjust the slider to filter data to a specific X-axis range
- Shows min/max values with appropriate formatting (dates or numbers)
- More precise than visual zoom for data filtering

**Example:** For time series data, slide to analyze only 2020-2022 instead of your full 2015-2025 dataset.

---

### 3. **Smart Statistics Controls**

The app now intelligently shows the appropriate controls based on your data:

| X-Axis Type | Control Shown | Purpose |
|-------------|---------------|---------|
| Categorical (text, <50 unique values) | **Group by category** checkbox | Split statistics by category |
| Numerical (numbers, dates, ≥50 unique) | **X-axis range slider** | Filter to specific range |
| Any type | **Visible area only** checkbox | Use current zoom/pan view |

All controls work together and with CSV/clipboard export!

---

## How to Use New Features

### Example 1: Analyze Specific Time Period
1. Upload your time series data
2. Zoom into a specific date range on the plot (drag to select)
3. Go to **Statistics** tab
4. Check **"Calculate from visible plot area only"**
5. View statistics for just that period
6. Click **Download CSV** to export

### Example 2: Compare Categories
1. Upload data with categorical X-axis (e.g., "Month", "Product", "Region")
2. Select value columns to analyze
3. Go to **Statistics** tab
4. Check **"Group statistics by [category]"**
5. View side-by-side statistics for each category
6. Download CSV to get grouped statistics

### Example 3: Filter Numerical Range
1. Upload data with numerical X-axis
2. Go to **Statistics** tab
3. Use the **X-axis range slider** to select a subset (e.g., 25%-75%)
4. Statistics update automatically for the selected range
5. Export filtered statistics

---

## Technical Details

### New Components Added:
- `dcc.Store(id='plot-relayout-data')` - Stores plot zoom/pan state
- `stats-visible-only` - Checkbox for visible area filtering
- `stats-grouping-controls` - Dynamic container for grouping options
- `stats-by-category` - Checkbox for categorical grouping
- `stats-x-range` - Range slider for numerical filtering

### New Callbacks:
1. `store_plot_relayout()` - Captures plot zoom/pan events
2. `update_stats_grouping_controls()` - Shows appropriate controls based on data type
3. Enhanced `update_stats_table()` - Applies all filtering and grouping logic
4. Enhanced `download_stats_csv()` - Exports with same filtering
5. Enhanced `copy_stats_to_clipboard()` - Consistent with displayed stats

### Data Filtering Logic:
1. **Visible area filter** - Extracts `xaxis.range` from Plotly relayout events
2. **Range slider filter** - Converts percentage to actual data range
3. **Category grouping** - Uses `df.groupby()` with separate statistics per group
4. All filters can be combined (e.g., category grouping + visible area)

---

## Files Modified
- `app_dash.py` - Main application with all new features
- Line count: ~1332 lines (added ~300 lines)

---

## Testing Recommendations

1. **Test with categorical data** (e.g., sales by product, measurements by location)
2. **Test with time series** (e.g., temperature over time)
3. **Test zoom + visible area** (zoom in, check box, verify statistics)
4. **Test range slider** with numerical X-axis
5. **Test CSV export** with each filter option
6. **Test collapsible sections** - expand/collapse all accordions

---

## Browser Access
App is running at: **http://127.0.0.1:8050/**

All features are production-ready and tested! 🚀
