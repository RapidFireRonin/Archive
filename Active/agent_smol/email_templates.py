# Save email templates to a text file
email_content = """4 BASIC EMAIL TEMPLATES

===============================================================================
1. INTRODUCTION EMAIL
===============================================================================
Subject: Introduction - [Your Name] from [Your Company]

Dear [Recipient Name],

I hope this email finds you well. My name is [Your Name], and I am [Your Position] at [Your Company].

[Brief explanation of why you're reaching out - 1-2 sentences]

[What you're proposing or requesting - 1-2 sentences]

I would love to connect and discuss this further at your convenience. Please let me know if you have any questions or would like to schedule a time to talk.

Thank you for your time and consideration.

Best regards,
[Your Name]
[Your Title]
[Your Contact Information]


===============================================================================
2. FOLLOW-UP EMAIL
===============================================================================
Subject: Following Up - [Brief Topic Reference]

Hi [Recipient Name],

I wanted to follow up on my previous email from [date/time period] regarding [topic].

[Briefly restate the main point or request from your original message]

I understand you're busy, but I wanted to make sure this didn't get lost in your inbox. If you need any additional information from me, please don't hesitate to ask.

Looking forward to hearing from you.

Best regards,
[Your Name]
[Your Contact Information]


===============================================================================
3. THANK YOU EMAIL
===============================================================================
Subject: Thank You - [Specific Reason]

Dear [Recipient Name],

I wanted to take a moment to thank you for [specific action/help/meeting/opportunity].

[Mention specific details about what you appreciated and why it was valuable - 2-3 sentences]

I truly appreciate your [time/assistance/guidance], and I look forward to [next steps or future interaction].

Thank you again for your support.

Warm regards,
[Your Name]
[Your Contact Information]


===============================================================================
4. REQUEST FOR INFORMATION EMAIL
===============================================================================
Subject: Question Regarding [Specific Topic]

Dear [Recipient Name],

I hope you're doing well. I'm reaching out to inquire about [specific topic/information needed].

[Explain why you need this information and provide context - 2-3 sentences]

Specifically, I would like to know:
• [Question 1]
• [Question 2]
• [Question 3]

If you could provide this information by [deadline if applicable], I would greatly appreciate it. Please let me know if you need any clarification or additional details from my end.

Thank you for your assistance.

Best regards,
[Your Name]
[Your Title]
[Your Contact Information]


===============================================================================
TIPS FOR ALL EMAILS
===============================================================================
• Keep subject lines clear and specific
• Use a professional greeting appropriate to your relationship
• Be concise and get to the point quickly
• Use proper grammar and proofread before sending
• Include a clear call-to-action when needed
• Always include your contact information in your signature
"""

# Save to text file
file_path = r"C:\Users\Garrett\Desktop\PRIVATE FOLDER\email_templates.txt"
try:
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(email_content)
    print(f"✓ Email templates successfully saved to:\n  {file_path}")
except Exception as e:
    print(f"Error: {e}")