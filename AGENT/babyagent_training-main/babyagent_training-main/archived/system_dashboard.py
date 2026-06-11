import psutil
import platform
from flask import Flask, render_template_string
import threading
import webbrowser
import time

app = Flask(__name__)

# HTML Template with modern, clean design
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>System Dashboard</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        
        .dashboard {
            background: rgba(255, 255, 255, 0.95);
            border-radius: 20px;
            padding: 40px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            max-width: 900px;
            width: 100%;
        }
        
        h1 {
            text-align: center;
            color: #333;
            margin-bottom: 10px;
            font-size: 2.5em;
        }
        
        .subtitle {
            text-align: center;
            color: #666;
            margin-bottom: 40px;
            font-size: 1.1em;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 15px;
            padding: 25px;
            color: white;
            transition: transform 0.3s ease;
        }
        
        .stat-card:hover {
            transform: translateY(-5px);
        }
        
        .stat-card.cpu {
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        }
        
        .stat-card.ram {
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        }
        
        .stat-card.temp {
            background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
        }
        
        .stat-label {
            font-size: 0.9em;
            opacity: 0.9;
            margin-bottom: 10px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        
        .stat-value {
            font-size: 3em;
            font-weight: bold;
            margin-bottom: 5px;
        }
        
        .stat-subtext {
            font-size: 0.9em;
            opacity: 0.8;
        }
        
        .progress-bar {
            width: 100%;
            height: 8px;
            background: rgba(255, 255, 255, 0.3);
            border-radius: 10px;
            overflow: hidden;
            margin-top: 15px;
        }
        
        .progress-fill {
            height: 100%;
            background: white;
            border-radius: 10px;
            transition: width 0.5s ease;
        }
        
        .system-info {
            background: #f8f9fa;
            border-radius: 15px;
            padding: 20px;
            margin-top: 20px;
        }
        
        .info-row {
            display: flex;
            justify-content: space-between;
            padding: 10px 0;
            border-bottom: 1px solid #e0e0e0;
        }
        
        .info-row:last-child {
            border-bottom: none;
        }
        
        .info-label {
            color: #666;
            font-weight: 600;
        }
        
        .info-value {
            color: #333;
        }
        
        .refresh-time {
            text-align: center;
            color: #999;
            margin-top: 20px;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <div class="dashboard">
        <h1>🖥️ System Dashboard</h1>
        <p class="subtitle">Real-time system monitoring</p>
        
        <div class="stats-grid">
            <div class="stat-card cpu">
                <div class="stat-label">CPU Usage</div>
                <div class="stat-value" id="cpu-usage">{{ cpu_percent }}%</div>
                <div class="stat-subtext">{{ cpu_count }} Cores</div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: {{ cpu_percent }}%"></div>
                </div>
            </div>
            
            <div class="stat-card ram">
                <div class="stat-label">RAM Usage</div>
                <div class="stat-value" id="ram-usage">{{ ram_percent }}%</div>
                <div class="stat-subtext">{{ ram_used }} / {{ ram_total }} GB</div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: {{ ram_percent }}%"></div>
                </div>
            </div>
            
            <div class="stat-card temp">
                <div class="stat-label">CPU Temperature</div>
                <div class="stat-value" id="temp">{{ cpu_temp }}°C</div>
                <div class="stat-subtext">{{ temp_status }}</div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: {{ temp_percent }}%"></div>
                </div>
            </div>
        </div>
        
        <div class="system-info">
            <div class="info-row">
                <span class="info-label">System</span>
                <span class="info-value">{{ system }}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Processor</span>
                <span class="info-value">{{ processor }}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Architecture</span>
                <span class="info-value">{{ architecture }}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Total RAM</span>
                <span class="info-value">{{ ram_total }} GB</span>
            </div>
        </div>
        
        <div class="refresh-time">Auto-refreshes every 2 seconds</div>
    </div>
    
    <script>
        // Auto-refresh the page every 2 seconds
        setTimeout(function() {
            location.reload();
        }, 2000);
    </script>
</body>
</html>
"""

def get_cpu_temperature():
    """Get CPU temperature (Windows-specific)"""
    try:
        # Try to get temperature using psutil
        temps = psutil.sensors_temperatures()
        if temps:
            for name, entries in temps.items():
                for entry in entries:
                    return entry.current
    except:
        pass
    
    # If psutil doesn't work, try WMI for Windows
    try:
        import wmi
        w = wmi.WMI(namespace="root\\OpenHardwareMonitor")
        temperature_infos = w.Sensor()
        for sensor in temperature_infos:
            if sensor.SensorType == 'Temperature' and 'CPU' in sensor.Name:
                return int(sensor.Value)
    except:
        pass
    
    return "N/A"

@app.route('/')
def dashboard():
    # Get CPU info
    cpu_percent = psutil.cpu_percent(interval=1)
    cpu_count = psutil.cpu_count()
    
    # Get RAM info
    ram = psutil.virtual_memory()
    ram_percent = ram.percent
    ram_total = round(ram.total / (1024**3), 2)
    ram_used = round(ram.used / (1024**3), 2)
    
    # Get CPU temperature
    cpu_temp = get_cpu_temperature()
    if cpu_temp != "N/A":
        temp_status = "Normal" if cpu_temp < 70 else "High" if cpu_temp < 85 else "Critical"
        temp_percent = min(100, (cpu_temp / 100) * 100)
    else:
        temp_status = "Unavailable"
        temp_percent = 0
    
    # Get system info
    system = f"{platform.system()} {platform.release()}"
    processor = platform.processor()
    architecture = platform.machine()
    
    return render_template_string(
        HTML_TEMPLATE,
        cpu_percent=cpu_percent,
        cpu_count=cpu_count,
        ram_percent=ram_percent,
        ram_total=ram_total,
        ram_used=ram_used,
        cpu_temp=cpu_temp,
        temp_status=temp_status,
        temp_percent=temp_percent,
        system=system,
        processor=processor,
        architecture=architecture
    )

def open_browser():
    """Open the browser after a short delay"""
    time.sleep(1.5)
    webbrowser.open('http://127.0.0.1:5000/')

if __name__ == '__main__':
    print("=" * 60)
    print("🖥️  SYSTEM DASHBOARD STARTING...")
    print("=" * 60)
    print("\n✅ Dashboard will open in your browser automatically!")
    print("📊 Real-time monitoring of CPU, RAM, and Temperature")
    print("🔄 Auto-refreshes every 2 seconds")
    print("\n🌐 URL: http://127.0.0.1:5000/")
    print("\n⚠️  Press CTRL+C to stop the server\n")
    print("=" * 60)
    
    # Open browser in a separate thread
    threading.Thread(target=open_browser, daemon=True).start()
    
    # Run Flask app
    app.run(debug=False, port=5000)