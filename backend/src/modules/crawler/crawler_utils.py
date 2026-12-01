import ipaddress
import re
import socket
import unicodedata
from urllib.parse import urlsplit

from modules.crawler.crawler_exceptions import CrawlerURLNotAllowedError


def slugify(input_str: str, allow_unicode: bool = False):
    """
    Convert to ASCII if 'allow_unicode' is False. Convert spaces or repeated
    dashes to single dashes. Remove characters that aren't alphanumerics,
    underscores, or hyphens. Convert to lowercase. Also strip leading and
    trailing whitespace, dashes, and underscores.
    """
    input_str = str(input_str)
    if allow_unicode:
        input_str = unicodedata.normalize("NFKC", input_str)
    else:
        input_str = (
            unicodedata.normalize("NFKD", input_str)
            .encode("ascii", "ignore")
            .decode("ascii")
        )
    input_str = re.sub(r"[^\w\s-]", "", input_str.lower())
    return re.sub(r"[-\s]+", "-", input_str).strip("-_")


def check_url(url: str) -> None:
    """Raises unless the crawler may fetch the URL: http(s), and its host is
    resolved now to public addresses only. A name that resolves differently
    when the crawler fetches it is not covered."""
    try:
        parts = urlsplit(url)
        host = parts.hostname
    except ValueError:
        raise CrawlerURLNotAllowedError(url, "it is no valid URL")
    if parts.scheme not in ("http", "https"):
        raise CrawlerURLNotAllowedError(url, "its scheme is not http or https")
    if not host:
        raise CrawlerURLNotAllowedError(url, "it has no host")
    try:
        addresses = {info[4][0] for info in socket.getaddrinfo(host, None)}
    except (socket.gaierror, UnicodeError):
        raise CrawlerURLNotAllowedError(url, "its host cannot be resolved")
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if not ip.is_global or ip.is_multicast:
            raise CrawlerURLNotAllowedError(
                url, "its host is or resolves to a non-public address"
            )
