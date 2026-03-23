#!/usr/bin/env python3
"""Send files from a folder as email attachments, batched to stay under size limits."""

import argparse
import getpass
import mimetypes
import smtplib
import sys
import webbrowser
from email.message import EmailMessage
from pathlib import Path

MAX_EMAIL_SIZE_MB = 25
MAX_EMAIL_SIZE_BYTES = MAX_EMAIL_SIZE_MB * 1_024 * 1_024

SMTP_SERVERS = {
    "gmail": ("smtp.gmail.com", 587),
    "outlook": ("smtp-mail.outlook.com", 587),
    "yahoo": ("smtp.mail.yahoo.com", 587),
}


def format_size(size_bytes: int) -> str:
    if size_bytes < 1_024:
        return f"{size_bytes} B"
    if size_bytes < 1_048_576:
        return f"{size_bytes / 1_024:.1f} KB"
    return f"{size_bytes / 1_048_576:.1f} MB"


def batch_files(files: list[Path]) -> list[list[Path]]:
    batches: list[list[Path]] = []
    current_batch: list[Path] = []
    current_size = 0

    for f in files:
        file_size = f.stat().st_size
        if file_size > MAX_EMAIL_SIZE_BYTES:
            print(f"  WARNING: {f.name} ({format_size(file_size)}) exceeds {MAX_EMAIL_SIZE_MB}MB limit, skipping")
            continue
        if current_batch and current_size + file_size > MAX_EMAIL_SIZE_BYTES:
            batches.append(current_batch)
            current_batch = []
            current_size = 0
        current_batch.append(f)
        current_size += file_size

    if current_batch:
        batches.append(current_batch)
    return batches


def build_message(
    sender: str, recipient: str, files: list[Path], subject: str
) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = subject

    filenames = ", ".join(f.name for f in files)
    msg.set_content(f"Please find attached: {filenames}")

    for file_path in files:
        mime_type, _ = mimetypes.guess_type(str(file_path))
        maintype, subtype = (mime_type or "application/octet-stream").split("/", 1)
        msg.add_attachment(
            file_path.read_bytes(),
            maintype=maintype,
            subtype=subtype,
            filename=file_path.name,
        )
    return msg


def preview_and_confirm(
    files: list[Path], batches: list[list[Path]], recipient: str, subject: str
) -> bool:
    total_size = sum(f.stat().st_size for f in files)

    print(f"\nFolder: {files[0].parent}")
    print(f"To:     {recipient}")
    print(f"Subject: {subject}")
    print(f"\nFiles ({len(files)}, {format_size(total_size)} total):")
    print("-" * 50)
    for f in files:
        print(f"  {f.name:<40} {format_size(f.stat().st_size):>8}")
    print("-" * 50)

    if len(batches) == 1:
        print(f"\nAll files fit in 1 email.")
    else:
        print(f"\nSplit into {len(batches)} emails (max {MAX_EMAIL_SIZE_MB}MB each):")
        for i, batch in enumerate(batches, 1):
            batch_size = sum(f.stat().st_size for f in batch)
            names = ", ".join(f.name for f in batch)
            print(f"  Email {i}: {names} ({format_size(batch_size)})")

    response = input("\nSend? [y/N] ").strip().lower()
    return response in ("y", "yes")


def send_batches(
    batches: list[list[Path]],
    recipient: str,
    sender: str,
    password: str,
    provider: str,
    subject: str,
) -> None:
    host, port = SMTP_SERVERS[provider]

    with smtplib.SMTP(host, port) as server:
        server.starttls()
        server.login(sender, password)

        for i, batch in enumerate(batches, 1):
            batch_subject = subject if len(batches) == 1 else f"{subject} ({i}/{len(batches)})"
            msg = build_message(sender, recipient, batch, batch_subject)
            server.send_message(msg)
            names = ", ".join(f.name for f in batch)
            print(f"  Sent email {i}/{len(batches)}: {names}")

    print(f"\nDone. {len(batches)} email(s) sent.")


