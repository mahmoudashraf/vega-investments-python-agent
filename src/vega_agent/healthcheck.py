"""A dependency-free health command usable by the image and hosting platform."""

from urllib.request import urlopen


def main() -> None:
    with urlopen("http://127.0.0.1:8080/health", timeout=2) as response:
        if response.status != 200:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
