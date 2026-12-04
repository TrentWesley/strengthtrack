from django import template

from training.models import plain_number

register = template.Library()


@register.filter
def plain(value):
    """Show a stored decimal as typed (8.0 -> 8, 225.50 -> 225.5); None -> ""."""
    return plain_number(value) or ""


@register.filter
def duration(session):
    """A finished workout's length: "45 min", "1 h 5 min"."""
    minutes = int((session.finished_at - session.started_at).total_seconds() // 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours} h {minutes} min" if hours else f"{minutes} min"
