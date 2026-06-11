# Journal_App.py
import sys
import os
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTextEdit,
    QLineEdit, QTabWidget, QLabel, QDateEdit, QProgressBar, QListWidget,
    QListWidgetItem, QMessageBox, QCheckBox, QInputDialog, QCalendarWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QTextBrowser, QScrollArea,
    QComboBox
)
from PyQt5.QtCore import QDate, Qt, QDateTime
from PyQt5.QtGui import QTextCharFormat, QBrush, QColor, QTextCursor
from database import init_db, get_connection
import openai

# Get OpenAI API key from environment variable
openai.api_key = os.getenv('OPENAI_API_KEY')

def get_chatbot_response(prompt, system_prompt):
    response = openai.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        max_tokens=150,
        n=1,
        temperature=0.7,
    )
    answer = response.choices[0].message.content
    return answer

class GoalPlannerApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Goal Planner App')
        self.resize(800, 600)
        init_db()  # Ensure the database is initialized before the app runs
        self.apply_styles()
        self.initUI()

    def apply_styles(self):
        # Apply modern styling
        self.setStyleSheet("""
            /* Main window */
            #MainWindow {
                background-color: #004080;  /* Lighter blue */
                font-family: Arial, sans-serif;
                font-size: 14px;
            }
            /* Tabs */
            QTabBar::tab {
                height: 30px;
                width: 120px;
                font-size: 12px;
                background: #0059b3;  /* Lighter blue */
                color: white;
                border: 1px solid #A0A0A0;
                border-bottom: none;
                padding: 3px;
            }
            QTabBar::tab:selected {
                background: #0073e6;  /* Even lighter when selected */
            }
            QTabWidget::pane {
                border-top: 2px solid #C2C7CB;
            }
            /* Buttons */
            QPushButton {
                background-color: #0059b3;
                color: white;
                border: 1px solid #A0A0A0;
                padding: 3px;
            }
            QPushButton:hover {
                background-color: #0073e6;
            }
            /* Inputs */
            QLineEdit, QTextEdit, QDateEdit, QComboBox {
                background-color: #ffffff;
                border: 1px solid #A0A0A0;
            }
            /* Chat display */
            QTextBrowser {
                background-color: #ffffff;
                border: 1px solid #A0A0A0;
            }
            /* Labels */
            QLabel {
                color: black;
                font-weight: bold;
            }
        """)
        # Set window object name to apply styles
        self.setObjectName('MainWindow')

    def initUI(self):
        main_layout = QVBoxLayout()
        self.tabs = QTabWidget()
        self.tab_widgets = {}  # Dictionary to hold tab-specific widgets
        for tab_name in ['Exercise', 'Health', 'Career', 'Learning', 'Personal']:
            tab = self.create_tab(tab_name)
            self.tabs.addTab(tab, tab_name)
        main_layout.addWidget(self.tabs)
        self.setLayout(main_layout)

    def create_tab(self, tab_name):
        tab_widget = QWidget()
        layout = QVBoxLayout()

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)

        # Journal Section
        journal_label = QLabel('Journal Entries')
        journal_label.setStyleSheet("font-size: 16px; margin-top: 10px;")
        scroll_layout.addWidget(journal_label)

        journal_layout = QHBoxLayout()

        journal_text = QTextEdit()
        journal_text.setPlaceholderText('Write your journal entry here...')
        journal_layout.addWidget(journal_text)

        journal_buttons_layout = QVBoxLayout()

        save_journal_btn = QPushButton('Save Journal Entry')
        save_journal_btn.clicked.connect(lambda _, t=tab_name, jt=journal_text: self.save_journal_entry(t, jt))
        journal_buttons_layout.addWidget(save_journal_btn)

        template_layout = QHBoxLayout()
        self.template_combo = QComboBox()
        self.template_combo.addItems(['Select Template', 'Daily Reflection', 'Gratitude Journal', 'Goal Setting'])
        template_layout.addWidget(self.template_combo)

        load_template_btn = QPushButton('Load Template')
        load_template_btn.clicked.connect(lambda _, jt=journal_text: self.load_journal_template(jt))
        template_layout.addWidget(load_template_btn)
        journal_buttons_layout.addLayout(template_layout)

        journal_layout.addLayout(journal_buttons_layout)
        scroll_layout.addLayout(journal_layout)

        journal_list = QListWidget()
        scroll_layout.addWidget(journal_list)

        # Store widgets in the tab_widgets dictionary
        self.tab_widgets[tab_name] = {
            'journal_text': journal_text,
            'journal_list': journal_list,
            # Additional widgets will be added here
        }

        self.load_journal_entries(tab_name)

        # Goals Section
        goals_label = QLabel('Goals')
        goals_label.setStyleSheet("font-size: 16px; margin-top: 20px;")
        scroll_layout.addWidget(goals_label)

        goal_input_layout = QHBoxLayout()
        goal_description = QLineEdit()
        goal_description.setPlaceholderText('Enter your goal...')
        goal_input_layout.addWidget(goal_description)

        goal_deadline = QDateEdit()
        goal_deadline.setDate(QDate.currentDate())
        goal_deadline.setCalendarPopup(True)
        goal_input_layout.addWidget(goal_deadline)

        add_goal_btn = QPushButton('Add Goal')
        add_goal_btn.clicked.connect(lambda _, t=tab_name, gd=goal_description, ddl=goal_deadline: self.add_goal(t, gd, ddl))
        goal_input_layout.addWidget(add_goal_btn)
        scroll_layout.addLayout(goal_input_layout)

        goals_list = QListWidget()
        scroll_layout.addWidget(goals_list)

        self.tab_widgets[tab_name].update({
            'goal_description': goal_description,
            'goal_deadline': goal_deadline,
            'goals_list': goals_list,
        })

        self.load_goals(tab_name)

        # Chat with Assistant Section
        chatbot_label = QLabel('Chat with Assistant')
        chatbot_label.setStyleSheet("font-size: 16px; margin-top: 20px;")
        scroll_layout.addWidget(chatbot_label)

        chatbot_layout = QVBoxLayout()

        # System Prompt Input
        prompt_layout = QHBoxLayout()
        prompt_label = QLabel('System Prompt:')
        prompt_layout.addWidget(prompt_label)

        system_prompt_input = QLineEdit()
        system_prompt_input.setText("You are a master of deep pertinent questions related to the user's goals. Using the provided question and data respond only in question format.")
        prompt_layout.addWidget(system_prompt_input)
        chatbot_layout.addLayout(prompt_layout)

        # Expanded Chat Display using QTextBrowser
        chatbot_display = QTextBrowser()
        chatbot_display.setStyleSheet("padding: 10px;")
        chatbot_display.setFixedHeight(200)
        chatbot_layout.addWidget(chatbot_display)

        # Button to view saved messages
        view_saved_btn = QPushButton('View Saved Messages')
        view_saved_btn.clicked.connect(lambda _, t=tab_name: self.view_saved_messages(t))
        chatbot_layout.addWidget(view_saved_btn)

        input_layout = QHBoxLayout()
        chatbot_question = QLineEdit()
        chatbot_question.setPlaceholderText('Ask a question or type "Start conversation"...')
        input_layout.addWidget(chatbot_question)

        chatbot_btn = QPushButton('Send')
        chatbot_btn.clicked.connect(lambda _, t=tab_name, cq=chatbot_question, cd=chatbot_display, sp=system_prompt_input: self.chat_with_bot(t, cq, cd, sp))
        input_layout.addWidget(chatbot_btn)
        chatbot_layout.addLayout(input_layout)
        scroll_layout.addLayout(chatbot_layout)

        self.tab_widgets[tab_name].update({
            'chatbot_question': chatbot_question,
            'chatbot_display': chatbot_display,
            'system_prompt_input': system_prompt_input,
        })

        self.load_chatbot_conversation(tab_name)

        # Habit Tracking Section
        habit_label = QLabel('Habit Tracking')
        habit_label.setStyleSheet("font-size: 16px; margin-top: 20px;")
        scroll_layout.addWidget(habit_label)

        # Calendar and Habit Input Layout
        calendar_habit_layout = QHBoxLayout()

        # Calendar Widget
        calendar = QCalendarWidget()
        calendar.setGridVisible(True)
        calendar.clicked.connect(lambda date, t=tab_name: self.load_habits_for_date(date, t))
        calendar_habit_layout.addWidget(calendar)

        # Habit Input and Table Layout
        habit_input_table_layout = QVBoxLayout()

        # Add Habit Entry Section
        habit_input_layout = QHBoxLayout()
        habit_name_input = QLineEdit()
        habit_name_input.setPlaceholderText('Enter habit name...')
        habit_input_layout.addWidget(habit_name_input)

        add_habit_btn = QPushButton('Add Habit')
        add_habit_btn.clicked.connect(lambda _, t=tab_name, hni=habit_name_input: self.add_habit(t, hni))
        habit_input_layout.addWidget(add_habit_btn)
        habit_input_table_layout.addLayout(habit_input_layout)

        # Habit Table
        habit_table = QTableWidget()
        habit_table.setColumnCount(2)
        habit_table.setHorizontalHeaderLabels(['Habit', 'Status'])
        habit_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        habit_table.verticalHeader().setVisible(False)
        habit_input_table_layout.addWidget(habit_table)

        calendar_habit_layout.addLayout(habit_input_table_layout)
        scroll_layout.addLayout(calendar_habit_layout)

        self.tab_widgets[tab_name].update({
            'calendar': calendar,
            'habit_name_input': habit_name_input,
            'habit_table': habit_table,
        })

        self.highlight_habits(tab_name)

        scroll_area.setWidget(scroll_content)
        layout.addWidget(scroll_area)
        tab_widget.setLayout(layout)
        return tab_widget

    # Journal Methods
    def load_journal_template(self, journal_text_widget):
        selected_template = self.template_combo.currentText()
        if selected_template == 'Select Template':
            QMessageBox.warning(self, 'Warning', 'Please select a template from the dropdown.')
            return
        elif selected_template == 'Daily Reflection':
            template = ("Daily Reflection:\n- What went well today?\n- What could have been better?\n- What did I learn today?\n")
        elif selected_template == 'Gratitude Journal':
            template = ("Gratitude Journal:\n- I am grateful for...\n- Today, I appreciated...\n- I feel thankful for...\n")
        elif selected_template == 'Goal Setting':
            template = ("Goal Setting:\n- Short-term Goals:\n- Long-term Goals:\n- Action Plan:\n")
        else:
            template = ""
        journal_text_widget.setPlainText(template)
        QMessageBox.information(self, 'Template Loaded', f'{selected_template} template has been loaded.')

    def save_journal_entry(self, tab_name, journal_text_widget):
        entry_text = journal_text_widget.toPlainText().strip()
        if not entry_text:
            QMessageBox.warning(self, 'Warning', 'Please write something before saving.')
            return
        conn = get_connection()
        c = conn.cursor()
        c.execute('INSERT INTO journals (tab, entry, date) VALUES (?, ?, ?)',
                  (tab_name, entry_text, QDateTime.currentDateTime().toString()))
        conn.commit()
        conn.close()
        journal_text_widget.clear()
        self.load_journal_entries(tab_name)
        QMessageBox.information(self, 'Success', 'Journal entry saved!')

    def load_journal_entries(self, tab_name):
        journal_list = self.tab_widgets[tab_name]['journal_list']
        conn = get_connection()
        c = conn.cursor()
        c.execute('SELECT entry, date FROM journals WHERE tab = ? ORDER BY id DESC', (tab_name,))
        entries = c.fetchall()
        conn.close()
        journal_list.clear()
        for entry, date in entries:
            item = QListWidgetItem(f'{date}\n{entry}')
            journal_list.addItem(item)

    # Goal Methods
    def add_goal(self, tab_name, goal_description_widget, goal_deadline_widget):
        description = goal_description_widget.text().strip()
        deadline = goal_deadline_widget.date().toString()
        if description:
            conn = get_connection()
            c = conn.cursor()
            c.execute('''
                INSERT INTO goals (tab, description, deadline, progress, is_completed)
                VALUES (?, ?, ?, ?, ?)
            ''', (tab_name, description, deadline, 0, 0))
            conn.commit()
            conn.close()
            goal_description_widget.clear()
            self.load_goals(tab_name)
            QMessageBox.information(self, 'Success', 'Goal added!')
        else:
            QMessageBox.warning(self, 'Warning', 'Please enter a goal description.')

    def load_goals(self, tab_name):
        goals_list = self.tab_widgets[tab_name]['goals_list']
        conn = get_connection()
        c = conn.cursor()
        c.execute('''
            SELECT id, description, deadline, progress, is_completed
            FROM goals WHERE tab = ? ORDER BY id DESC
        ''', (tab_name,))
        goals = c.fetchall()
        conn.close()
        goals_list.clear()
        for goal in goals:
            goal_id, description, deadline, progress, is_completed = goal
            item_widget = QWidget()
            item_layout = QHBoxLayout()
            item_layout.setContentsMargins(0, 0, 0, 0)

            checkbox = QCheckBox()
            checkbox.setChecked(bool(is_completed))
            checkbox.stateChanged.connect(lambda state, gid=goal_id, t=tab_name: self.update_goal_status(state, gid, t))
            item_layout.addWidget(checkbox)

            label = QLabel(f'{description} (Due: {deadline})')
            item_layout.addWidget(label)

            progress_bar = QProgressBar()
            progress_bar.setValue(progress)
            progress_bar.setFixedWidth(100)
            item_layout.addWidget(progress_bar)

            update_btn = QPushButton('Update Progress')
            update_btn.clicked.connect(lambda _, gid=goal_id, pb=progress_bar, t=tab_name: self.update_progress(gid, pb, t))
            item_layout.addWidget(update_btn)

            delete_btn = QPushButton('Delete')
            delete_btn.clicked.connect(lambda _, gid=goal_id, t=tab_name: self.delete_goal(gid, t))
            item_layout.addWidget(delete_btn)

            item_widget.setLayout(item_layout)
            list_item = QListWidgetItem()
            list_item.setSizeHint(item_widget.sizeHint())

            goals_list.addItem(list_item)
            goals_list.setItemWidget(list_item, item_widget)

    def update_goal_status(self, state, goal_id, tab_name):
        is_completed = 1 if state == Qt.Checked else 0
        conn = get_connection()
        c = conn.cursor()
        c.execute('UPDATE goals SET is_completed = ? WHERE id = ?', (is_completed, goal_id))
        conn.commit()
        conn.close()
        self.load_goals(tab_name)

    def update_progress(self, goal_id, progress_bar, tab_name):
        progress, ok = QInputDialog.getInt(self, 'Update Progress', 'Enter progress percentage (0-100):', min=0, max=100)
        if ok:
            conn = get_connection()
            c = conn.cursor()
            c.execute('UPDATE goals SET progress = ? WHERE id = ?', (progress, goal_id))
            conn.commit()
            conn.close()
            progress_bar.setValue(progress)

    def delete_goal(self, goal_id, tab_name):
        confirm = QMessageBox.question(self, 'Delete Goal', 'Are you sure you want to delete this goal?', QMessageBox.Yes | QMessageBox.No)
        if confirm == QMessageBox.Yes:
            conn = get_connection()
            c = conn.cursor()
            c.execute('DELETE FROM goals WHERE id = ?', (goal_id,))
            conn.commit()
            conn.close()
            self.load_goals(tab_name)

    # Chatbot Methods
    def chat_with_bot(self, tab_name, chatbot_question_widget, chatbot_display_widget, system_prompt_widget):
        user_input = chatbot_question_widget.text().strip()
        if user_input:
            # Get goals to include in the prompt
            goals_text = self.get_goals_text(tab_name)
            full_prompt = f"{goals_text}\nUser Input: {user_input}"
            system_prompt = system_prompt_widget.text().strip()

            # Get response from GPT-4o
            try:
                answer = get_chatbot_response(full_prompt, system_prompt)
                # Save question and answer to database
                conn = get_connection()
                c = conn.cursor()
                timestamp = QDateTime.currentDateTime().toString()
                c.execute('''
                    INSERT INTO chatbot_conversations (tab, question, answer, date)
                    VALUES (?, ?, ?, ?)
                ''', (tab_name, user_input, answer, timestamp))
                conn.commit()
                conn.close()
                self.display_chat_message(chatbot_display_widget, "You", user_input, timestamp, tab_name, user=True)
                self.display_chat_message(chatbot_display_widget, "Assistant", answer, timestamp, tab_name, user=False)
                chatbot_question_widget.clear()
            except Exception as e:
                QMessageBox.warning(self, 'Error', f'An error occurred: {str(e)}')
        else:
            QMessageBox.warning(self, 'Warning', 'Please enter a message.')

    def get_goals_text(self, tab_name):
        # Retrieve goals from the database
        conn = get_connection()
        c = conn.cursor()
        c.execute('SELECT description, deadline, progress FROM goals WHERE tab = ?', (tab_name,))
        goals = c.fetchall()
        conn.close()
        goals_text = "User's Goals:\n"
        for description, deadline, progress in goals:
            goals_text += f"- {description} (Due: {deadline}, Progress: {progress}%)\n"
        return goals_text

    def display_chat_message(self, chat_display, sender, message, timestamp, tab_name, user=True):
        color = "#1E90FF" if user else "#228B22"
        formatted_message = f'<p><span style="color:{color}; font-weight:bold;">[{timestamp}] {sender}:</span><br>{message}</p>'
        chat_display.append(formatted_message)
        chat_display.moveCursor(QTextCursor.End)

    def load_chatbot_conversation(self, tab_name):
        chatbot_display = self.tab_widgets[tab_name]['chatbot_display']
        chatbot_display.clear()
        conn = get_connection()
        c = conn.cursor()
        c.execute('SELECT question, answer, date FROM chatbot_conversations WHERE tab = ? ORDER BY id ASC', (tab_name,))
        conversations = c.fetchall()
        conn.close()
        for question, answer, date in conversations:
            self.display_chat_message(chatbot_display, "You", question, date, tab_name, user=True)
            self.display_chat_message(chatbot_display, "Assistant", answer, date, tab_name, user=False)

    def view_saved_messages(self, tab_name):
        conn = get_connection()
        c = conn.cursor()
        c.execute('SELECT message, date FROM saved_messages WHERE tab = ? ORDER BY id ASC', (tab_name,))
        messages = c.fetchall()
        conn.close()

        if messages:
            saved_msgs = ""
            for msg, date in messages:
                saved_msgs += f'[{date}]\n{msg}\n\n'
            QMessageBox.information(self, 'Saved Messages', saved_msgs)
        else:
            QMessageBox.information(self, 'Saved Messages', 'No saved messages.')

    # Habit Tracking Methods
    def highlight_habits(self, tab_name):
        calendar = self.tab_widgets[tab_name]['calendar']
        # Highlight dates on the calendar that have habits
        conn = get_connection()
        c = conn.cursor()
        c.execute('SELECT DISTINCT date FROM habit_tracking WHERE tab = ?', (tab_name,))
        dates = c.fetchall()
        conn.close()
        format = QTextCharFormat()
        format.setBackground(QBrush(QColor("lightblue")))
        for date_str, in dates:
            date = QDate.fromString(date_str, 'yyyy-MM-dd')
            if date.isValid():
                calendar.setDateTextFormat(date, format)

    def load_habits_for_date(self, date, tab_name):
        date_str = date.toString('yyyy-MM-dd')
        habit_table = self.tab_widgets[tab_name]['habit_table']
        conn = get_connection()
        c = conn.cursor()
        c.execute('''
            SELECT id, habit, status FROM habit_tracking
            WHERE tab = ? AND date = ?
        ''', (tab_name, date_str))
        habits = c.fetchall()
        conn.close()

        habit_table.blockSignals(True)
        habit_table.setRowCount(len(habits))
        for row, habit in enumerate(habits):
            habit_id, habit_name, status = habit

            # Habit Name
            habit_item = QTableWidgetItem(habit_name)
            habit_item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
            habit_table.setItem(row, 0, habit_item)

            # Status Checkbox
            status_item = QTableWidgetItem()
            status_item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            status_item.setCheckState(Qt.Checked if status == 'Done' else Qt.Unchecked)
            habit_table.setItem(row, 1, status_item)

        habit_table.blockSignals(False)
        habit_table.itemChanged.connect(lambda item, t=tab_name: self.handle_habit_table_item_changed(item, t))

    def handle_habit_table_item_changed(self, item, tab_name):
        if item.column() == 1:
            row = item.row()
            habit_name_item = self.tab_widgets[tab_name]['habit_table'].item(row, 0)
            habit_name = habit_name_item.text()
            status = 'Done' if item.checkState() == Qt.Checked else 'Not Done'
            date_str = self.tab_widgets[tab_name]['calendar'].selectedDate().toString('yyyy-MM-dd')
            conn = get_connection()
            c = conn.cursor()
            c.execute('''
                UPDATE habit_tracking
                SET status = ?
                WHERE tab = ? AND date = ? AND habit = ?
            ''', (status, tab_name, date_str, habit_name))
            conn.commit()
            conn.close()
            self.highlight_habits(tab_name)

    def add_habit(self, tab_name, habit_name_input_widget):
        habit_name = habit_name_input_widget.text().strip()
        if habit_name:
            date_str = self.tab_widgets[tab_name]['calendar'].selectedDate().toString('yyyy-MM-dd')
            conn = get_connection()
            c = conn.cursor()
            c.execute('''
                INSERT INTO habit_tracking (tab, date, habit, status)
                VALUES (?, ?, ?, ?)
            ''', (tab_name, date_str, habit_name, 'Not Done'))
            conn.commit()
            conn.close()
            habit_name_input_widget.clear()
            self.load_habits_for_date(self.tab_widgets[tab_name]['calendar'].selectedDate(), tab_name)
            self.highlight_habits(tab_name)
            QMessageBox.information(self, 'Success', 'Habit added!')
        else:
            QMessageBox.warning(self, 'Warning', 'Please enter a habit name.')

# Modify the database initialization to include the saved_messages table
def init_db():
    conn = get_connection()
    c = conn.cursor()
    try:
        # Create tables
        c.execute('''
            CREATE TABLE IF NOT EXISTS journals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tab TEXT,
                entry TEXT,
                date TEXT
            )
        ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tab TEXT,
                description TEXT,
                deadline TEXT,
                progress INTEGER,
                is_completed INTEGER
            )
        ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS chatbot_conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tab TEXT,
                question TEXT,
                answer TEXT,
                date TEXT
            )
        ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS habit_tracking (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tab TEXT,
                date TEXT,
                habit TEXT,
                status TEXT
            )
        ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS saved_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tab TEXT,
                message TEXT,
                date TEXT
            )
        ''')
        conn.commit()
    except Exception as e:
        print(f"An error occurred during database initialization: {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = GoalPlannerApp()
    window.show()
    sys.exit(app.exec_())
