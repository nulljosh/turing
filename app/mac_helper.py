"""Her small Swift helpers: gui/helpers/ocr.swift reads the screen's text, gui/helpers/ax.swift lists what can be clicked, gui/helpers/pdf.swift
reads a PDF, gui/helpers/mind.swift asks Apple's own model. The Mac download carries them compiled (gui/build.sh); a source checkout runs the scripts with swift."""
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # the checkout, or Samantha.app/Contents/Resources/app
BUILT = (os.path.join(HERE, "..", "..", "Helpers"), os.path.join(HERE, "gui", "build", "Samantha.app", "Contents", "Helpers"))


def mac_helper(name):
    """The start of the command that runs one helper: a compiled copy (the download's, or one gui/build.sh made here), else
    swift and the script. Compiled is faster, and Xcode 15's swift cannot run the PDF script at all."""
    for folder in BUILT:
        built = os.path.normpath(os.path.join(folder, name))
        if os.access(built, os.X_OK):
            return [built]
    return ["swift", os.path.join(HERE, "gui", "helpers", name + ".swift")]
