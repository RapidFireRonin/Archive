import plotly.graph_objects as go
from datetime import datetime

# Define timeline events with a child's perspective
events = [
    {"date": "1770-03-05", "title": "Boston Massacre", "child_feeling": "Scared by the chaos"},
    {"date": "1773-12-16", "title": "Boston Tea Party", "child_feeling": "Astonished by rebellion"},
    {"date": "1776-07-04", "title": "Declaration of Independence", "child_feeling": "Hopeful for freedom"},
    {"date": "1777-10-07", "title": "Battle of Saratoga", "child_feeling": "Worried as battles roared"},
    {"date": "1781-10-19", "title": "Battle of Yorktown", "child_feeling": "Relieved as fighting waned"},
    {"date": "1783-09-03", "title": "Treaty of Paris", "child_feeling": "Joyful with peace arriving"}
]

# Convert string dates to datetime objects
for event in events:
    event["date"] = datetime.strptime(event["date"], "%Y-%m-%d")

# Extract dates for the timeline line
x_dates = [event["date"] for event in events]

# Create the timeline figure
fig = go.Figure()

# Add the horizontal timeline line
fig.add_trace(
    go.Scatter(
        x=[min(x_dates), max(x_dates)],
        y=[0, 0],
        mode="lines",
        line=dict(color="black", width=2),
        showlegend=False
    )
)

# Add event markers and annotations
for event in events:
    fig.add_trace(
        go.Scatter(
            x=[event["date"]],
            y=[0],
            mode="markers",
            marker=dict(size=12, color="orange"),
            name=event["title"],
            hovertext=f"{event['title']}: {event['child_feeling']}",
            hoverinfo="text"
        )
    )
    fig.add_annotation(
        x=event["date"],
        y=0,
        text=f"<b>{event['title']}</b><br>{event['child_feeling']}",
        showarrow=True,
        arrowhead=2,
        ax=0,
        ay=-40
    )

# Update layout for better aesthetics
fig.update_layout(
    title="Revolutionary War Timeline (Child's Perspective)",
    xaxis_title="Date",
    yaxis_visible=False,
    xaxis=dict(
        showgrid=False,
        zeroline=False,
        type="date"
    ),
    plot_bgcolor="white",
    height=600
)

# Display the timeline
fig.show()