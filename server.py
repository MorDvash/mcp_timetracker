#!/usr/bin/env python3
"""
MCP Server for Time Tracker (https://time.infra.tikalk.dev/)

This server provides tools to interact with the Tikalk time tracking system.
"""

import os
import httpx
from datetime import datetime
from typing import Optional
from urllib.parse import urlencode

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Configuration - can be set via environment variables
BASE_URL = os.getenv("TIMETRACKER_BASE_URL", "https://time.infra.tikalk.dev")
PHPSESSID = os.getenv("TIMETRACKER_PHPSESSID", "")
LOGIN_EMAIL = os.getenv("TIMETRACKER_LOGIN", "")

# Create the MCP server
server = Server("timetracker")


def get_cookies() -> str:
    """Build the cookie string for authentication."""
    if not PHPSESSID or not LOGIN_EMAIL:
        raise ValueError(
            "Missing authentication credentials. "
            "Please set TIMETRACKER_PHPSESSID and TIMETRACKER_LOGIN environment variables."
        )
    return f"tt_PHPSESSID={PHPSESSID}; tt_login={LOGIN_EMAIL}"


def get_headers(referer_date: str) -> dict:
    """Build the headers for the request."""
    return {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "accept-language": "en,en-US;q=0.9,he;q=0.8",
        "cache-control": "max-age=0",
        "content-type": "application/x-www-form-urlencoded",
        "origin": BASE_URL,
        "referer": f"{BASE_URL}/time.php?date={referer_date}",
        "sec-ch-ua": '"Google Chrome";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"macOS"',
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "same-origin",
        "sec-fetch-user": "?1",
        "upgrade-insecure-requests": "1",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Cookie": get_cookies(),
    }


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available tools for time tracking."""
    return [
        Tool(
            name="update_time",
            description="""Update/add a time entry for a specific date in the time tracker.

Use this tool to log work hours for a project on a specific date.
The date should be in YYYY-MM-DD format.
Hours can be decimal (e.g., 8.5 for 8 hours and 30 minutes).

Common projects include internal work, client projects, etc.
The form data parameters depend on the specific time tracker configuration.""",
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "Date for the time entry in YYYY-MM-DD format (e.g., 2025-11-24)",
                    },
                    "project": {
                        "type": "string",
                        "description": "Project name or ID to log time against",
                    },
                    "hours": {
                        "type": "number",
                        "description": "Number of hours to log (can be decimal, e.g., 8.5)",
                    },
                    "description": {
                        "type": "string",
                        "description": "Description of work performed (optional)",
                        "default": "",
                    },
                    "client": {
                        "type": "string",
                        "description": "Client name or ID (optional, depends on time tracker config)",
                        "default": "",
                    },
                },
                "required": ["date", "project", "hours"],
            },
        ),
        Tool(
            name="get_time_page",
            description="""Fetch the time tracking page for a specific date to see current entries.

Use this to check what time entries already exist for a date before adding new ones.""",
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "Date to fetch in YYYY-MM-DD format (e.g., 2025-11-24)",
                    },
                },
                "required": ["date"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle tool calls."""

    if name == "update_time":
        return await handle_update_time(arguments)
    elif name == "get_time_page":
        return await handle_get_time_page(arguments)
    else:
        return [TextContent(type="text", text=f"Unknown tool: {name}")]


async def handle_update_time(arguments: dict) -> list[TextContent]:
    """Handle the update_time tool call."""
    date = arguments.get("date")
    project = arguments.get("project")
    hours = arguments.get("hours")
    description = arguments.get("description", "")
    client = arguments.get("client", "")

    # Validate date format
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return [TextContent(
            type="text",
            text=f"Invalid date format: {date}. Please use YYYY-MM-DD format."
        )]

    # Build form data - adjust field names based on actual form requirements
    form_data = {
        "project": project,
        "hours": str(hours),
        "description": description,
    }
    if client:
        form_data["client"] = client

    url = f"{BASE_URL}/time.php?date={date}"

    try:
        async with httpx.AsyncClient(verify=False, timeout=30.0) as client_http:
            response = await client_http.post(
                url,
                headers=get_headers(date),
                data=form_data,
                follow_redirects=True,
            )

            if response.status_code == 200:
                return [TextContent(
                    type="text",
                    text=f"Successfully submitted time entry:\n"
                         f"  Date: {date}\n"
                         f"  Project: {project}\n"
                         f"  Hours: {hours}\n"
                         f"  Description: {description}\n"
                         f"  Response status: {response.status_code}"
                )]
            else:
                return [TextContent(
                    type="text",
                    text=f"Failed to submit time entry. Status: {response.status_code}\n"
                         f"Response: {response.text[:500]}"
                )]

    except httpx.RequestError as e:
        return [TextContent(
            type="text",
            text=f"Request error: {str(e)}"
        )]
    except ValueError as e:
        return [TextContent(
            type="text",
            text=f"Configuration error: {str(e)}"
        )]


async def handle_get_time_page(arguments: dict) -> list[TextContent]:
    """Handle the get_time_page tool call."""
    date = arguments.get("date")

    # Validate date format
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return [TextContent(
            type="text",
            text=f"Invalid date format: {date}. Please use YYYY-MM-DD format."
        )]

    url = f"{BASE_URL}/time.php?date={date}"

    try:
        async with httpx.AsyncClient(verify=False, timeout=30.0) as client_http:
            response = await client_http.get(
                url,
                headers=get_headers(date),
                follow_redirects=True,
            )

            if response.status_code == 200:
                # Return a summary of the page content
                return [TextContent(
                    type="text",
                    text=f"Time tracking page for {date}:\n"
                         f"Status: {response.status_code}\n"
                         f"Content length: {len(response.text)} chars\n\n"
                         f"Page content (first 2000 chars):\n{response.text[:2000]}"
                )]
            else:
                return [TextContent(
                    type="text",
                    text=f"Failed to fetch time page. Status: {response.status_code}"
                )]

    except httpx.RequestError as e:
        return [TextContent(
            type="text",
            text=f"Request error: {str(e)}"
        )]
    except ValueError as e:
        return [TextContent(
            type="text",
            text=f"Configuration error: {str(e)}"
        )]


async def main():
    """Run the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
