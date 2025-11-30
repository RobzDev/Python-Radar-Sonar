import sys
import serial
import threading
from PyQt5 import QtWidgets, QtCore
import pyqtgraph as pg
import numpy as np

# ------------------------------
# Serial Reader Thread
# ------------------------------
class SerialReader(QtCore.QObject):
    data_received = QtCore.pyqtSignal(int, int)  # angle, distance

    def __init__(self, port="COM3", baud=9600):
        super().__init__()
        self.ser = serial.Serial(port, baud, timeout=1)
        self.running = True
        thread = threading.Thread(target=self.read_data)
        thread.daemon = True
        thread.start()

    def read_data(self):
        buffer = ""
        while self.running:
            char = self.ser.read().decode(errors="ignore")
            if not char:
                continue
            buffer += char

            if char == ".":
                try:
                    buffer = buffer.replace(".", "")
                    angle, dist = buffer.split(",")
                    angle = int(angle)
                    dist = int(dist)
                    self.data_received.emit(angle, dist)
                except:
                    pass
                buffer = ""


# ------------------------------
# Radar Widget
# ------------------------------
class RadarWidget(pg.PlotWidget):
    def __init__(self):
        super().__init__()
        self.setAspectLocked(True)
        self.hideAxis("bottom")
        self.hideAxis("left")

        self.angle = 0
        self.distance = 0

        # Create radar arcs
        self.rings = []
        for r in [100, 200, 300, 400]:
            circle = pg.QtGui.QGraphicsEllipseItem(-r, -r, r * 2, r * 2)
            circle.setPen(pg.mkPen((0, 255, 0), width=2))
            self.addItem(circle)
            self.rings.append(circle)

        # sweep line
        self.sweep = pg.PlotDataItem(pen=pg.mkPen((0, 255, 0), width=3))
        self.addItem(self.sweep)

        # detected object
        self.target = pg.ScatterPlotItem(size=12, brush=pg.mkBrush(255, 0, 0))
        self.addItem(self.target)

    def update_radar(self, angle, dist):
        self.angle = angle
        self.distance = dist

        rad = np.radians(angle)
        sweep_x = np.cos(rad) * 450
        sweep_y = np.sin(rad) * 450

        self.sweep.setData([0, sweep_x], [0, sweep_y])

        if dist < 40:
            px = np.cos(rad) * (dist * 10)
            py = np.sin(rad) * (dist * 10)
            self.target.setData([px], [py])
        else:
            self.target.setData([], [])


# ------------------------------
# Main Window
# ------------------------------
class RadarWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Python Radar GUI")
        self.resize(800, 800)

        self.radar = RadarWidget()

        # labels
        self.lbl_angle = QtWidgets.QLabel("Angle: 0°")
        self.lbl_dist = QtWidgets.QLabel("Distance: 0 cm")

        layout = QtWidgets.QVBoxLayout()
        layout.addWidget(self.radar)
        layout.addWidget(self.lbl_angle)
        layout.addWidget(self.lbl_dist)

        container = QtWidgets.QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        # serial reader
        self.serial = SerialReader("COM3")
        self.serial.data_received.connect(self.update_data)

    def update_data(self, angle, distance):
        self.lbl_angle.setText(f"Angle: {angle}°")
        self.lbl_dist.setText(f"Distance: {distance} cm")
        self.radar.update_radar(angle, distance)


# ------------------------------
# Run App
# ------------------------------
app = QtWidgets.QApplication(sys.argv)
window = RadarWindow()
window.show()
sys.exit(app.exec_())
