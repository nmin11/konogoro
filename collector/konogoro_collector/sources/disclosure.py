"""How much of a posting may be shown, by source.

A company's own careers page is translated in full.
A job board whose terms forbid copying or translating what it carries is shown as facts only:
the title as written, the values read from the posting, and the link.
Add a board here when its collector is added.
"""

FACTS_ONLY: frozenset[str] = frozenset()
