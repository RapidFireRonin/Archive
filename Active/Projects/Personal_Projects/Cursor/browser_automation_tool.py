import os
import time
import pyperclip
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from openai import OpenAI
import tkinter as tk
from tkinter import simpledialog

# Initialize OpenAI API
api_key = os.getenv('OPENAI_API_KEY')
openai = OpenAI(api_key=api_key)

# Set up Chrome options
chrome_options = Options()
chrome_options.add_argument("--start-maximized")

# Set up the WebDriver with the correct path to ChromeDriver
service = Service('C:\\Users\\Garrett\\Desktop\\Chromedriver\\chromedriver-win64\\chromedriver.exe')
driver = webdriver.Chrome(service=service, options=chrome_options)

# Function to take a screenshot
def take_screenshot(step):
    driver.save_screenshot(f'screenshot_{step}.png')

# Function to process the prompt
def process_prompt(prompt):
    response = openai.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "You are a browser automation assistant. Your task is to perform actions within a web browser as instructed by the user. You can navigate to websites, click links, fill forms, and extract information. Always take a screenshot after each action to provide visual feedback."},
            {"role": "user", "content": prompt}
        ],
        max_tokens=150
    )
    return response.choices[0].message.content.strip()

# Function to execute actions based on the prompt
def execute_actions(prompt):
    actions = process_prompt(prompt)
    for step, action in enumerate(actions.split('.')):
        if "search wikipedia for" in action.lower():
            search_term = action.split("for")[-1].strip()
            driver.get("https://en.wikipedia.org")
            search_box = driver.find_element(By.NAME, "search")
            search_box.send_keys(search_term)
            search_box.submit()
            time.sleep(3)  # Wait for the page to load
            take_screenshot(f"wikipedia_search_{step}")
            # Extract main text
            main_text = driver.find_element(By.ID, "bodyContent").text
            pyperclip.copy(main_text)
            print("Main text copied to clipboard.")
        elif "click" in action:
            # Example: click link with text 'Albert Einstein'
            link_text = action.split(" ")[-1]
            try:
                driver.find_element(By.LINK_TEXT, link_text).click()
                take_screenshot(f"click_{step}")
            except Exception as e:
                print(f"Error clicking link: {e}")
        elif "type" in action:
            # Example: type 'hello' into input with id 'search'
            parts = action.split(" ")
            text = parts[1]
            element_id = parts[-1]
            try:
                driver.find_element(By.ID, element_id).send_keys(text)
                take_screenshot(f"type_{step}")
            except Exception as e:
                print(f"Error typing text: {e}")
        else:
            print(f"Executing action: {action}")
        time.sleep(2)  # Moderate pace

# Set up the UI
root = tk.Tk()
root.withdraw()  # Hide the main window

while True:
    user_prompt = simpledialog.askstring("Input", "Enter your prompt:")
    if user_prompt:
        execute_actions(user_prompt)
    else:
        break

driver.quit()
