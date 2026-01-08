import base64
import io
import json
from pathlib import Path
from typing import Optional

import dash
import dash_bootstrap_components as dbc
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, State, callback_context, dash_table, dcc, html

# Helpers


def load_dataframe(contents: str, filename: str, sheet_name: Optional[str]) -> pd.DataFrame:
    """Load dataframe from uploaded file contents."""
    content_type, content_string = contents.split(',')
    decoded = base64.b64decode(content_string)
    ext = Path(filename).suffix.lower()
    
    if ext in {'.csv', '.txt'}:
        return pd.read_csv(io.StringIO(decoded.decode('utf-8')))
    elif ext == '.tsv':
        return pd.read_csv(io.StringIO(decoded.decode('utf-8')), sep='\t')
    elif ext in {'.xls', '.xlsx'}:
        return pd.read_excel(io.BytesIO(decoded), sheet_name=sheet_name or 0)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def parse_percentiles(text: str) -> list[float]:
    """Parse comma-separated percentiles."""
    if not text or not text.strip():
        return [0.25, 0.5, 0.75]
    vals = []
    for part in text.split(','):
        try:
            v = float(part.strip())
            if v > 1:
                v = v / 100.0
            if 0 < v < 1:
                vals.append(v)
        except ValueError:
            continue
    return sorted(set(round(v, 4) for v in vals)) or [0.25, 0.5, 0.75]


def detect_outliers(series: pd.Series):
    """Detect outliers using IQR method."""
    clean = pd.to_numeric(series, errors='coerce').dropna()
    if clean.empty:
        return clean, np.nan, np.nan
    q1, q3 = np.percentile(clean, [25, 75])
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    mask = (clean < lower) | (clean > upper)
    return clean[mask], lower, upper


def coerce_datetime(series: pd.Series) -> pd.Series:
    """Try to convert series to datetime."""
    try:
        return pd.to_datetime(series)
    except Exception:
        return series


# Initialize app
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True
)

