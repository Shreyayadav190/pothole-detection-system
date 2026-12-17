# Manual demonstration checklist
Preconditions: backend on :8000, frontend on :5173, `backend/models/best.pt` present, admin credentials from `.env`.

- [ ] `/api/health` shows `model_loaded: true`.
- [ ] Detect page: upload a pothole photo -> original + annotated image, count, confidences, severity, next steps.
- [ ] Detect page: upload a road photo with no pothole -> clear "No pothole detected" message.
- [ ] Detect page: choose a .txt/.pdf -> error shown. Choose an image over 8 MB -> error shown.
- [ ] Detect page: stop the backend -> "Cannot reach the server" message (no crash).
- [ ] Report page: submit with empty required fields -> field errors. Submit valid report -> success + link.
- [ ] Report text "near the school... slipping... injured" -> urgency Urgent with risk cues listed.
- [ ] Dashboard: counts match the number of reports; filters (date, severity, city, status) change numbers; map shows located reports.
- [ ] Report details: image, detection, sentiment/urgency, recommendation with reason, map, history.
- [ ] Log out, open Admin -> "Administrators only". Citizen account -> same. Log in as admin -> queue sorted by priority score.
- [ ] Admin: change severity, set priority, add notes, change status, mark resolved -> history entries appear.
- [ ] Admin: Export CSV opens in Excel with correct rows.
- [ ] Feedback form on a report -> appears for admin under "Citizen feedback".
- [ ] Rename/delete `best.pt`, restart backend -> reports still save with an "image analysis unavailable" warning.
