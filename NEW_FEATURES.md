# New Features Quick Guide

## 🎯 Click-to-Position Annotations

**Problem Solved**: No more typing nanosecond timestamps!

### How to Use:
1. Navigate to the **Annotations** section in the sidebar
2. **Click anywhere on the plot** where you want to add an annotation
3. The X and Y coordinates automatically populate in the annotation fields
4. Type your annotation text
5. Adjust size and color as needed
6. Click "Add Text"

**Pro Tip**: For datetime X-axes, clicking handles the timestamp conversion automatically!

---

## 📁 Drag & Drop File Upload

**Enhanced Upload Interface**: More intuitive file handling

### How to Use:
1. Look for the large **drag & drop box** at the top of the sidebar
2. **Option 1**: Drag a file from your file explorer directly into the box
3. **Option 2**: Click the "Click to Upload" link to browse files
4. Supports: CSV, TXT, TSV, Excel (.xls, .xlsx)

**Visual Feedback**: 
- Dashed blue border indicates drop zone
- Hover shows cursor change
- Clear "Drag & Drop or Click to Upload" message

---

## 💾 Export Statistics to CSV

**Export Your Analysis**: Save statistics tables for reports

### How to Use:
1. Go to the **Statistics** tab
2. Configure your desired percentiles
3. Select value columns to analyze
4. Click **"💾 Download CSV"** button at the top
5. File saves as `statistics.csv` in your Downloads folder

**What's Included**:
- Count, mean, std, min, max
- All custom percentiles (25%, 50%, 75%, or your custom values)
- All selected numeric columns

---

## 📋 Copy Statistics (Browser Function)

### How to Use:
1. Go to the **Statistics** tab  
2. Click **"📋 Copy to Clipboard"** button
3. Use your browser's built-in table copy function:
   - Select the table cells you want
   - Right-click → Copy
   - Or Ctrl+C after selecting
4. Paste into Excel, Word, or any application

**Note**: Due to browser security, direct clipboard access requires user interaction with the table itself.

---

## 🖱️ Complete Workflow Example

### Scenario: Analyzing Temperature Data with Annotations

1. **Upload Data**:
   - Drag `temperature_data.csv` into the upload box
   - Data loads automatically

2. **Create Plot**:
   - X-axis: timestamp
   - Value columns: temperature, humidity

3. **Add Peak Annotation**:
   - **Click on the highest temperature point** in the plot
   - Coordinates auto-fill
   - Type: "Peak Temperature Event"
   - Add Text

4. **Highlight Problem Period**:
   - Go to Shape Annotation
   - Select "Rectangle"
   - **Click plot** for X0/Y0 (start of period)
   - Manually enter X1/Y1 (end of period) or click again
   - Set alpha to 0.2 for semi-transparent overlay
   - Add Shape

5. **Export Analysis**:
   - Go to Statistics tab
   - Review mean, std, percentiles
   - Click "Download CSV"
   - Attach to report

---

## 🔧 Technical Details

### Click-to-Position Implementation
- Uses Plotly's `clickData` event
- Captures click coordinates: `{x: value, y: value}`
- Handles datetime conversion automatically
- Updates annotation X/Y inputs in real-time

### Drag & Drop Implementation  
- Built on `dcc.Upload` component (Dash native)
- Supports multiple file types via `accept` property
- Styled with CSS for clear visual feedback
- Base64 encoding handles file contents

### CSV Export Implementation
- Uses `dcc.Download` component
- Leverages pandas `to_csv()` method
- Includes all statistics from current view
- Filename: `statistics.csv` (timestamped optionally)

---

## 💡 Tips & Tricks

### Annotation Positioning
- **Zoom in** on the plot area before clicking for precise positioning
- Click directly on data points for exact alignment
- For shapes, click twice to set opposite corners
- Use the clear button to remove all annotations and start over

### File Upload
- **Drag multiple** files won't work (single file mode)
- Excel files: specify sheet name in the input box
- Large files (>10MB) may take a moment to load
- Progress indication appears in feedback area

### Statistics Export
- **Change percentiles** before exporting (e.g., "5,10,90,95")
- Export updates when you change column selection
- CSV format is Excel-compatible (opens directly)
- Use for backup or sharing analysis with collaborators

### Browser Compatibility
- Drag & drop: Works in all modern browsers
- Click events: Full support (Chrome, Firefox, Edge, Safari)
- Download: Automatic in most browsers, may prompt in some

---

## 🐛 Troubleshooting

**Annotations not appearing?**
- Check that X/Y values are within plot range
- For datetime X-axis, ensure format matches your data
- Click "Clear All Annotations" and try again

**Drag & Drop not working?**
- Ensure you're dragging over the dashed box area
- Try clicking "Click to Upload" instead
- Check file type is supported (CSV, Excel, TXT)

**CSV download not starting?**
- Check browser's download settings/permissions
- Look in Downloads folder (may auto-download)
- Try different browser if issue persists

**Click coordinates not capturing?**
- Ensure plot has rendered completely
- Try clicking on a data point directly
- Check browser console for any errors

---

## 🎨 Customization Ideas

Combine these features for professional results:

1. **Report-Ready Figures**:
   - Click to add annotations at key events
   - Add semi-transparent rectangles for context
   - Export statistics table for figure caption
   - Screenshot plot with annotations

2. **Interactive Exploration**:
   - Drag & drop new datasets quickly
   - Click points to annotate outliers
   - Export different percentile combinations
   - Compare multiple analyses

3. **Presentation Mode**:
   - Large text annotations for visibility
   - High-contrast colors for shapes
   - Download stats for backup slides
   - Clear annotations between demo sections
