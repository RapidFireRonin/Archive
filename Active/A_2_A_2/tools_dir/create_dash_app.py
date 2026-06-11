def create_dash_app(data_json: str, ui_spec: dict) -> str:
    """
    Generates a Dash app folder from your data and layout spec.

    Args:
      data_json: JSON string mapping table names → row-dict lists.
      ui_spec: {
        "charts": [
          {"data_key": str, "type": "line"|"bar", "options": dict}, …
        ]
      }

    Returns:
      Path to the temp folder containing app.py, data.json, spec.json.
    """
    import json, tempfile, os

    # Persist raw inputs
    tmpdir = tempfile.mkdtemp(prefix="dash_app_")
    with open(os.path.join(tmpdir, "data.json"), "w", encoding="utf-8") as f:
        f.write(data_json)
    with open(os.path.join(tmpdir, "spec.json"), "w", encoding="utf-8") as f:
        json.dump(ui_spec, f)

    # Generate app.py
    app_code = f"""
import json
import pandas as pd
from dash import Dash, dcc, html
import plotly.express as px

# Load data & spec
with open('data.json') as f:
    data = json.load(f)
with open('spec.json') as f:
    spec = json.load(f)

# If ui_spec was passed as a list, treat it as spec['charts']
if isinstance(spec, list):
    spec = {{'charts': spec}}

dfs = {{k: pd.DataFrame(v) for k, v in data.items()}}
app = Dash(__name__)
graphs = []
for i, chart in enumerate(spec.get('charts', [])):
    df = dfs.get(chart['data_key'], pd.DataFrame())
    opts = chart.get('options', {{}})
    if chart.get('type') == 'line':
        fig = px.line(df, **opts)
    elif chart.get('type') == 'bar':
        fig = px.bar(df, **opts)
    else:
        fig = px.line(df, **opts)
    graphs.append(dcc.Graph(id=f"graph-{{i}}", figure=fig))

app.layout = html.Div(children=graphs)

if __name__ == '__main__':
    app.run_server(debug=False)
"""
    with open(os.path.join(tmpdir, "app.py"), "w", encoding="utf-8") as f:
        f.write(app_code)

    return tmpdir
