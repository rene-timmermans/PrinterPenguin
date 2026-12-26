Name:           printpenguin
Version:        %{pp_version}
Release:        1%{?dist}
Summary:        Network printer status, ink and toner levels and alerts
License:        GPL-3.0-or-later
URL:            https://github.com/rene-timmermans/PrintPenguin
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch
Requires:       python3 >= 3.11
Requires:       python3-pyside6 >= 6.6
Requires:       qt6-qtbase-gui
Requires:       iproute
Requires:       xdg-utils
Recommends:     qt6-qtwayland
Recommends:     cups-client
Recommends:     polkit
# The package was called printerpenguin before 0.7.0.
Provides:       printerpenguin = %{version}-%{release}
Obsoletes:      printerpenguin < 0.7.0
%global __brp_python_bytecompile %{nil}

%description
Discover local printers via Bonjour, SNMP and IPP. Inspect consumables
and errors, open the printer web interface or export the list to CSV.
The desktop interface is available in Dutch and English.

%prep
%setup -q

%install
sh packaging/stage.sh "%{buildroot}"

%files
%{_bindir}/printpenguin
%{_datadir}/printpenguin/
%{_datadir}/applications/PrintPenguin.desktop
%{_datadir}/icons/hicolor/*/apps/com.infodatek.printpenguin.png
%{_docdir}/printpenguin/
%license %{_datadir}/licenses/printpenguin/