# Layout
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H2("Time Series Analysis App", className="text-primary mb-4"),
        ])
    ]),
    
    dbc.Row([
        # Sidebar
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H5("Data", className="card-title"),
                    dcc.Upload(
                        id='upload-data',
                        children=html.Div([
                            '📁 Drag & Drop or ',
                            html.A('Click to Upload', style={'color': '#007bff', 'text-decoration': 'underline'}),
                            html.Br(),
                            html.Small('CSV, Excel, or TXT files', className='text-muted')
                        ], style={
                            'width': '100%',
                            'height': '80px',
                            'lineHeight': '80px',
                            'borderWidth': '2px',
                            'borderStyle': 'dashed',
                            'borderRadius': '8px',
                            'borderColor': '#007bff',
                            'textAlign': 'center',
                            'backgroundColor': '#f8f9fa',
                            'cursor': 'pointer',
                            'padding': '10px'
                        }),
                        multiple=False
                    ),
                    dbc.Row([
                        dbc.Col([
                            dcc.Dropdown(id='sheet-name', placeholder='Select Excel sheet', clearable=True),
                        ], width=8),
                        dbc.Col([
                            dbc.Button("↻", id='reset-btn', color="secondary", size="sm", className="w-100", title="Reset to uploaded data"),
                        ], width=4),
                    ], className="mt-2"),
                    html.Hr(),
                    
                    dbc.Accordion([
                        dbc.AccordionItem([
                            dbc.Label("X axis"),
                            dcc.Dropdown(id='x-col', clearable=False),
                            dbc.Label("Value columns", className="mt-2"),
                            dcc.Dropdown(id='value-cols', multi=True),
                        ], title="Columns", item_id="columns"),
                        
                        dbc.AccordionItem([
                            dbc.Input(id='derived-name', placeholder='New column name', className="mb-2"),
                            dbc.Input(id='derived-expr', placeholder='Expression (e.g., col1 + col2)', className="mb-2"),
                            dbc.Button("Add derived column", id='add-derived-btn', color="info", size="sm", className="w-100"),
                            dbc.Input(id='filter-expr', placeholder='Filter (e.g., quality == 1)', className="mt-2 mb-2"),
                            dbc.Button("Apply filter", id='apply-filter-btn', color="info", size="sm", className="w-100"),
                            html.Div(id='feedback', className="mt-2 text-info small"),
                        ], title="Derived & Filters", item_id="derived"),
                    ], start_collapsed=True, always_open=True, flush=True),
                    html.Hr(),
                    
                    dbc.Accordion([
                        dbc.AccordionItem([
                            dbc.Label("Trace type"),
                            dcc.Dropdown(
                                id='trace-type',
                                options=[
                                    {'label': 'Line/Scatter', 'value': 'scatter'},
                                    {'label': 'Bar', 'value': 'bar'}
                                ],
                                value='scatter',
                                clearable=False
                            ),
                            dbc.Input(id='x-title', placeholder='X axis title', className="mt-2"),
                            dbc.Input(id='y-title', placeholder='Y axis title', className="mt-2"),
                            dbc.Input(id='y2-title', placeholder='Secondary Y axis title (optional)', className="mt-2"),
                            
                            dbc.Row([
                                dbc.Col([
                                    dbc.Label("Plot BG", className="small"),
                                    dbc.Input(type="color", id='bg-color', value='#ffffff', className="form-control-color w-100"),
                                    dbc.Label("Alpha", className="small mt-1"),
                                    dcc.Slider(id='bg-alpha', min=0, max=1, step=0.1, value=1, marks={0: '0', 1: '1'}),
                                ], width=4),
                                dbc.Col([
                                    dbc.Label("Canvas BG", className="small"),
                                    dbc.Input(type="color", id='paper-color', value='#ffffff', className="form-control-color w-100"),
                                    dbc.Label("Alpha", className="small mt-1"),
                                    dcc.Slider(id='paper-alpha', min=0, max=1, step=0.1, value=1, marks={0: '0', 1: '1'}),
                                ], width=4),
                                dbc.Col([
                                    dbc.Label("Grid", className="small"),
                                    dbc.Input(type="color", id='grid-color', value='#e5e5e5', className="form-control-color w-100"),
                                    dbc.Label("Alpha", className="small mt-1"),
                                    dcc.Slider(id='grid-alpha', min=0, max=1, step=0.1, value=1, marks={0: '0', 1: '1'}),
                                ], width=4),
                            ], className="mt-2"),
                            
                            dbc.Row([
                                dbc.Col([
                                    dbc.Checkbox(id='show-xgrid', label='X grid', value=True),
                                ], width=6),
                                dbc.Col([
                                    dbc.Checkbox(id='show-ygrid', label='Y grid', value=True),
                                ], width=6),
                            ], className="mt-2"),
                            
                            dbc.Label("Legend position", className="mt-2"),
                            dcc.Dropdown(
                                id='legend-pos',
                                options=[
                                    {'label': 'Top', 'value': 'top'},
                                    {'label': 'Bottom', 'value': 'bottom'},
                                    {'label': 'Right', 'value': 'right'},
                                    {'label': 'Left', 'value': 'left'},
                                ],
                                value='top',
                                clearable=False
                            ),
                            
                            dbc.Textarea(
                                id='layout-overrides',
                                placeholder="Custom layout overrides (JSON)",
                                className="mt-2",
                                style={'height': '80px', 'font-size': '12px'}
                            ),
                        ], title="Plot Styling", item_id="styling"),
                    ], start_collapsed=True, always_open=True, flush=True),
                    html.Hr(),
                    
                    dbc.Accordion([
                        dbc.AccordionItem([
                            dbc.RadioItems(
                                id='annot-mode',
                                options=[
                                    {'label': '📝 Text', 'value': 'text'},
                                    {'label': '🔷 Shape', 'value': 'shape'},
                                ],
                                value='text',
                                inline=True,
                                className="mb-2"
                            ),
                            dbc.Alert(
                                "💡 Click on the plot to set position",
                                color="info",
                                className="py-2 mb-2 small"
                            ),
                            
                            html.Div(id='text-annot-controls', children=[
                                dbc.Label("Text Annotation"),
                                dbc.Input(id='annot-text', placeholder='Annotation text', className="mb-2"),
                                dbc.Row([
                                    dbc.Col([dbc.Input(id='annot-x', placeholder='X (or click plot)', type='text')], width=4),
                                    dbc.Col([dbc.Input(id='annot-y', placeholder='Y (or click plot)', type='number')], width=4),
                                    dbc.Col([dbc.Input(id='annot-size', placeholder='Size', value='12', type='number')], width=4),
                                ], className="mb-2"),
                                dbc.Input(type="color", id='annot-color', value='#000000', className="form-control-color w-100 mb-2"),
                                dbc.Button("Add Text", id='add-text-btn', color="info", size="sm", className="w-100 mb-3"),
                            ]),
                            
                            html.Div(id='shape-annot-controls', children=[
                            dcc.Dropdown(
                                id='shape-type',
                                options=[
                                    {'label': 'Rectangle', 'value': 'rect'},
                                    {'label': 'Circle', 'value': 'circle'},
                                    {'label': 'Line', 'value': 'line'},
                                    {'label': 'Horizontal Line', 'value': 'hline'},
                                    {'label': 'Vertical Line', 'value': 'vline'},
                                ],
                                value='rect',
                                clearable=False,
                                className="mb-2"
                            ),
                            dbc.Row([
                                dbc.Col([dbc.Input(id='shape-x0', placeholder='X0', type='text')], width=6),
                                dbc.Col([dbc.Input(id='shape-y0', placeholder='Y0', type='number')], width=6),
                            ], className="mb-2"),
                            dbc.Row([
                                dbc.Col([dbc.Input(id='shape-x1', placeholder='X1', type='text')], width=6),
                                dbc.Col([dbc.Input(id='shape-y1', placeholder='Y1', type='number')], width=6),
                            ], className="mb-2"),
                            dbc.Row([
                                dbc.Col([
                                    dbc.Input(type="color", id='shape-color', value='#ff0000', className="form-control-color w-100"),
                                ], width=6),
                                dbc.Col([
                                    dcc.Slider(id='shape-alpha', min=0, max=1, step=0.1, value=0.3, marks={0: '0', 1: '1'}),
                                ], width=6),
                            ], className="mb-2"),
                            dbc.Button("Add Shape", id='add-shape-btn', color="info", size="sm", className="w-100 mb-2"),
                            ], style={'display': 'none'}),
                            
                            dbc.Button("Clear All Annotations", id='clear-annot-btn', color="danger", size="sm", className="w-100"),
                        ], title="Annotations", item_id="annotations"),
                    ], start_collapsed=True, always_open=True, flush=True),
                    html.Hr(),
                    
                    dbc.Accordion([
                        dbc.AccordionItem([
                            dbc.Input(id='percentiles', placeholder='Percentiles (e.g., 10,90)', value='10,90'),
                        ], title="Statistics", item_id="statistics"),
                    ], start_collapsed=True, always_open=True, flush=True),
                    html.Hr(),
                    
                    dbc.Accordion([
                        dbc.AccordionItem([
                            dcc.Dropdown(id='analysis-target', clearable=False),
                            dbc.Button("Open series popup", id='analyze-btn', color="success", className="w-100 mt-2", size="sm"),
                        ], title="Series Analysis", item_id="series-analysis"),
                    ], start_collapsed=True, always_open=True, flush=True),
                ])
            ], className="sticky-top", style={'max-height': '100vh', 'overflow-y': 'auto'})
        ], width=3),
        
        # Main content
        dbc.Col([
            dbc.Tabs([
                dbc.Tab([
                    dcc.Graph(id='ts-plot', style={'height': '600px'}),
                    html.Hr(),
                    html.Div(id='series-controls')
                ], label="Plot"),
                dbc.Tab([
                    dbc.Row([
                        dbc.Col([
                            dbc.ButtonGroup([
                                dbc.Button("📋 Copy to Clipboard", id='copy-stats-btn', color="primary", size="sm"),
                                dbc.Button("💾 Download CSV", id='download-stats-btn', color="success", size="sm"),
                            ], className="mb-3")
                        ])
                    ]),
                    dbc.Row([
                        dbc.Col([
                            dbc.Card([
                                dbc.CardBody([
                                    html.H6("Statistics Options", className="card-title"),
                                    dbc.Checkbox(id='stats-visible-only', label='📊 Calculate from visible plot area only', value=False, className="mb-2"),
                                    html.Div(id='stats-grouping-controls'),
                                    # Hidden default components for callbacks
                                    html.Div(id='hidden-stats-controls', children=[
                                        dbc.Checkbox(id='stats-by-category', value=False),
                                        html.Div([
                                            dcc.RangeSlider(id='stats-x-range', min=0, max=100, value=[0, 100]),
                                        ]),
                                    ], style={'display': 'none'}),
                                ])
                            ], className="mb-3")
                        ])
                    ]),
                    html.Div(id='stats-feedback', className="mb-2"),
                    html.Div(id='stats-table-container'),
                    dcc.Download(id='download-stats-csv'),
                    dcc.Store(id='plot-relayout-data'),
                ], label="Statistics"),
                dbc.Tab([
                    html.Div(id='data-table-container')
                ], label="Data Preview"),
                dbc.Tab([
                    html.P("Use the 'Custom layout overrides' box to pass Plotly layout parameters as JSON."),
                    html.P("Examples:"),
                    html.Pre("{'title': {'text': 'My Plot'}}\n{'yaxis': {'range': [0, 10]}}\n{'xaxis': {'type': 'date'}}"),
                ], label="Code Overrides"),
            ])
        ], width=9)
    ]),
    
    # Modal for series analysis
    dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle(id='modal-title')),
        dbc.ModalBody(id='modal-body'),
        dbc.ModalFooter(
            dbc.Button("Close", id='close-modal', className="ms-auto", n_clicks=0)
        ),
    ], id='analysis-modal', size='xl', is_open=False),
    
    # Hidden divs for data storage
    dcc.Store(id='base-data'),
    dcc.Store(id='working-data'),
    dcc.Store(id='filename'),
    dcc.Store(id='annotations-store', data={'text': [], 'shapes': []}),
], fluid=True)


