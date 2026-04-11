"""Tests for transport types and auto-detection."""

from datetime import timedelta
from pathlib import Path

import pytest

from mcp.client.transports import (
    SSETransport,
    StdioTransport,
    StreamableHTTPTransport,
    TransportType,
    infer_transport,
)


class TestStreamableHTTPTransport:
    """Tests for StreamableHTTPTransport configuration."""

    def test_basic_initialization(self) -> None:
        """Test basic transport initialization."""
        transport = StreamableHTTPTransport(url="http://localhost:8000")
        assert transport.url == "http://localhost:8000"
        assert transport.headers is None
        assert transport.timeout == 30
        assert transport.sse_read_timeout == 300
        assert transport.auth is None
        assert transport.terminate_on_close is True

    def test_with_custom_timeout(self) -> None:
        """Test transport with custom timeout."""
        transport = StreamableHTTPTransport(url="http://localhost:8000", timeout=60, sse_read_timeout=120)
        assert transport.timeout == 60
        assert transport.sse_read_timeout == 120

    def test_with_timedelta_timeout(self) -> None:
        """Test transport with timedelta timeout."""
        transport = StreamableHTTPTransport(
            url="http://localhost:8000",
            timeout=timedelta(seconds=45),
            sse_read_timeout=timedelta(minutes=10),
        )
        assert transport.timeout == timedelta(seconds=45)
        assert transport.sse_read_timeout == timedelta(minutes=10)

    def test_with_headers(self) -> None:
        """Test transport with custom headers."""
        headers = {"Authorization": "Bearer token"}
        transport = StreamableHTTPTransport(url="http://localhost:8000", headers=headers)
        assert transport.headers == headers


class TestSSETransport:
    """Tests for SSETransport configuration."""

    def test_basic_initialization(self) -> None:
        """Test basic SSE transport initialization."""
        transport = SSETransport(url="http://localhost:8000/sse")
        assert transport.url == "http://localhost:8000/sse"
        assert transport.headers is None
        assert transport.timeout == 5
        assert transport.sse_read_timeout == 300
        assert transport.auth is None

    def test_with_custom_timeout(self) -> None:
        """Test SSE transport with custom timeout."""
        transport = SSETransport(url="http://localhost:8000/sse", timeout=10)
        assert transport.timeout == 10

    def test_with_headers(self) -> None:
        """Test SSE transport with custom headers."""
        headers = {"X-Custom": "value"}
        transport = SSETransport(url="http://localhost:8000/sse", headers=headers)
        assert transport.headers == headers


class TestStdioTransport:
    """Tests for StdioTransport configuration."""

    def test_basic_initialization(self) -> None:
        """Test basic stdio transport initialization."""
        transport = StdioTransport(command="python")
        assert transport.command == "python"
        assert transport.args == []
        assert transport.env is None
        assert transport.cwd is None
        assert transport.encoding == "utf-8"
        assert transport.encoding_error_handler == "strict"

    def test_with_args(self) -> None:
        """Test stdio transport with command arguments."""
        transport = StdioTransport(command="python", args=["server.py", "--debug"])
        assert transport.command == "python"
        assert transport.args == ["server.py", "--debug"]

    def test_with_env(self) -> None:
        """Test stdio transport with environment variables."""
        env = {"DEBUG": "1", "PYTHONPATH": "/src"}
        transport = StdioTransport(command="python", env=env)
        assert transport.env == env

    def test_with_cwd(self) -> None:
        """Test stdio transport with working directory."""
        cwd = Path("/home/user/project")
        transport = StdioTransport(command="python", cwd=cwd)
        assert transport.cwd == cwd

    def test_with_encoding(self) -> None:
        """Test stdio transport with custom encoding."""
        transport = StdioTransport(command="python", encoding="utf-16", encoding_error_handler="ignore")
        assert transport.encoding == "utf-16"
        assert transport.encoding_error_handler == "ignore"


