import pandas as pd
import re
import uuid
from datetime import datetime, timedelta

df = pd.read_csv("tickets.csv")

processed = []
rejected = []
seen = []

email_regex = r'^[\w\.-]+@[\w\.-]+\.\w+$'

routing = {
    "wifi": "Network",
    "login": "IT Support",
    "software": "Applications",
    "hardware": "Infrastructure",
    "other": "General"
}

sla_rules = {
    "High": 4,
    "Medium": 24,
    "Low": 72
}

def generate_ticket_id():
    return "TICKET-" + str(uuid.uuid4())[:8]

for _, row in df.iterrows():

    ticket_id = row.get("Ticket ID")
    name = str(row.get("Name")).strip()
    email = str(row.get("Email")).strip().lower()
    issue = str(row.get("Issue Type")).strip().lower()
    priority = str(row.get("Priority")).strip().capitalize()
    description = str(row.get("Description")).strip()

    try:
        timestamp = pd.to_datetime(row.get("Timestamp"))
    except:
        rejected.append({**row, "reason": "Invalid timestamp"})
        continue

    if not re.match(email_regex, email):
        rejected.append({**row, "reason": "Invalid email"})
        continue

    if priority not in sla_rules:
        rejected.append({**row, "reason": "Invalid priority"})
        continue

    if issue not in routing:
        rejected.append({**row, "reason": "Unknown issue type"})
        continue

    duplicate = False
    for prev in seen:
        if prev["email"] == email and prev["issue"] == issue:
            diff = abs((timestamp - prev["timestamp"]).total_seconds())
            if diff < 86400:
                duplicate = True
                break

    if duplicate:
        rejected.append({**row, "reason": "Duplicate ticket"})
        continue

    seen.append({
        "email": email,
        "issue": issue,
        "timestamp": timestamp
    })

    if pd.isna(ticket_id):
        ticket_id = generate_ticket_id()

    team = routing[issue]

    sla_deadline = timestamp + timedelta(hours=sla_rules[priority])

    processed.append({
        "ticket_id": ticket_id,
        "name": name,
        "email": email,
        "issue_type": issue,
        "priority": priority,
        "team": team,
        "description": description,
        "timestamp": timestamp,
        "sla_deadline": sla_deadline
    })

processed_df = pd.DataFrame(processed)
rejected_df = pd.DataFrame(rejected)

processed_df.to_csv("outputs/processed_tickets.csv", index=False)
rejected_df.to_csv("outputs/rejected_tickets.csv", index=False)

summary = {
    "Total Tickets": len(df),
    "Processed Tickets": len(processed_df),
    "Rejected Tickets": len(rejected_df)
}

summary_df = pd.DataFrame(list(summary.items()), columns=["Metric", "Value"])
summary_df.to_csv("outputs/summary_report.csv", index=False)

print("Automation completed successfully")
print("Total tickets:", len(df))
print("Processed tickets:", len(processed_df))
print("Rejected tickets:", len(rejected_df))
print("Output files generated in 'outputs' folder")