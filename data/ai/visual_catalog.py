"""Visual curriculum contract. Targets are not generated content counts."""
TARGETS = {
    "mathematics":300,"physics":200,"chemistry":200,"biology":200,
    "history":200,"geography":150,"uzbek":150,"literature":100,
    "english":150,"russian":150,"informatics":150,"astronomy":100,
    "economics":100,"law":100,
}
RENDERERS = {
    "mathematics":("graph","geometry","equation"),
    "physics":("motion","circuit","optics","wave"),
    "chemistry":("molecule","reaction","solution"),
    "biology":("anatomy","cell","genetics","ecosystem"),
    "history":("timeline","historical_map","family_tree"),
    "geography":("map","cycle","climate"),
    "uzbek":("syntax","morphology","spelling"),
    "literature":("plot","character_map","literary_device"),
    "english":("syntax","dialogue","tense_timeline"),
    "russian":("syntax","dialogue","morphology"),
    "informatics":("algorithm","flowchart","number_system"),
    "astronomy":("orbit","phases","eclipse"),
    "economics":("market","budget","interest"),
    "law":("decision_tree","case_study","institution_map"),
}

def validate_scenario(item):
    subject=item.get("subject")
    if subject not in TARGETS:
        raise ValueError("Unknown subject")
    if item.get("renderer") not in RENDERERS[subject]:
        raise ValueError("Renderer does not match subject")
    if not isinstance(item.get("topic_id"),int) or item["topic_id"]<1:
        raise ValueError("Real textbook topic ID required")
    if item.get("grade") not in range(1,12):
        raise ValueError("Invalid grade")
    for field in ("id","title","source","explanation"):
        if not isinstance(item.get(field),str) or not item[field].strip():
            raise ValueError("Missing "+field)
    steps=item.get("steps")
    if not isinstance(steps,list) or len(steps)<3:
        raise ValueError("At least three animation steps required")
    for step in steps:
        if not isinstance(step,dict) or not step.get("caption") or not isinstance(step.get("duration_ms"),int) or not 100<=step["duration_ms"]<=30000:
            raise ValueError("Invalid animation step")
    for field in ("example","exercise"):
        value=item.get(field)
        if not isinstance(value,dict) or not all(value.get(k) is not None for k in ("question","answer","solution")):
            raise ValueError("Missing "+field)
    return item
