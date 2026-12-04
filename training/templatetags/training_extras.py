from django import template

from training.models import plain_number

register = template.Library()


@register.filter
def plain(value):
    """Show a stored decimal as typed (8.0 -> 8, 225.50 -> 225.5); None -> ""."""
    return plain_number(value) or ""
