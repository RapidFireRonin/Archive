
import folium
import os

# Define National Parks with approximate coordinates
national_parks = [
    {"name": "Olympic National Park", "location": [47.9700, -123.5000], "color": "green"},
    {"name": "Yellowstone National Park", "location": [44.4280, -110.5885], "color": "orange"},
    {"name": "Great Smoky Mountains National Park", "location": [35.6118, -83.4895], "color": "blue"},
    {"name": "Everglades National Park", "location": [25.3280, -80.9320], "color": "red"}
]

# Define the path where the HTML map will be saved
map_file_path = r"C:/Users/Garrett/Desktop/HIERARCHY/Projects/Active/GEM/cross_country_map.html"

# Create a Folium map, centered roughly in the middle of the route
m = folium.Map(location=[40.0, -95.0], zoom_start=4)

# Add markers for each national park
route_points = []
for park in national_parks:
    folium.Marker(
        location=park["location"],
        popup=park["name"],
        icon=folium.Icon(color=park["color"])
    ).add_to(m)
    route_points.append(park["location"])

# Draw a PolyLine connecting the parks in order
folium.PolyLine(route_points, color="purple", weight=5, opacity=0.7).add_to(m)

# Save the map to an HTML file
m.save(map_file_path)

print(f"Cross-country map saved to: {map_file_path}")
