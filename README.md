# Time Tracker MCP Server

An MCP (Model Context Protocol) server for interacting with the Tikalk Time Tracker (https://time.infra.tikalk.dev/).

## Features

- **update_time**: Log hours for a specific date and project
- **get_time_page**: Fetch and view existing time entries for a date

## Installation

1. Clone this repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and configure your credentials:
   ```bash
   cp .env.example .env
   ```

## Configuration

You need to provide authentication credentials via environment variables:

| Variable | Description |
|----------|-------------|
| `TIMETRACKER_PHPSESSID` | Your PHP session ID (from browser cookies: `tt_PHPSESSID`) |
| `TIMETRACKER_LOGIN` | Your login email (URL encoded, e.g., `user%40tikalk.com`) |
| `TIMETRACKER_BASE_URL` | (Optional) Base URL, defaults to `https://time.infra.tikalk.dev` |

### Getting Your Credentials

1. Log in to https://time.infra.tikalk.dev/ in your browser
2. Open Developer Tools (F12)
3. Go to Application > Cookies
4. Copy the values of `tt_PHPSESSID` and `tt_login`

## Usage with Claude Desktop

Add this to your Claude Desktop configuration (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "timetracker": {
      "command": "python",
      "args": ["/path/to/mcp_timetracker/server.py"],
      "env": {
        "TIMETRACKER_PHPSESSID": "your_session_id",
        "TIMETRACKER_LOGIN": "your.email%40tikalk.com"
      }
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
      "cwd": "/path/to/mcp_timetracker",
      "env": {
        "TIMETRACKER_PHPSESSID": "your_session_id",
        "TIMETRACKER_LOGIN": "your.email%40tikalk.com"
      }
    }
  }
}
```

## Tools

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

## Notes

- Session cookies expire periodically; you may need to refresh credentials
- The server uses HTTPS with SSL verification disabled for compatibility
- Form field names may need adjustment based on the actual time tracker form structure
