import matplotlib.pyplot as plt
import datetime

# Simulated Dallas weather data for the past 7 days
dates = [datetime.date.today() - datetime.timedelta(days=i) for i in range(6, -1, -1)]
temps = [70, 72, 68, 75, 71, 69, 73]  # sample Fahrenheit temperatures

plt.figure(figsize=(10,5))
plt.plot(dates, temps, marker='o', linestyle='-', color='b')
plt.title("Dallas Weather - Last 7 Days")
plt.xlabel("Date")
plt.ylabel("Temperature (°F)")
plt.grid(True)
plt.tight_layout()
plt.savefig("dallas_weather.png")
# End of script