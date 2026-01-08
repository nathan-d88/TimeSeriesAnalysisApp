# Time Series Analysis Dash App

A professional Dash application for time-series data visualization with advanced styling, annotations, and multi-axis support. Upload CSV/Excel files and create report-ready figures with full GUI control.

## ✨ Latest Features

### 🖱️ Click-to-Position Annotations
**No more typing timestamps!** Simply click anywhere on the plot to set annotation coordinates. Perfect for datetime axes where manual entry is tedious.

### 📁 Drag & Drop File Upload  
Enhanced upload interface with visual feedback. Drag files directly from your file explorer or click to browse.

### 💾 Export Statistics
Download statistics tables as CSV or copy to clipboard for reports and documentation.

## Features

### Data Management
- **Drag & Drop Upload**: Visual drag-and-drop interface for CSV, Excel, and TXT files
- Upload CSV, TSV/TXT, or Excel files (with sheet selection)
- Create derived columns using pandas expressions
- Filter data with pandas query syntax
- Reset to original data anytime

### Visualization
- **Trace Types**: Line/Scatter or Bar charts
- **Color Selection**: Native HTML5 color pickers with transparency (alpha) control
- **Per-Series Styling**:
  - Individual colors with alpha channel
  - Line styles (solid, dash, dot, dash-dot)
  - Marker symbols (circle, square, diamond, triangle, x)
  - Toggle lines and/or markers
  - **Secondary Y-axis assignment** for each series

### Plot Customization
- Background colors with transparency (plot and canvas)
- Grid colors with alpha control
- Axis titles (primary and secondary Y)
- Legend positioning (top, bottom, left, right)
- Custom Plotly layout overrides via JSON

### Annotations
- **Click-to-Position**: Click anywhere on plot to set annotation coordinates (no manual timestamp entry!)
- **Text Annotations**: Add labels with custom position, size, and color
- **Shape Annotations**:
  - Rectangle
  - Circle
  - Line
  - Horizontal line (span entire plot)
  - Vertical line (span entire plot)
  - All with color and transparency control

### Analysis
- Statistical summary table with customizable percentiles
- **Export to CSV**: Download statistics table for reports
- **Copy to Clipboard**: Browser-based table copying
- Per-series popup analysis with outlier detection (IQR method)
- Data preview table (first 50 rows)

## Setup

### Requirements
- Python 3.10+

### Installation
```bash
pip install -r requirements_dash.txt
```

## Usage

### Run the App
```bash
python app_dash.py
```
App will run on: **http://127.0.0.1:8050**

### Workflow

1. **Upload Data**: 
   - **Drag & drop** your file into the upload box, or
   - Click "Click to Upload" to browse files
2. **Select Columns**: Choose X-axis and value columns
3. **Style Series**: 
   - Set colors using color pickers
   - Adjust transparency with alpha sliders
   - Choose line styles and markers
   - Assign to primary (left) or secondary (right) Y-axis
4. **Add Annotations**:
   - **Click on the plot** to position annotations automatically
   - Text: Enter text, adjust size and color
   - Shapes: Select type, click for coordinates, set color and opacity
5. **Customize Layout**: Adjust backgrounds, grids, and titles
6. **Analyze**: 
   - View statistics table
   - **Download as CSV** or copy to clipboard
   - Open series popup for outlier analysis

### Example: Secondary Y-Axis
Perfect for comparing data with different scales (e.g., temperature vs pressure):
- Assign temperature series to primary Y-axis (left)
- Assign pressure series to secondary Y-axis (right)
- Set different titles for each axis

### Example: Annotations
- Add horizontal line at y=100 to mark threshold
- Add text "Peak Event" at specific timestamp
- Add shaded rectangle to highlight time period

## Advanced Features

### Derived Columns
Create calculated columns:
- Expression: `temperature * 1.8 + 32` (Celsius to Fahrenheit)
- Expression: `np.log(value)` (logarithmic transformation)

### Filtering
Remove noise/outliers:
- `quality_flag == 1` (keep only quality data)
- `value.between(0, 100)` (remove out-of-range)
- `timestamp > '2024-01-01'` (filter by date)

### Custom Layout Overrides
Add any Plotly layout property as JSON:
```json
{
  "title": {"text": "My Report", "font": {"size": 20}},
  "yaxis": {"type": "log"},
  "xaxis": {"tickformat": "%Y-%m-%d"}
}
```

## Tips

- **Transparency**: Use alpha < 1 for overlapping data or background highlights
- **Secondary Y-axis**: Essential when series have different units or magnitudes  
- **Annotations**: Add context to your plots for presentations and reports
- **Color Pickers**: Visual selection is faster than typing hex codes
- **Save/Export**: Use Plotly's built-in camera icon to download plots

## Why Dash?

This app uses Dash instead of Shiny for Python because:
- ✅ Native HTML5 color picker widgets
- ✅ Better transparency/alpha control
- ✅ More mature Plotly integration
- ✅ Larger ecosystem and community
- ✅ Better for production deployments

## Files

- `app_dash.py` - Main application
- `requirements_dash.txt` - Dependencies
- `test_data.csv` - Sample time-series data
- `test_data.xlsx` - Sample Excel data
