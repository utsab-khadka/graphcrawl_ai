import time
import httpx
import logging

from graphcrawl_ai.exceptions.extraction.html_from_url_exceptions import(
    InvalidUrl,
    HTTPStatusError,
    ProtocolError,
    NetworkError,
    RetryTimeoutError
)

from graphcrawl_ai.utils.log_utils import safe_url

logger = logging.getLogger(__name__)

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

    headers = {"User-Agent": "GraphCrawl/0.1.0"}
    async with httpx.AsyncClient() as client:   
        for attempt in range(1, crawl_retry+1):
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
            
            except httpx.HTTPStatusError as exc:
                status_code = exc.response.status_code
                if 500 <= status_code < 600:
                    if attempt==crawl_retry:
                        raise HTTPStatusError(status_code=status_code, url=safe_url(url)) from exc
                else:
                    raise HTTPStatusError(status_code=status_code, url=safe_url(url)) from exc
                logger.warning(
                    "Attempt %d/%d, received %d from given URL '%s'! Retrying...",
                    attempt, crawl_retry, status_code, safe_url(url)
                )
                    
            except httpx.UnsupportedProtocol as exc:
                raise ProtocolError(url=safe_url(url)) from exc
            
            except httpx.NetworkError as exc:
                raise NetworkError(err_msg=exc) from exc
            
            except httpx.TimeoutException as exc:
                if attempt==crawl_retry:
                    raise RetryTimeoutError(url=safe_url(url), attempt=attempt, max_retry=crawl_retry) from exc
                logger.warning(
                    "Attempt %d/%d failed due to timeout on given URL '%s'! Retrying...",
                   attempt, crawl_retry, safe_url(url)
                )