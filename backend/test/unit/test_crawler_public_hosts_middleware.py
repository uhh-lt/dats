"""Unit tests for `PublicHostsMiddleware`: the crawler drops every request the
job start would reject, also the ones it makes on its own (redirects, meta
refreshes, image downloads). Scrapy's own middlewares and the image pipeline
build these requests here without network; that each of them then passes the
downloader middlewares (Scrapy's engine sends spider requests, followed
redirects and image downloads through `Downloader.fetch`) is not run here."""

from pathlib import Path

import pytest
from scrapy import Request
from scrapy.core.downloader.middleware import DownloaderMiddlewareManager
from scrapy.crawler import Crawler
from scrapy.downloadermiddlewares.redirect import (
    MetaRefreshMiddleware,
    RedirectMiddleware,
)
from scrapy.exceptions import IgnoreRequest
from scrapy.http import HtmlResponse, Response
from scrapy.utils.test import get_crawler

from modules.crawler.crawled_item import CrawledItem
from modules.crawler.crawler_settings import get_settings
from modules.crawler.pipelines.custom_images_download_pipeline import (
    CustomImagesDownloadPipeline,
)
from modules.crawler.public_hosts_middleware import PublicHostsMiddleware
from modules.crawler.spiders.list_of_urls_spider import ListOfURLSSpider

PAGE = "https://news.example/article"


@pytest.fixture(scope="function")
def crawler(tmp_path: Path) -> Crawler:
    """A crawler with the settings of the crawler script."""
    return get_crawler(ListOfURLSSpider, settings_dict=get_settings(tmp_path))


def _passes(request: Request) -> bool:
    """Whether the middleware lets the request through to the download."""
    try:
        PublicHostsMiddleware().process_request(request)
    except IgnoreRequest:
        return False
    return True


def test_the_crawler_checks_requests_before_every_other_downloader_middleware(
    crawler: Crawler,
):
    """The middleware is the first of the downloader middlewares of the crawler,
    so no other middleware sends or answers a request before it is checked."""
    manager = DownloaderMiddlewareManager.from_crawler(crawler)

    assert isinstance(manager.middlewares[0], PublicHostsMiddleware)


@pytest.mark.parametrize(
    "url,passes",
    [
        # public pages
        pytest.param(PAGE, True, id="public-name"),
        pytest.param("http://93.184.215.14/", True, id="public-ipv4"),
        # an inline image fetches nothing
        pytest.param("data:image/png;base64,iVBORw0KGgo=", True, id="data"),
        # what the job start rejects
        pytest.param("file:///etc/passwd", False, id="file"),
        pytest.param("http://169.254.169.254/", False, id="link-local"),
        pytest.param("http://localhost/", False, id="localhost"),
        pytest.param("https://intranet.example/", False, id="private-name"),
        pytest.param("http://unknown.example/", False, id="unresolvable"),
    ],
)
def test_the_middleware_drops_the_urls_the_job_start_rejects(
    crawler_hosts: None, url: str, passes: bool
):
    """The middleware runs the check of the job start on a request."""
    assert _passes(Request(url)) == passes


@pytest.mark.parametrize(
    "location,passes",
    [
        # http to https of the same page
        pytest.param(PAGE, True, id="to-https"),
        # another public host
        pytest.param("http://93.184.215.14/moved", True, id="to-public"),
        # a private address
        pytest.param("http://10.0.0.5/admin", False, id="to-private"),
        # a name of a private address
        pytest.param("http://intranet.example/", False, id="to-private-name"),
    ],
)
def test_a_redirect_is_fetched_only_to_a_public_host(
    crawler: Crawler, crawler_hosts: None, location: str, passes: bool
):
    """The request of a redirect (302) of a public page passes the middleware
    only if it goes to a public host."""
    request = Request("http://news.example/article")
    response = Response(
        request.url, status=302, headers={"Location": location}, request=request
    )

    redirected = RedirectMiddleware.from_crawler(crawler).process_response(
        request, response
    )

    assert isinstance(redirected, Request)
    assert redirected.url == location
    assert _passes(redirected) == passes


@pytest.mark.parametrize(
    "location,passes",
    [
        # another public host
        pytest.param("http://93.184.215.14/moved", True, id="to-public"),
        # a private address
        pytest.param("http://10.0.0.5/admin", False, id="to-private"),
    ],
)
def test_a_meta_refresh_is_fetched_only_to_a_public_host(
    crawler: Crawler, crawler_hosts: None, location: str, passes: bool
):
    """The request of a meta refresh of a public page passes the middleware only
    if it goes to a public host."""
    request = Request(PAGE)
    body = f'<html><head><meta http-equiv="refresh" content="0;url={location}">'
    response = HtmlResponse(
        PAGE, body=f"{body}</head></html>".encode(), request=request
    )

    refreshed = MetaRefreshMiddleware.from_crawler(crawler).process_response(
        request, response
    )

    assert isinstance(refreshed, Request)
    assert refreshed.url == location
    assert _passes(refreshed) == passes


def test_only_images_of_public_hosts_are_downloaded(
    crawler: Crawler, crawler_hosts: None
):
    """Of the image requests the image pipeline makes for the `<img src>` of a
    crawled page, only the one of a public host passes the middleware."""
    public = "https://news.example/photo.jpg"
    private = "http://10.0.0.5/photo.jpg"
    local = "file:///var/lib/photo.jpg"
    item = CrawledItem(image_urls=[public, private, local])
    pipeline = CustomImagesDownloadPipeline.from_crawler(crawler)

    requests = pipeline.get_media_requests(item, info=None)  # type: ignore[arg-type]

    assert {request.url: _passes(request) for request in requests} == {
        public: True,
        private: False,
        local: False,
    }
