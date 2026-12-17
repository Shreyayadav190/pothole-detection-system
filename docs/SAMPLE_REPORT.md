# Sample report (DEMONSTRATION DATA ONLY - invented for illustration, not produced by a trained model)

| Field | Value |
|---|---|
| Road / city | Demo Road, Sampletown |
| Complaint | "The pothole near the school is very dangerous. Two-wheelers are slipping, and someone may get seriously injured." |
| Detection (illustrative) | 2 potholes, largest covers 12% of image, mean confidence 0.78 |
| Estimated visual severity | High (largest box >10% of image) |
| Risk cues found | school_or_hospital (20), accident_or_injury (30), vehicle_damage (10) |
| Urgency | Urgent (60 risk points >= 40) |
| Priority score | 50 (severity) + 40 (risk, capped) + 5 (negative tone) = 95 -> High |
| Suggested steps | Flag for urgent human review; immediate safety assessment; temporary warnings if authorised; refer to road authority |
| Final decision | Rests with the responsible road engineer |
