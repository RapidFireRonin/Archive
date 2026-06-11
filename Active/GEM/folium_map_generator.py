
import folium
import os

# Define the path where the HTML map will be saved
# Using forward slashes for path to avoid issues with backslash escaping
map_file_path = r"C:/Users/Garrett/Desktop/HIERARCHY/Projects/Active/GEM/folium_map.html"

# Create a Folium map centered around a default location (e.g., London)
m = folium.Map(location=[51.5, -0.1], zoom_start=10)

# Add a marker to the map
folium.Marker(
    location=[51.5, -0.12],
    popup="London Marker",
    icon=folium.Icon(color="red")
).add_to(m)

# Save the map to an HTML file
m.save(map_file_path)

print(f"Folium map saved to: {map_file_path}")