class TestInferTransport:
    """Tests for transport auto-detection."""

    def test_infer_streamablehttp_from_http_url(self) -> None:
        """Test inferring StreamableHTTP transport from http:// URL."""
        transport = infer_transport(url="http://localhost:8000")
        assert isinstance(transport, StreamableHTTPTransport)
        assert transport.url == "http://localhost:8000"

    def test_infer_streamablehttp_from_https_url(self) -> None:
        """Test inferring StreamableHTTP transport from https:// URL."""
        transport = infer_transport(url="https://example.com/mcp")
        assert isinstance(transport, StreamableHTTPTransport)
        assert transport.url == "https://example.com/mcp"

    def test_infer_sse_from_sse_url(self) -> None:
        """Test inferring SSE transport from sse:// URL."""
        transport = infer_transport(url="sse://localhost:8000/stream")
        assert isinstance(transport, SSETransport)
        # sse:// should be converted to http://
        assert transport.url == "http://localhost:8000/stream"

    def test_infer_stdio_from_command(self) -> None:
        """Test inferring Stdio transport from command."""
        transport = infer_transport(command="python")
        assert isinstance(transport, StdioTransport)
        assert transport.command == "python"

    def test_infer_stdio_with_args(self) -> None:
        """Test inferring Stdio transport with additional arguments."""
        transport = infer_transport(
            command="python",
            args=["server.py", "--port=8000"],
            env={"DEBUG": "1"},
        )
        assert isinstance(transport, StdioTransport)
        assert transport.command == "python"
        assert transport.args == ["server.py", "--port=8000"]
        assert transport.env == {"DEBUG": "1"}

    def test_infer_streamablehttp_with_additional_kwargs(self) -> None:
        """Test inferring StreamableHTTP with additional parameters."""
        transport = infer_transport(
            url="http://localhost:8000",
            headers={"Authorization": "Bearer token"},
            timeout=60,
        )
        assert isinstance(transport, StreamableHTTPTransport)
        assert transport.headers == {"Authorization": "Bearer token"}
        assert transport.timeout == 60

    def test_infer_sse_with_additional_kwargs(self) -> None:
        """Test inferring SSE with additional parameters."""
        transport = infer_transport(
            url="sse://localhost:8000",
            headers={"Custom": "value"},
            timeout=10,
        )
        assert isinstance(transport, SSETransport)
        assert transport.headers == {"Custom": "value"}
        assert transport.timeout == 10

    def test_infer_raises_on_missing_parameters(self) -> None:
        """Test that infer_transport raises when unable to determine transport."""
        with pytest.raises(ValueError) as exc_info:
            infer_transport()
        assert "Cannot infer transport type" in str(exc_info.value)

    def test_infer_raises_on_invalid_parameters(self) -> None:
        """Test that infer_transport raises with only invalid parameters."""
        with pytest.raises(ValueError) as exc_info:
            infer_transport(timeout=30)  # type: ignore
        assert "Cannot infer transport type" in str(exc_info.value)

    def test_url_case_insensitive(self) -> None:
        """Test that URL scheme detection is case-insensitive."""
        transport_http = infer_transport(url="HTTP://localhost:8000")
        assert isinstance(transport_http, StreamableHTTPTransport)

        transport_sse = infer_transport(url="SSE://localhost:8000")
        assert isinstance(transport_sse, SSETransport)


class TestTransportTypeAlias:
    """Tests for TransportType union type."""

    def test_transport_type_accepts_streamablehttp(self) -> None:
        """Test that TransportType accepts StreamableHTTPTransport."""
        transport: TransportType = StreamableHTTPTransport(url="http://localhost:8000")
        assert isinstance(transport, StreamableHTTPTransport)

    def test_transport_type_accepts_sse(self) -> None:
        """Test that TransportType accepts SSETransport."""
        transport: TransportType = SSETransport(url="http://localhost:8000")
        assert isinstance(transport, SSETransport)

    def test_transport_type_accepts_stdio(self) -> None:
        """Test that TransportType accepts StdioTransport."""
        transport: TransportType = StdioTransport(command="python")
        assert isinstance(transport, StdioTransport)
