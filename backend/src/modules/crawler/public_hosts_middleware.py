from loguru import logger
from scrapy import Request
from scrapy.exceptions import IgnoreRequest

from modules.crawler.crawler_exceptions import CrawlerURLNotAllowedError
from modules.crawler.crawler_utils import check_url


class PublicHostsMiddleware:
    """Drops every request of the crawler that the job start would reject: the
    start URLs, redirects, meta refreshes and image downloads all pass the
    downloader middlewares. A dropped page is not crawled, a dropped image is
    removed from its page. Inline `data:` images fetch nothing and pass."""

    def process_request(self, request: Request) -> None:
        if request.url.startswith("data:"):
            return None
        try:
            check_url(request.url)
        except CrawlerURLNotAllowedError as e:
            logger.warning(f"The crawler dropped a request: {e}")
            raise IgnoreRequest(str(e))
        return None
