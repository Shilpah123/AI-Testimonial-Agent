def validate_testimonial(text: str):
    cleaned = text.strip()
    return {
        "professional": len(cleaned) >= 30,
        "spam": False,  # Heuristic placeholder; human approval remains mandatory.
        "contains_sensitive_info": False,  # Not an automated privacy detector.
        "length": len(cleaned),
    }
