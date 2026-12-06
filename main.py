import flet as ft
import json
import os
from datetime import datetime, timedelta

# File name to save appointments permanently on the phone or computer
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
# SECTION 1: File Handling, Lists, & Exception Handling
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
# SECTION 2: Functions, Conditionals, & Date Math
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
# MAIN APPLICATION UI (Flet Framework)
# ---------------------------------------------------------
def main(page: ft.Page):
    page.title = "Appointments"
    page.bgcolor = "#FAF9F6"  # Soft white background
    page.theme_mode = ft.ThemeMode.LIGHT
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

        # Build the 5 primary category buttons using a loop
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
            ft.Text("Tap a category below:", size=20, weight=ft.FontWeight.W_600, color="#111111"),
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
                        weight=ft.FontWeight.W_600,
                        color="#111111",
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
                                color="#000000",
                            ),
                            ft.Text(f"Location: {appt['location']}", size=18, color="#111111"),
                            ft.Text(f"Notes: {appt['notes']}", size=18, color="#111111"),
                            ft.Divider(height=8),
                            ft.Text("Reminders:", size=18, weight=ft.FontWeight.BOLD, color=colors["bg"]),
                            ft.Text(reminders_display, size=16, weight=ft.FontWeight.W_600, color="#111111"),
                        ],
                        spacing=6,
                    ),
                    bgcolor="#FFFFFF",
                    border=ft.Border.all(2, colors["bg"]),
                    border_radius=12,
                    padding=16,
                )
                event_cards.append(card)

        page.add(
            top_bar,
            ft.Divider(height=15, color="transparent"),
            ft.Column(controls=event_cards, spacing=14),
        )
        page.update()

    # -----------------------------------------------------
    # SCREEN 3: ADD NEW EVENT SCREEN (High-Contrast Inputs)
    # -----------------------------------------------------
    def show_add_event_screen(category_name):
        page.clean()
        current_form_reminders.clear()
        colors = CATEGORIES[category_name]

        # Shared high-contrast label and border styling for senior readability
        high_contrast_label = ft.TextStyle(color="#111111", size=18, weight=ft.FontWeight.BOLD)
        high_contrast_hint = ft.TextStyle(color="#444444", size=18)

        def make_text_field(label_text, hint_text="", width=None, multiline=False, min_lines=1):
            return ft.TextField(
                label=label_text,
                hint_text=hint_text,
                width=width,
                multiline=multiline,
                min_lines=min_lines,
                text_size=22,
                color="#000000",
                cursor_color="#000000",
                bgcolor="#FFFFFF",
                border_color="#222222",
                focused_border_color=colors["bg"],
                border_width=2,
                focused_border_width=3,
                label_style=high_contrast_label,
                hint_style=high_contrast_hint,
            )

        name_field = make_text_field("Name", "e.g., Nancy, Delores")
        event_field = make_text_field("Event", "Doctor's name or Place")
        date_field = make_text_field("Date (MM/DD/YYYY)", "e.g., 12/15/2026")
        time_field = make_text_field("Time", "e.g., 2:30", width=200)

        ampm_dropdown = ft.Dropdown(
            label="AM / PM",
            width=145,
            text_size=22,
            color="#000000",
            bgcolor="#FFFFFF",
            border_color="#222222",
            focused_border_color=colors["bg"],
            border_width=2,
            label_style=high_contrast_label,
            value="AM",
            options=[
                ft.DropdownOption("AM"),
                ft.DropdownOption("PM"),
            ],
        )

        location_field = make_text_field("Location / Address", "Clinic or street address")
        notes_field = make_text_field("Notes", "Bring insurance card, fasting, etc.", multiline=True, min_lines=2)

        # Dropdown 1: Numbers 1 through 12
        number_dropdown = ft.Dropdown(
            label="Amount",
            width=130,
            text_size=22,
            color="#000000",
            bgcolor="#FFFFFF",
            border_color="#222222",
            focused_border_color=colors["bg"],
            border_width=2,
            label_style=high_contrast_label,
            value="1",
            options=[ft.DropdownOption(str(num)) for num in range(1, 13)],
        )

        # Dropdown 2: Time units
        unit_dropdown = ft.Dropdown(
            label="Time Unit",
            width=210,
            text_size=22,
            color="#000000",
            bgcolor="#FFFFFF",
            border_color="#222222",
            focused_border_color=colors["bg"],
            border_width=2,
            label_style=high_contrast_label,
            value="hours",
            options=[
                ft.DropdownOption("minutes"),
                ft.DropdownOption("hours"),
                ft.DropdownOption("days"),
                ft.DropdownOption("weeks"),
                ft.DropdownOption("months"),
                ft.DropdownOption("years"),
            ],
        )

        added_reminders_column = ft.Column(spacing=6)
        error_text = ft.Text("", size=18, color="#B71C1C", weight=ft.FontWeight.BOLD)

        def get_full_time_string():
            """Combines the typed 12-hour time with the AM/PM dropdown if not already typed."""
            raw_time = time_field.value.strip().upper().replace(".", "")
            if raw_time.endswith("AM") or raw_time.endswith("PM"):
                return raw_time
            return f"{raw_time} {ampm_dropdown.value}"

        def add_reminder_to_list(e):
            if not date_field.value or not time_field.value:
                error_text.value = "Please enter Date and Time first before adding a reminder."
                page.update()
                return

            error_text.value = ""
            amt = number_dropdown.value
            unit = unit_dropdown.value
            full_time = get_full_time_string()
            trigger = calculate_reminder_time(date_field.value, full_time, amt, unit)

            if trigger == "Invalid Date/Time":
                error_text.value = "Use format MM/DD/YYYY (e.g., 12/15/2026) and HH:MM (e.g., 2:30)."
                page.update()
                return

            label_text = f"{amt} {unit} before"
            current_form_reminders.append({"label": label_text, "trigger_time": trigger})

            added_reminders_column.controls.append(
                ft.Text(f"✓ {label_text} (Alerts at {trigger})", size=18, color="#1B5E20", weight=ft.FontWeight.BOLD)
            )
            page.update()

        def save_new_appointment(e):
            if not name_field.value or not event_field.value or not date_field.value or not time_field.value:
                error_text.value = "Please fill in Name, Event, Date, and Time."
                page.update()
                return

            full_time = get_full_time_string()
            try:
                parsed_dt = parse_event_datetime(date_field.value, full_time)
                formatted_date = parsed_dt.strftime("%m/%d/%Y")
                formatted_time = parsed_dt.strftime("%I:%M %p")
            except ValueError:
                error_text.value = "Use format MM/DD/YYYY (e.g., 12/15/2026) and HH:MM (e.g., 2:30)."
                page.update()
                return

            new_appt = {
                "category": category_name,
                "name": name_field.value.strip(),
                "event": event_field.value.strip(),
                "date": formatted_date,
                "time": formatted_time,
                "location": location_field.value.strip() if location_field.value else "Not listed",
                "notes": notes_field.value.strip() if notes_field.value else "None",
                "reminders": list(current_form_reminders),
            }

            appointments.append(new_appt)
            save_appointments(appointments)
            show_category_screen(category_name)

        page.add(
            ft.Row(
                controls=[
                    ft.Button(
                        content=ft.Text("Cancel", size=20, weight=ft.FontWeight.BOLD, color="#000000"),
                        bgcolor="#E0E0E0",
                        height=50,
                        on_click=lambda e: show_category_screen(category_name),
                    ),
                    ft.Text(f"New {category_name}", size=24, weight=ft.FontWeight.BOLD, color=colors["bg"]),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            error_text,
            name_field,
            event_field,
            date_field,
            ft.Row(controls=[time_field, ampm_dropdown], spacing=12),
            location_field,
            notes_field,
            ft.Divider(height=10),
            ft.Text("Add Reminder Notifications:", size=20, weight=ft.FontWeight.BOLD, color="#000000"),
            ft.Row(controls=[number_dropdown, unit_dropdown], spacing=12),
            ft.Button(
                content=ft.Text("+ Add This Reminder", size=20, weight=ft.FontWeight.BOLD, color="#000000"),
                bgcolor="#FFF59D",
                height=55,
                on_click=add_reminder_to_list,
            ),
            added_reminders_column,
            ft.Divider(height=15),
            ft.Button(
                content=ft.Text("SAVE APPOINTMENT", size=22, weight=ft.FontWeight.BOLD, color=colors["text"]),
                bgcolor=colors["bg"],
                height=65,
                width=360,
                on_click=save_new_appointment,
            ),
        )
        page.update()

    # Launch the Home Screen when the app opens
    show_home_screen()


# Start the Flet app
ft.run(main)