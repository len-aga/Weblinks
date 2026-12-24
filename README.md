# Weblinks

Create website shortcuts in the Sailfish OS app grid. Give each shortcut a name, choose its icon and select the browser that opens it. Tap an existing shortcut inside Weblinks to edit it.

Weblinks lists installed apps that declare themselves as web browsers or HTTP(S) handlers. New shortcuts default to the system browser. Existing shortcuts keep their assigned browser.

For the icon, use the Weblinks symbol, fetch the website favicon or select a local PNG, JPEG or ICO image.

## Install

Download the RPM from [GitHub Releases](https://github.com/len-aga/Weblinks/releases) and open it on your Sailfish OS device. With Developer Mode enabled, you can also install it from a terminal:

```sh
sha256sum -c SHA256SUMS
devel-su rpm -Uvh harbour-jolla-weblinks-0.1.0-5.noarch.rpm
```

Open **Weblinks** in the app grid. The package ID is `harbour-jolla-weblinks`. Upgrades keep your existing shortcuts.

## Build

Run `./build.sh` with RPM build tools installed. The resulting package is placed in `dist/`.
