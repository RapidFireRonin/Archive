import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import random
from dash import Dash, html, dcc, Input, Output
import dash_bootstrap_components as dbc

# -----------------------
# Synthetic Data Generation
# -----------------------
np.random.seed(42)

# Date range
base_date = datetime(2024, 1, 1)
dates = [base_date + timedelta(days=i) for i in range(180)]  # ~6 months

num_patients = 200
patient_ids = [f"PAT_{i:03d}" for i in range(1, num_patients+1)]
ages = np.random.randint(30, 85, size=num_patients)
genders = np.random.choice(['M', 'F'], size=num_patients, p=[0.48, 0.52])

patient_data = pd.DataFrame({
    "Patient_ID": patient_ids,
    "Age": ages,
    "Gender": genders
})

# Generate vitals
vital_records = []
for pid in patient_ids:
    visit_dates = np.random.choice(dates, size=50, replace=False)
    visit_dates.sort()
    for d in visit_dates:
        vital_records.append({
            "Patient_ID": pid,
            "Date": d,
            "Heart_Rate": np.random.normal(75, 10),
            "Blood_Pressure": np.random.normal(120, 15),
            "Respiration_Rate": np.random.normal(16, 2),
            "Oxygen_Sat": np.random.normal(97, 1),
            "Temperature": np.random.normal(98.6, 0.7)
        })

vitals_df = pd.DataFrame(vital_records)
vitals_df["Heart_Rate"] = vitals_df["Heart_Rate"].clip(50, 120)
vitals_df["Blood_Pressure"] = vitals_df["Blood_Pressure"].clip(90, 180)

# Lab Results
lab_records = []
for pid in patient_ids:
    lab_dates = np.random.choice(dates, size=20, replace=False)
    lab_dates.sort()
    for d in lab_dates:
        lab_records.append({
            "Patient_ID": pid,
            "Date": d,
            "CRP_Level": abs(np.random.normal(5, 2)),
            "WBC_Count": abs(np.random.normal(7, 1.5)),
            "RBC_Count": abs(np.random.normal(4.5, 0.5)),
            "Creatinine": abs(np.random.normal(1.0, 0.2)),
            "eGFR": np.random.normal(90, 15)
        })
labs_df = pd.DataFrame(lab_records)

# Imaging Metadata
imaging_types = ['CT', 'MRI', 'Ultrasound']
imaging_records = []
for pid in patient_ids:
    img_dates = np.random.choice(dates, size=10, replace=False)
    for d in img_dates:
        imaging_records.append({
            "Patient_ID": pid,
            "Imaging_Type": np.random.choice(imaging_types),
            "Imaging_Date": d,
            "Severity_Score": np.random.randint(0, 101)
        })
imaging_df = pd.DataFrame(imaging_records)

# Predictions & Outcomes
conditions = ['Early Heart Failure', 'Sepsis Risk', 'Respiratory Decline']
prediction_records = []
for pid in patient_ids:
    pred_dates = np.random.choice(dates, size=30, replace=False)
    pred_dates.sort()
    for d in pred_dates:
        predicted_score = np.random.random()
        actual_outcome = 'Positive' if predicted_score > 0.7 else 'Negative'
        prediction_records.append({
            "Patient_ID": pid,
            "Date": d,
            "Predicted_Risk_Score": predicted_score,
            "Condition": np.random.choice(conditions),
            "Actual_Outcome": actual_outcome,
            "Confidence_Interval_Low": predicted_score - 0.1,
            "Confidence_Interval_High": predicted_score + 0.1
        })
predictions_df = pd.DataFrame(prediction_records)

# Department Adoption
departments = ["Cardiology", "ICU", "General Medicine", "Emergency"]
dept_records = []
# Changed freq='M' to freq='MS' to avoid future warnings
month_range = pd.date_range("2024-01-01", periods=6, freq='MS')
for dept in departments:
    for m in month_range:
        num_scans = np.random.randint(50, 200)
        avg_conf = round(np.random.uniform(0.6, 0.9), 2)
        adoption_rate = round(np.random.uniform(0.4, 0.9), 2)
        feedback = np.random.uniform(3.0, 4.5)
        dept_records.append({
            "Department": dept,
            "Month": m,
            "Number_of_Scans": num_scans,
            "Avg_Prediction_Confidence": avg_conf,
            "Adoption_Rate": adoption_rate,
            "Clinician_Feedback_Score": feedback
        })
dept_df = pd.DataFrame(dept_records)

# -----------------------
# Dashboard Setup & Theming
# -----------------------
app = Dash(__name__, external_stylesheets=[dbc.themes.LUX])

