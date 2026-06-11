import os
import sys
import openai
import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from PyQt5.QtWidgets import QApplication, QMainWindow, QPushButton, QFileDialog, QMessageBox, QVBoxLayout, QWidget

# Set your OpenAI API key
openai.api_key = os.getenv('OPENAI_API_KEY')

# Function to get the chart type object from a string
def get_chart_type(chart_type_str):
    chart_types = {
        'bar-horizontal': XL_CHART_TYPE.BAR_CLUSTERED,
        'bar-vertical': XL_CHART_TYPE.COLUMN_CLUSTERED,
        'line': XL_CHART_TYPE.LINE_MARKERS,
        'pie': XL_CHART_TYPE.PIE,
    }
    return chart_types.get(chart_type_str.lower(), XL_CHART_TYPE.COLUMN_CLUSTERED)

# Function to find slide layout by name
def find_layout_by_name(prs, layout_name):
    for layout in prs.slide_layouts:
        if layout.name == layout_name:
            return layout
    return None

# Function to generate Excel file using GPT-4o-mini
def generate_excel_from_gpt(prompt):
    response = openai.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a helpful assistant that generates Excel data based on prompts."},
            {"role": "user", "content": prompt}
        ],
        max_tokens=1500,
        n=1,
        temperature=0.5
    )
    
    # Process the response to create a DataFrame
    data = response.choices[0].message['content'].strip().split('\n')
    columns = data[0].split(',')
    rows = [row.split(',') for row in data[1:]]
    df = pd.DataFrame(rows, columns=columns)
    df.to_excel('generated_data.xlsx', index=False)
    return 'generated_data.xlsx'

# Function to create the PowerPoint presentation
def create_presentation(excel_file, template_pptx):
    df = pd.read_excel(excel_file)
    prs = Presentation(template_pptx)

    for question_id in df['question_id'].unique():
        question_data = df[df['question_id'] == question_id]
        question_text = question_data['question_text'].iloc[0]
        text_summary = question_data['text_summary'].iloc[0]
        chart_type_str = question_data['chart_type'].iloc[0]
        chart_type = get_chart_type(chart_type_str)
        chart_layout_name = question_data['chart_layout'].iloc[0]

        slide_layout = find_layout_by_name(prs, chart_layout_name)
        slide = prs.slides.add_slide(slide_layout)
        slide.shapes.title.text = question_text

        chart_data = CategoryChartData()
        chart_data.categories = question_data['response'].tolist()
        chart_data.add_series('Series 1', (question_data['value']*100).tolist())

        text_placeholder = slide.placeholders[11]
        text_placeholder.text = text_summary

        chart_placeholder = slide.placeholders[10]
        chart_frame = chart_placeholder.insert_chart(chart_type, chart_data)
        chart = chart_frame.chart

        if chart_type in (XL_CHART_TYPE.BAR_CLUSTERED, XL_CHART_TYPE.COLUMN_CLUSTERED, XL_CHART_TYPE.LINE_MARKERS):
            for series in chart.series:
                fill = series.format.fill
                fill.solid()
                fill.fore_color.rgb = RGBColor(0x14, 0x60, 0x82)
                series.has_data_labels = True
                for point in series.points:
                    point.data_label.number_format = '0%'
                    point.data_label.font.size = Pt(10)
                    point.data_label.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
                chart.has_title = False
                chart.has_legend = False
                chart.value_axis.visible = False
                chart.category_axis.visible = True

            if chart.category_axis and chart.category_axis.has_major_gridlines:
                chart.category_axis.major_gridlines.format.line.fill.background()

            if chart.value_axis and chart.value_axis.has_major_gridlines:
                chart.value_axis.major_gridlines.format.line.fill.background()

    prs.save('output_presentation.pptx')
    print("Presentation created successfully!")
    return 'output_presentation.pptx'

# PyQt5 UI Application
class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Healthcare Presentation Generator')
        self.setGeometry(100, 100, 400, 200)

        self.layout = QVBoxLayout()

        self.generate_button = QPushButton('Generate Excel from GPT-4o-mini', self)
        self.generate_button.clicked.connect(self.generate_excel)
        self.layout.addWidget(self.generate_button)

        self.load_button = QPushButton('Load Excel and Create Presentation', self)
        self.load_button.clicked.connect(self.load_excel_and_create_presentation)
        self.layout.addWidget(self.load_button)

        self.widget = QWidget()
        self.widget.setLayout(self.layout)
        self.setCentralWidget(self.widget)

    def generate_excel(self):
        prompt = "Generate an Excel file with the following columns: question_id, question_text, text_summary, chart_type, chart_layout, response, value. Create 5 sample rows."
        try:
            excel_file = generate_excel_from_gpt(prompt)
            QMessageBox.information(self, 'Success', f'Excel file created: {excel_file}')
        except Exception as e:
            QMessageBox.critical(self, 'Error', f'Failed to generate Excel file: {e}')

    def load_excel_and_create_presentation(self):
        options = QFileDialog.Options()
        options |= QFileDialog.ReadOnly
        excel_file, _ = QFileDialog.getOpenFileName(self, "Load Excel File", "", "Excel Files (*.xlsx);;All Files (*)", options=options)
        template_pptx, _ = QFileDialog.getOpenFileName(self, "Load PowerPoint Template", "", "PowerPoint Files (*.pptx);;All Files (*)", options=options)
        if excel_file and template_pptx:
            try:
                presentation_file = create_presentation(excel_file, template_pptx)
                QMessageBox.information(self, 'Success', f'Presentation created: {presentation_file}')
            except Exception as e:
                QMessageBox.critical(self, 'Error', f'Failed to create presentation: {e}')
        else:
            QMessageBox.warning(self, 'Input Needed', 'Please select both Excel file and PowerPoint template.')

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = App()
    ex.show()
    sys.exit(app.exec_())