# Callbacks

@app.callback(
    [Output('sheet-name', 'options'),
     Output('sheet-name', 'value')],
    Input('upload-data', 'contents'),
    State('upload-data', 'filename'),
    prevent_initial_call=True
)
def populate_sheet_names(contents, filename):
    """Populate Excel sheet names dropdown."""
    if not contents or not filename:
        return [], None
    
    ext = Path(filename).suffix.lower()
    if ext not in {'.xls', '.xlsx'}:
        return [], None
    
    try:
        content_type, content_string = contents.split(',')
        decoded = base64.b64decode(content_string)
        excel_file = pd.ExcelFile(io.BytesIO(decoded))
        sheet_names = excel_file.sheet_names
        options = [{'label': name, 'value': name} for name in sheet_names]
        default = sheet_names[0] if sheet_names else None
        return options, default
    except Exception:
        return [], None


@app.callback(
    [Output('text-annot-controls', 'style'),
     Output('shape-annot-controls', 'style')],
    Input('annot-mode', 'value')
)
def toggle_annotation_controls(mode):
    """Show/hide annotation controls based on mode."""
    if mode == 'text':
        return {'display': 'block'}, {'display': 'none'}
    else:
        return {'display': 'none'}, {'display': 'block'}


@app.callback(
    [Output('base-data', 'data'),
     Output('working-data', 'data'),
     Output('filename', 'data'),
     Output('feedback', 'children')],
    Input('upload-data', 'contents'),
    State('upload-data', 'filename'),
    State('sheet-name', 'value'),
    prevent_initial_call=True
)
def load_data(contents, filename, sheet_name):
    """Load uploaded file."""
    if not contents:
        return None, None, None, "No file uploaded"
    try:
        df = load_dataframe(contents, filename, sheet_name)
        data = df.to_json(date_format='iso', orient='split')
        return data, data, filename, f"Loaded {df.shape[0]} rows × {df.shape[1]} columns"
    except Exception as e:
        return None, None, None, f"Error loading file: {str(e)}"


@app.callback(
    [Output('x-col', 'options'),
     Output('x-col', 'value'),
     Output('value-cols', 'options'),
     Output('value-cols', 'value'),
     Output('analysis-target', 'options'),
     Output('analysis-target', 'value')],
    Input('working-data', 'data'),
    prevent_initial_call=True
)
def update_column_selectors(data):
    """Update column dropdowns when data changes."""
    if not data:
        return [], None, [], [], [], None
    df = pd.read_json(io.StringIO(data), orient='split')
    cols = list(df.columns)
    options = [{'label': c, 'value': c} for c in cols]
    x_val = cols[0] if cols else None
    value_val = cols[1:2] if len(cols) > 1 else []
    return options, x_val, options, value_val, options, value_val[0] if value_val else None


@app.callback(
    Output('working-data', 'data', allow_duplicate=True),
    Output('feedback', 'children', allow_duplicate=True),
    Input('reset-btn', 'n_clicks'),
    State('base-data', 'data'),
    prevent_initial_call=True
)
def reset_data(n_clicks, base_data):
    """Reset working data to original upload."""
    if not base_data:
        return None, "No data to reset"
    return base_data, "Reset to uploaded data"


@app.callback(
    Output('working-data', 'data', allow_duplicate=True),
    Output('feedback', 'children', allow_duplicate=True),
    Input('add-derived-btn', 'n_clicks'),
    State('working-data', 'data'),
    State('derived-name', 'value'),
    State('derived-expr', 'value'),
    prevent_initial_call=True
)
def add_derived(n_clicks, data, name, expr):
    """Add derived column."""
    if not data:
        return data, "No data loaded"
    if not name or not expr:
        return data, "Provide column name and expression"
    try:
        df = pd.read_json(io.StringIO(data), orient='split')
        df[name] = df.eval(expr, engine='python')
        return df.to_json(date_format='iso', orient='split'), f"Added column '{name}'"
    except Exception as e:
        return data, f"Error: {str(e)}"


@app.callback(
    Output('working-data', 'data', allow_duplicate=True),
    Output('feedback', 'children', allow_duplicate=True),
    Input('apply-filter-btn', 'n_clicks'),
    State('working-data', 'data'),
    State('filter-expr', 'value'),
    prevent_initial_call=True
)
def apply_filter(n_clicks, data, expr):
    """Apply filter to data."""
    if not data:
        return data, "No data loaded"
    if not expr:
        return data, "No filter expression provided"
    try:
        df = pd.read_json(io.StringIO(data), orient='split')
        original_len = len(df)
        filtered = df.query(expr, engine='python')
        return filtered.to_json(date_format='iso', orient='split'), f"Filter applied: {len(filtered)} rows remain (was {original_len})"
    except Exception as e:
        return data, f"Filter error: {str(e)}"


