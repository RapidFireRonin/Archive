import reflex as rx
from models import CalendarEvent
from state import CalendarState
from typing import Optional

def event_card(event: CalendarEvent, view_mode: str = "month") -> rx.Component:
    """Event card component that displays event information."""
    
    if view_mode == "month":
        return month_event_card(event)
    elif view_mode == "week":
        return week_event_card(event)
    else:
        return day_event_card(event)

def month_event_card(event: CalendarEvent) -> rx.Component:
    """Event card for month view - compact format."""
    return rx.box(
        rx.text(
            event.title,
            font_size="xs",
            color="white",
            overflow="hidden",
            white_space="nowrap",
            text_overflow="ellipsis",
            font_weight="medium"
        ),
        
        bg=get_event_color(event.color),
        border_radius="sm",
        padding="1",
        margin_bottom="1",
        cursor="pointer",
        _hover={"bg": get_event_hover_color(event.color)},
        on_click=lambda: CalendarState.open_edit_event_modal(event),
        width="100%",
        min_height="16px"
    )

def week_event_card(event: CalendarEvent) -> rx.Component:
    """Event card for week view - shows time and title."""
    duration_minutes = event.duration_minutes()
    height = max(20, min(duration_minutes, 60))  # Scale height based on duration
    
    return rx.box(
        rx.vstack(
            rx.text(
                event.start.strftime("%H:%M"),
                font_size="xs",
                color="white",
                font_weight="bold"
            ),
            rx.text(
                event.title,
                font_size="xs",
                color="white",
                overflow="hidden",
                white_space="nowrap",
                text_overflow="ellipsis"
            ),
            spacing="0",
            align="start",
            width="100%"
        ),
        
        bg=get_event_color(event.color),
        border_radius="md",
        padding="2",
        cursor="move",
        _hover={"bg": get_event_hover_color(event.color)},
        on_click=lambda: CalendarState.open_edit_event_modal(event),
        width="100%",
        height=f"{height}px",
        position="relative",
        border_left=f"3px solid {get_event_border_color(event.color)}",
        box_shadow="sm"
    )

def day_event_card(event: CalendarEvent) -> rx.Component:
    """Event card for day view - detailed format."""
    duration_minutes = event.duration_minutes()
    height = max(30, duration_minutes)  # 1 minute = 1 pixel
    
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.text(
                    event.start.strftime("%H:%M"),
                    font_size="sm",
                    color="white",
                    font_weight="bold"
                ),
                rx.text(
                    f"({duration_minutes}m)",
                    font_size="xs",
                    color="white",
                    opacity="0.8"
                ),
                justify="between",
                width="100%"
            ),
            rx.text(
                event.title,
                font_size="sm",
                color="white",
                font_weight="medium",
                overflow="hidden",
                text_overflow="ellipsis"
            ),
            rx.cond(
                event.description,
                rx.text(
                    event.description,
                    font_size="xs",
                    color="white",
                    opacity="0.9",
                    overflow="hidden",
                    text_overflow="ellipsis",
                    max_height="40px"
                ),
                rx.fragment()
            ),
            spacing="1",
            align="start",
            width="100%",
            height="100%"
        ),
        
        bg=get_event_color(event.color),
        border_radius="md",
        padding="3",
        cursor="move",
        _hover={"bg": get_event_hover_color(event.color)},
        on_click=lambda: CalendarState.open_edit_event_modal(event),
        width="100%",
        height=f"{height}px",
        min_height="30px",
        position="relative",
        border_left=f"4px solid {get_event_border_color(event.color)}",
        box_shadow="md",
        
        # Resize handle at bottom
        _after={
            "content": '""',
            "position": "absolute",
            "bottom": "0",
            "left": "0",
            "right": "0",
            "height": "4px",
            "bg": "white",
            "opacity": "0.3",
            "cursor": "ns-resize"
        }
    )

def get_event_color(color: str) -> str:
    """Get the background color for an event."""
    color_map = {
        "blue": "blue.500",
        "red": "red.500",
        "green": "green.500",
        "yellow": "yellow.500",
        "purple": "purple.500",
        "pink": "pink.500",
        "indigo": "indigo.500",
        "teal": "teal.500",
        "orange": "orange.500",
        "gray": "gray.500"
    }
    return color_map.get(color, "blue.500")

def get_event_hover_color(color: str) -> str:
    """Get the hover color for an event."""
    color_map = {
        "blue": "blue.600",
        "red": "red.600",
        "green": "green.600",
        "yellow": "yellow.600",
        "purple": "purple.600",
        "pink": "pink.600",
        "indigo": "indigo.600",
        "teal": "teal.600",
        "orange": "orange.600",
        "gray": "gray.600"
    }
    return color_map.get(color, "blue.600")

def get_event_border_color(color: str) -> str:
    """Get the border color for an event."""
    color_map = {
        "blue": "blue.700",
        "red": "red.700",
        "green": "green.700",
        "yellow": "yellow.700",
        "purple": "purple.700",
        "pink": "pink.700",
        "indigo": "indigo.700",
        "teal": "teal.700",
        "orange": "orange.700",
        "gray": "gray.700"
    }
    return color_map.get(color, "blue.700")

def draggable_event_card(event: CalendarEvent, view_mode: str = "month") -> rx.Component:
    """Enhanced event card with drag and drop functionality."""
    # This would include drag and drop handlers in a full implementation
    # For now, we'll use the basic event card
    return event_card(event, view_mode)