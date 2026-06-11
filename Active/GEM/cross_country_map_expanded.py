
import folium
import os

# Define National Parks with approximate coordinates from internal knowledge
national_parks_route = [
    {"name": "Olympic National Park, WA", "location": [47.9700, -123.5000], "color": "darkgreen"},
    {"name": "Crater Lake National Park, OR", "location": [42.9400, -122.1000], "color": "green"},
    {"name": "Yosemite National Park, CA", "location": [37.8600, -119.5300], "color": "lightgreen"},
    {"name": "Grand Canyon National Park, AZ", "location": [36.1000, -112.1100], "color": "orange"},
    {"name": "Rocky Mountain National Park, CO", "location": [40.3400, -105.6900], "color": "darkblue"},
    {"name": "Hot Springs National Park, AR", "location": [34.5200, -93.0600], "color": "lightblue"},
    {"name": "Mammoth Cave National Park, KY", "location": [37.1800, -86.1000], "color": "purple"},
    {"name": "Great Smoky Mountains National Park, TN/NC", "location": [35.6100, -83.4900], "color": "cadetblue"},
    {"name": "Everglades National Park, FL", "location": [25.3200, -80.9300], "color": "red"}
]

# Define the path where the HTML map will be saved
map_file_path = r"C:/Users/Garrett/Desktop/HIERARCHY/Projects/Active/GEM/cross_country_map_expanded.html"

# Create a Folium map, centered to encompass the route
m = folium.Map(location=[38.0, -100.0], zoom_start=4)

# Add markers for each national park and collect points for the polyline
route_coordinates = []
for park in national_parks_route:
    folium.Marker(
        location=park["location"],
        popup=park["name"],
        icon=folium.Icon(color=park["color"])
    ).add_to(m)
    route_coordinates.append(park["location"])

# Draw a PolyLine connecting the parks in order
folium.PolyLine(route_coordinates, color="darkred", weight=3, opacity=0.8).add_to(m)

# Save the map to an HTML file
m.save(map_file_path)

print(f"Expanded cross-country map saved to: {map_file_path}")