@app.callback(
    Output('series-controls', 'children'),
    Input('value-cols', 'value'),
    prevent_initial_call=True
)
def update_series_controls(value_cols):
    """Generate per-series styling controls."""
    if not value_cols:
        return html.Div("Select value columns to style traces", className="text-muted")
    
    palette = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', 
               '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']
    
    cards = []
    for idx, col in enumerate(value_cols):
        cards.append(
            dbc.Card([
                dbc.CardBody([
                    html.H6(col, className="card-title"),
                    dbc.Row([
                        dbc.Col([
                            dbc.Label("Color", className="small"),
                            dbc.Input(
                                type="color",
                                id={'type': 'series-color', 'index': col},
                                value=palette[idx % len(palette)],
                                className="form-control-color w-100"
                            ),
                            dbc.Label("Alpha", className="small mt-1"),
                            dcc.Slider(
                                id={'type': 'series-alpha', 'index': col},
                                min=0, max=1, step=0.1, value=1,
                                marks={0: '0', 1: '1'}
                            ),
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Line style", className="small"),
                            dcc.Dropdown(
                                id={'type': 'line-style', 'index': col},
                                options=[
                                    {'label': 'Solid', 'value': 'solid'},
                                    {'label': 'Dash', 'value': 'dash'},
                                    {'label': 'Dot', 'value': 'dot'},
                                    {'label': 'Dash-dot', 'value': 'dashdot'},
                                ],
                                value='solid',
                                clearable=False
                            ),
                            dbc.Label("Y-axis", className="small mt-2"),
                            dcc.Dropdown(
                                id={'type': 'y-axis', 'index': col},
                                options=[
                                    {'label': 'Primary (left)', 'value': 'y'},
                                    {'label': 'Secondary (right)', 'value': 'y2'},
                                ],
                                value='y',
                                clearable=False
                            ),
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Marker", className="small"),
                            dcc.Dropdown(
                                id={'type': 'marker-symbol', 'index': col},
                                options=[
                                    {'label': 'Circle', 'value': 'circle'},
                                    {'label': 'Square', 'value': 'square'},
                                    {'label': 'Diamond', 'value': 'diamond'},
                                    {'label': 'Triangle', 'value': 'triangle-up'},
                                    {'label': 'X', 'value': 'x'},
                                ],
                                value='circle',
                                clearable=False
                            ),
                        ], width=3),
                        dbc.Col([
                            dbc.Checkbox(
                                id={'type': 'show-line', 'index': col},
                                label='Line',
                                value=True,
                                className="mt-4"
                            ),
                            dbc.Checkbox(
                                id={'type': 'show-markers', 'index': col},
                                label='Markers',
                                value=True
                            ),
                        ], width=3),
                    ])
                ])
            ], className="mb-2")
        )
    
    return html.Div(cards)


