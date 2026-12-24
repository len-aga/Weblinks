import QtQuick 2.6
import Sailfish.Silica 1.0
import Sailfish.Pickers 1.0
import io.thp.pyotherside 1.5

ApplicationWindow {
    Python {
        id: backend
        property bool ready: false
        property var links: []
        property var browsers: []
        function refresh() {
            call("weblinks.shortcuts", [], function(rows) { links = rows || [] })
        }
        Component.onCompleted: {
            addImportPath(Qt.resolvedUrl("../python"))
            importModule("weblinks", function() { call("weblinks.browsers", [], function(rows) { browsers = rows || []; ready = true; refresh() }) })
        }
    }

    initialPage: Component {
        Page {
            id: page
            property string message: ""
            property bool saving: false
            property string selectedId: ""
            property string iconPath: ""
            property string selectedImage: ""
            Component {
                id: picker
                ImagePickerPage {
                    onSelectedContentPropertiesChanged: if (selectedContentProperties.filePath)
                        page.selectedImage = selectedContentProperties.filePath
                }
            }

            function clear() {
                selectedId = ""
                titleField.text = ""
                address.text = ""
                iconPath = ""
                selectedImage = ""
                icons.currentIndex = 0
                browserChoice.currentIndex = 0
            }
            SilicaFlickable {
                anchors.fill: parent
                contentHeight: form.height + Theme.paddingLarge
                Column {
                    id: form
                    width: parent.width
                    spacing: Theme.paddingMedium
                    PageHeader { title: "Weblinks" }
                    TextField { id: titleField; width: parent.width; label: "Name"; placeholderText: label; maximumLength: 80 }
                    TextField {
                        id: address
                        width: parent.width
                        label: "Internetadresse"
                        placeholderText: "https://example.org"
                        inputMethodHints: Qt.ImhUrlCharactersOnly | Qt.ImhNoAutoUppercase
                    }
                    ComboBox {
                        id: browserChoice
                        label: "Browser"
                        menu: ContextMenu {
                            Repeater {
                                model: backend.browsers
                                MenuItem { text: modelData.name }
                            }
                        }
                    }
                    ComboBox {
                        id: icons
                        label: "Symbol"
                        menu: ContextMenu {
                            MenuItem { text: page.selectedId ? "Beibehalten" : "Standardsymbol" }
                            MenuItem { text: "Webseiten-Icon" }
                            MenuItem { text: "Eigenes Bild" }
                            MenuItem { text: "Standardsymbol"; visible: !!page.selectedId }
                        }
                    }
                    Button {
                        visible: icons.currentIndex === 2
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: "Bild auswählen"
                        onClicked: pageStack.push(picker)
                    }
                    Image {
                        anchors.horizontalCenter: parent.horizontalCenter
                        visible: source.toString() !== ""
                        width: visible ? Theme.itemSizeSmall : 0
                        height: width
                        fillMode: Image.PreserveAspectFit
                        source: icons.currentIndex === 2 ? page.selectedImage
                              : icons.currentIndex === 0 ? page.iconPath : ""
                    }
                    Button {
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: page.selectedId ? "Änderungen speichern" : "Symbol erstellen"
                        enabled: backend.ready && !page.saving && !!titleField.text.trim() && !!address.text.trim()
                                 && browserChoice.currentIndex >= 0 && browserChoice.currentIndex < backend.browsers.length
                                 && (icons.currentIndex !== 2 || !!page.selectedImage)
                        onClicked: {
                            page.saving = true
                            var editing = !!page.selectedId
                            var mode = ["keep", "website", "file", "default"][icons.currentIndex]
                            backend.call("weblinks.create", [titleField.text, address.text, page.selectedId,
                                                            mode, page.selectedImage, backend.browsers[browserChoice.currentIndex].id], function(result) {
                                page.saving = false
                                page.message = result && result.ok ? (editing ? "Weblink aktualisiert." : "Symbol im App-Menü erstellt.")
                                             : result ? result.error : "Keine Antwort beim Speichern."
                                if (result && result.ok) {
                                    page.clear()
                                    backend.refresh()
                                }
                            })
                        }
                    }
                    Label {
                        x: Theme.horizontalPageMargin
                        width: parent.width - 2 * x
                        wrapMode: Text.Wrap
                        visible: text !== ""
                        text: page.message
                    }
                    Button {
                        visible: !!page.selectedId
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: "Neuer Weblink"
                        onClicked: page.clear()
                    }
                    SectionHeader { text: "Gespeicherte Weblinks"; visible: backend.links.length > 0 }
                    Repeater {
                        model: backend.links
                        ListItem {
                            enabled: !page.saving
                            onClicked: {
                                page.selectedId = modelData.id
                                titleField.text = modelData.name
                                address.text = modelData.address
                                page.iconPath = modelData.icon
                                page.selectedImage = ""
                                icons.currentIndex = 0
                                browserChoice.currentIndex = -1
                                for (var i = 0; i < backend.browsers.length; i++) {
                                    if (backend.browsers[i].id === modelData.browser) {
                                        browserChoice.currentIndex = i
                                        break
                                    }
                                }
                                page.message = ""
                            }
                            DetailItem {
                                anchors.verticalCenter: parent.verticalCenter
                                label: modelData.name
                                value: modelData.address
                            }
                        }
                    }
                }
            }
        }
    }
}
