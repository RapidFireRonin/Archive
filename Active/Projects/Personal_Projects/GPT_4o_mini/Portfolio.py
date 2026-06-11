from flask import Flask, render_template_string
import matplotlib.pyplot as plt
import io
import base64

app = Flask(__name__)

# Function to generate graph images

def generate_graph_image(title, x_data, y_data, xlabel, ylabel):
    fig, ax = plt.subplots()
    ax.plot(x_data, y_data, marker='o')
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    buf.seek(0)
    encoded_image = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return f"data:image/png;base64,{encoded_image}"

# Generate the graph images
customer_satisfaction_graph = generate_graph_image(
    "Customer Satisfaction Over Time", [1, 2, 3, 4], [75, 85, 90, 95], "Quarter", "Satisfaction (%)"
)
market_growth_graph = generate_graph_image(
    "Market Growth for Peninsula CPR", [1, 2, 3, 4], [20, 50, 75, 100], "Year", "Client Acquisition (%)"
)
neuro_project_graph = generate_graph_image(
    "Neurotherapeutic Project Milestones", [1, 2, 3], [30, 60, 100], "Phase", "Completion (%)"
)

HTML_CONTENT = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Garrett Stephenson - Product Owner Portfolio</title>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;700&display=swap">
    <style>
        body {
            font-family: 'Roboto', sans-serif;
            margin: 0;
            padding: 0;
            background-color: #f4f4f4;
            color: #333;
        }
        header {
            background: #007acc;
            color: #fff;
            padding: 3rem;
            text-align: center;
        }
        header h1 {
            font-size: 3.5rem;
        }
        header p {
            font-size: 1.5rem;
        }
        .container {
            max-width: 1200px;
            margin: 2rem auto;
            padding: 2rem;
        }
        .section {
            margin-bottom: 4rem;
            padding: 2rem;
            background: #fff;
            box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
            border-radius: 10px;
        }
        .section-title {
            font-size: 2rem;
            margin-bottom: 1.5rem;
            color: #005a99;
        }
        .split {
            display: flex;
            flex-direction: row;
            gap: 2rem;
            flex-wrap: wrap;
        }
        .split .half {
            flex: 1;
            min-width: 300px;
        }
        img {
            max-width: 100%;
            height: auto;
            border-radius: 10px;
        }
        .graph-image {
            display: block;
            margin: 2rem auto;
            max-width: 90%;
        }
        .button {
            display: inline-block;
            margin-top: 2rem;
            padding: 1rem 2rem;
            color: #fff;
            background: #007acc;
            text-decoration: none;
            border-radius: 5px;
        }
        .button:hover {
            background: #005a99;
        }
    </style>