SETUP_GUIDES = {
    "gmail": {
        "url": "https://myaccount.google.com/apppasswords",
        "steps": [
            "Go to https://myaccount.google.com/apppasswords",
            "Sign in to your Google account",
            "You may need to enable 2-Step Verification first (Security > 2-Step Verification)",
            "On the App Passwords page, enter a name (e.g. 'send-documents') and click Create",
            "Copy the 16-character password — this is your app password",
            "Use it with: --sender your@gmail.com",
        ],
    },
    "outlook": {
        "url": "https://account.live.com/proofs/AppPassword",
        "steps": [
            "Go to https://account.live.com/proofs/AppPassword",
            "Sign in to your Microsoft account",
            "Enable 2-Step Verification if not already on (Security > Advanced security options)",
            "Create a new app password and copy it",
            "Use it with: --sender your@outlook.com --provider outlook",
        ],
    },
    "yahoo": {
        "url": "https://login.yahoo.com/account/security/app-passwords",
        "steps": [
            "Go to https://login.yahoo.com/account/security/app-passwords",
            "Sign in and enable 2-Step Verification if needed",
            "Generate a new app password for 'Other App'",
            "Copy the password",
            "Use it with: --sender your@yahoo.com --provider yahoo",
        ],
    },
}


def run_setup(provider: str) -> None:
    guide = SETUP_GUIDES[provider]
    print(f"\n  App Password Setup — {provider.title()}")
    print("=" * 50)
    for i, step in enumerate(guide["steps"], 1):
        print(f"  {i}. {step}")
    print("=" * 50)

    response = input(f"\nOpen {provider.title()} app password page in browser? [Y/n] ").strip().lower()
    if response not in ("n", "no"):
        webbrowser.open(guide["url"])
        print("Opened in browser.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Run '%(prog)s setup' to get help generating an app password.",
    )
    subparsers = parser.add_subparsers(dest="command")

    setup_parser = subparsers.add_parser(
        "setup",
        help="Guide for generating an app password from your email provider",
    )
    setup_parser.add_argument(
        "setup_provider",
        nargs="?",
        choices=SMTP_SERVERS.keys(),
        default="gmail",
        help="Email provider to set up (default: gmail)",
    )

    send_parser = subparsers.add_parser(
        "send",
        help="Send files from a folder as email attachments",
    )
    send_parser.add_argument(
        "recipient",
        help="Recipient email address",
    )
    send_parser.add_argument(
        "folder",
        nargs="?",
        type=Path,
        default=Path.cwd(),
        help="Folder containing documents (default: current directory)",
    )
    send_parser.add_argument("--sender", required=True, help="Your email address")
    send_parser.add_argument(
        "--subject",
        default=None,
        help="Email subject (default: folder name)",
    )
    send_parser.add_argument(
        "--provider",
        choices=SMTP_SERVERS.keys(),
        default="gmail",
        help="Email provider (default: gmail)",
    )
    send_parser.add_argument(
        "--max-size",
        type=int,
        default=MAX_EMAIL_SIZE_MB,
        help=f"Max email size in MB (default: {MAX_EMAIL_SIZE_MB})",
    )

    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    if args.command == "setup":
        run_setup(args.setup_provider)
        sys.exit(0)

    if args.command != "send":
        print("Usage: send-documents.py {setup,send} ...\n")
        print("  setup  Guide for generating an app password")
        print("  send   Send files from a folder as email attachments")
        print("\nRun with --help for full usage.")
        sys.exit(1)

    folder = args.folder.resolve()

    if not folder.is_dir():
        print(f"Error: {folder} is not a directory")
        sys.exit(1)

    if args.max_size != MAX_EMAIL_SIZE_MB:
        MAX_EMAIL_SIZE_BYTES = args.max_size * 1_024 * 1_024
        MAX_EMAIL_SIZE_MB = args.max_size

    files = sorted(f for f in folder.iterdir() if f.is_file() and not f.name.startswith("."))

    if not files:
        print(f"No files found in {folder}")
        sys.exit(1)

    subject = args.subject or folder.name
    batches = batch_files(files)

    if not batches:
        print("No files small enough to send.")
        sys.exit(1)

    if not preview_and_confirm(files, batches, args.recipient, subject):
        print("Cancelled.")
        sys.exit(0)

    password = getpass.getpass("App password: ")
    send_batches(batches, args.recipient, args.sender, password, args.provider, subject)
