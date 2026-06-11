import streamlit as st
import pandas as pd
import plotly.graph_objects as go

def main():
    st.title("Lean Canvas Interactive App")

    # Sidebar for navigation
    page = st.sidebar.selectbox("Choose a section", 
        ["Problem", "Solution", "Unique Value Proposition", "Unfair Advantage", 
         "Customer Segments", "Key Metrics", "Channels", "Cost Structure", "Revenue Streams"])

    if page == "Problem":
        problem_section()
    elif page == "Solution":
        solution_section()
    elif page == "Unique Value Proposition":
        uvp_section()
    elif page == "Unfair Advantage":
        unfair_advantage_section()
    elif page == "Customer Segments":
        customer_segments_section()
    elif page == "Key Metrics":
        key_metrics_section()
    elif page == "Channels":
        channels_section()
    elif page == "Cost Structure":
        cost_structure_section()
    elif page == "Revenue Streams":
        revenue_streams_section()

def problem_section():
    st.header("Problem")
    problems = []
    for i in range(3):
        problem = st.text_input(f"Problem {i+1}", key=f"problem_{i}")
        if problem:
            problems.append(problem)
    
    if problems:
        fig = go.Figure(data=[go.Table(
            header=dict(values=["Top Problems"]),
            cells=dict(values=[problems])
        )])
        st.plotly_chart(fig)

def solution_section():
    st.header("Solution")
    solutions = []
    for i in range(3):
        solution = st.text_input(f"Solution {i+1}", key=f"solution_{i}")
        if solution:
            solutions.append(solution)
    
    if solutions:
        fig = go.Figure(data=[go.Table(
            header=dict(values=["Top Solutions"]),
            cells=dict(values=[solutions])
        )])
        st.plotly_chart(fig)

def uvp_section():
    st.header("Unique Value Proposition")
    uvp = st.text_area("Enter your Unique Value Proposition")
    if uvp:
        st.info(uvp)

def unfair_advantage_section():
    st.header("Unfair Advantage")
    advantage = st.text_input("Enter your Unfair Advantage")
    if advantage:
        st.success(advantage)

def customer_segments_section():
    st.header("Customer Segments")
    segments = st.text_area("Enter your Customer Segments (one per line)")
    if segments:
        segment_list = segments.split('\n')
        fig = go.Figure(data=[go.Pie(labels=segment_list, values=[1]*len(segment_list))])
        st.plotly_chart(fig)

def key_metrics_section():
    st.header("Key Metrics")
    metrics = {}
    for i in range(3):
        metric = st.text_input(f"Metric {i+1}", key=f"metric_{i}")
        value = st.number_input(f"Value for Metric {i+1}", key=f"value_{i}")
        if metric and value:
            metrics[metric] = value
    
    if metrics:
        fig = go.Figure(data=[go.Bar(x=list(metrics.keys()), y=list(metrics.values()))])
        st.plotly_chart(fig)

def channels_section():
    st.header("Channels")
    channels = st.text_area("Enter your Channels (one per line)")
    if channels:
        channel_list = channels.split('\n')
        fig = go.Figure(data=[go.Table(
            header=dict(values=["Channels"]),
            cells=dict(values=[channel_list])
        )])
        st.plotly_chart(fig)

def cost_structure_section():
    st.header("Cost Structure")
    costs = {}
    for i in range(3):
        cost_item = st.text_input(f"Cost Item {i+1}", key=f"cost_{i}")
        amount = st.number_input(f"Amount for Cost Item {i+1}", key=f"amount_{i}")
        if cost_item and amount:
            costs[cost_item] = amount
    
    if costs:
        fig = go.Figure(data=[go.Pie(labels=list(costs.keys()), values=list(costs.values()))])
        st.plotly_chart(fig)

def revenue_streams_section():
    st.header("Revenue Streams")
    streams = {}
    for i in range(3):
        stream = st.text_input(f"Revenue Stream {i+1}", key=f"stream_{i}")
        amount = st.number_input(f"Amount for Stream {i+1}", key=f"stream_amount_{i}")
        if stream and amount:
            streams[stream] = amount
    
    if streams:
        fig = go.Figure(data=[go.Bar(x=list(streams.keys()), y=list(streams.values()))])
        st.plotly_chart(fig)

if __name__ == "__main__":
    main()