custom_css = """
body {
    font-family: 'Open Sans', sans-serif;
    background-color: #f9f9f9;
}

.navbar-brand {
    font-weight: bold;
    font-size: 1.5em;
    color: #001489 !important;
}

.metric-title {
    font-size: 1.2em;
    font-weight: 600;
    color: #333333;
}

.metric-value {
    font-size: 2em;
    font-weight: 700;
    color: #001489;
}

.section-title {
    font-size: 1.4em;
    font-weight: 700;
    color: #001489;
    margin-bottom: 0.5em;
}
"""

# Use string concatenation instead of f-string or format to avoid parsing issues
app.index_string = """
<!DOCTYPE html>
<html>
    <head>
        <title>Philips Health Insights</title>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>""" + custom_css + """</style>
        {%favicon%}
        {%css%}
    </head>
    <body>
        <div id="app">
            {%app_entry%}
        </div>
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
"""

def compute_accuracy_over_time(condition):
    df_cond = predictions_df[predictions_df['Condition'] == condition].copy()
    df_cond['Predicted_Positive'] = df_cond['Predicted_Risk_Score'] > 0.7
    df_cond['Correct'] = ((df_cond['Predicted_Positive']) & (df_cond['Actual_Outcome'] == 'Positive')) | \
                         ((~df_cond['Predicted_Positive']) & (df_cond['Actual_Outcome'] == 'Negative'))
    acc_df = df_cond.groupby(pd.Grouper(key='Date', freq='M'))['Correct'].mean().reset_index()
    return acc_df

def create_accuracy_figure(condition):
    acc_df = compute_accuracy_over_time(condition)
    fig = px.line(
        acc_df, x='Date', y='Correct',
        title=f'Model Accuracy Over Time: {condition}',
        template='plotly_white',
        color_discrete_sequence=['#001489']
    )
    fig.update_yaxes(title='Accuracy', tickformat=".0%")
    fig.update_layout(margin=dict(l=20,r=20,t=60,b=20))
    return fig

def create_adoption_figure(dept):
    ddf = dept_df[dept_df['Department'] == dept]
    fig = px.line(
        ddf, x='Month', y='Adoption_Rate', 
        title=f'Adoption Rate: {dept}',
        template='plotly_white',
        color_discrete_sequence=['#009FDA']
    )
    fig.update_yaxes(title='Adoption Rate', tickformat=".0%")
    fig.update_layout(margin=dict(l=20,r=20,t=60,b=20))
    return fig

def create_risk_distribution_figure(condition):
    pdf = predictions_df[predictions_df['Condition'] == condition]
    fig = px.histogram(
        pdf, x='Predicted_Risk_Score', nbins=20,
        title=f'Risk Score Distribution: {condition}',
        template='plotly_white',
        color_discrete_sequence=['#00BFA5']
    )
    fig.update_layout(margin=dict(l=20,r=20,t=60,b=20))
    return fig

def create_correlation_heatmap(condition):
    merged = pd.merge(
        predictions_df[predictions_df['Condition'] == condition],
        labs_df,
        on=['Patient_ID','Date'], how='inner'
    )
    corr_cols = ['Predicted_Risk_Score', 'CRP_Level', 'WBC_Count', 'RBC_Count', 'Creatinine', 'eGFR']
    corr = merged[corr_cols].corr()
    fig = px.imshow(
        corr, text_auto=True,
        title=f'Correlation Matrix ({condition})',
        color_continuous_scale='Tealrose',
        template='plotly_white'
    )
    fig.update_layout(margin=dict(l=20,r=20,t=60,b=20))
    return fig

def create_outcome_scatter(condition):
    pdf = predictions_df[predictions_df['Condition'] == condition].copy()
    fig = px.scatter(
        pdf, x='Predicted_Risk_Score', y='Confidence_Interval_High',
        color='Actual_Outcome',
        title=f'Predicted Risk vs. Outcome: {condition}',
        template='plotly_white',
        color_discrete_map={'Positive':'#009FDA', 'Negative':'#E74C3C'},
        hover_data=['Patient_ID', 'Confidence_Interval_Low','Confidence_Interval_High']
    )
    fig.update_yaxes(title='Confidence Interval (Upper Bound)')
    fig.update_layout(margin=dict(l=20,r=20,t=60,b=20))
    return fig

default_condition = conditions[0]
default_dept = departments[0]

