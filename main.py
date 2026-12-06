import flet as ft
import json
import os
from datetime import datetime, timedelta

# File name to save appointments permanently on the phone/computer
DATA_FILE = "appointments_data.json"

# High-contrast category settings (Nested Dictionary)
CATEGORIES = {
    "Medical": {"bg": "#B71C1C", "text": "#FFFFFF"},  # Deep Red, White text
    "Beauty":  {"bg": "#1B5E20", "text": "#FFFFFF"},  # Forest Green, White text
    "Social":  {"bg": "#FBC02D", "text": "#000000"},  # Bright Gold, Black text
    "Family":  {"bg": "#0D47A1", "text": "#FFFFFF"},  # Deep Navy Blue, White text
    "Church":  {"bg": "#4A148C", "text": "#FFFFFF"},  # Deep Purple, White text
}


# ---------------------------------------------------------
# SECTION: File Handling, Lists, & Exception Handling
# ---------------------------------------------------------
def load_appointments():
    """Loads saved appointments from a JSON file, or returns an empty list."""
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data
    except (json.JSONDecodeError, IOError):
        return []


def save_appointments(appointments_list):
    """Saves the list of appointment dictionaries to a JSON file."""
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(appointments_list, file, indent=4)


# ---------------------------------------------------------
# SECTION: Functions, Conditionals, & Date Math
# ---------------------------------------------------------
def parse_event_datetime(date_str, time_str):
    """
    Parses MM/DD/YYYY and 12-hour HH:MM AM/PM strings into a datetime object.
    Normalizes variations like 'am', 'a.m.', 'AM', or 'P.M.' so user typing is forgiving.
    """
    clean_date = date_str.strip()
    clean_time = time_str.strip().upper().replace(".", "")
    return datetime.strptime(f"{clean_date} {clean_time}", "%m/%d/%Y %I:%M %p")


def calculate_reminder_time(date_str, time_str, amount_str, unit_str):
    """
    Combines MM/DD/YYYY and 12-hour time strings, subtracts the chosen reminder interval,
    and returns a formatted MM/DD/YYYY HH:MM AM/PM reminder timestamp string.
    """
    try:
        event_dt = parse_event_datetime(date_str, time_str)
        amount = int(amount_str)

        if unit_str == "minutes":
            delta = timedelta(minutes=amount)
        elif unit_str == "hours":
            delta = timedelta(hours=amount)
        elif unit_str == "days":
            delta = timedelta(days=amount)
        elif unit_str == "weeks":
            delta = timedelta(weeks=amount)
        elif unit_str == "months":
            delta = timedelta(days=amount * 30)  # Approximate 30 days/month
        elif unit_str == "years":
            delta = timedelta(days=amount * 365)  # Approximate 365 days/year
        else:
            delta = timedelta(minutes=0)

        reminder_dt = event_dt - delta
        return reminder_dt.strftime("%m/%d/%Y %I:%M %p")
    except ValueError:
        return "Invalid Date/Time"


def get_due_reminders(appointments_list):
    """Loops through all appointments and checks if any reminder time has arrived."""
    now_dt = datetime.now()
    due_messages = []

    for appt in appointments_list:
        for rem in appt["reminders"]:
            if rem["trigger_time"] != "Invalid Date/Time":
                try:
                    trigger_dt = datetime.strptime(rem["trigger_time"], "%m/%d/%Y %I:%M %p")
                    if trigger_dt <= now_dt:
                        msg = (
                            f"REMINDER ({appt['category']}): {appt['name']} - "
                            f"{appt['event']} at {appt['time']} ({rem['label']})"
                        )
                        due_messages.append(msg)
                except ValueError:
                    continue

    return due_messages


