# Built-in imports
import io
import os
import tempfile
import shutil
from datetime import datetime

# Third-party imports
import PIL
from PIL import Image, TiffImagePlugin
from PIL.ExifTags import TAGS

# Local imports


def convert_ifd_rational(obj):
    if isinstance(obj, TiffImagePlugin.IFDRational):
        return float(obj)
    elif isinstance(obj, datetime):
        return obj.isoformat()
    else:
        return obj
