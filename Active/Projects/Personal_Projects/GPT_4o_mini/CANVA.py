from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor

# Create a PowerPoint presentation object
presentation = Presentation()

# Add a title slide
slide_layout = presentation.slide_layouts[0]  # 0 is the title slide layout
slide = presentation.slides.add_slide(slide_layout)

# Title and subtitle
title = slide.shapes.title
subtitle = slide.placeholders[1]

title.text = 'Customer Personas for AI Product'
subtitle.text = 'Exploring how these personas create business value'

# Add a slide for the personas
slide_layout = presentation.slide_layouts[5]  # 5 is a blank slide layout
slide = presentation.slides.add_slide(slide_layout)

# Add personas as text box
text_box = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(8), Inches(5))
text_frame = text_box.text_frame

# Adding personas to the text frame
personas = [
    '1. Emily, the Social Media Manager',
    '2. Mark, the Small Business Owner',
    '3. Sarah, the Teacher',
    '4. David, the Freelance Graphic Designer',
    '5. Lisa, the Event Planner',
    '6. Tom, the Nonprofit Director',
    '7. Jessica, the Blogger',
    '8. Michael, the E-commerce Entrepreneur',
    '9. Anna, the Real Estate Agent',
    '10. Kevin, the HR Manager',
    '11. Rachel, the Student',
    '12. John, the Fitness Trainer',
    '13. Megan, the Wedding Planner',
    '14. Chris, the YouTuber',
    '15. Laura, the Corporate Trainer'
]

# Formatting text box
text_frame.text = 'Customer Personas:'
text_frame.paragraphs[0].font.bold = True
text_frame.paragraphs[0].font.size = Pt(18)
text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT

for persona in personas:
    p = text_frame.add_paragraph()
    p.text = persona
    p.font.size = Pt(14)
    p.alignment = PP_ALIGN.LEFT

# Save the presentation
presentation.save('customer_personas_presentation.pptx')