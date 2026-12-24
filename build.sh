#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
payload="$work/payload"
app="$payload/usr/share/harbour-jolla-weblinks"
mkdir -p "$app/qml" "$app/python" "$payload/usr/share/applications" "$payload/usr/bin" dist
cp qml/*.qml "$app/qml/"
cp python/*.py "$app/python/"
cp harbour-jolla-weblinks.desktop "$payload/usr/share/applications/"
mkdir -p "$payload/usr/share/icons/hicolor/172x172/apps"
cp weblinks.png "$payload/usr/share/icons/hicolor/172x172/apps/harbour-jolla-weblinks.png"
cat > "$payload/usr/bin/harbour-jolla-weblinks-open" <<'SCRIPT'
#!/bin/sh
exec /usr/bin/python3 /usr/share/harbour-jolla-weblinks/python/weblinks.py "$@"
SCRIPT
chmod 755 "$payload/usr/bin/harbour-jolla-weblinks-open"
if ! command -v rpmbuild >/dev/null; then
    tools="$HOME/.cache/sailupp-plus/rpm-tools"
    export RPM_CONFIGDIR="$tools/usr/lib/rpm"
    export LD_LIBRARY_PATH="$tools/usr/lib/x86_64-linux-gnu"
    export PATH="$tools/usr/bin:$PATH"
fi
rpmbuild -bb --define "_topdir $work" --define "payload $payload" --define '__os_install_post %{nil}' --define '_binary_payload w3.gzdio' harbour-jolla-weblinks.spec
cp "$work"/RPMS/noarch/*.rpm dist/
