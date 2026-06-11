import streamlit as st
from folium_tool import FoliumTool  # or wherever your tool is defined

map_html = FoliumTool(center=[48.8566, 2.3522], zoom_start=12).forward()
st.components.v1.html(map_html, height=600)
