import reflex as rx
from datetime import datetime, timedelta
from typing import Optional
from state import CalendarState
from .event_card import event_card

def day_cell(date: datetime, hour: Optional[int] = None, view_mode: str = "month") -> rx.Component:
    """Individual day cell component that can contain events."""
    
    if view_mode == "month":
        return month_day_cell(date)
    elif view_mode == "week":
        return week_hour_cell(date, hour)
    else:
        return day_hour_cell(date, hour)

def month_day_cell(date: datetime) -> rx.Component:
    """Day cell for month view."""
    # Simplified for initial implementation
    is_today = date.date() == datetime.now().date()
    is_current_month = True  # Simplified
    
    return rx.box(
        rx.vstack(
            # Date number
            rx.text(
                date.day,
                font_size="sm",
                font_weight="bold" if is_today else "normal",
                color="blue.600" if is_today else ("gray.900" if is_current_month else "gray.400"),
                margin_bottom="1"
            ),
            
            # Events placeholder (simplified for now)
            rx.box(
                # Events will be rendered here in full implementation
                height="80px"
            ),
            
            spacing="1",
            align="start",
            width="100%",
            height="100%",
            padding="2"
        ),
        
        border="1px solid #e2e8f0",
        border_right="0",
        border_bottom="0",
        bg="white" if is_current_month else "gray.50",
        _hover={"bg": "blue.50"},
        cursor="pointer",
        position="relative",
        flex="1",
        min_height="120px",
        # on_click handler would be added in full implementation
    )

def week_hour_cell(date: datetime, hour: int) -> rx.Component:
    """Hour cell for week view."""
    cell_datetime = date.replace(hour=hour, minute=0, second=0, microsecond=0)
    # Simplified - events would be filtered here in full implementation
    
    return rx.box(
        # Event content placeholder
        rx.box(
            width="100%",
            height="100%"
        ),
        
        border_right="1px solid #e2e8f0",
        border_bottom="1px solid #f1f5f9",
        bg="white",
        _hover={"bg": "blue.50"},
        cursor="pointer",
        position="relative",
        flex="1",
        height="60px",
        padding="1",
        on_click=lambda: create_event_at_time(cell_datetime)
    )

def day_hour_cell(date: datetime, hour: int) -> rx.Component:
    """Hour cell for day view."""
    cell_datetime = date.replace(hour=hour, minute=0, second=0, microsecond=0)
    # Simplified - events would be filtered here in full implementation
    
    return rx.box(
        # Event content placeholder
        rx.box(
            width="100%",
            height="100%"
        ),
        
        border_bottom="1px solid #f1f5f9",
        bg="white",
        _hover={"bg": "blue.50"},
        cursor="pointer",
        position="relative",
        flex="1",
        height="60px",
        padding="2",
        on_click=lambda: create_event_at_time(cell_datetime)
    )

def create_event_at_time(start_time: datetime):
    """Helper function to create a new event at a specific time."""
    # This would be called when clicking on an empty time slot
    # For now, we'll just open the new event modal
    # In a full implementation, we'd pre-populate the time
    return CalendarState.open_new_event_modal()