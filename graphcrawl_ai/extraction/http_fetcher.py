import time
import httpx
import asyncio
import logging

from graphcrawl_ai.exceptions.extraction.html_from_url_exceptions import(
    FetchError,
    InvalidUrl,
    HTTPStatusError,
    ProtocolError,
    ServerProtocolError,
    NetworkError,
    ConnectionFailedError,
    RetryTimeoutError,
    RedirectError
)

from graphcrawl_ai.utils.log_utils import safe_url

logger = logging.getLogger(__name__)


_RETRIABLE_STATUS_CODES = frozenset((408, 500, 502, 503, 504))
_CRAWL_BASE = 1
_CRAWL_EXPONENT = 2
_CRAWL_CAP = 30

async def fetch_html(url: str = "", crawl_timeout: int = 30, crawl_retry: int = 3) -> str:
    """Download the raw HTML content from a given web address.

    This function connects to a website, downloads its layout and text, and returns 
    the raw page content. It includes automatic fallback systems to try loading the 
    webpage again if a timeout occurs or if the connection drops.

    Args:
        url: The link to the website you want to read.
        crawl_timeout: How many seconds to wait for the webpage to load.
        crawl_retry: How many times to try loading the webpage again if it fails.

    Returns:
        The raw text and layout string saved directly from the website.

    Note:
        This function stops and issues specific errors if the link is typed wrong, 
        if the website fails to load, or if all retry attempts are used up.
    """

    max_attempt = 1 + crawl_retry

    headers = {"User-Agent": "GraphCrawl/0.1.0"}
    async with httpx.AsyncClient() as client:   
        for attempt in range(1, max_attempt+1):
            delay = min(_CRAWL_CAP, _CRAWL_BASE * (_CRAWL_EXPONENT ** (attempt-1)))
            try:
                logger.debug(
                    "Attempt to fetch HTML from given URL '%s'. | Attempt = %d",
                    safe_url(url), attempt
                )
                start = time.perf_counter()
                
                response = await client.get(url=url, timeout=crawl_timeout, headers=headers, follow_redirects=True) 
                response.raise_for_status()

                raw_html_data = response.text

                elapsed = time.perf_counter() - start
                logger.debug(
                    "HTML Fetched Successfully from given URL '%s' | Time taken: %.3f sec",
                    safe_url(url), elapsed
                )

                return raw_html_data
            
            except (httpx.InvalidURL, UnicodeEncodeError) as exc:
                raise InvalidUrl(url=safe_url(url)) from exc

            except httpx.ConnectError as exc:
                if attempt == max_attempt:
                    raise ConnectionFailedError(url=safe_url(url)) from exc
                logger.warning(
                    "Attempt %d failed, failed to establish connection for URL '%s'! Retrying with %.3f sec delay...",
                    attempt, safe_url(url), delay
                )
            
            except httpx.HTTPStatusError as exc:
                status_code = exc.response.status_code
                if (attempt == max_attempt) or (status_code not in _RETRIABLE_STATUS_CODES):
                    raise HTTPStatusError(status_code=status_code, url=safe_url(url)) from exc
                logger.warning(
                    "Attempt %d failed, received %d from given URL '%s'! Retrying with %.3f sec delay...",
                    attempt, status_code, safe_url(url), delay
                )

            except httpx.RemoteProtocolError as exc:
                if attempt == max_attempt:
                    raise ServerProtocolError(
                        url=safe_url(url)
                    ) from exc
                logger.warning(
                    "Attempt %d failed, server for %s violated the HTTP protocol! Retrying with %.3f sec delay...",
                    attempt, safe_url(url)
                )
            
            except httpx.UnsupportedProtocol as exc:
                raise ProtocolError(url=safe_url(url)) from exc
            
            except httpx.NetworkError as exc:
                raise NetworkError(err_msg=exc) from exc
            
            except httpx.TimeoutException as exc:
                if attempt==max_attempt:
                    raise RetryTimeoutError(url=safe_url(url), max_attempt=attempt) from exc
                logger.warning(
                    "Attempt %d failed due to timeout on given URL '%s'! Retrying with %.3f sec delay...",
                   attempt, safe_url(url), delay
                )

            except httpx.TooManyRedirects as exc:
                raise RedirectError(
                    f"Too many redirects for '{safe_url(url)}'"
                ) from exc

            except httpx.RequestError as exc:
                raise FetchError(
                    f"Unexpected error occurred during fetching HTML for '{safe_url(url)}'"
                ) from exc

            #Delaying with asyncio.sleep()
            await asyncio.sleep(delay)