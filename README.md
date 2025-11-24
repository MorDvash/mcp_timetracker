# Time Tracker MCP Server

An MCP (Model Context Protocol) server for interacting with the Tikalk Time Tracker (https://time.infra.tikalk.dev/).

Built with FastMCP for a clean, decorator-based API.

## Features

- **login**: Authenticate with email and password
- **update_time**: Log hours for a specific date and project
- **get_time_page**: Fetch and view existing time entries for a date

## Installation

1. Clone this repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage with Claude Desktop

Add this to your Claude Desktop configuration (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "timetracker": {
      "command": "python",
      "args": ["/path/to/mcp_timetracker/server.py"]
    }
  }
}
```

## Usage with Claude Code

Add this to your MCP configuration:

```json
{
  "mcpServers": {
    "timetracker": {
      "command": "python",
      "args": ["server.py"],
      "cwd": "/path/to/mcp_timetracker"
    }
  }
}
```

## Tools

### login

Authenticate with the time tracker. **Call this first before using other tools.**

**Parameters:**
- `email` (required): Your email address (e.g., user@tikalk.com)
- `password` (required): Your password

**Example:**
```
Use login with email="user@tikalk.com", password="yourpassword"
```

### update_time

Log work hours for a specific date.

**Parameters:**
- `date` (required): Date in YYYY-MM-DD format
- `project` (required): Project name or ID
- `hours` (required): Number of hours (decimal allowed, e.g., 8.5)
- `description` (optional): Work description
- `client` (optional): Client name or ID

**Example:**
```
Use update_time with date="2025-11-24", project="Internal", hours=8, description="Development work"
```

### get_time_page

Fetch the time tracking page to see existing entries.

**Parameters:**
- `date` (required): Date in YYYY-MM-DD format

## Development

Run the server directly for testing:
```bash
python server.py
```

## Configuration (Optional)

You can optionally pre-configure session credentials via environment variables:

| Variable | Description |
|----------|-------------|
| `TIMETRACKER_PHPSESSID` | Pre-configured PHP session ID |
| `TIMETRACKER_LOGIN` | Pre-configured login email (URL encoded) |
| `TIMETRACKER_BASE_URL` | (Optional) Base URL, defaults to `https://time.infra.tikalk.dev` |

However, it's recommended to use the `login` tool instead for automatic authentication.

## Notes

- Session is stored in memory and will persist for the duration of the MCP server process
- Form field names may need adjustment based on the actual time tracker form structure
