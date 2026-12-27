"""The application's navigation (RD-1; DESIGN_SCREEN_SPECS §1.1, C-110, C-120): one list of groups
and links, each with the permission it needs, read by the header, its second row, the phone bar and
the phone's More sheet. A link the person may not open is absent, and so is a group left empty.

A page with no link of its own marks the link it belongs to: the one whose address, or one of whose
`covers`, is the longest beginning of the page's address.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass

from starlette.requests import Request

from app.models import Tenant


@dataclass(frozen=True)
class Link:
    href: str
    label: str
    permission: str | None = None  # none: every member's
    covers: tuple[str, ...] = ()  # addresses of pages it stands for, outside its own


@dataclass(frozen=True)
class Group:
    label: str
    links: tuple[Link, ...]


GROUPS: tuple[Group, ...] = (
    Group("Today", (Link("/app/floor", "Today", "inventory.view"),)),
    Group(
        "Stock",
        (
            Link("/app", "Inventory", "inventory.view"),
            Link("/app/counts", "Counts", "inventory.view", ("/app/onboarding/count",)),
            Link("/app/expiring", "Expiring", "inventory.view"),
            Link("/app/catalog", "Items", "inventory.view", ("/app/items",)),
            Link("/app/scan", "Scan", "inventory.view"),
        ),
    ),
    Group(
        "Receiving",
        (
            Link("/app/receiving", "Receiving", "receiving.record"),
            Link("/app/deliveries", "Deliveries", "receiving.record"),
            Link("/app/suppliers", "Suppliers", "reorder.view"),
        ),
    ),
    Group(
        "Use",
        (
            Link("/app/sales/daily", "Sales", "sales.record"),
            Link("/app/sales/import", "Import", "sales.import"),
            Link("/app/usage", "Usage", "sales.record"),
            Link("/app/production", "Production", "production.record"),
            Link("/app/waste", "Waste", "waste.record"),
        ),
    ),
    Group("Menu", (Link("/app/products", "Products", "recipe.view", ("/app/recipes",)),)),
    Group(
        "Review",
        (
            Link("/app/exceptions", "Exceptions", "exception.view"),
            Link("/app/reorder", "Reorder", "reorder.view"),
            Link("/app/promotions", "Promotions", "reports.financial"),
            Link(
                "/app/reports",
                "Reports",
                "reports.operational",
                ("/app/valuation", "/app/health", "/app/report"),
            ),
        ),
    ),
    Group(
        "Settings",
        (
            Link(
                "/app/settings",
                "Settings",
                None,
                (
                    "/app/team",
                    "/app/locations",
                    "/app/connection",
                    "/app/mappings",
                    "/app/subscription",
                    "/app/audit",
                    "/app/exports",
                    "/billing",
                ),
            ),
        ),
    ),
)
# The phone bar: (address, its word there, its icon). Everything else is under More.
PHONE_BAR = (
    ("/app/floor", "Today", "today"),
    ("/app/receiving", "Receive", "receive"),
    ("/app/counts", "Count", "count"),
    ("/app/waste", "Waste", "waste"),
)


@dataclass(frozen=True)
class NavLink:
    href: str
    label: str
    current: str | None  # aria-current: "page" on the page itself, "true" on one it stands for
    icon: str | None = None


@dataclass(frozen=True)
class NavGroup:
    label: str
    links: tuple[NavLink, ...]

    @property
    def href(self) -> str:
        """Where the group's own link goes: the first of its pages the person may open."""
        return self.links[0].href

    @property
    def current(self) -> bool:
        return any(link.current for link in self.links)

    @property
    def where(self) -> str:
        """The page's place, above its title: the group and its page, once when they share a name."""
        page = next((link.label for link in self.links if link.current), self.label)
        return self.label if page == self.label else f"{self.label} · {page}"


@dataclass(frozen=True)
class Navigation:
    groups: tuple[NavGroup, ...]
    bar: tuple[NavLink, ...]
    more: tuple[NavGroup, ...]  # what the phone bar does not hold

    @property
    def group(self) -> NavGroup | None:
        """The group the page is in: its pages are the header's second row."""
        return next((group for group in self.groups if group.current), None)

    @property
    def more_current(self) -> bool:
        return any(group.current for group in self.more)


def marked(path: str) -> Link | None:
    """The link a page marks: its own, else the one it belongs to. The dashboard's address begins
    every other, so it marks itself alone."""
    best, length = None, 0
    for group in GROUPS:
        for link in group.links:
            for start in (link.href, *link.covers):
                inside = path == start or (start != "/app" and path.startswith(start + "/"))
                if inside and len(start) > length:
                    best, length = link, len(start)
    return best


def build(path: str | None, permissions: Collection[str]) -> Navigation:
    """The navigation of a person holding `permissions` on the page at `path`; no path marks
    nothing (a refused change, a page that is not there)."""
    here = marked(path) if path is not None else None

    def shown(link: Link, label: str | None = None, icon: str | None = None) -> NavLink:
        current = None if link is not here else "page" if link.href == path else "true"
        return NavLink(link.href, label or link.label, current, icon)

    allowed = [
        (
            group.label,
            [n for n in group.links if n.permission is None or n.permission in permissions],
        )
        for group in GROUPS
    ]
    by_href = {link.href: link for _label, links in allowed for link in links}
    in_bar = {href for href, _label, _icon in PHONE_BAR}
    rest = [(label, [n for n in links if n.href not in in_bar]) for label, links in allowed]
    return Navigation(
        groups=tuple(NavGroup(g, tuple(shown(n) for n in links)) for g, links in allowed if links),
        bar=tuple(
            shown(by_href[href], label, icon) for href, label, icon in PHONE_BAR if href in by_href
        ),
        more=tuple(NavGroup(g, tuple(shown(n) for n in links)) for g, links in rest if links),
    )


def current_business(request: Request, tenant: Tenant | None = None) -> str:
    """The business the person is in, for the header and More: the switcher's current one, or the
    page's own on a support visit, which has no switcher."""
    current = [name for _id, name, on in getattr(request.state, "businesses", None) or () if on]
    return current[0] if current else tenant.name if tenant is not None else ""


def navigation(request: Request, mark: bool = True) -> Navigation:
    """For the templates: the signed-in member's navigation on this page."""
    permissions = getattr(request.state, "permissions", ())
    return build(request.url.path if mark else None, permissions)
