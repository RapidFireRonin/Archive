import sys
import os
import re
import json
import openai
import folium
import threading
import tempfile
import logging
from geopy.geocoders import Nominatim, OpenCage, GoogleV3
from geopy.extra.rate_limiter import RateLimiter
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QTextEdit, QMessageBox, QFileDialog
)
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtCore import QUrl, Qt

# Import openrouteservice for routing
import openrouteservice

# Configure logging
logging.basicConfig(level=logging.DEBUG)

class MapExplorer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Map Explorer')
        self.setGeometry(100, 100, 1200, 800)
        self.initUI()

        # Set up OpenAI API key
        openai.api_key = os.environ.get('OPENAI_API_KEY')
        if not openai.api_key:
            QMessageBox.critical(
                self, "API Key Error",
                "Please set the OPENAI_API_KEY environment variable."
            )
            sys.exit(1)

        # Set up OpenRouteService client
        ors_api_key = os.environ.get('ORS_API_KEY')
        if not ors_api_key:
            QMessageBox.critical(
                self, "API Key Error",
                "Please set the ORS_API_KEY environment variable."
            )
            sys.exit(1)
        self.ors_client = openrouteservice.Client(key=ors_api_key)

        # Initialize geocoders with rate limiters
        try:
            self.geolocator_nominatim = Nominatim(user_agent="map_explorer")
            self.geocode_nominatim = RateLimiter(
                self.geolocator_nominatim.geocode,
                min_delay_seconds=1,
                max_retries=3,
                error_wait_seconds=5
            )
            logging.debug("Nominatim geocoder initialized.")
        except Exception as e:
            logging.error(f"Error initializing Nominatim: {e}")
            self.geolocator_nominatim = None
            self.geocode_nominatim = None

        open_cage_api_key = os.environ.get('OPENCAGE_API_KEY')
        if open_cage_api_key:
            try:
                self.geolocator_opencage = OpenCage(
                    api_key=open_cage_api_key
                )
                self.geocode_opencage = RateLimiter(
                    self.geolocator_opencage.geocode,
                    min_delay_seconds=1,
                    max_retries=3,
                    error_wait_seconds=5
                )
                logging.debug("OpenCage geocoder initialized.")
            except Exception as e:
                logging.error(f"Error initializing OpenCage: {e}")
                self.geolocator_opencage = None
                self.geocode_opencage = None
        else:
            self.geolocator_opencage = None
            self.geocode_opencage = None

        google_api_key = os.environ.get('GOOGLE_API_KEY')
        if google_api_key:
            try:
                self.geolocator_google = GoogleV3(api_key=google_api_key)
                self.geocode_google = RateLimiter(
                    self.geolocator_google.geocode,
                    min_delay_seconds=1,
                    max_retries=3,
                    error_wait_seconds=5
                )
                logging.debug("GoogleV3 geocoder initialized.")
            except Exception as e:
                logging.error(f"Error initializing GoogleV3: {e}")
                self.geolocator_google = None
                self.geocode_google = None
        else:
            self.geolocator_google = None
            self.geocode_google = None

        # Initialize variables
        self.map = None
        self.temp_dir = tempfile.gettempdir()

    def initUI(self):
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Layouts
        main_layout = QHBoxLayout()
        control_layout = QVBoxLayout()
        map_layout = QVBoxLayout()

        # ChatGPT Controls
        chatgpt_label = QLabel("Enter your mapping request:")
        self.chatgpt_input = QTextEdit()
        self.chatgpt_input.setFixedHeight(100)
        self.chatgpt_button = QPushButton("Process Request")
        self.chatgpt_button.clicked.connect(
            self.process_prompt_with_chatgpt
        )
        self.chatgpt_status_label = QLabel("")
        self.chatgpt_status_label.setAlignment(Qt.AlignCenter)

        # Text Response Display
        self.text_response_label = QLabel("Response:")
        self.text_response_display = QTextEdit()
        self.text_response_display.setReadOnly(True)

        # Save Map Button
        self.save_map_button = QPushButton("Save Map")
        self.save_map_button.clicked.connect(self.save_map)

        # Add widgets to control layout
        control_layout.addWidget(chatgpt_label)
        control_layout.addWidget(self.chatgpt_input)
        control_layout.addWidget(self.chatgpt_button)
        control_layout.addWidget(self.chatgpt_status_label)
        control_layout.addWidget(self.text_response_label)
        control_layout.addWidget(self.text_response_display)
        control_layout.addWidget(self.save_map_button)
        control_layout.addStretch()

        # Map View
        self.web_view = QWebEngineView()
        map_layout.addWidget(self.web_view)

        # Add layouts to main layout
        main_layout.addLayout(control_layout)
        main_layout.addLayout(map_layout)

        central_widget.setLayout(main_layout)

    def process_prompt_with_chatgpt(self):
        prompt = self.chatgpt_input.toPlainText()
        if not prompt.strip():
            self.chatgpt_status_label.setText("Please enter a prompt.")
            return

        # Clear previous status and response
        self.chatgpt_status_label.setText("Processing prompt...")
        self.text_response_display.clear()

        # Prepare the message for the assistant
        system_prompt = (
            "You are an assistant that helps interpret user requests "
            "for a mapping application. When the user provides a prompt, "
            "analyze it and output a JSON object with the following format:\n\n"
            "{\n"
            '  "action": "ActionType",\n'
            '  "data": {\n'
            "    // action-specific data\n"
            "  },\n"
            '  "text": "Short text response to the user."\n'
            "}\n\n"
            "Possible actions:\n"
            '- "PlotRoute": When the user wants to plan a route between '
            'locations or know the distance between places.\n'
            '  - "locations": List of specific location names '
            '(cities, landmarks, addresses) in the order they should '
            'be connected.\n'
            '  - "profile": (Optional) Routing profile to use, e.g., '
            '"driving-car", "cycling-regular", "foot-walking", "foot-hiking".\n'
            '  - In the "text" field, include the total distance and '
            'duration of the route.\n\n'
            '- "PlotPoints": When the user wants to see locations plotted '
            'on a map.\n'
            '  - "locations": List of location names.\n\n'
            '- "PlotArea": When the user wants to highlight an area on the map.\n'
            '  - "area": Name or description of the area.\n\n'
            '- "ShowElevationProfile": When the user wants to see elevation '
            'changes along a route.\n'
            '  - "locations": List of location names.\n'
            '  - "profile": (Optional) Routing profile to use, e.g., '
            '"foot-hiking".\n\n'
            "**Important Instructions:**\n"
            "- Provide **only** the JSON object and nothing else.\n"
            "- Do not include any code block formatting, such as "
            "triple backticks (```).\n"
            "- Do not include any explanations, apologies, or additional text.\n"
            "- If the user mentions a general area or route, provide a list "
            "of specific locations (e.g., city names, landmarks) along "
            "that route that can be used as waypoints.\n"
            "- Ensure the JSON is properly formatted and valid.\n"
            "- Make sure to always use geocodable locations that are suitable "
            "for routing via OpenRouteService API.\n"
            "- Ensure that the locations are within the maximum number of "
            "waypoints allowed by the API (maximum 50 waypoints).\n"
            "- If the user mentions offroad locations or national parks, "
            "consider using an appropriate profile like 'foot-hiking'."
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]

        try:
            # Send the prompt to ChatGPT
            response = openai.chat.completions.create(
                model="gpt-4",
                messages=messages,
                max_tokens=500,
                n=1,
                temperature=0,
            )

            # Extract the assistant's reply
            assistant_reply = response.choices[0].message.content

            # Remove code block formatting if present
            assistant_reply = assistant_reply.strip()
            if assistant_reply.startswith("```") and \
               assistant_reply.endswith("```"):
                assistant_reply = assistant_reply[3:-3].strip()
                assistant_reply = re.sub(
                    r'^\w+\n', '', assistant_reply
                ).strip()

            # Parse the JSON response
            try:
                action_data = json.loads(assistant_reply)
                action = action_data.get("action")
                data = action_data.get("data")
                text_response = action_data.get("text", "")
            except json.JSONDecodeError as e:
                self.chatgpt_status_label.setText(
                    "Failed to parse ChatGPT response."
                )
                logging.error(f"JSONDecodeError: {e}")
                logging.error(f"Assistant Reply: {assistant_reply}")
                return

            # Handle actions
            if action == "PlotRoute":
                locations = data.get("locations", [])
                profile = data.get("profile", None)
                if not locations:
                    self.chatgpt_status_label.setText(
                        "No locations provided for plotting route."
                    )
                    return
                threading.Thread(
                    target=self.plot_route_between_locations,
                    args=(locations, text_response, profile)
                ).start()
                self.chatgpt_status_label.setText("Route plotted on map.")
            elif action == "PlotPoints":
                locations = data.get("locations", [])
                if not locations:
                    self.chatgpt_status_label.setText(
                        "No locations provided for plotting."
                    )
                    return
                threading.Thread(
                    target=self.plot_locations_on_map,
                    args=(locations,)
                ).start()
                self.chatgpt_status_label.setText("Locations plotted on map.")
                self.text_response_display.setPlainText(text_response)
            elif action == "PlotArea":
                area = data.get("area", "")
                if not area:
                    self.chatgpt_status_label.setText(
                        "No area provided for plotting."
                    )
                    return
                threading.Thread(
                    target=self.plot_area_on_map,
                    args=(area,)
                ).start()
                self.chatgpt_status_label.setText("Area plotted on map.")
                self.text_response_display.setPlainText(text_response)
            elif action == "ShowElevationProfile":
                locations = data.get("locations", [])
                profile = data.get("profile", 'foot-hiking')
                if not locations:
                    self.chatgpt_status_label.setText(
                        "No locations provided for elevation profile."
                    )
                    return
                threading.Thread(
                    target=self.show_elevation_profile,
                    args=(locations, profile)
                ).start()
                self.chatgpt_status_label.setText(
                    "Elevation profile displayed."
                )
                self.text_response_display.setPlainText(text_response)
            else:
                self.chatgpt_status_label.setText(f"Unknown action: {action}")
                logging.error(f"Assistant Reply: {assistant_reply}")
        except Exception as e:
            logging.error(f"Error: {e}")
            self.chatgpt_status_label.setText(f"Error processing prompt: {e}")

    def geocode_location(self, location_name):
        geocoders = []
        if self.geocode_nominatim:
            geocoders.append(('Nominatim', self.geocode_nominatim))
        if self.geocode_opencage:
            geocoders.append(('OpenCage', self.geocode_opencage))
        if self.geocode_google:
            geocoders.append(('GoogleV3', self.geocode_google))

        for geocoder_name, geocode_function in geocoders:
            try:
                location = geocode_function(location_name, timeout=10)
                if location:
                    logging.debug(
                        f"{geocoder_name} found the location: {location_name}"
                    )
                    return location
                else:
                    logging.debug(
                        f"{geocoder_name} could not find the location: "
                        f"{location_name}"
                    )
            except Exception as e:
                logging.error(
                    f"{geocoder_name} geocoding error for '{location_name}': "
                    f"{e}"
                )

        self.chatgpt_status_label.setText(
            f"Could not geocode location: {location_name}"
        )
        return None

    def plot_route_between_locations(
            self, location_names, assistant_text='', profile=None):
        try:
            # Geocode the locations to get coordinates
            coordinates = []
            valid_location_names = []
            for location_name in location_names:
                location = self.geocode_location(location_name)
                if location:
                    coordinates.append(
                        [location.longitude, location.latitude]
                    )
                    valid_location_names.append(location_name)
                else:
                    logging.error(
                        f"Could not geocode location: {location_name}"
                    )

            if len(coordinates) < 2:
                self.chatgpt_status_label.setText(
                    "At least two valid locations are required to plot a route."
                )
                return

            # Use the profile specified, or default to 'driving-car'
            if not profile:
                profile = 'driving-car'

            # Request directions from OpenRouteService
            try:
                if len(coordinates) > 50:
                    self.chatgpt_status_label.setText(
                        "Too many locations. The maximum is 50."
                    )
                    return

                # Increase the snapping radius to 5000 meters
                radiuses = [5000] * len(coordinates)

                route = self.ors_client.directions(
                    coordinates,
                    profile=profile,
                    format='geojson',
                    radiuses=radiuses,
                )
            except openrouteservice.exceptions.ApiError as e:
                self.chatgpt_status_label.setText(f"Routing API error: {e}")
                logging.error(f"Routing API error: {e}")
                return
            except Exception as e:
                self.chatgpt_status_label.setText(
                    "An unexpected error occurred while calculating the route."
                )
                logging.error(
                    "An unexpected error occurred while calculating the route:"
                    f" {e}"
                )
                return

            # Check if route is empty
            if not route or not route.get('features'):
                self.chatgpt_status_label.setText(
                    "No route could be found between the specified locations."
                )
                logging.error(
                    "No route could be found between the specified locations."
                )
                return

            # Extract distance and duration
            summary = route['features'][0]['properties']['summary']
            distance = summary['distance']
            duration = summary['duration']

            # Convert to km and hours
            distance_km = distance / 1000
            duration_hr = duration / 3600

            # Add to properties
            props = route['features'][0]['properties']
            props['distance'] = f"{distance_km:.2f} km"
            props['duration'] = f"{duration_hr:.2f} hours"

            # Create folium map
            start_lat = coordinates[0][1]
            start_lon = coordinates[0][0]
            folium_map = folium.Map(
                location=[start_lat, start_lon], zoom_start=5
            )

            # Add route to the map
            folium.GeoJson(
                route,
                name='route',
                tooltip=folium.GeoJsonTooltip(
                    fields=['distance', 'duration'],
                    aliases=['Distance:', 'Duration:']
                ),
                style_function=lambda x: {'color': 'blue', 'weight': 5}
            ).add_to(folium_map)

            # Add markers for the locations
            for idx, (lon, lat) in enumerate(coordinates):
                location_name = valid_location_names[idx]
                folium.Marker(
                    location=[lat, lon], popup=location_name
                ).add_to(folium_map)

            # Add Layer Control
            folium.LayerControl().add_to(folium_map)

            # Save and display map
            self.display_map(folium_map)

            # Update the text response
            self.text_response_display.setPlainText(
                f"{assistant_text}\nTotal distance: {distance_km:.2f} km\n"
                f"Estimated duration: {duration_hr:.2f} hours"
            )

        except Exception as e:
            logging.error(f"Error in plot_route_between_locations: {e}")
            self.chatgpt_status_label.setText(f"Error plotting route: {e}")

    def plot_locations_on_map(self, location_names):
        try:
            # Geocode the locations to get coordinates
            locations = []
            for loc_name in location_names:
                location = self.geocode_location(loc_name)
                if location:
                    locations.append(
                        (location.latitude, location.longitude, loc_name)
                    )
                else:
                    logging.error(f"Could not geocode location: {loc_name}")

            if not locations:
                self.chatgpt_status_label.setText(
                    "No valid locations to plot."
                )
                return

            # Calculate average lat/lon
            avg_lat = sum([loc[0] for loc in locations]) / len(locations)
            avg_lon = sum([loc[1] for loc in locations]) / len(locations)

            folium_map = folium.Map(
                location=[avg_lat, avg_lon], zoom_start=5
            )

            # Use MarkerCluster
            from folium.plugins import MarkerCluster
            marker_cluster = MarkerCluster().add_to(folium_map)

            # Add markers
            for lat, lon, name in locations:
                folium.Marker(
                    location=[lat, lon], popup=name
                ).add_to(marker_cluster)

            # Add Layer Control
            folium.LayerControl().add_to(folium_map)

            # Save and display map
            self.display_map(folium_map)
        except Exception as e:
            logging.error(f"Error in plot_locations_on_map: {e}")
            self.chatgpt_status_label.setText(
                f"Error plotting locations: {e}"
            )

    def plot_area_on_map(self, area_name):
        try:
            # Geocode the area
            location = self.geocode_location(area_name)
            if not location:
                self.chatgpt_status_label.setText(
                    f"Could not geocode area: {area_name}"
                )
                return

            # Get the boundary polygon
            try:
                import osmnx as ox
                gdf = ox.geocode_to_gdf(area_name)
            except Exception as e:
                self.chatgpt_status_label.setText(
                    f"Error retrieving area geometry: {e}"
                )
                logging.error(f"Error retrieving area geometry: {e}")
                return

            # Create folium map
            folium_map = folium.Map(
                location=[location.latitude, location.longitude],
                zoom_start=10
            )

            # Add the area polygon
            folium.GeoJson(gdf).add_to(folium_map)

            # Add Layer Control
            folium.LayerControl().add_to(folium_map)

            # Save and display map
            self.display_map(folium_map)
        except Exception as e:
            logging.error(f"Error in plot_area_on_map: {e}")
            self.chatgpt_status_label.setText(f"Error plotting area: {e}")

    def show_elevation_profile(self, location_names, profile='foot-hiking'):
        try:
            # Geocode the locations
            coordinates = []
            for location_name in location_names:
                location = self.geocode_location(location_name)
                if location:
                    coordinates.append(
                        [location.longitude, location.latitude]
                    )
                else:
                    logging.error(
                        f"Could not geocode location: {location_name}"
                    )

            if len(coordinates) < 2:
                self.chatgpt_status_label.setText(
                    "At least two valid locations are required."
                )
                return

            # Request directions with elevation data
            try:
                route = self.ors_client.directions(
                    coordinates,
                    profile=profile,
                    format='geojson',
                    elevation=True,
                    radiuses=[5000]*len(coordinates),
                )
            except Exception as e:
                self.chatgpt_status_label.setText(
                    "An error occurred while calculating the route."
                )
                logging.error(
                    "An error occurred while calculating the route: "
                    f"{e}"
                )
                return

            # Extract elevation data
            coords_with_elev = route['features'][0]['geometry']['coordinates']

            if not coords_with_elev:
                self.chatgpt_status_label.setText(
                    "No elevation data available for the route."
                )
                return

            distances = []
            elevations = []
            total_distance = 0

            for i in range(len(coords_with_elev)):
                lon, lat, ele = coords_with_elev[i]
                elevations.append(ele)
                if i > 0:
                    prev = coords_with_elev[i - 1]
                    seg_dist = openrouteservice.utils.haversine_distance(
                        (prev[0], prev[1]), (lon, lat)
                    )
                    total_distance += seg_dist
                distances.append(total_distance / 1000)  # in km

            # Create elevation profile plot
            import matplotlib.pyplot as plt
            plt.figure(figsize=(10, 4))
            plt.plot(distances, elevations, color='green')
            plt.xlabel('Distance (km)')
            plt.ylabel('Elevation (m)')
            plt.title('Elevation Profile')
            plt.grid(True)

            # Save the plot
            plot_path = os.path.join(
                self.temp_dir, 'elevation_profile.png'
            )
            plt.savefig(plot_path)
            plt.close()

            # Display the map with the route
            start_lat = coordinates[0][1]
            start_lon = coordinates[0][0]
            folium_map = folium.Map(
                location=[start_lat, start_lon], zoom_start=7
            )

            # Add route to the map
            folium.GeoJson(
                route,
                name='route',
                style_function=lambda x: {'color': 'blue', 'weight': 5}
            ).add_to(folium_map)

            # Add markers for the locations
            for idx, (lon, lat) in enumerate(coordinates):
                location_name = location_names[idx]
                folium.Marker(
                    location=[lat, lon], popup=location_name
                ).add_to(folium_map)

            # Add the elevation profile as an image overlay
            from PIL import Image
            import base64
            import io

            img = Image.open(plot_path)
            buffered = io.BytesIO()
            img.save(buffered, format="PNG")
            img_b64 = base64.b64encode(buffered.getvalue()).decode()

            html = '<img src="data:image/png;base64,{}">'.format(img_b64)
            iframe = folium.IFrame(html, width=650, height=200)
            popup = folium.Popup(iframe, max_width=650)
            folium.Marker(
                location=[start_lat, start_lon], popup=popup
            ).add_to(folium_map)

            # Add Layer Control
            folium.LayerControl().add_to(folium_map)

            # Save and display map
            self.display_map(folium_map)
        except Exception as e:
            logging.error(f"Error in show_elevation_profile: {e}")
            self.chatgpt_status_label.setText(
                f"Error displaying elevation profile: {e}"
            )

    def display_map(self, folium_map):
        try:
            # Save the map to an HTML file
            self.map_path = os.path.join(self.temp_dir, 'map.html')
            folium_map.save(self.map_path)
            self.web_view.load(QUrl.fromLocalFile(self.map_path))
        except Exception as e:
            logging.error(f"Error in display_map: {e}")
            self.chatgpt_status_label.setText(f"Error displaying map: {e}")

    def save_map(self):
        try:
            options = QFileDialog.Options()
            filename, _ = QFileDialog.getSaveFileName(
                self, "Save Map As", "",
                "HTML Files (*.html);;All Files (*)",
                options=options
            )
            if filename:
                import shutil
                shutil.copyfile(self.map_path, filename)
                QMessageBox.information(
                    self, "Map Saved", f"Map has been saved to {filename}"
                )
        except Exception as e:
            logging.error(f"Error in save_map: {e}")
            QMessageBox.critical(
                self, "Error", f"Error saving map: {e}"
            )

    def closeEvent(self, event):
        # Clean up temporary files
        try:
            os.remove(self.map_path)
            os.remove(os.path.join(self.temp_dir, 'elevation_profile.png'))
        except Exception:
            pass
        event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MapExplorer()
    window.show()
    sys.exit(app.exec_())
