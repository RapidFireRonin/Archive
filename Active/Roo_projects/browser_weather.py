import webbrowser
import requests

def main():
    # Get a short weather summary for Dallas
    url = "https://wttr.in/Dallas?format=3"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.text.strip()
    except Exception as e:
        data = f"Error retrieving weather data: {e}"
    
    print("Dallas Weather Summary:")
    print(data)
    
    # Open detailed weather information in the browser
    print("Opening detailed weather page in your browser...")
    webbrowser.open("https://wttr.in/Dallas")

if __name__ == "__main__":
    main()