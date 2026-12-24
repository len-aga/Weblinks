Name: harbour-jolla-weblinks
Version: 0.1.0
Release: 5
Summary: Website shortcuts for Sailfish OS
License: LicenseRef-Private
BuildArch: noarch
AutoReqProv: no
Requires: libsailfishapp-launcher
Requires: sailfishsilica-qt5
Requires: sailfish-components-pickers-qt5
Requires: pyotherside-qml-plugin-python3-qt5
Requires: python3-base >= 3.9
Requires: /usr/bin/gio
Requires: /usr/bin/xdg-open

%description
Creates Website shortcuts in the Sailfish application grid.

%install
mkdir -p %{buildroot}
cp -a %{payload}/. %{buildroot}/

%files
/usr/share/icons/hicolor/172x172/apps/harbour-jolla-weblinks.png
/usr/bin/harbour-jolla-weblinks-open
/usr/share/applications/harbour-jolla-weblinks.desktop
/usr/share/harbour-jolla-weblinks
