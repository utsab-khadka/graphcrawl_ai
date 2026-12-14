from urllib.parse import urlsplit, urlunsplit


def safe_url(url: str) -> str:

    try:
        split_url = urlsplit(str(url))
    except ValueError as exc:
        return "<invalid-url>"
                         
    url_scheme = split_url.scheme
    netloc = split_url.netloc.rsplit("@", 1)[-1]
    path = split_url.path
    query = ""
    fragment = ""

    return urlunsplit((url_scheme, netloc, path, query, fragment))
