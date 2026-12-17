"""Rule-based repair guidance. Suggestions only; the responsible road engineer decides the method."""
DISCLAIMER = ("These are general guidelines. The final repair method and material depend on site conditions "
              "and the responsible road authority's engineer.")


def recommend(severity: str | None, road_condition: str | None, urgency: str, risk_labels: list[str],
              detected: bool) -> dict:
    actions, why = [], []
    if not detected and severity is None:
        actions += ["Request a clearer photo or arrange a site inspection to confirm the report.",
                    "Record the location for future maintenance."]
        why.append("The AI did not confirm a pothole in the image (or no image analysis was available).")
    elif severity == "Low":
        actions += ["Arrange inspection and monitoring.",
                    "Consider a suitable small-pothole repair after inspection.",
                    "Record the location for future maintenance."]
        why.append("Estimated visual severity is Low.")
    elif severity == "Medium":
        actions += ["Prioritize a maintenance inspection.",
                    "Consider an appropriate patch repair.",
                    "Check drainage and the surrounding pavement."]
        why.append("Estimated visual severity is Medium.")
    elif severity == "High":
        actions += ["Flag for urgent human review.",
                    "Recommend an immediate safety assessment.",
                    "Consider temporary traffic controls or warnings when authorized.",
                    "Refer the site to the responsible road maintenance authority."]
        why.append("Estimated visual severity is High.")

    if road_condition in ("wet", "waterlogged"):
        actions.append("Check drainage: standing water weakens pavement and hides pothole depth.")
        why.append(f"Road condition reported as '{road_condition}'.")
    if road_condition == "damaged_edges":
        actions.append("Inspect the surrounding pavement and edges for wider failure.")
        why.append("Damaged road edges were reported.")
    if urgency in ("Elevated", "Urgent"):
        actions.append("Escalate for earlier review." if urgency == "Elevated"
                       else "Escalate for urgent human review because the complaint describes safety risks.")
        why.append(f"Complaint urgency is {urgency}" + (": " + "; ".join(risk_labels) if risk_labels else "") + ".")
    return {"suggested_action": "\n".join(f"- {a}" for a in actions),
            "rationale": " ".join(why) + " " + DISCLAIMER}