@app.callback(
    Output('ts-plot', 'figure'),
    [Input('working-data', 'data'),
     Input('x-col', 'value'),
     Input('value-cols', 'value'),
     Input('trace-type', 'value'),
     Input('x-title', 'value'),
     Input('y-title', 'value'),
     Input('y2-title', 'value'),
     Input('bg-color', 'value'),
     Input('bg-alpha', 'value'),
     Input('paper-color', 'value'),
     Input('paper-alpha', 'value'),
     Input('grid-color', 'value'),
     Input('grid-alpha', 'value'),
     Input('show-xgrid', 'value'),
     Input('show-ygrid', 'value'),
     Input('legend-pos', 'value'),
     Input('layout-overrides', 'value'),
     Input('annotations-store', 'data'),
     Input({'type': 'series-color', 'index': dash.dependencies.ALL}, 'value'),
     Input({'type': 'series-alpha', 'index': dash.dependencies.ALL}, 'value'),
     Input({'type': 'line-style', 'index': dash.dependencies.ALL}, 'value'),
     Input({'type': 'marker-symbol', 'index': dash.dependencies.ALL}, 'value'),
     Input({'type': 'y-axis', 'index': dash.dependencies.ALL}, 'value'),
     Input({'type': 'show-line', 'index': dash.dependencies.ALL}, 'value'),
     Input({'type': 'show-markers', 'index': dash.dependencies.ALL}, 'value')],
    prevent_initial_call=True
)
def update_plot(data, x_col, value_cols, trace_type, x_title, y_title, y2_title,
                bg_color, bg_alpha, paper_color, paper_alpha, grid_color, grid_alpha,
                show_xgrid, show_ygrid, legend_pos, layout_overrides, annotations,
                colors, alphas, line_styles, markers, y_axes, show_lines, show_markers):
    """Update the main plot."""
    if not data or not value_cols or not x_col:
        return go.Figure()
    
    df = pd.read_json(io.StringIO(data), orient='split')
    x_data = coerce_datetime(df[x_col]) if x_col in df else df.index
    
    fig = go.Figure()
    
    # Helper to convert hex + alpha to rgba
    def hex_to_rgba(hex_color, alpha):
        hex_color = hex_color.lstrip('#')
        r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        return f'rgba({r},{g},{b},{alpha})'
    
    for idx, col in enumerate(value_cols):
        color = colors[idx] if idx < len(colors) else '#1f77b4'
        alpha = alphas[idx] if idx < len(alphas) else 1
        dash = line_styles[idx] if idx < len(line_styles) else 'solid'
        marker = markers[idx] if idx < len(markers) else 'circle'
        yaxis = y_axes[idx] if idx < len(y_axes) else 'y'
        show_line = show_lines[idx] if idx < len(show_lines) else True
        show_marker = show_markers[idx] if idx < len(show_markers) else True
        
        color_rgba = hex_to_rgba(color, alpha)
        
        mode_parts = []
        if show_line:
            mode_parts.append('lines')
        if show_marker:
            mode_parts.append('markers')
        mode = '+'.join(mode_parts) if mode_parts else 'markers'
        
        if trace_type == 'bar':
            fig.add_trace(go.Bar(
                x=x_data,
                y=df[col],
                name=col,
                marker_color=color_rgba,
                yaxis=yaxis
            ))
        else:
            fig.add_trace(go.Scatter(
                x=x_data,
                y=df[col],
                name=col,
                mode=mode,
                line={'color': color_rgba, 'dash': dash},
                marker={'color': color_rgba, 'symbol': marker, 'size': 8},
                yaxis=yaxis
            ))
    
    # Legend positioning
    legend_map = {
        'top': {'orientation': 'h', 'y': 1.05, 'x': 0.5, 'xanchor': 'center', 'yanchor': 'bottom'},
        'bottom': {'orientation': 'h', 'y': -0.2, 'x': 0.5, 'xanchor': 'center', 'yanchor': 'top'},
        'right': {'orientation': 'v', 'x': 1.05, 'y': 0.5, 'xanchor': 'left', 'yanchor': 'middle'},
        'left': {'orientation': 'v', 'x': -0.15, 'y': 0.5, 'xanchor': 'right', 'yanchor': 'middle'},
    }
    
    # Check if secondary axis is needed
    has_secondary = any(ya == 'y2' for ya in y_axes) if y_axes else False
    
    layout_kwargs = {
        'plot_bgcolor': hex_to_rgba(bg_color, bg_alpha),
        'paper_bgcolor': hex_to_rgba(paper_color, paper_alpha),
        'xaxis': {
            'title': x_title or '',
            'showgrid': show_xgrid,
            'gridcolor': hex_to_rgba(grid_color, grid_alpha)
        },
        'yaxis': {
            'title': y_title or '',
            'showgrid': show_ygrid,
            'gridcolor': hex_to_rgba(grid_color, grid_alpha)
        },
        'legend': legend_map.get(legend_pos, legend_map['top']),
        'margin': {'l': 60, 'r': 80 if has_secondary else 40, 't': 60, 'b': 60}
    }
    
    # Add secondary Y-axis if needed
    if has_secondary:
        layout_kwargs['yaxis2'] = {
            'title': y2_title or '',
            'overlaying': 'y',
            'side': 'right',
            'showgrid': False
        }
    
    # Apply custom overrides
    if layout_overrides:
        try:
            overrides = json.loads(layout_overrides)
            if isinstance(overrides, dict):
                layout_kwargs.update(overrides)
        except:
            pass
    
    fig.update_layout(**layout_kwargs)
    
    # Add annotations
    if annotations:
        # Text annotations
        for annot in annotations.get('text', []):
            fig.add_annotation(
                x=annot['x'],
                y=annot['y'],
                text=annot['text'],
                showarrow=True,
                arrowhead=2,
                font={'size': annot['size'], 'color': annot['color']}
            )
        
        # Shape annotations
        for shape in annotations.get('shapes', []):
            shape_config = {
                'type': shape['type'],
                'x0': shape['x0'],
                'y0': shape['y0'],
                'x1': shape['x1'],
                'y1': shape['y1'],
                'line': {'color': shape['color'], 'width': 2},
                'fillcolor': shape['color'],
                'opacity': shape['alpha']
            }
            fig.add_shape(**shape_config)
    
    return fig


@app.callback(
    Output('annotations-store', 'data'),
    [Input('add-text-btn', 'n_clicks'),
     Input('add-shape-btn', 'n_clicks'),
     Input('clear-annot-btn', 'n_clicks')],
    [State('annot-text', 'value'),
     State('annot-x', 'value'),
     State('annot-y', 'value'),
     State('annot-size', 'value'),
     State('annot-color', 'value'),
     State('shape-type', 'value'),
     State('shape-x0', 'value'),
     State('shape-y0', 'value'),
     State('shape-x1', 'value'),
     State('shape-y1', 'value'),
     State('shape-color', 'value'),
     State('shape-alpha', 'value'),
     State('annotations-store', 'data')],
    prevent_initial_call=True
)
def update_annotations(add_text_clicks, add_shape_clicks, clear_clicks,
                      annot_text, annot_x, annot_y, annot_size, annot_color,
                      shape_type, shape_x0, shape_y0, shape_x1, shape_y1,
                      shape_color, shape_alpha, current_annotations):
    """Update annotations store."""
    ctx = callback_context
    if not ctx.triggered:
        return current_annotations or {'text': [], 'shapes': []}
    
    trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
    
    if trigger_id == 'clear-annot-btn':
        return {'text': [], 'shapes': []}
    
    annotations = current_annotations or {'text': [], 'shapes': []}
    
    if trigger_id == 'add-text-btn' and annot_text and annot_x and annot_y:
        annotations['text'].append({
            'text': annot_text,
            'x': annot_x,
            'y': float(annot_y),
            'size': int(annot_size) if annot_size else 12,
            'color': annot_color
        })
    
    elif trigger_id == 'add-shape-btn' and shape_x0 and shape_y0:
        # Handle special line types
        if shape_type == 'hline':
            shape_config = {
                'type': 'line',
                'x0': shape_x0,
                'x1': shape_x1 if shape_x1 else shape_x0,
                'y0': float(shape_y0),
                'y1': float(shape_y0),
                'color': shape_color,
                'alpha': shape_alpha
            }
        elif shape_type == 'vline':
            shape_config = {
                'type': 'line',
                'x0': shape_x0,
                'x1': shape_x0,
                'y0': float(shape_y0),
                'y1': float(shape_y1) if shape_y1 else float(shape_y0),
                'color': shape_color,
                'alpha': shape_alpha
            }
        else:
            shape_config = {
                'type': shape_type,
                'x0': shape_x0,
                'x1': shape_x1 if shape_x1 else shape_x0,
                'y0': float(shape_y0),
                'y1': float(shape_y1) if shape_y1 else float(shape_y0),
                'color': shape_color,
                'alpha': shape_alpha
            }
        annotations['shapes'].append(shape_config)
    
    return annotations