app.layout = dbc.Container(fluid=True, children=[
    # Navbar
    dbc.Navbar(
        dbc.Container([
            dbc.NavbarBrand("Philips Health Insights – Visual Diagnostic Intelligence", class_name="mx-auto")
        ]),
        color="white",
        light=True,
        sticky="top",
        style={"borderBottom":"2px solid #001489"}
    ),
    # Filters and KPI Row
    dbc.Row([
        dbc.Col(
            dbc.Card(
                dbc.CardBody([
                    html.Div("Filter by Condition", className="metric-title"),
                    dcc.Dropdown(
                        id='condition-dropdown',
                        options=[{"label": c, "value": c} for c in conditions],
                        value=default_condition,
                        clearable=False,
                        style={"marginBottom":"1em"}
                    ),
                    html.Div("Filter by Department", className="metric-title"),
                    dcc.Dropdown(
                        id='dept-dropdown',
                        options=[{"label": d, "value": d} for d in departments],
                        value=default_dept,
                        clearable=False
                    )
                ]),
                style={"height":"100%", "border":"1px solid #DADADA","backgroundColor":"#ffffff"}
            ),
            width=3,
            style={"marginTop":"20px"}
        ),
        dbc.Col(
            dbc.Row([
                dbc.Col(
                    dbc.Card(
                        dbc.CardBody([
                            html.Div("Overall Accuracy", className="metric-title"),
                            html.Div(f"{compute_accuracy_over_time(default_condition)['Correct'].mean():.1%}", className="metric-value")
                        ]), style={"border":"1px solid #DADADA","textAlign":"center","backgroundColor":"#ffffff"}
                    ), width=4
                ),
                dbc.Col(
                    dbc.Card(
                        dbc.CardBody([
                            html.Div("Avg Adoption Rate", className="metric-title"),
                            html.Div(f"{dept_df['Adoption_Rate'].mean():.1%}", className="metric-value")
                        ]), style={"border":"1px solid #DADADA","textAlign":"center","backgroundColor":"#ffffff"}
                    ), width=4
                ),
                dbc.Col(
                    dbc.Card(
                        dbc.CardBody([
                            html.Div("Avg Clinician Feedback", className="metric-title"),
                            html.Div(f"{dept_df['Clinician_Feedback_Score'].mean():.2f}", className="metric-value")
                        ]), style={"border":"1px solid #DADADA","textAlign":"center","backgroundColor":"#ffffff"}
                    ), width=4
                ),
            ], style={"marginTop":"20px"}, justify="evenly"
            ),
            width=9
        )
    ], justify="start", style={"marginBottom":"20px"}),

    # Main Visualizations
    dbc.Row([
        dbc.Col([
            html.Div("Performance Over Time", className="section-title"),
            dcc.Graph(id='accuracy-chart')
        ], width=6),
        dbc.Col([
            html.Div("Department Engagement", className="section-title"),
            dcc.Graph(id='adoption-chart')
        ], width=6)
    ], style={"marginBottom":"30px"}),

    dbc.Row([
        dbc.Col([
            html.Div("Risk Score Distribution", className="section-title"),
            dcc.Graph(id='risk-distribution')
        ], width=6),
        dbc.Col([
            html.Div("Lab Correlations with Risk", className="section-title"),
            dcc.Graph(id='correlation-heatmap')
        ], width=6),
    ], style={"marginBottom":"30px"}),

    dbc.Row([
        dbc.Col([
            html.Div("Predictions vs. Outcomes", className="section-title"),
            dcc.Graph(id='outcome-scatter')
        ], width=12)
    ], style={"marginBottom":"30px"}),

], style={"maxWidth":"95%", "margin":"auto"})

# -----------------------
# Callbacks
# -----------------------
@app.callback(
    Output('accuracy-chart', 'figure'),
    Input('condition-dropdown', 'value')
)
def update_accuracy_chart(selected_condition):
    return create_accuracy_figure(selected_condition)

@app.callback(
    Output('adoption-chart', 'figure'),
    Input('dept-dropdown', 'value')
)
def update_adoption_chart(selected_dept):
    return create_adoption_figure(selected_dept)

@app.callback(
    Output('risk-distribution', 'figure'),
    Input('condition-dropdown', 'value')
)
def update_risk_distribution(selected_condition):
    return create_risk_distribution_figure(selected_condition)

@app.callback(
    Output('correlation-heatmap', 'figure'),
    Input('condition-dropdown', 'value')
)
def update_correlation_heatmap_figure(selected_condition):
    return create_correlation_heatmap(selected_condition)

@app.callback(
    Output('outcome-scatter', 'figure'),
    Input('condition-dropdown', 'value')
)
def update_outcome_scatter_figure(selected_condition):
    return create_outcome_scatter(selected_condition)

if __name__ == "__main__":
    app.run_server(debug=False)
