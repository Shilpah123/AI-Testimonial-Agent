from app.validator_agent import validate_testimonial

def categorize_testimonial(text: str):
    text_lower = text.lower()
    categories = []
    keyword_groups = {
        "AI": ("ai", "artificial intelligence", "llm", "agentic"),
        "Automation": ("automation", "automated", "workflow"),
        "Documentation": ("documentation", "technical writing", "content"),
        "Leadership": ("leadership", "mentor", "mentoring", "led"),
        "Collaboration": ("team", "collaboration", "cross-functional"),
    }
    for category, keywords in keyword_groups.items():
        if any(word in text_lower for word in keywords):
            categories.append(category)
    return categories

def process_testimonial(data):
    validation = validate_testimonial(data["testimonial"])
    return {
        **data,
        "categories": categorize_testimonial(data["testimonial"]),
        "validation": validation,
        "approved": False,
    }
