from __future__ import annotations

import argparse

from suppression_service import BounceNotice, InfraiEmailClient, decide_hard_bounce


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply the hard-bounce suppression decision for one player.")
    parser.add_argument("email")
    parser.add_argument("--soft", action="store_true", help="record a soft bounce without changing suppression")
    args = parser.parse_args()
    result = decide_hard_bounce(
        BounceNotice(player_email=args.email, hard_bounce=not args.soft),
        InfraiEmailClient(),
    )
    print(f"{result.email}: suppressed={result.suppressed}; {result.reason}")


if __name__ == "__main__":
    main()

