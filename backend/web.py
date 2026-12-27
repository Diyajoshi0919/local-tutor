"""Download a web page and keep only its readable text (for /import)."""
import ipaddress
import socket
from html.parser import HTMLParser
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

MAX_PAGE = 2 * 1024 * 1024


def check_url(url: str) -> None:
    """Only public web addresses, so nobody can use the server to read local ones."""
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError("Link must start with http:// or https://")
    for info in socket.getaddrinfo(parts.hostname, None):
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise ValueError("That address is not a public web page")


class _CheckedRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class _Text(HTMLParser):
    SKIP = {"script", "style", "nav", "footer", "noscript"}

    def __init__(self):
        super().__init__()
        self.parts, self.title, self._skip, self._in_title = [], "", 0, False

    def handle_starttag(self, tag, attrs):
        self._skip += tag in self.SKIP
        self._in_title = tag == "title"

    def handle_endtag(self, tag):
        self._skip -= tag in self.SKIP and self._skip > 0
        self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data.strip()
        elif not self._skip and data.strip():
            self.parts.append(data.strip())


def html_to_text(html: str) -> tuple[str, str]:
    parser = _Text()
    parser.feed(html)
    return parser.title, "\n".join(parser.parts)


def read_page(url: str) -> tuple[str, str]:
    check_url(url)
    request = Request(url, headers={"User-Agent": "LocalTutor"})
    with build_opener(_CheckedRedirect).open(request, timeout=15) as response:
        html = response.read(MAX_PAGE).decode("utf-8", errors="ignore")
    title, text = html_to_text(html)
    return title or urlparse(url).hostname, text