# ---------------------------------------------------------
# MAIN APPLICATION UI (Flet 1.1.4 Framework)
# ---------------------------------------------------------
def main(page: ft.Page):
    page.title = "Appointments"
    page.bgcolor = "#FAF9F6"  # Soft white background
    page.window.width = 400
    page.window.height = 750
    page.scroll = ft.ScrollMode.AUTO
    page.padding = 20

    # Load existing appointments into memory
    appointments = load_appointments()

    # Temporary list to hold multiple reminders while adding a single event
    current_form_reminders = []

    def show_banner_alerts():
        """Displays in-app push alert banners at the top of the home screen if reminders are due."""
        due = get_due_reminders(appointments)
        if not due:
            return ft.Container()

        alert_cards = []
        for text in due:
            alert_cards.append(
                ft.Container(
                    content=ft.Text(text, size=18, weight=ft.FontWeight.BOLD, color="#000000"),
                    bgcolor="#FFF59D",
                    border=ft.Border.all(2, "#F57F17"),
                    border_radius=10,
                    padding=12,
                )
            )
        return ft.Column(controls=alert_cards, spacing=8)

    # -----------------------------------------------------
    # SCREEN 1: HOME SCREEN (5 High-Contrast Buttons)
    # -----------------------------------------------------
    def show_home_screen(e=None):
        page.clean()

        header = ft.Row(
            controls=[
                ft.Container(
                    content=ft.Text("A", size=28, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                    bgcolor="#E65100",  # Bright Orange icon badge
                    width=50,
                    height=50,
                    border_radius=12,
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Text("Appointments", size=30, weight=ft.FontWeight.BOLD, color="#000000"),
            ],
            spacing=15,
        )

        # Build the 5 primary category buttons using a for-loop
        category_buttons = []
        for cat_name, colors in CATEGORIES.items():
            count = 0
            for item in appointments:
                if item["category"] == cat_name:
                    count += 1

            btn = ft.Button(
                content=ft.Row(
                    controls=[
                        ft.Text(cat_name, size=26, weight=ft.FontWeight.BOLD, color=colors["text"]),
                        ft.Text(f"({count})", size=22, color=colors["text"]),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                bgcolor=colors["bg"],
                height=75,
                width=360,
                style=ft.ButtonStyle(
                    shape=ft.RoundedRectangleBorder(radius=14),
                    padding=ft.Padding.symmetric(horizontal=24),
                ),
                on_click=lambda e, c=cat_name: show_category_screen(c),
            )
            category_buttons.append(btn)

        page.add(
            header,
            ft.Divider(height=15, color="transparent"),
            show_banner_alerts(),
            ft.Text("Tap a category below:", size=20, color="#333333"),
            ft.Column(controls=category_buttons, spacing=16),
        )
        page.update()

    # -----------------------------------------------------
    # SCREEN 2: CATEGORY LIST SCREEN (With "+" Button)
    # -----------------------------------------------------
    def show_category_screen(category_name):
        page.clean()
        colors = CATEGORIES[category_name]

        top_bar = ft.Row(
            controls=[
                ft.Button(
                    content=ft.Text("← Back", size=20, weight=ft.FontWeight.BOLD, color="#000000"),
                    bgcolor="#E0E0E0",
                    height=55,
                    on_click=show_home_screen,
                ),
                ft.Text(category_name, size=28, weight=ft.FontWeight.BOLD, color=colors["bg"]),
                ft.Button(
                    content=ft.Text("+", size=32, weight=ft.FontWeight.BOLD, color=colors["text"]),
                    bgcolor=colors["bg"],
                    width=65,
                    height=55,
                    on_click=lambda e: show_add_event_screen(category_name),
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

        # Filter events belonging to this category
        filtered_events = []
        for idx, appt in enumerate(appointments):
            if appt["category"] == category_name:
                filtered_events.append((idx, appt))

        event_cards = []
        if len(filtered_events) == 0:
            event_cards.append(
                ft.Container(
                    content=ft.Text(
                        f"No {category_name} appointments yet.\nTap the + button above to add one.",
                        size=20,
                        color="#444444",
                    ),
                    padding=20,
                )
            )
        else:
            for original_index, appt in filtered_events:
                reminder_lines = []
                for r in appt["reminders"]:
                    reminder_lines.append(f"• {r['label']} (Alert: {r['trigger_time']})")
                reminders_display = "\n".join(reminder_lines) if reminder_lines else "None"

                def delete_event(e, index_to_remove=original_index):
                    appointments.pop(index_to_remove)
                    save_appointments(appointments)
                    show_category_screen(category_name)

                card = ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Text(
                                        f"{appt['name']} — {appt['event']}",
                                        size=22,
                                        weight=ft.FontWeight.BOLD,
                                        color="#000000",
                                        expand=True,
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE_OUTLINE,
                                        icon_color="#B71C1C",
                                        icon_size=28,
                                        tooltip="Delete Appointment",
                                        on_click=delete_event,
                                    ),
                                ]
                            ),
                            ft.Text(
                                f"Date: {appt['date']}   |   Time: {appt['time']}",
                                size=19,
                                weight=ft.FontWeight.W_600,
                                color="#111111",
                            ),
                            ft.Text(f"Location: {appt['location']}", size=18, color="#222222"),
                            ft.Text(f"Notes: {appt['notes']}", size=18, color="#222222"),
                            ft.Divider(height=8),
                            ft.Text("Reminders:", size=18, weight=ft.FontWeight.BOLD, color=colors["bg"]),
                            ft.Text(reminders_display, size=16, color="#333333"),
                        ],
                        spacing=6,
                    ),
                    bgcolor="#