@app.callback(
    [Output('annot-x', 'value'),
     Output('annot-y', 'value'),
     Output('shape-x0', 'value'),
     Output('shape-y0', 'value')],
    Input('ts-plot', 'clickData'),
    State('annot-mode', 'value'),
    prevent_initial_call=True
)
def update_annotation_position(click_data, mode):
    """Update annotation X/Y from plot click based on mode."""
    if not click_data or 'points' not in click_data:
        return dash.no_update, dash.no_update, dash.no_update, dash.no_update
    
    point = click_data['points'][0]
    x_val = str(point.get('x', ''))
    y_val = point.get('y', '')
    
    if mode == 'text':
        # Update text annotation inputs
        return x_val, y_val, dash.no_update, dash.no_update
    else:
        # Update shape annotation inputs (first click sets x0/y0)
        return dash.no_update, dash.no_update, x_val, y_val


@app.callback(
    Output('plot-relayout-data', 'data'),
    Input('ts-plot', 'relayoutData'),
    prevent_initial_call=True
)
def store_plot_relayout(relayout_data):
    """Store plot zoom/pan state for visible area statistics."""
    return relayout_data


@app.callback(
    Output('stats-grouping-controls', 'children'),
    [Input('working-data', 'data'),
     Input('x-col', 'value')],
    prevent_initial_call=True
)
def update_stats_grouping_controls(data, x_col):
    """Show grouping controls based on X-axis type."""
    if not data or not x_col:
        return html.Div()
    
    df = pd.read_json(io.StringIO(data), orient='split')
    x_series = df[x_col]
    
    # Check if x_col is categorical or has limited unique values
    is_categorical = x_series.dtype == 'object' or x_series.dtype.name == 'category'
    unique_count = x_series.nunique()
    
    if is_categorical or unique_count < 50:
        # Show checkbox for categorical grouping in visible area
        return html.Div([
            dbc.Checkbox(
                id={'type': 'stats-by-category-display', 'index': 0},
                label=f'📊 Group statistics by {x_col} (categorical)',
                value=False,
                className="mb-2"
            )
        ])
    else:
        # Show slider for numerical/datetime binning in visible area
        try:
            x_numeric = pd.to_datetime(x_series) if not pd.api.types.is_numeric_dtype(x_series) else x_series
            x_min = x_numeric.min()
            x_max = x_numeric.max()
            
            # For datetime, show as date strings
            if pd.api.types.is_datetime64_any_dtype(x_numeric):
                marks = {
                    0: str(x_min.date()) if hasattr(x_min, 'date') else str(x_min),
                    100: str(x_max.date()) if hasattr(x_max, 'date') else str(x_max)
                }
                label_text = f'📅 Filter X-axis range ({x_col})'
            else:
                marks = {0: f'{x_min:.2f}', 100: f'{x_max:.2f}'}
                label_text = f'🔢 Filter X-axis range ({x_col})'
            
            return html.Div([
                dbc.Label(label_text, className="small"),
                dcc.RangeSlider(
                    id={'type': 'stats-x-range-display', 'index': 0},
                    min=0,
                    max=100,
                    value=[0, 100],
                    marks=marks,
                    tooltip={"placement": "bottom", "always_visible": False},
                    className="mb-2"
                )
            ])
        except Exception:
            return html.Div()


@app.callback(
    Output('stats-by-category', 'value'),
    Input({'type': 'stats-by-category-display', 'index': dash.dependencies.ALL}, 'value'),
    prevent_initial_call=True
)
def sync_category_checkbox(display_values):
    """Sync display checkbox to hidden State checkbox."""
    if display_values and len(display_values) > 0:
        return display_values[0]
    return False


@app.callback(
    Output('stats-x-range', 'value'),
    Input({'type': 'stats-x-range-display', 'index': dash.dependencies.ALL}, 'value'),
    prevent_initial_call=True
)
def sync_range_slider(display_values):
    """Sync display range slider to hidden State slider."""
    if display_values and len(display_values) > 0:
        return display_values[0]
    return [0, 100]


@app.callback(
    Output('stats-table-container', 'children'),
    [Input('working-data', 'data'),
     Input('x-col', 'value'),
     Input('value-cols', 'value'),
     Input('percentiles', 'value'),
     Input('stats-visible-only', 'value'),
     Input('plot-relayout-data', 'data')],
    [State('stats-by-category', 'value'),
     State('stats-x-range', 'value')],
    prevent_initial_call=True
)
def update_stats_table(data, x_col, value_cols, percentiles_str, visible_only, relayout_data, by_category, x_range):
    """Update statistics table with grouping and filtering options."""
    if not data:
        return html.Div("No data loaded", className="text-muted")
    
    df = pd.read_json(io.StringIO(data), orient='split')
    cols = value_cols if value_cols else df.select_dtypes(include=['number']).columns.tolist()
    
    if not cols:
        return html.Div("No numeric columns selected", className="text-muted")
    
    # Filter by visible area if requested
    if visible_only and relayout_data and x_col:
        x_range_keys = ['xaxis.range[0]', 'xaxis.range[1]', 'xaxis.range']
        x_min, x_max = None, None
        
        for key in x_range_keys:
            if key in relayout_data:
                if key == 'xaxis.range':
                    x_min, x_max = relayout_data[key]
                else:
                    if x_min is None and 'xaxis.range[0]' in relayout_data:
                        x_min = relayout_data['xaxis.range[0]']
                    if x_max is None and 'xaxis.range[1]' in relayout_data:
                        x_max = relayout_data['xaxis.range[1]']
        
        if x_min is not None and x_max is not None:
            x_series = coerce_datetime(df[x_col])
            try:
                # Try to parse as datetime if x_min/x_max are strings
                if isinstance(x_min, str):
                    x_min = pd.to_datetime(x_min)
                if isinstance(x_max, str):
                    x_max = pd.to_datetime(x_max)
                df = df[(x_series >= x_min) & (x_series <= x_max)]
            except Exception:
                # Fallback to numeric comparison
                try:
                    df = df[(x_series >= float(x_min)) & (x_series <= float(x_max))]
                except Exception:
                    pass
    
    # Apply X-range slider filter if provided
    if x_range and x_range != [0, 100] and x_col:
        x_series = df[x_col]
        try:
            x_numeric = pd.to_datetime(x_series) if not pd.api.types.is_numeric_dtype(x_series) else x_series
            x_min_val = x_numeric.min()
            x_max_val = x_numeric.max()
            x_range_span = x_max_val - x_min_val
            
            filter_min = x_min_val + (x_range_span * x_range[0] / 100)
            filter_max = x_min_val + (x_range_span * x_range[1] / 100)
            
            df = df[(x_numeric >= filter_min) & (x_numeric <= filter_max)]
        except Exception:
            pass
    
    percentiles = parse_percentiles(percentiles_str)
    
    # Group by category if requested
    if by_category and x_col:
        x_series = df[x_col]
        is_categorical = x_series.dtype == 'object' or x_series.dtype.name == 'category'
        
        if is_categorical or x_series.nunique() < 50:
            grouped_tables = []
            for category, group_df in df.groupby(x_col):
                if len(group_df) > 0:
                    desc = group_df[cols].describe(percentiles=percentiles).reset_index()
                    desc.rename(columns={'index': 'stat'}, inplace=True)
                    desc.insert(0, x_col, str(category))
                    grouped_tables.append(desc)
            
            if grouped_tables:
                combined = pd.concat(grouped_tables, ignore_index=True)
                return dash_table.DataTable(
                    id='stats-datatable',
                    data=combined.to_dict('records'),
                    columns=[{'name': i, 'id': i} for i in combined.columns],
                    style_table={'overflowX': 'auto'},
                    style_cell={'textAlign': 'left', 'padding': '10px'},
                    style_header={'backgroundColor': 'rgb(230, 230, 230)', 'fontWeight': 'bold'},
                    style_data_conditional=[
                        {
                            'if': {'column_id': x_col},
                            'backgroundColor': 'rgb(248, 248, 255)',
                            'fontWeight': 'bold'
                        }
                    ]
                )
    
    # Default: overall statistics
    desc = df[cols].describe(percentiles=percentiles).reset_index()
    desc.rename(columns={'index': 'stat'}, inplace=True)
    
    info_text = ""
    if visible_only or (x_range and x_range != [0, 100]):
        info_text = f" (filtered to {len(df)} rows)"
    
    return html.Div([
        html.P(f"Statistics for {len(df)} data points{info_text}", className="text-muted small") if info_text else None,
        dash_table.DataTable(
            id='stats-datatable',
            data=desc.to_dict('records'),
            columns=[{'name': i, 'id': i} for i in desc.columns],
            style_table={'overflowX': 'auto'},
            style_cell={'textAlign': 'left', 'padding': '10px'},
            style_header={'backgroundColor': 'rgb(230, 230, 230)', 'fontWeight': 'bold'}
        )
    ])


