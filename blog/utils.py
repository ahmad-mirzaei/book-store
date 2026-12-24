
import markdown
import bleach


ALLOWED_TAGS = [
    "p", "br",
    "h2", "h3", "h4",
    "strong", "em",
    "ul", "ol", "li",
    "blockquote",
    "pre", "code",
    "a", "hr",
    "table", "thead", "tbody",
    "tr", "th", "td",
]

ALLOWED_ATTRIBUTES = {
    "a": ["href", "title"],
    "code": ["class"],
    "pre": ["class"],
    "th": ["scope"],
}

ALLOWED_PROTOCOLS = [
    "http",
    "https",
    "mailto",
]


def render_markdown(content):
    html = markdown.markdown(
        content or "",
        extensions=[
            "fenced_code",
            "tables",
            "sane_lists",
        ],
    )

    clean_html = bleach.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=ALLOWED_PROTOCOLS,
        strip=True,
    )

    return clean_html
