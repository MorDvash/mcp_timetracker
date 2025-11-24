#!/usr/bin/env python3
"""
MCP Server for Time Tracker (https://time.infra.tikalk.dev/)

This server provides tools to interact with the Tikalk time tracking system.
Uses FastMCP for a simpler, decorator-based API.
"""

import os
import httpx
from datetime import datetime
from urllib.parse import quote

from mcp.server.fastmcp import FastMCP

# Configuration
BASE_URL = os.getenv("TIMETRACKER_BASE_URL", "https://time.infra.tikalk.dev")

# Create the FastMCP server
mcp = FastMCP("timetracker")

# Session storage (in-memory, will be populated by login)
session = {
    "phpsessid": os.getenv("TIMETRACKER_PHPSESSID", ""),
    "login_email": os.getenv("TIMETRACKER_LOGIN", ""),
    "authenticated": False,
}


def get_cookies() -> str:
    """Build the cookie string for authentication."""
    if not session["phpsessid"] or not session["login_email"]:
        raise ValueError(
            "Not authenticated. Please use the 'login' tool first with your email and password."
        )
    return f"tt_PHPSESSID={session['phpsessid']}; tt_login={session['login_email']}"


def get_headers(referer_path: str = "/time.php") -> dict:
    """Build the headers for the request."""
    headers = {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "accept-language": "en,en-US;q=0.9,he;q=0.8",
        "cache-control": "max-age=0",
        "content-type": "application/x-www-form-urlencoded",
        "origin": BASE_URL,
        "referer": f"{BASE_URL}{referer_path}",
        "sec-ch-ua": '"Google Chrome";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"macOS"',
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "same-origin",
        "sec-fetch-user": "?1",
        "upgrade-insecure-requests": "1",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
    }
    # Only add cookies if authenticated
    if session["phpsessid"] and session["login_email"]:
        headers["Cookie"] = get_cookies()
    return headers


@mcp.tool()
async def login(email: str, password: str) -> str:
    """
    Authenticate with the time tracker using email and password.

    This must be called before using other tools like update_time or get_time_page.
    The session will be stored for subsequent requests.

    Args:
        email: Your email address (e.g., user@tikalk.com)
        password: Your password

    Returns:
        Success or failure message
    """
    url = f"{BASE_URL}/login.php"

    headers = {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "accept-language": "en,en-US;q=0.9,he;q=0.8",
        "cache-control": "max-age=0",
        "content-type": "application/x-www-form-urlencoded",
        "origin": BASE_URL,
        "referer": f"{BASE_URL}/login.php",
        "sec-ch-ua": '"Google Chrome";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"macOS"',
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "same-origin",
        "sec-fetch-user": "?1",
        "upgrade-insecure-requests": "1",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
    }

    # Form data for login
    form_data = {
        "login": email,
        "password": password,
    }

    try:
        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            response = await client.post(
                url,
                headers=headers,
                data=form_data,
                follow_redirects=False,  # Don't follow redirects to capture cookies
            )

            # Extract cookies from response
            cookies = response.cookies

            # Also check Set-Cookie headers
            phpsessid = None
            login_cookie = None

            # Get from cookies jar
            for cookie in cookies.jar:
                if cookie.name == "tt_PHPSESSID":
                    phpsessid = cookie.value
                elif cookie.name == "tt_login":
                    login_cookie = cookie.value

            # If we got a redirect (302) and cookies, login was successful
            if response.status_code in [200, 302] and phpsessid:
                session["phpsessid"] = phpsessid
                session["login_email"] = login_cookie or quote(email, safe="")
                session["authenticated"] = True

                return (
                    f"Successfully logged in!\n"
                    f"  Email: {email}\n"
                    f"  Session ID: {phpsessid[:10]}...\n"
                    f"  Status: Authenticated"
                )
            elif response.status_code in [200, 302]:
                # Try to use the email as login cookie if not provided
                session["login_email"] = quote(email, safe="")

                # Check if there's a session cookie in the response headers
                set_cookie_headers = response.headers.get_list("set-cookie")
                for cookie_header in set_cookie_headers:
                    if "tt_PHPSESSID=" in cookie_header:
                        # Extract session ID from header
                        parts = cookie_header.split(";")[0]
                        if "=" in parts:
                            phpsessid = parts.split("=", 1)[1]
                            session["phpsessid"] = phpsessid
                            session["authenticated"] = True
                    if "tt_login=" in cookie_header:
                        parts = cookie_header.split(";")[0]
                        if "=" in parts:
                            login_cookie = parts.split("=", 1)[1]
                            session["login_email"] = login_cookie

                if session["phpsessid"]:
                    return (
                        f"Successfully logged in!\n"
                        f"  Email: {email}\n"
                        f"  Session ID: {session['phpsessid'][:10]}...\n"
                        f"  Status: Authenticated"
                    )
                else:
                    return (
                        f"Login request completed but no session cookie received.\n"
                        f"  Status code: {response.status_code}\n"
                        f"  Response headers: {dict(response.headers)}\n"
                        f"  This may indicate invalid credentials."
                    )
            else:
                return (
                    f"Login failed.\n"
                    f"  Status code: {response.status_code}\n"
                    f"  Response: {response.text[:500]}"
                )

    except httpx.RequestError as e:
        return f"Request error during login: {str(e)}"


