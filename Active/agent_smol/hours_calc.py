import sys
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton,
    QVBoxLayout, QFormLayout, QSpinBox, QTimeEdit
)
from PyQt6.QtCore import QTime


class WorkCalculator(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Workday Calculator")

        layout = QVBoxLayout()
        form = QFormLayout()

        # --- TIME INPUT ---
        self.leave_home_time = QTimeEdit()
        self.leave_home_time.setDisplayFormat("hh:mm AP")
        self.leave_home_time.setTime(QTime(5, 15))

        # --- COMMUTE INPUTS ---
        self.commute_there = QSpinBox()
        self.commute_there.setRange(0, 300)
        self.commute_there.setValue(90)
        self.commute_there.setSuffix(" min (drive to work)")

        self.commute_back = QSpinBox()
        self.commute_back.setRange(0, 300)
        self.commute_back.setValue(90)
        self.commute_back.setSuffix(" min (drive home)")

        # --- WORK SETTINGS ---
        self.required_hours = QSpinBox()
        self.required_hours.setRange(1, 16)
        self.required_hours.setValue(8)
        self.required_hours.setSuffix(" hrs required")

        self.lunch = QSpinBox()
        self.lunch.setRange(0, 180)
        self.lunch.setValue(60)
        self.lunch.setSuffix(" min (unpaid)")

        # Add to form
        form.addRow("Leave Home Time:", self.leave_home_time)
        form.addRow("Drive to Work:", self.commute_there)
        form.addRow("Drive Home:", self.commute_back)
        form.addRow("Required Work Hours:", self.required_hours)
        form.addRow("Lunch Break:", self.lunch)

        layout.addLayout(form)

        # Button
        self.calc_button = QPushButton("Calculate")
        self.calc_button.clicked.connect(self.calculate)
        layout.addWidget(self.calc_button)

        # Outputs
        self.arrival_label = QLabel("Arrive at Work: ")
        self.leave_label = QLabel("Leave Work: ")
        self.home_label = QLabel("Arrive Home: ")
        self.breakdown_label = QLabel("")

        layout.addWidget(self.arrival_label)
        layout.addWidget(self.leave_label)
        layout.addWidget(self.home_label)
        layout.addWidget(self.breakdown_label)

        self.setLayout(layout)

    def calculate(self):
        try:
            # Convert QTime
            leave_qtime = self.leave_home_time.time()
            leave_home = datetime.strptime(
                leave_qtime.toString("HH:mm"), "%H:%M"
            )

            commute_there = self.commute_there.value()
            commute_back = self.commute_back.value()
            required_hours = self.required_hours.value()
            lunch_minutes = self.lunch.value()

            # Arrival time
            arrival = leave_home + timedelta(minutes=commute_there)

            # Paid drive (only time ABOVE 45 min each way)
            extra_there = max(0, commute_there - 45)
            extra_back = max(0, commute_back - 45)

            paid_drive_hours = (extra_there + extra_back) / 60

            # Remaining work needed onsite
            remaining_work_hours = required_hours - paid_drive_hours
            remaining_work_hours = max(0, remaining_work_hours)

            # Time onsite (work + lunch)
            onsite_time = timedelta(
                hours=remaining_work_hours,
                minutes=lunch_minutes
            )

            leave_work = arrival + onsite_time
            home_arrival = leave_work + timedelta(minutes=commute_back)

            # UI updates
            self.arrival_label.setText(
                f"Arrive at Work: {arrival.strftime('%I:%M %p')}"
            )
            self.leave_label.setText(
                f"Leave Work: {leave_work.strftime('%I:%M %p')}"
            )
            self.home_label.setText(
                f"Arrive Home: {home_arrival.strftime('%I:%M %p')}"
            )

            self.breakdown_label.setText(
                f"Paid drive time: {paid_drive_hours:.2f} hrs | "
                f"Onsite work needed: {remaining_work_hours:.2f} hrs"
            )

        except Exception as e:
            self.arrival_label.setText("Error")
            self.leave_label.setText(str(e))
            self.home_label.setText("")
            self.breakdown_label.setText("")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = WorkCalculator()
    window.resize(420, 300)
    window.show()
    sys.exit(app.exec())