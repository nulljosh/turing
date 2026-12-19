"""Her small Swift helpers: swift/ocr.swift reads the screen's text, swift/ax.swift lists what can be clicked, swift/pdf.swift
reads a PDF. The Mac download carries them compiled (gui/build.sh); a source checkout runs the scripts with swift."""
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # the checkout, or Samantha.app/Contents/Resources/app
BUILT = os.path.join(HERE, "..", "..", "Helpers")


def mac_helper(name):
    """The start of the command that runs one helper: the app's compiled copy, or swift and the script."""
    built = os.path.normpath(os.path.join(BUILT, name))
    return [built] if os.access(built, os.X_OK) else ["swift", os.path.join(HERE, "swift", name + ".swift")]
