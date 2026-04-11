"""
Transport types and utilities for MCP clients.

This module provides structured types for different transport implementations
and an auto-detection function to infer the transport type from configuration.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path
from typing import Any, Literal

import httpx

logger = logging.getLogger(__name__)


@dataclass
class StreamableHTTPTransport:
    """Configuration for StreamableHTTP transport."""

    url: str
    """The endpoint URL."""

    headers: dict[str, str] | None = None
    """Optional headers to include in requests."""

    timeout: float | timedelta = 30
    """HTTP timeout for regular operations. Defaults to 30 seconds."""

    sse_read_timeout: float | timedelta = 300
    """Timeout for SSE read operations. Defaults to 5 minutes."""

    auth: httpx.Auth | None = None
    """Optional HTTPX authentication handler."""

    terminate_on_close: bool = True
    """Whether to terminate the session when the transport closes."""


@dataclass
class SSETransport:
    """Configuration for Server-Sent Events transport."""

    url: str
    """The SSE endpoint URL."""

    headers: dict[str, Any] | None = None
    """Optional headers to include in requests."""

    timeout: float = 5
    """HTTP timeout for regular operations. Defaults to 5 seconds."""

    sse_read_timeout: float = 300
    """Timeout for SSE read operations. Defaults to 5 minutes."""

    auth: httpx.Auth | None = None
    """Optional HTTPX authentication handler."""


@dataclass
class StdioTransport:
    """Configuration for Standard Input/Output transport."""

    command: str
    """The executable to run to start the server."""

    args: list[str] = field(default_factory=lambda: [])
    """Command line arguments to pass to the executable."""

    env: dict[str, str] | None = None
    """
    The environment to use when spawning the process.

    If not specified, the result of get_default_environment() will be used.
    """

    cwd: str | Path | None = None
    """The working directory to use when spawning the process."""

    encoding: str = "utf-8"
    """
    The text encoding used when sending/receiving messages to the server.
    Defaults to utf-8.
    """

    encoding_error_handler: Literal["strict", "ignore", "replace"] = "strict"
    """
    The text encoding error handler.

    See https://docs.python.org/3/library/codecs.html#codec-base-classes for
    more information.
    """


TransportType = StreamableHTTPTransport | SSETransport | StdioTransport


def infer_transport(
    url: str | None = None,
    command: str | None = None,
    **kwargs: Any,
) -> TransportType:
    """
    Infer the transport type from configuration parameters.

    Auto-detects the transport type based on the provided parameters:
    - If a URL starting with http:// or https:// is provided, returns StreamableHTTPTransport
    - If a URL starting with sse:// is provided, returns SSETransport
    - If a command is provided, returns StdioTransport

    Args:
        url: Optional endpoint URL for HTTP-based transports.
        command: Optional command to execute for stdio transport.
        **kwargs: Additional transport-specific keyword arguments.

    Returns:
        The inferred transport configuration object.

    Raises:
        ValueError: If the transport type cannot be determined from the parameters.

    Examples:
        >>> transport = infer_transport(url="http://localhost:8000")
        >>> isinstance(transport, StreamableHTTPTransport)
        True

        >>> transport = infer_transport(command="python", args=["server.py"])
        >>> isinstance(transport, StdioTransport)
        True
    """
    if url:
        url_lower = url.lower()
        if url_lower.startswith("sse://"):
            # Convert sse:// URL to http(s)://
            http_url = url.replace("sse://", "http://", 1)
            logger.debug(f"Detected SSE transport from URL: {url}")
            return SSETransport(url=http_url, **kwargs)
        elif url_lower.startswith("http://") or url_lower.startswith("https://"):
            logger.debug(f"Detected StreamableHTTP transport from URL: {url}")
            return StreamableHTTPTransport(url=url, **kwargs)

    if command:
        logger.debug(f"Detected Stdio transport from command: {command}")
        return StdioTransport(command=command, **kwargs)

    raise ValueError("Cannot infer transport type. Provide either 'url' (for HTTP/SSE) or 'command' (for stdio).")
