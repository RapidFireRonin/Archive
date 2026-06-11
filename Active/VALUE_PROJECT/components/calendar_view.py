import reflex as rx
from datetime import datetime, timedelta
from typing import List
import calendar
from state import CalendarState
from models import CalendarEvent
from .day_cell import day_cell
from .event_card import event_card

def calendar_view() -> rx.Component:
    """Main calendar view component that switches between day/week/month views."""
    return rx.cond(
        CalendarState.current_view == "day",
        day_view(),
        rx.cond(
            CalendarState.current_view == "week",
            week_view(),
            month_view()
        )
    )

def day_view() -> rx.Component:
    """Single day view with hourly slots."""
    return rx.vstack(
        # Date header
        rx.hstack(
            rx.button(
                "‹",
                on_click=CalendarState.navigate_date(-1),
                variant="ghost",
                size="2"
            ),
            rx.heading(
                "Selected Day",  # Simplified for now
                size="4",
                flex="1",
                text_align="center"
            ),
            rx.button(
                "›",
                on_click=CalendarState.navigate_date(1),
                variant="ghost",
                size="2"
            ),
            justify="between",
            align="center",
            width="100%",
            padding="4",
            border_bottom="1px solid #e2e8f0"
        ),
        
        # Time slots
        rx.vstack(
            *[
                rx.hstack(
                    rx.text(
                        f"{hour:02d}:00",
                        width="60px",
                        font_size="sm",
                        color="gray.600",
                        text_align="right"
                    ),
                    rx.box(
                        # Events for this hour will be positioned here
                        # Note: In a full implementation, events would be filtered and positioned here
                        position="relative",
                        height="60px",
                        border_bottom="1px solid #f1f5f9",
                        flex="1",
                        _hover={"bg": "gray.50"}
                    ),
                    align="start",
                    width="100%",
                    spacing="2"
                )
                for hour in range(24)
            ],
            spacing="0",
            width="100%"
        ),
        
        width="100%",
        height="100%",
        spacing="0"
    )

def week_view() -> rx.Component:
    """Week view of the calendar."""
    return rx.vstack(
        # Week navigation
        rx.hstack(
            rx.button(
                "<",
                on_click=CalendarState.navigate_date(-7),
                variant="ghost",
                size="2"
            ),
            rx.heading(
                "Week View",  # Simplified for now
                size="4",
                flex="1",
                text_align="center"
            ),
            rx.button(
                ">",
                on_click=CalendarState.navigate_date(7),
                variant="ghost",
                size="2"
            ),
            justify="between",
            align="center",
            width="100%",
            margin_bottom="4"
        ),
        
        # Week grid (simplified)
        rx.box(
            "Week view content would go here",
            height="400px",
            border="1px solid #e2e8f0",
            border_radius="md",
            padding="4"
        ),
        
        width="100%"
    )

def month_calendar_grid() -> rx.Component:
    """Generate a proper calendar grid using state data."""
    return rx.grid(
        rx.foreach(
            CalendarState.calendar_flat_days,
            lambda day_data: rx.cond(
                day_data["is_current_month"],
                # Actual day cell
                rx.box(
                    rx.vstack(
                        rx.text(
                            day_data["day"],
                            font_size="sm",
                            font_weight=rx.cond(day_data["is_today"], "bold", "normal"),
                            color=rx.cond(day_data["is_today"], "blue.600", "gray.700"),
                        ),
                        # Events for this day (simplified)
                        rx.box(
                            rx.text(
                                day_data["event_count"],
                                font_size="xs",
                                color="gray.500",
                            ),
                            height="60px",
                            width="100%"
                        ),
                        spacing="1",
                        align="start",
                        width="100%",
                        height="100%"
                    ),
                    border="1px solid",
                    border_color="gray.200",
                    min_height="100px",
                    bg=rx.cond(day_data["is_today"], "blue.50", "white"),
                    _hover={"bg": rx.cond(day_data["is_today"], "blue.100", "gray.50")},
                    cursor="pointer",
                    padding="2",
                    position="relative"
                ),
                # Empty cell for days from previous/next month
                rx.box(
                    min_height="100px",
                    border="1px solid",
                    border_color="gray.100",
                    bg="gray.50",
                )
            )
        ),
        template_columns="repeat(7, 1fr)",
        gap="1",
        width="100%",
    )

def month_view() -> rx.Component:
    """Month view of the calendar."""
    return rx.vstack(
        # Month navigation
        rx.hstack(
            rx.button(
                "‹",
                on_click=CalendarState.navigate_date(-1),
                variant="ghost",
                size="2"
            ),
            rx.heading(
                CalendarState.current_month_year,
                size="4",
                flex="1",
                text_align="center"
            ),
            rx.button(
                "›",
                on_click=CalendarState.navigate_date(1),
                variant="ghost",
                size="2"
            ),
            justify="between",
            align="center",
            width="100%",
            margin_bottom="4"
        ),
        
        # Days of week header
        rx.hstack(
            rx.text("Sun", font_weight="bold", flex="1", text_align="center"),
            rx.text("Mon", font_weight="bold", flex="1", text_align="center"),
            rx.text("Tue", font_weight="bold", flex="1", text_align="center"),
            rx.text("Wed", font_weight="bold", flex="1", text_align="center"),
            rx.text("Thu", font_weight="bold", flex="1", text_align="center"),
            rx.text("Fri", font_weight="bold", flex="1", text_align="center"),
            rx.text("Sat", font_weight="bold", flex="1", text_align="center"),
            width="100%",
            padding="2",
            bg="gray.100"
        ),
        
        # Month grid
        month_calendar_grid(),
        
        width="100%",
        spacing="0"
    )