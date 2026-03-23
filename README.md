# Scripts

A collection of useful utility scripts.

---

## send-documents.py

Send all files from a folder as email attachments, automatically batching them into multiple emails if they exceed the size limit (default 25MB).

### What it does

- Scans a folder for files and attaches them to one or more emails
- Automatically splits files into batches that fit within the email size limit
- Skips files that exceed the size limit individually
- Shows a preview of what will be sent and asks for confirmation before sending
- Supports Gmail, Outlook, and Yahoo via SMTP with app passwords
- Includes a guided setup command to help you generate an app password

### Prerequisites

- Python 3.10+
- An app password from your email provider (not your regular login password)

### Usage

#### 1. Generate an app password

Run the setup command to get step-by-step instructions for your email provider:

```bash
# Gmail (default)
python send-documents.py setup

# Outlook
python send-documents.py setup outlook

# Yahoo
python send-documents.py setup yahoo
```

This prints the steps and optionally opens the app password page in your browser.

#### 2. Send files

```bash
python send-documents.py send recipient@example.com /path/to/folder --sender you@gmail.com
```

This will:

1. Scan `/path/to/folder` for all non-hidden files
2. Group them into batches that fit under the 25MB limit
3. Show a summary with file names, sizes, and batch breakdown
4. Ask for confirmation (`y/N`)
5. Prompt for your app password (hidden input)
6. Send the email(s)

#### Options

| Flag | Description | Default |
|------|-------------|---------|
| `--sender` | Your email address (required) | — |
| `--provider` | Email provider (`gmail`, `outlook`, `yahoo`) | `gmail` |
| `--subject` | Email subject line | Folder name |
| `--max-size` | Max email size in MB | `25` |

If no folder is specified, the current directory is used.

#### Examples

```bash
# Send all files in ~/invoices via Gmail
python send-documents.py send boss@company.com ~/invoices --sender me@gmail.com

# Send with a custom subject via Outlook
python send-documents.py send client@co.com ./docs --sender me@outlook.com --provider outlook --subject "Project files"

# Use a 10MB limit instead of 25MB
python send-documents.py send someone@example.com ./photos --sender me@gmail.com --max-size 10
```
