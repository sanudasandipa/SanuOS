"""Debian uses PyQt6. Windows previews may also use PySide6 Essentials."""
try:
    from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W
except ModuleNotFoundError as exc:
    if exc.name != "PyQt6":
        raise
    from PySide6 import QtCore as C, QtGui as G, QtWidgets as W