@app.callback(
    Output('stats-feedback', 'children'),
    Input('copy-stats-btn', 'n_clicks'),
    State('working-data', 'data'),
    State('x-col', 'value'),
    State('value-cols', 'value'),
    State('percentiles', 'value'),
    State('stats-visible-only', 'value'),
    State('plot-relayout-data', 'data'),
    State('stats-by-category', 'value'),
    State('stats-x-range', 'value'),
    prevent_initial_call=True
)
def copy_stats_to_clipboard(n_clicks, data, x_col, value_cols, percentiles_str, 
                           visible_only, relayout_data, by_category, x_range):
    """Copy statistics table to clipboard."""
    if not data:
        return dbc.Alert("No data available", color="warning", dismissable=True, duration=3000)
    
    try:
        df = pd.read_json(io.StringIO(data), orient='split')
        cols = value_cols if value_cols else df.select_dtypes(include=['number']).columns.tolist()
        
        # Apply same filtering as stats table
        if visible_only and relayout_data and x_col:
            x_range_keys = ['xaxis.range[0]', 'xaxis.range[1]', 'xaxis.range']
            x_min, x_max = None, None
            
            for key in x_range_keys:
                if key in relayout_data:
                    if key == 'xaxis.range':
                        x_min, x_max = relayout_data[key]
                    else:
                        if x_min is None and 'xaxis.range[0]' in relayout_data:
                            x_min = relayout_data['xaxis.range[0]']
                        if x_max is None and 'xaxis.range[1]' in relayout_data:
                            x_max = relayout_data['xaxis.range[1]']
            
            if x_min is not None and x_max is not None:
                x_series = coerce_datetime(df[x_col])
                try:
                    if isinstance(x_min, str):
                        x_min = pd.to_datetime(x_min)
                    if isinstance(x_max, str):
                        x_max = pd.to_datetime(x_max)
                    df = df[(x_series >= x_min) & (x_series <= x_max)]
                except Exception:
                    try:
                        df = df[(x_series >= float(x_min)) & (x_series <= float(x_max))]
                    except Exception:
                        pass
        
        if x_range and x_range != [0, 100] and x_col:
            x_series = df[x_col]
            try:
                x_numeric = pd.to_datetime(x_series) if not pd.api.types.is_numeric_dtype(x_series) else x_series
                x_min_val = x_numeric.min()
                x_max_val = x_numeric.max()
                x_range_span = x_max_val - x_min_val
                
                filter_min = x_min_val + (x_range_span * x_range[0] / 100)
                filter_max = x_min_val + (x_range_span * x_range[1] / 100)
                
                df = df[(x_numeric >= filter_min) & (x_numeric <= filter_max)]
            except Exception:
                pass
        
        percentiles = parse_percentiles(percentiles_str)
        desc = df[cols].describe(percentiles=percentiles)
        
        return dbc.Alert(
            "✓ Statistics ready! Use browser's copy function or download CSV instead.",
            color="info",
            dismissable=True,
            duration=4000
        )
    except Exception as e:
        return dbc.Alert(f"Error: {str(e)}", color="danger", dismissable=True, duration=3000)


