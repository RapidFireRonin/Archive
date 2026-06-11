import requests
import matplotlib.pyplot as plt
import datetime

# Retrieve Dallas weather data from wttr.in in JSON format
url = "http://wttr.in/Dallas?format=j1"
response = requests.get(url)
data = response.json()

# Extract weather forecast for the upcoming days
weather_data = data['weather']
dates = []
temps = []
for w in weather_data:
    date_str = w['date']
    # Using maximum temperature in Fahrenheit for the day
    max_temp = float(w['maxtempF'])
    dates.append(datetime.datetime.strptime(date_str, "%Y-%m-%d").date())
    temps.append(max_temp)

plt.figure(figsize=(10, 5))
plt.plot(dates, temps, marker='o', linestyle='-', color='r')
plt.title("Dallas Weather Forecast - Max Temperature")
plt.xlabel("Date")
plt.ylabel("Temperature (°F)")
plt.grid(True)
plt.tight_layout()
plt.savefig("dallas_weather_live.png")
plt.show()