</head>
<body>
    <header>
        <h1>Garrett Stephenson - Product Owner Portfolio</h1>
        <p>Dynamic Product Leader Bridging Healthcare & Business</p>
    </header>

    <div class="container">
        <div class="section">
            <h2 class="section-title">Business Leadership - Chase Bank Case Study</h2>
            <div class="split">
                <div class="half">
                    <p><strong>Chase Bank - Manager On Duty/Licensed Relationship Banker</strong></p>
                    <p><em>Bremerton, WA (October 2018 - Present)</em></p>
                    <ul>
                        <li><strong>Customer Satisfaction Champion</strong>: Implemented market strategies that boosted customer satisfaction to over 95%, earning multiple recognitions.</li>
                        <li><strong>Market Leader Award</strong>: Achieved 100% completion rate for banker new customer interview tools (Q1 2023).</li>
                        <li><strong>Referral Network Builder</strong>: Generated 200+ direct business partner referrals across mortgage, investment, and small business sectors.</li>
                        <li><strong>Branch Leadership</strong>: Supported three award-winning branches, coaching teams of 8-15 staff members.</li>
                    </ul>
                    <p><strong>Customer Pain Points</strong>: Customers needed a personalized banking experience, leading to frustrations with standardized procedures. We identified the need for tailored financial guidance, which helped in increasing customer loyalty and satisfaction.</p>
                    <p><strong>User Story</strong>: As a small business owner, I want a banker who understands my specific needs, so I can make informed decisions on loans and investments without unnecessary delays.</p>
                </div>
                <div class="half">
                    <img src="{{ customer_satisfaction_graph }}" alt="Customer Satisfaction Growth Graph">
                </div>
            </div>
        </div>

        <div class="section">
            <h2 class="section-title">Healthcare Visionary - Uganda Medical Clinic Case Study</h2>
            <p><strong>Global Health Contribution - Uganda (2015)</strong></p>
            <ul>
                <li><strong>Building Foundations</strong>: Established the first permanent medical clinic in the region, bringing sustainable healthcare to underserved communities.</li>
                <li><strong>Cross-Functional Leadership</strong>: Coordinated an international team of nurses, translators, and volunteers to deliver essential healthcare services.</li>
                <li><strong>Funding & Roadmap Development</strong>: Led efforts in sourcing funding, mapping project strategies, and ensuring critical healthcare interventions were successfully executed.</li>
            </ul>
            <p><strong>Customer Pain Points</strong>: The region lacked consistent medical care, leading to untreated chronic conditions and high mortality rates. Our intervention aimed to establish a stable healthcare infrastructure to provide continuous treatment and education.</p>
            <p><strong>User Story</strong>: As a resident of the community, I need access to reliable healthcare services so that I can manage my chronic health condition and improve my quality of life.</p>
            <img class="graph-image" src="{{ customer_satisfaction_graph }}" alt="Healthcare Impact Visualization">
        </div>

        <div class="section">
            <h2 class="section-title">Business Project Case Study - Peninsula CPR</h2>
            <div class="split">
                <div class="half">
                    <h3>Peninsula CPR - Growth & Adoption</h3>
                    <ul>
                        <li><strong>Startup Success</strong>: Founded Peninsula CPR to address a local gap in emergency training services.</li>
                        <li><strong>Market Strategy</strong>: Conducted voice of customer interviews and identified a target market of 30+ local businesses including healthcare providers, mental health facilities, and churches.</li>
                        <li><strong>Rapid Adoption</strong>: Achieved a 100% adoption rate for hybrid online/traditional CPR training courses within one year.</li>
                    </ul>
                    <p><strong>Customer Pain Points</strong>: Local businesses needed cost-effective and flexible CPR training for employees to meet regulatory requirements, but traditional courses were time-consuming and inflexible.</p>
                    <p><strong>User Story</strong>: As a healthcare provider, I want a flexible CPR training solution so that I can ensure my staff are compliant without impacting daily operations.</p>
                </div>
                <div class="half">
                    <img class="graph-image" src="{{ market_growth_graph }}" alt="Market Growth for Peninsula CPR">
                </div>
            </div>
        </div>

        <div class="section">
            <h2 class="section-title">Healthcare Project Case Study - Neurotherapeutic Research</h2>
            <div class="split">
                <div class="half">
                    <h3>UW Tacoma Laboratory - Neurotherapeutic Project</h3>
                    <ul>
                        <li><strong>Cutting-Edge Research</strong>: Led a project on neurotherapeutic drug delivery in partnership with junior lab techs and a PhD scientist.</li>
                        <li><strong>Scientific Presentation</strong>: Presented research findings at the SAMURS symposium, garnering positive feedback from a panel of PhDs.</li>
                        <li><strong>Product Roadmap Development</strong>: Crafted a product roadmap focusing on safety data, customer profiling, and user-driven innovation.</li>
                    </ul>
                    <p><strong>Customer Pain Points</strong>: Patients with neurological conditions faced limited treatment options with high risks and uncertain efficacy. Our research aimed to provide safer, more effective treatments.</p>
                    <p><strong>User Story</strong>: As a patient with a neurological disorder, I want a treatment that minimizes side effects while effectively managing my condition so that I can lead a more stable life.</p>
                </div>
                <div class="half">
                    <img class="graph-image" src="{{ neuro_project_graph }}" alt="Neurotherapeutic Project Milestones">
                </div>
            </div>
        </div>

        <div class="section">
            <h2 class="section-title">AI-Assisted Python Projects - Bridging Business & Tech</h2>
            <ul>
                <li>Developed a <strong>multi-window chatbot system</strong> using GPT-4 API to enhance customer support workflows.</li>
                <li>Created a <strong>CLI automation tool</strong> for file organization, simplifying repetitive business operations.</li>
                <li><strong>Prompt Engineering</strong>: Designed AI agent workflows that emulate software engineers, technical experts, and customer service representatives to optimize project outcomes.</li>
            </ul>
        </div>

        <div class="section">
            <h2 class="section-title">Let's Connect</h2>
            <p>I am eager to join a company where I can harness both my <strong>business leadership</strong> and <strong>healthcare expertise</strong> to drive innovative solutions as a Product Owner. Let's create a future where technology and healthcare meet seamlessly.</p>
            <a class="button" href="https://linkedin.com/in/garrett-stephenson">Connect with me on LinkedIn</a>
            <p>📞 <strong>Contact</strong>: (253) 313-6294</p>
        </div>

        <div class="section">
            <h2 class="section-title">Testimonials</h2>
            <blockquote>"Garrett's dual expertise in finance and healthcare is what sets him apart. His ability to apply strategic thinking to complex problems makes him an ideal product owner." - [Name, Colleague]</blockquote>
        </div>

        <div class="section">
            <h2 class="section-title">Why Me?</h2>
            <ul>
                <li><strong>Balanced Leadership</strong>: Combining insights from <strong>banking</strong>, <strong>small business strategy</strong>, and <strong>global healthcare</strong>.</li>
                <li><strong>Technological Prowess</strong>: Skilled in <strong>Python development</strong>, <strong>cloud tools</strong>, and <strong>DevOps</strong> to create impactful tech solutions.</li>
                <li><strong>Human-Centered Approach</strong>: Whether leading teams in a bank or managing healthcare projects in Uganda, I place <strong>people at the heart</strong> of every solution.</li>
            </ul>
        </div>
    </div>

    <footer>
        <p style="text-align: center; padding: 2rem; background-color: #007acc; color: #fff;">
            &copy; 2024 Garrett Stephenson. All rights reserved.
        </p>
    </footer>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(
        HTML_CONTENT,
        customer_satisfaction_graph=customer_satisfaction_graph,
        market_growth_graph=market_growth_graph,
        neuro_project_graph=neuro_project_graph
    )

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
