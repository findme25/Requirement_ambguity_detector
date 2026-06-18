"""
Sprint 4 | US-11  — Pre-loaded demo samples
Each entry has a title, description, and the requirement text.
"""

DEMO_SAMPLES = [
    {
        "title": "Sample 1 · User Login (High Risk)",
        "description": "Vague performance terms, weak modals, passive voice, missing AC",
        "text": (
            "The system should allow users to log in quickly. "
            "Appropriate validation should be applied to the login form. "
            "Errors will be displayed to the user if needed. "
            "The login page should look clean and be easy to use."
        ),
    },
    {
        "title": "Sample 2 · Report Generation (Medium Risk)",
        "description": "Passive voice, weak modals, vague temporal references",
        "text": (
            "The system shall generate a sales report every week and email it to managers."
             " The report should include sales data from all regional offices." 
             "Users may customize the report layout before generation."
        ),
    },
    {
        "title": "Sample 3 · Payment Processing (Well-Written)",
        "description": "Specific SLA, active voice, full acceptance criteria — baseline green",
        "text": (
            "The system must process payment transactions within 3 seconds under 1000 "
            "concurrent users during peak hours. "
            "The payment service must retry failed transactions up to 3 times with a "
            "5-second interval before marking them as failed. "
            "Acceptance Criteria: "
            "Given a customer with a valid card submits a payment, "
            "when the transaction is authorised, "
            "then a confirmation email is dispatched within 30 seconds and the order "
            "status is updated to 'Confirmed'."
        ),
    },
]
