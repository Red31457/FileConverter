#!/usr/bin/env python3
"""
DataConv - multi-format data converter, validator & query CLI
"""

import sys
import os

# add current dir to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dataconv.cli import main

if __name__ == '__main__':
    main()
