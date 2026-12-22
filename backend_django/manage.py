#!/usr/bin/env python
import os, sys
from pathlib import Path
PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if PROJECT_ROOT not in sys.path: sys.path.insert(0, PROJECT_ROOT)
if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend_django.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)
