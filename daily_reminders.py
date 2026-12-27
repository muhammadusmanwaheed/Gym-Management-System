from database import init_database
from reminders import generate_reminders

init_database()
print(f"{generate_reminders()} new reminder(s) created.")