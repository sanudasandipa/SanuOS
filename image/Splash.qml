import QtQuick

Rectangle {
    id: scene
    property int stage: 0
    color: "#071f25"
    Image {
        anchors.fill: parent
        source: "file:///usr/share/wallpapers/SanuOS/Afterglow.png"
        fillMode: Image.PreserveAspectCrop
        opacity: 0.52
    }
    Column {
        anchors.centerIn: parent
        spacing: 15
        Image {
            anchors.horizontalCenter: parent.horizontalCenter
            source: "file:///usr/share/icons/hicolor/scalable/apps/sanuos-home.svg"
            sourceSize.width: 92
            sourceSize.height: 92
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "SanuOS"
            color: "white"
            font.pixelSize: 34
            font.weight: Font.DemiBold
        }
        Rectangle {
            width: 162
            height: 3
            radius: 1.5
            color: "#405b5d"
            Rectangle {
                width: parent.width * Math.min(1, Math.max(1, scene.stage) / 6.0)
                height: parent.height
                radius: 1.5
                color: "#a3ecc9"
                Behavior on width { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
            }
        }
    }
}
