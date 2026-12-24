"""Manage website shortcuts in the Sailfish application grid."""
from html.parser import HTMLParser
import os
import configparser
import shlex
import shutil
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import uuid4

LEGACY_BROWSERS = {
    "firefox": "harbour-firefox-sailfish.desktop",
    "sailfox": "harbour-sailfox.desktop",
    "sailfish": "sailfish-browser.desktop",
}
DEFAULT_BROWSER = "default"
PREFIX = "harbour-jolla-weblinks-"


DEFAULT_ICON = "/usr/share/icons/hicolor/172x172/apps/harbour-jolla-weblinks.png"
LIMIT = 2 * 1024 * 1024


def data_home():
    return Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share")))


def installed_browsers():
    result = {}
    seen = set()
    roots = [data_home(), *map(Path, os.environ.get(
        "XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":"))]
    for root in roots:
        if not root.is_absolute():
            continue
        applications = root / "applications"
        for path in sorted(applications.rglob("*.desktop")):
            identifier = "-".join(path.relative_to(applications).parts)
            if identifier in seen or not re.fullmatch(r"[a-zA-Z0-9_.-]+[.]desktop", identifier):
                continue
            seen.add(identifier)
            desktop = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                desktop.read_string(path.read_text(encoding="utf-8"))
                entry = desktop["Desktop Entry"]
                if entry.get("Type") != "Application" or entry.getboolean("Hidden", False):
                    continue
                categories = entry.get("Categories", "").split(";")
                schemes = entry.get("MimeType", "").split(";")
                if "WebBrowser" not in categories and not {"x-scheme-handler/http", "x-scheme-handler/https"}.intersection(schemes):
                    continue
                command = shlex.split(entry.get("Exec", ""))
                if not command or not shutil.which(entry.get("TryExec") or command[0]):
                    continue
                result[identifier] = (entry["Name"], path)
            except (OSError, UnicodeError, configparser.Error, ValueError, KeyError):
                continue
    return result


def browsers():
    return [{"id": DEFAULT_BROWSER, "name": "Systemstandard"}] + [
        {"id": key, "name": label}
        for key, (label, _) in sorted(installed_browsers().items(), key=lambda row: row[1][0].casefold())
    ]


def shortcuts():
    rows = []
    for entry in (data_home() / "applications").glob(PREFIX + "*.desktop"):
        identifier = entry.stem[len(PREFIX):]
        if not re.fullmatch(r"[a-f0-9]{32}", identifier):
            continue
        try:
            fields = dict(line.split("=", 1) for line in entry.read_text(encoding="utf-8").splitlines() if "=" in line)
            rows.append({"id": identifier, "name": fields["Name"].replace("\\\\", "\\"),
                         "address": fields["X-Jolla-Weblink"], "icon": fields.get("Icon", DEFAULT_ICON),
                         "browser": fields.get("X-Jolla-Weblink-Browser", "firefox")})
            row = rows[-1]
            row["browser"] = LEGACY_BROWSERS.get(row["browser"], row["browser"])
        except (OSError, ValueError, KeyError):
            continue
    return sorted(rows, key=lambda row: row["name"].casefold())


def web_address(address):
    address = address.strip()
    if not re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*://", address):
        address = "https://" + address
    url = urlsplit(address)
    if (url.scheme not in ("http", "https") or not url.hostname or url.username is not None
                or any(char.isspace() or ord(char) < 32 or ord(char) == 127 or char == "\\" for char in address)):
        raise ValueError
    url.port
    return address


class IconLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.icons = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "link" and values.get("href") and "icon" in (values.get("rel") or "").lower().split():
            self.icons.append(values["href"])


class WebRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme not in ("http", "https"):
            raise ValueError("Invalid redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(url):
    opener = build_opener(WebRedirect())
    with opener.open(Request(web_address(url), headers={"User-Agent": "Weblinks/0.1"}), timeout=5) as response:
        return response.geturl(), response.read(LIMIT + 1)


def image_extension(data):
    if len(data) <= LIMIT:
        for magic, extension in ((b"\x89PNG\r\n\x1a\n", "png"), (b"\xff\xd8\xff", "jpg"),
                                 (b"\x00\x00\x01\x00", "ico")):
            if data.startswith(magic):
                return extension
    raise ValueError("Invalid image")


def website_icon(address):
    base, page = address, b""
    try:
        base, page = download(address)
    except (OSError, ValueError):
        pass
    parser = IconLinks()
    parser.feed(page.decode("utf-8", errors="replace"))
    for link in parser.icons[:3] + ["/favicon.ico"]:
        try:
            candidate = urljoin(base, link)
            if urlsplit(candidate).scheme not in ("http", "https"):
                continue
            _, data = download(candidate)
            return data, image_extension(data)
        except (OSError, ValueError):
            continue
    raise ValueError("No favicon")


def create(name, address, identifier="", mode="keep", image="", browser=""):
    name = name.strip()
    if not name or len(name) > 80 or any(ord(char) < 32 or ord(char) == 127 for char in name):
        return {"error": "Gib einen Namen mit höchstens 80 Zeichen ein."}
    try:
        address = web_address(address)
    except ValueError:
        return {"error": "Gib eine gültige HTTP- oder HTTPS-Adresse ein."}

    applications = data_home() / "applications"
    previous = None
    if identifier:
        previous = next((row for row in shortcuts() if row["id"] == identifier), None)
        if not previous:
            return {"error": "Der Weblink wurde nicht gefunden."}
    else:
        identifier = uuid4().hex
    browser = browser or (previous["browser"] if previous else DEFAULT_BROWSER)
    browser = LEGACY_BROWSERS.get(browser, browser)
    if browser != DEFAULT_BROWSER and browser not in installed_browsers():
        return {"error": "Der gewählte Browser ist nicht verfügbar."}
    icon = previous["icon"] if previous and mode == "keep" else DEFAULT_ICON
    new_icon = None
    if mode in ("website", "file"):
        try:
            if mode == "website":
                data, extension = website_icon(address)
            else:
                path = Path(unquote(urlsplit(image).path) if image.startswith("file:") else image)
                with path.open("rb") as stream:
                    data = stream.read(LIMIT + 1)
                extension = image_extension(data)
            directory = data_home() / "harbour-jolla-weblinks" / "icons"
            directory.mkdir(parents=True, exist_ok=True)
            new_icon = directory / (identifier + "-" + uuid4().hex + "." + extension)
            new_icon.write_bytes(data)
            icon = str(new_icon)
        except (OSError, ValueError):
            if new_icon:
                new_icon.unlink(missing_ok=True)
            return {"error": "Kein verwendbares Symbol gefunden. Wähle PNG, JPEG, ICO oder das Standardsymbol."}
    filename = applications / (PREFIX + identifier + ".desktop")
    # Keep user text out of Exec. The URL is carried in a separate desktop entry key.
    name = name.replace("\\", "\\\\")
    content = (f"[Desktop Entry]\nType=Application\nName={name}\n"
               f"Exec=/usr/bin/harbour-jolla-weblinks-open {identifier}\n"
               f"Icon={icon}\nTerminal=false\nX-Nemo-Single-Instance=no\n"
               f"X-Jolla-Weblink={address}\nX-Jolla-Weblink-Browser={browser}\n\n[X-Sailjail]\nSandboxing=Disabled\n")
    try:
        applications.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=applications, delete=False) as stream:
            temporary = Path(stream.name)
            try:
                stream.write(content)
                stream.close()
                temporary.chmod(0o644)
                temporary.replace(filename)
            finally:
                temporary.unlink(missing_ok=True)
    except OSError:
        if new_icon:
            new_icon.unlink(missing_ok=True)
        return {"error": "Das Symbol konnte nicht gespeichert werden."}
    if previous and previous["icon"] != icon:
        old_icon = Path(previous["icon"])
        if old_icon.parent == data_home() / "harbour-jolla-weblinks" / "icons" and old_icon.name.startswith(identifier + "-"):
            try:
                old_icon.unlink(missing_ok=True)
            except OSError:
                pass
    return {"ok": True}


def open_shortcut(identifier):
    if not re.fullmatch(r"[a-f0-9]{32}", identifier):
        raise SystemExit("Ungültige Verknüpfung.")
    applications = data_home() / "applications"
    entry = applications / (PREFIX + identifier + ".desktop")
    fields = dict(line.split("=", 1) for line in entry.read_text(encoding="utf-8").splitlines() if "=" in line)
    address = fields.get("X-Jolla-Weblink", "")
    if not address.startswith(("http://", "https://")):
        raise SystemExit("Webadresse fehlt.")
    try:
        address = web_address(address)
    except ValueError:
        raise SystemExit("Ungültige Webadresse.") from None
    browser = fields.get("X-Jolla-Weblink-Browser", "firefox")
    browser = LEGACY_BROWSERS.get(browser, browser)
    if browser == DEFAULT_BROWSER:
        os.execv("/usr/bin/xdg-open", ["xdg-open", address])
    selected = installed_browsers().get(browser)
    if selected is None:
        raise SystemExit("Der gewählte Browser ist nicht verfügbar.")
    os.execv("/usr/bin/gio", ["gio", "launch", str(selected[1]), address])


if __name__ == "__main__":
    open_shortcut(sys.argv[1])
