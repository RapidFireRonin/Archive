import sys
import json
import os
from datetime import timedelta
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QLineEdit, QTextEdit, QPushButton, QVBoxLayout, QWidget, QDateTimeEdit, QComboBox, QCheckBox, QHBoxLayout, QSpinBox, QDateEdit, QListWidget, QMessageBox
from PyQt5.QtCore import QDateTime, QDate
import smtplib
from email.mime.text import MIMEText
import schedule
import time
from threading import Thread
import anthropic

USER_FILE = "users.json"
LOG_FILE = "schedule_log.json"

# Initialize the Anthropi client with an API key
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

def load_users():
    try:
        with open(USER_FILE, "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return {}

def save_users(users):
    with open(USER_FILE, "w") as file:
        json.dump(users, file, indent=4)

def load_logs():
    try:
        with open(LOG_FILE, "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return []

def save_logs(logs):
    with open(LOG_FILE, "w") as file:
        json.dump(logs, file, indent=4)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.users = load_users()
        self.logs = load_logs()

        self.setWindowTitle('SMS Notification App')
        self.setGeometry(100, 100, 600, 800)

        self.user_label = QLabel('User:', self)
        self.user_dropdown = QComboBox(self)
        self.user_dropdown.addItems(self.users.keys())
        self.user_dropdown.currentIndexChanged.connect(self.load_user_details)

        self.message_label = QLabel('Message:', self)
        self.message_input = QTextEdit(self)
        self.message_input.textChanged.connect(self.update_character_count)

        self.char_count_label = QLabel('Character Count: 0', self)

        self.generate_button = QPushButton('Generate Message', self)
        self.generate_button.clicked.connect(self.generate_message)

        self.log_list = QListWidget(self)
        self.load_log_list()

        self.delete_button = QPushButton('Delete Selected', self)
        self.delete_button.clicked.connect(self.delete_selected_log)

        self.show_details_button = QPushButton('Show Details', self)
        self.show_details_button.clicked.connect(self.toggle_details)

        self.send_now_button = QPushButton('Send Now', self)
        self.send_now_button.clicked.connect(self.send_sms)

        self.details_widget = QWidget(self)
        self.details_layout = QVBoxLayout()

        self.name_label = QLabel('User Name:', self)
        self.name_input = QLineEdit(self)

        self.email_label = QLabel('Email:', self)
        self.email_input = QLineEdit(self)

        self.password_label = QLabel('Password:', self)
        self.password_input = QLineEdit(self)
        self.password_input.setEchoMode(QLineEdit.Password)

        self.phone_label = QLabel('Phone Number:', self)
        self.phone_input = QLineEdit(self)

        self.new_user_button = QPushButton('Save New User', self)
        self.new_user_button.clicked.connect(self.save_new_user)

        self.datetime_label = QLabel('Schedule DateTime:', self)
        self.datetime_input = QDateTimeEdit(self)
        self.datetime_input.setDateTime(QDateTime.currentDateTime())

        self.repeat_checkbox = QCheckBox('Repeat', self)
        self.repeat_checkbox.stateChanged.connect(self.toggle_repeat_options)

        self.repeat_times_label = QLabel('Repeat Times:', self)
        self.repeat_times_spinbox = QSpinBox(self)
        self.repeat_times_spinbox.setMinimum(1)

        self.weekly_checkbox = QCheckBox('Repeat Weekly', self)
        self.interval_spinbox = QSpinBox(self)
        self.interval_spinbox.setMinimum(1)
        self.interval_spinbox.setPrefix("Every ")
        self.interval_spinbox.setSuffix(" week(s)")

        self.until_date_label = QLabel('Until Date:', self)
        self.until_date_input = QDateEdit(self)
        self.until_date_input.setDate(QDate.currentDate())

        self.day_checkboxes = {
            "Monday": QCheckBox("Monday", self),
            "Tuesday": QCheckBox("Tuesday", self),
            "Wednesday": QCheckBox("Wednesday", self),
            "Thursday": QCheckBox("Thursday", self),
            "Friday": QCheckBox("Friday", self),
            "Saturday": QCheckBox("Saturday", self),
            "Sunday": QCheckBox("Sunday", self)
        }

        self.schedule_button = QPushButton('Schedule', self)

        self.details_layout.addWidget(self.name_label)
        self.details_layout.addWidget(self.name_input)
        self.details_layout.addWidget(self.email_label)
        self.details_layout.addWidget(self.email_input)
        self.details_layout.addWidget(self.password_label)
        self.details_layout.addWidget(self.password_input)
        self.details_layout.addWidget(self.phone_label)
        self.details_layout.addWidget(self.phone_input)
        self.details_layout.addWidget(self.new_user_button)
        self.details_layout.addWidget(self.datetime_label)
        self.details_layout.addWidget(self.datetime_input)
        self.details_layout.addWidget(self.repeat_checkbox)
        self.details_layout.addWidget(self.repeat_times_label)
        self.details_layout.addWidget(self.repeat_times_spinbox)
        self.details_layout.addWidget(self.weekly_checkbox)
        self.details_layout.addWidget(self.interval_spinbox)
        self.details_layout.addWidget(self.until_date_label)
        self.details_layout.addWidget(self.until_date_input)

        days_layout = QHBoxLayout()
        for day, checkbox in self.day_checkboxes.items():
            days_layout.addWidget(checkbox)
        self.details_layout.addLayout(days_layout)

        self.details_layout.addWidget(self.schedule_button)

        self.details_widget.setLayout(self.details_layout)
        self.details_widget.setVisible(False)

        layout = QVBoxLayout()
        layout.addWidget(self.user_label)
        layout.addWidget(self.user_dropdown)
        layout.addWidget(self.message_label)
        layout.addWidget(self.message_input)
        layout.addWidget(self.char_count_label)
        layout.addWidget(self.generate_button)
        layout.addWidget(self.send_now_button)
        layout.addWidget(QLabel('Scheduled Messages:'))
        layout.addWidget(self.log_list)
        layout.addWidget(self.delete_button)
        layout.addWidget(self.show_details_button)
        layout.addWidget(self.details_widget)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        self.schedule_button.clicked.connect(self.schedule_sms)

    def update_character_count(self):
        char_count = len(self.message_input.toPlainText())
        self.char_count_label.setText(f'Character Count: {char_count}')

    def load_user_details(self):
        user = self.user_dropdown.currentText()
        if user in self.users:
            self.name_input.setText(user)
            self.email_input.setText(self.users[user]['email'])
            self.password_input.setText(self.users[user]['password'])
            self.phone_input.setText(self.users[user]['phone'])

    def save_new_user(self):
        user = self.name_input.text()
        email = self.email_input.text()
        password = self.password_input.text()
        phone = self.phone_input.text()

        self.users[user] = {'email': email, 'password': password, 'phone': phone}
        save_users(self.users)
        self.user_dropdown.clear()
        self.user_dropdown.addItems(self.users.keys())
        print("User saved successfully")

    def send_sms(self):
        user = self.user_dropdown.currentText()
        if user in self.users:
            email = self.users[user]['email']
            password = self.users[user]['password']
            phone_number = self.users[user]['phone']
            message = self.message_input.toPlainText()
            send_sms_via_email(email, password, phone_number, message)
        else:
            QMessageBox.warning(self, "Error", "Please select a valid user.")

    def schedule_sms(self):
        user = self.user_dropdown.currentText()
        if user in self.users:
            email = self.users[user]['email']
            password = self.users[user]['password']
            phone_number = self.users[user]['phone']
            message = self.message_input.toPlainText()
            datetime = self.datetime_input.dateTime().toPyDateTime()
            repeat = self.repeat_checkbox.isChecked()
            repeat_times = self.repeat_times_spinbox.value()
            repeat_weekly = self.weekly_checkbox.isChecked()
            interval = self.interval_spinbox.value()
            until_date = self.until_date_input.date().toPyDate()
            days = [day for day, checkbox in self.day_checkboxes.items() if checkbox.isChecked()]

            schedule_sms_via_email(user, email, password, phone_number, message, datetime, repeat, repeat_times, repeat_weekly, interval, until_date, days)

            log_entry = {
                "user": user,
                "email": email,
                "phone_number": phone_number,
                "message": message,
                "datetime": datetime.strftime("%m-%d-%Y %I:%M %p"),
                "repeat": repeat,
                "repeat_times": repeat_times,
                "repeat_weekly": repeat_weekly,
                "interval": interval,
                "until_date": until_date.strftime("%m-%d-%Y"),
                "days": days
            }
            self.logs.append(log_entry)
            save_logs(self.logs)
            self.load_log_list()
            print("Scheduled message logged successfully")
        else:
            QMessageBox.warning(self, "Error", "Please select a valid user.")

    def toggle_repeat_options(self, state):
        is_checked = state == 2
        self.repeat_times_label.setEnabled(is_checked)
        self.repeat_times_spinbox.setEnabled(is_checked)
        self.weekly_checkbox.setEnabled(is_checked)
        self.interval_spinbox.setEnabled(is_checked)
        self.until_date_label.setEnabled(is_checked)
        self.until_date_input.setEnabled(is_checked)
        for checkbox in self.day_checkboxes.values():
            checkbox.setEnabled(is_checked)

    def load_log_list(self):
        self.log_list.clear()
        for log in self.logs:
            repeat_info = f"Repeats every {log['interval']} weeks on {', '.join(log['days'])}" if log['repeat_weekly'] else f"Repeats {log['repeat_times']} times"
            until_info = f" until {log['until_date']}" if log['repeat'] else ""
            self.log_list.addItem(f"User: {log['user']}, Schedule: {log['datetime']}, Message: {log['message']}, {repeat_info}{until_info}")

    def delete_selected_log(self):
        selected_items = self.log_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "No selection", "Please select a log entry to delete.")
            return
        for item in selected_items:
            idx = self.log_list.row(item)
            self.logs.pop(idx)
        save_logs(self.logs)
        self.load_log_list()

    def toggle_details(self):
        if self.details_widget.isVisible():
            self.details_widget.setVisible(False)
            self.show_details_button.setText("Show Details")
        else:
            self.details_widget.setVisible(True)
            self.show_details_button.setText("Hide Details")

    def generate_message(self):
        user_input = self.message_input.toPlainText().strip()
        try:
            response = client.messages.create(
                model="claude-3-haiku-20240307",
                messages=[{"role": "user", "content": user_input}],
                max_tokens=4096,
                temperature=0.5,
            )
            print(response.content)
            # Extract the content from the response
            generated_text = response.content[0].text.strip()
            # Set the text in the message input field
            self.message_input.setText(generated_text)
           
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to generate message: {str(e)}")

def send_sms_via_email(email, password, phone_number, message):
    to_number = f"{phone_number}@vtext.com"

    # Split the message into chunks of 160 characters, preserving words
    message_chunks = []
    words = message.split()
    chunk = ""

    for word in words:
        if len(chunk) + len(word) + 1 > 160:
            message_chunks.append(chunk.strip())
            chunk = word
        else:
            chunk += " " + word

    if chunk:
        message_chunks.append(chunk.strip())

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as server:
            server.starttls()
            server.login(email, password)
            for chunk in message_chunks:
                msg = MIMEText(chunk)
                msg['Subject'] = ''
                msg['From'] = email
                msg['To'] = to_number
                server.sendmail(email, to_number, msg.as_string())
                time.sleep(1)  # Adding a 1-second delay between sending chunks
        print("Message sent successfully")
    except Exception as e:
        print(f"Failed to send message: {e}")




def schedule_sms_via_email(user, email, password, phone_number, message, datetime, repeat, repeat_times, repeat_weekly, interval, until_date, days):
    def job():
        send_sms_via_email(email, password, phone_number, message)

    schedule_time = datetime.strftime("%H:%M")
    current_date = datetime.date()

    if repeat_weekly and days:
        for day in days:
            day_sched = getattr(schedule.every(), day.lower())
            if interval > 1:
                for i in range(repeat_times):
                    next_run_date = current_date + timedelta(weeks=interval * i)
                    if next_run_date <= until_date:
                        day_sched.at(schedule_time).do(job)
            else:
                day_sched.at(schedule_time).do(job)
    elif repeat:
        for i in range(repeat_times):
            next_run_date = current_date + timedelta(weeks=interval * i)
            if next_run_date <= until_date:
                schedule.every(interval * 7).days.at(schedule_time).do(job)
    else:
        schedule.every().day.at(schedule_time).do(job)

    def run_schedule_thread():
        while True:
            schedule.run_pending()
            time.sleep(1)

    Thread(target=run_schedule_thread).start()

app = QApplication(sys.argv)
window = MainWindow()
window.show()
sys.exit(app.exec_())