@app.callback(
    Output('download-stats-csv', 'data'),
    Input('download-stats-btn', 'n_clicks'),
    State('working-data', 'data'),
    State('x-col', 'value'),
    State('value-cols', 'value'),
    State('percentiles', 'value'),
    State('stats-visible-only', 'value'),
    State('plot-relayout-data', 'data'),
    State('stats-by-category', 'value'),
    State('stats-x-range', 'value'),
    prevent_initial_call=True
)
def download_stats_csv(n_clicks, data, x_col, value_cols, percentiles_str,
                      visible_only, relayout_data, by_category, x_range):
    """Download statistics table as CSV with same filtering as display."""
    if not data:
        return None
    
    try:
        df = pd.read_json(io.StringIO(data), orient='split')
        cols = value_cols if value_cols else df.select_dtypes(include=['number']).columns.tolist()
        
        # Apply same filtering as stats table
        if visible_only and relayout_data and x_col:
            x_range_keys = ['xaxis.range[0]', 'xaxis.range[1]', 'xaxis.range']
            x_min, x_max = None, None
            
            for key in x_range_keys:
                if key in relayout_data:
                    if key == 'xaxis.range':
                        x_min, x_max = relayout_data[key]
                    else:
                        if x_min is None and 'xaxis.range[0]' in relayout_data:
                            x_min = relayout_data['xaxis.range[0]']
                        if x_max is None and 'xaxis.range[1]' in relayout_data:
                            x_max = relayout_data['xaxis.range[1]']
            
            if x_min is not None and x_max is not None:
                x_series = coerce_datetime(df[x_col])
                try:
                    if isinstance(x_min, str):
                        x_min = pd.to_datetime(x_min)
                    if isinstance(x_max, str):
                        x_max = pd.to_datetime(x_max)
                    df = df[(x_series >= x_min) & (x_series <= x_max)]
                except Exception:
                    try:
                        df = df[(x_series >= float(x_min)) & (x_series <= float(x_max))]
                    except Exception:
                        pass
        
        if x_range and x_range != [0, 100] and x_col:
            x_series = df[x_col]
            try:
                x_numeric = pd.to_datetime(x_series) if not pd.api.types.is_numeric_dtype(x_series) else x_series
                x_min_val = x_numeric.min()
                x_max_val = x_numeric.max()
                x_range_span = x_max_val - x_min_val
                
                filter_min = x_min_val + (x_range_span * x_range[0] / 100)
                filter_max = x_min_val + (x_range_span * x_range[1] / 100)
                
                df = df[(x_numeric >= filter_min) & (x_numeric <= filter_max)]
            except Exception:
                pass
        
        percentiles = parse_percentiles(percentiles_str)
        
        # Group by category if requested
        if by_category and x_col:
            x_series = df[x_col]
            is_categorical = x_series.dtype == 'object' or x_series.dtype.name == 'category'
            
            if is_categorical or x_series.nunique() < 50:
                grouped_tables = []
                for category, group_df in df.groupby(x_col):
                    if len(group_df) > 0:
                        desc = group_df[cols].describe(percentiles=percentiles).reset_index()
                        desc.rename(columns={'index': 'stat'}, inplace=True)
                        desc.insert(0, x_col, str(category))
                        grouped_tables.append(desc)
                
                if grouped_tables:
                    combined = pd.concat(grouped_tables, ignore_index=True)
                    return dcc.send_data_frame(combined.to_csv, "statistics_by_category.csv", index=False)
        
        # Default: overall statistics
        desc = df[cols].describe(percentiles=percentiles)
        return dcc.send_data_frame(desc.to_csv, "statistics.csv")
    except Exception:
        return None


@app.callback(
    Output('data-table-container', 'children'),
    Input('working-data', 'data'),
    prevent_initial_call=True
)
def update_data_table(data):
    """Update data preview table."""
    if not data:
        return html.Div("No data loaded", className="text-muted")
    
    df = pd.read_json(io.StringIO(data), orient='split')
    preview = df.head(50)
    
    return dash_table.DataTable(
        data=preview.to_dict('records'),
        columns=[{'name': i, 'id': i} for i in preview.columns],
        style_table={'overflowX': 'auto'},
        style_cell={'textAlign': 'left', 'padding': '10px', 'maxWidth': '200px', 'overflow': 'hidden', 'textOverflow': 'ellipsis'},
        style_header={'backgroundColor': 'rgb(230, 230, 230)', 'fontWeight': 'bold'},
        page_size=25
    )


@app.callback(
    [Output('analysis-modal', 'is_open'),
     Output('modal-title', 'children'),
     Output('modal-body', 'children')],
    [Input('analyze-btn', 'n_clicks'),
     Input('close-modal', 'n_clicks')],
    [State('analysis-modal', 'is_open'),
     State('working-data', 'data'),
     State('analysis-target', 'value')],
    prevent_initial_call=True
)
def toggle_modal(n_analyze, n_close, is_open, data, target_col):
    """Toggle series analysis modal."""
    ctx = callback_context
    if not ctx.triggered:
        return is_open, '', ''
    
    trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
    
    if trigger_id == 'close-modal':
        return False, '', ''
    
    if trigger_id == 'analyze-btn' and data and target_col:
        df = pd.read_json(io.StringIO(data), orient='split')
        if target_col not in df:
            return False, '', ''
        
        s = pd.to_numeric(df[target_col], errors='coerce').dropna()
        outliers, lower, upper = detect_outliers(s)
        
        # Stats
        stats_df = s.describe().to_frame(name=target_col).reset_index()
        stats_table = dash_table.DataTable(
            data=stats_df.to_dict('records'),
            columns=[{'name': i, 'id': i} for i in stats_df.columns],
            style_cell={'textAlign': 'left', 'padding': '8px'},
            style_header={'backgroundColor': 'rgb(230, 230, 230)', 'fontWeight': 'bold'}
        )
        
        # Outliers
        outlier_info = f"Found {len(outliers)} outlier(s)" if not outliers.empty else "No outliers found"
        outlier_bounds = f"IQR bounds: {lower:.3f} to {upper:.3f}" if not np.isnan(lower) else "Outlier bounds unavailable"
        
        # Plot
        fig = go.Figure()
        fig.add_trace(go.Scatter(y=s, mode='lines+markers', name=target_col))
        if not np.isnan(lower) and not np.isnan(upper):
            fig.add_hrect(y0=lower, y1=upper, fillcolor='#d0f0c0', opacity=0.2, line_width=0)
        fig.update_layout(height=400, margin={'l': 40, 'r': 40, 't': 40, 'b': 40})
        
        body = html.Div([
            html.H6(outlier_bounds),
            html.P(outlier_info, className="text-info"),
            html.H6("Statistics", className="mt-3"),
            stats_table,
            html.H6("Visualization", className="mt-3"),
            dcc.Graph(figure=fig)
        ])
        
        return True, f"Series: {target_col}", body
    
    return is_open, '', ''


if __name__ == '__main__':
    app.run(debug=True, port=8050)
