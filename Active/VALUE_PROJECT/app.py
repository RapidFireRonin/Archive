import reflex as rx
from state import CalendarState
from components.calendar_view import calendar_view
from components.edit_modal import edit_modal
from db import init_db

# Initialize database on startup
init_db()

def index() -> rx.Component:
    """Main calendar page with chat interface."""
    return rx.vstack(
        # Header
        rx.hstack(
            rx.heading("NovaCal", size="lg", color="blue.600"),
            rx.spacer(),
            rx.hstack(
                rx.button(
                    "Day",
                    on_click=CalendarState.set_view_mode("day"),
                    variant="outline" if CalendarState.current_view != "day" else "solid",
                    size="sm"
                ),
                rx.button(
                    "Week", 
                    on_click=CalendarState.set_view_mode("week"),
                    variant="outline" if CalendarState.current_view != "week" else "solid",
                    size="sm"
                ),
                rx.button(
                    "Month",
                    on_click=CalendarState.set_view_mode("month"),
                    variant="outline" if CalendarState.current_view != "month" else "solid",
                    size="sm"
                ),
                spacing="2"
            ),
            rx.button(
                "+ New Event",
                on_click=CalendarState.open_new_event_modal,
                bg="blue.500",
                color="white",
                size="sm"
            ),
            justify="between",
            align="center",
            width="100%",
            padding="4",
            border_bottom="1px solid #e2e8f0"
        ),
        
        # Main content area
        rx.hstack(
            # Calendar view
            rx.box(
                calendar_view(),
                flex="1",
                height="calc(100vh - 200px)",
                overflow="auto"
            ),
            
            # AI Chat sidebar
            rx.vstack(
                rx.heading("AI Assistant", size="md", margin_bottom="4"),
                rx.vstack(
                    rx.foreach(
                        CalendarState.chat_messages,
                        lambda msg: rx.box(
                            rx.text(msg["content"], font_size="sm"),
                            bg="gray.100" if msg["role"] == "user" else "blue.100",
                            padding="3",
                            border_radius="lg",
                            margin_bottom="2",
                            max_width="100%"
                        )
                    ),
                    height="300px",
                    overflow_y="auto",
                    width="100%",
                    spacing="2"
                ),
                rx.hstack(
                    rx.input(
                        placeholder="Tell me what to schedule...",
                        value=CalendarState.chat_input,
                        on_change=CalendarState.set_chat_input,
                        on_key_down=CalendarState.handle_chat_keydown,
                        flex="1"
                    ),
                    rx.button(
                        "Send",
                        on_click=CalendarState.send_chat_message,
                        bg="blue.500",
                        color="white",
                        size="sm"
                    ),
                    width="100%"
                ),
                width="300px",
                padding="4",
                border_left="1px solid #e2e8f0",
                height="calc(100vh - 120px)"
            ),
            width="100%",
            align="start"
        ),
        
        # Edit modal
        edit_modal(),
        
        width="100%",
        height="100vh",
        spacing="0"
    )

app = rx.App(
    state=CalendarState,
    stylesheets=[
        "https://cdn.jsdelivr.net/npm/tailwindcss@2.2.19/dist/tailwind.min.css"
    ]
)
app.add_page(index, route="/")

if __name__ == "__main__":
    app.run()