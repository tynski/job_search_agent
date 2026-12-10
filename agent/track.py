"""CLI for personal pipeline status tracking."""

import argparse
import sys
from pathlib import Path

from agent.digest import format_listing_block
from agent.storage import (
    DEFAULT_DB_PATH,
    VALID_PIPELINE_STATUSES,
    fetch_tracked_listings,
    find_listings_by_query,
    get_pipeline_stats,
    init_db,
    set_pipeline_status_by_query,
)


def format_listings_table(listings: list[dict]) -> str:
    """Format tracked listings into readable key:value blocks."""
    if not listings:
        return "No listings found matching criteria."

    lines = []
    for idx, item in enumerate(listings, start=1):
        lines.extend(format_listing_block(item, index=idx))
    lines.append("-" * 80)
    return "\n".join(lines)


def cmd_list(args: argparse.Namespace) -> None:
    db_path = Path(args.db)
    init_db(db_path)
    listings = fetch_tracked_listings(status=args.status, limit=args.limit, db_path=db_path)
    header_status = f"'{args.status}'" if args.status else "All"
    print(f"\n=== Tracked Job Listings ({header_status}: {len(listings)}) ===")
    print(format_listings_table(listings))
    print()


def cmd_find(args: argparse.Namespace) -> None:
    db_path = Path(args.db)
    init_db(db_path)
    matches = find_listings_by_query(args.query, db_path=db_path)
    print(f"\n=== Search Results for '{args.query}' ({len(matches)} match(es)) ===")
    print(format_listings_table(matches))
    print()


def cmd_set(args: argparse.Namespace) -> None:
    db_path = Path(args.db)
    init_db(db_path)

    listing_id = args.listing_id.strip()
    status = args.status.lower().strip()

    if status not in VALID_PIPELINE_STATUSES:
        print(
            f"Error: Invalid status '{status}'. Must be one of: {sorted(VALID_PIPELINE_STATUSES)}"
        )
        sys.exit(1)

    note_str = f" (note: '{args.note}')" if args.note is not None else ""

    if args.dry_run:
        matches = find_listings_by_query(listing_id, db_path=db_path)
        updated_count = 0
    else:
        updated_count, matches = set_pipeline_status_by_query(
            query=listing_id,
            status=status,
            notes=args.note,
            db_path=db_path,
        )

    if not matches:
        print(f"Error: No listings found matching '{listing_id}'.")
        sys.exit(1)
    if len(matches) > 1:
        print(f"\nFound {len(matches)} listings matching '{listing_id}':")
        print(format_listings_table(matches))
        print("Multiple listings matched! To update a specific listing, use its exact ID:")
        print(f"  python -m agent.track set <exact_id> {status}")
        sys.exit(1)

    item = matches[0]
    label = f"'{item['id']}' ({item.get('company', '')} - {item.get('title', '')})"
    if args.dry_run:
        print(f"[Dry run] Listing {label} would be updated to status '{status}'{note_str}")
    elif updated_count:
        print(f"Successfully updated listing {label} -> status: '{status}'{note_str}")
    else:
        print(f"Error: Listing {label} could not be updated.")
        sys.exit(1)


def cmd_stats(args: argparse.Namespace) -> None:
    db_path = Path(args.db)
    init_db(db_path)
    stats = get_pipeline_stats(db_path=db_path)
    total = sum(stats.values())

    print("\n=== Personal Pipeline Tracking Stats ===")
    print(f"{'STATUS':<15} | {'COUNT':<8}")
    print("-" * 26)
    for s in ["new", "shortlisted", "applied", "replied", "rejected"]:
        print(f"{s:<15} | {stats.get(s, 0):<8}")
    print("-" * 26)
    print(f"{'Total Listings':<15} | {total:<8}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Personal IT job search pipeline tracking CLI.")
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to SQLite database file.",
    )
    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    # Subcommand: list
    list_parser = subparsers.add_parser("list", help="List listings by tracking status.")
    list_parser.add_argument(
        "--status",
        type=str,
        default=None,
        choices=sorted(VALID_PIPELINE_STATUSES),
        help="Filter by pipeline tracking status.",
    )
    list_parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum listings to display.",
    )
    list_parser.set_defaults(func=cmd_list)

    # Subcommand: find
    find_parser = subparsers.add_parser(
        "find", help="Find listings by company name, title, or ID keyword."
    )
    find_parser.add_argument(
        "query", type=str, help="Search keyword (e.g. company name, title, or ID snippet)."
    )
    find_parser.set_defaults(func=cmd_find)

    # Subcommand: set
    set_parser = subparsers.add_parser("set", help="Set pipeline tracking status for one listing.")
    set_parser.add_argument("listing_id", help="Listing ID or a unique search term.")
    set_parser.add_argument(
        "status", help="Tracking status: " + ", ".join(sorted(VALID_PIPELINE_STATUSES))
    )
    set_parser.add_argument("--note", help="Optional note to attach to the listing.")
    set_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview the update without changing the listing.",
    )
    set_parser.set_defaults(func=cmd_set)

    # Subcommand: stats
    stats_parser = subparsers.add_parser(
        "stats", help="Display statistics of pipeline tracking statuses."
    )
    stats_parser.set_defaults(func=cmd_stats)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
