"""Template tag for JSON translations: {% t "key" name=value %}."""
from django import template

from core import i18n

register = template.Library()


@register.simple_tag(takes_context=True)
def t(context, key, **params):
    """Translate ``key`` into the language of the current request."""
    return i18n.translate(key, context.get("lang", i18n.DEFAULT_LANGUAGE), **params)
