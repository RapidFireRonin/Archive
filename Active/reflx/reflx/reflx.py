import reflex as rx

class State(rx.State):
    count: int = 0

    def increment(self):
        self.count += 1

def dashboard():
    return rx.center(
        rx.vstack(
            rx.heading("✨ Simple Dashboard", size="2xl", color="blue.600"),
            rx.text("Welcome to your Reflex-powered dashboard!", size="lg", color="gray.700"),
            rx.hstack(
                rx.card(
                    rx.vstack(
                        rx.text("Visitors", size="md", color="gray.500"),
                        rx.text("1,234", size="2xl", weight="bold", color="blue.700"),
                    ),
                    width="160px",
                    shadow="md",
                    padding="4",
                    border_radius="lg",
                ),
                rx.card(
                    rx.vstack(
                        rx.text("Revenue", size="md", color="gray.500"),
                        rx.text("$8,500", size="2xl", weight="bold", color="green.700"),
                    ),
                    width="160px",
                    shadow="md",
                    padding="4",
                    border_radius="lg",
                ),
                rx.card(
                    rx.vstack(
                        rx.text("Active", size="md", color="gray.500"),
                        rx.text("87", size="2xl", weight="bold", color="purple.700"),
                    ),
                    width="160px",
                    shadow="md",
                    padding="4",
                    border_radius="lg",
                ),
                spacing="6"
            ),
            rx.divider(),
            rx.text(f"Counter: {State.count}", size="lg", color="gray.800"),
            rx.button("Increment", on_click=State.increment, color_scheme="blue", size="md"),
            spacing="7",
            width="100%",
            max_width="600px",
            padding="8",
            border_radius="xl",
            box_shadow="lg",
            bg="white"
        ),
        min_height="100vh",
        bg="gray.100"
    )

app = rx.App()
app.add_page(dashboard, title="Simple Dashboard")
