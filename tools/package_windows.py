# SPDX-FileCopyrightText: 2026 Cyberalien
# SPDX-License-Identifier: GPL-3.0-only
"""Create signed CyInstaller packages; Inno Setup is retired for new releases."""
import sys
from cyinstaller_release import validate_package,main
if __name__=='__main__':main(['package',*sys.argv[1:]])
