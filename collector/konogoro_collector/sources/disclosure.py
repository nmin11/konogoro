"""What is shown of a posting, by source.

A company's own careers page is translated in full.
A job board whose terms forbid copying or translating what it carries is shown as facts only:
the title as written, the values read from the posting, and the link.
The reasons for each board are in docs/sources.md.
"""

# Job boards: their postings name the employer, which need not be in docs/companies.csv.
BOARDS: frozenset[str] = frozenset({"forkwell", "green", "japandev"})

FACTS_ONLY: frozenset[str] = frozenset({"green"})
