import reflex as rx
from state import CalendarState

def edit_modal() -> rx.Component:
    """Modal dialog for creating and editing events."""
    return rx.cond(
        CalendarState.show_edit_modal,
        rx.box(
            # Modal backdrop
            rx.box(
                # Modal content
                rx.box(
                    rx.vstack(
                        # Modal header
                        rx.hstack(
                            rx.heading(
                                "Event Details",  # Simplified for now
                                size="6",
                                color="gray.800"
                            ),
                            rx.spacer(),
                            rx.button(
                                "×",
                                on_click=CalendarState.close_edit_modal,
                                variant="ghost",
                                size="2",
                                color="gray.500",
                                _hover={"color": "gray.700"}
                            ),
                            justify="between",
                            align="center",
                            width="100%",
                            margin_bottom="6"
                        ),
                        
                        # Form fields
                        rx.vstack(
                            # Title field
                            rx.vstack(
                                rx.text("Title", font_weight="medium", color="gray.700"),
                                rx.input(
                                    placeholder="Event title",
                                    value=CalendarState.form_title,
                                    on_change=CalendarState.set_form_title,
                                    width="100%"
                                ),
                                spacing="1",
                                align="start",
                                width="100%"
                            ),
                            
                            # Date and time fields
                            rx.hstack(
                                rx.vstack(
                                    rx.text("Start Date", font_weight="medium", color="gray.700"),
                                    rx.input(
                                        type="date",
                                        value=CalendarState.form_start_date,
                                        on_change=CalendarState.set_form_start_date,
                                        width="100%"
                                    ),
                                    spacing="1",
                                    align="start",
                                    flex="1"
                                ),
                                rx.vstack(
                                    rx.text("Start Time", font_weight="medium", color="gray.700"),
                                    rx.input(
                                        type="time",
                                        value=CalendarState.form_start_time,
                                        on_change=CalendarState.set_form_start_time,
                                        width="100%"
                                    ),
                                    spacing="1",
                                    align="start",
                                    flex="1"
                                ),
                                spacing="4",
                                width="100%"
                            ),
                            
                            rx.hstack(
                                rx.vstack(
                                    rx.text("End Date", font_weight="medium", color="gray.700"),
                                    rx.input(
                                        type="date",
                                        value=CalendarState.form_end_date,
                                        on_change=CalendarState.set_form_end_date,
                                        width="100%"
                                    ),
                                    spacing="1",
                                    align="start",
                                    flex="1"
                                ),
                                rx.vstack(
                                    rx.text("End Time", font_weight="medium", color="gray.700"),
                                    rx.input(
                                        type="time",
                                        value=CalendarState.form_end_time,
                                        on_change=CalendarState.set_form_end_time,
                                        width="100%"
                                    ),
                                    spacing="1",
                                    align="start",
                                    flex="1"
                                ),
                                spacing="4",
                                width="100%"
                            ),
                            
                            # Description field
                            rx.vstack(
                                rx.text("Description", font_weight="medium", color="gray.700"),
                                rx.text_area(
                                    placeholder="Event description (optional)",
                                    value=CalendarState.form_description,
                                    on_change=CalendarState.set_form_description,
                                    width="100%",
                                    height="80px",
                                    resize="vertical"
                                ),
                                spacing="1",
                                align="start",
                                width="100%"
                            ),
                            
                            # Color picker
                            rx.vstack(
                                rx.text("Color", font_weight="medium", color="gray.700"),
                                rx.hstack(
                                    *[
                                        rx.box(
                                            width="30px",
                                            height="30px",
                                            bg=f"{color}.500",
                                            border_radius="md",
                                            cursor="pointer",
                                            border=rx.cond(CalendarState.form_color == color, f"3px solid {color}.700", "3px solid transparent"),
                                            _hover={"transform": "scale(1.1)"},
                                            on_click=CalendarState.set_form_color(color)
                                        )
                                        for color in ["blue", "red", "green", "yellow", "purple", "pink", "indigo", "teal"]
                                    ],
                                    spacing="2",
                                    wrap="wrap"
                                ),
                                spacing="1",
                                align="start",
                                width="100%"
                            ),
                            
                            spacing="4",
                            width="100%"
                        ),
                        
                        # Modal footer
                        rx.hstack(
                            rx.button(
                                "Delete",
                                on_click=CalendarState.close_edit_modal,
                                bg="red.500",
                                color="white",
                                _hover={"bg": "red.600"}
                            ),
                            rx.spacer(),
                            rx.button(
                                "Cancel",
                                on_click=CalendarState.close_edit_modal,
                                variant="outline",
                                color="gray.600",
                                border_color="gray.300"
                            ),
                            rx.button(
                                "Save Event",  # Simplified for now
                                on_click=CalendarState.save_form_event,
                                bg="blue.500",
                                color="white",
                                _hover={"bg": "blue.600"}
                            ),
                            justify="between",
                            width="100%",
                            margin_top="6"
                        ),
                        
                        spacing="0",
                        width="100%"
                    ),
                    
                    bg="white",
                    border_radius="xl",
                    box_shadow="2xl",
                    padding="8",
                    width="500px",
                    max_width="90vw",
                    max_height="90vh",
                    overflow_y="auto"
                ),
                
                position="fixed",
                top="0",
                left="0",
                right="0",
                bottom="0",
                bg="rgba(0, 0, 0, 0.5)",
                display="flex",
                align_items="center",
                justify_content="center",
                z_index="1000",
                on_click=CalendarState.close_edit_modal  # Close on backdrop click
            )
        ),
        rx.fragment()
    )

def delete_current_event():
    """Delete the currently editing event."""
    # Simplified for now - just close the modal
    CalendarState.close_edit_modal()