@mcp.tool()
async def update_time(
    date: str,
    project: str,
    hours: float,
    description: str = "",
    client: str = ""
) -> str:
    """
    Update/add a time entry for a specific date in the time tracker.

    Use this tool to log work hours for a project on a specific date.
    You must call 'login' first before using this tool.

    Args:
        date: Date for the time entry in YYYY-MM-DD format (e.g., 2025-11-24)
        project: Project name or ID to log time against
        hours: Number of hours to log (can be decimal, e.g., 8.5)
        description: Description of work performed (optional)
        client: Client name or ID (optional)

    Returns:
        Success or failure message
    """
    if not session["authenticated"] and not session["phpsessid"]:
        return "Not authenticated. Please use the 'login' tool first with your email and password."

    # Validate date format
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return f"Invalid date format: {date}. Please use YYYY-MM-DD format."

    # Build form data
    form_data = {
        "project": project,
        "hours": str(hours),
        "description": description,
    }
    if client:
        form_data["client"] = client

    url = f"{BASE_URL}/time.php?date={date}"

    try:
        async with httpx.AsyncClient(verify=False, timeout=30.0) as http_client:
            response = await http_client.post(
                url,
                headers=get_headers(f"/time.php?date={date}"),
                data=form_data,
                follow_redirects=True,
            )

            if response.status_code == 200:
                return (
                    f"Successfully submitted time entry:\n"
                    f"  Date: {date}\n"
                    f"  Project: {project}\n"
                    f"  Hours: {hours}\n"
                    f"  Description: {description}\n"
                    f"  Response status: {response.status_code}"
                )
            else:
                return (
                    f"Failed to submit time entry. Status: {response.status_code}\n"
                    f"Response: {response.text[:500]}"
                )

    except httpx.RequestError as e:
        return f"Request error: {str(e)}"
    except ValueError as e:
        return f"Configuration error: {str(e)}"


@mcp.tool()
async def get_time_page(date: str) -> str:
    """
    Fetch the time tracking page for a specific date to see current entries.

    Use this to check what time entries already exist for a date before adding new ones.
    You must call 'login' first before using this tool.

    Args:
        date: Date to fetch in YYYY-MM-DD format (e.g., 2025-11-24)

    Returns:
        Page content showing existing time entries
    """
    if not session["authenticated"] and not session["phpsessid"]:
        return "Not authenticated. Please use the 'login' tool first with your email and password."

    # Validate date format
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return f"Invalid date format: {date}. Please use YYYY-MM-DD format."

    url = f"{BASE_URL}/time.php?date={date}"

    try:
        async with httpx.AsyncClient(verify=False, timeout=30.0) as http_client:
            response = await http_client.get(
                url,
                headers=get_headers(f"/time.php?date={date}"),
                follow_redirects=True,
            )

            if response.status_code == 200:
                return (
                    f"Time tracking page for {date}:\n"
                    f"Status: {response.status_code}\n"
                    f"Content length: {len(response.text)} chars\n\n"
                    f"Page content (first 2000 chars):\n{response.text[:2000]}"
                )
            else:
                return f"Failed to fetch time page. Status: {response.status_code}"

    except httpx.RequestError as e:
        return f"Request error: {str(e)}"
    except ValueError as e:
        return f"Configuration error: {str(e)}"


if __name__ == "__main__":
    mcp.run()
