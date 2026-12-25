"""Run in background on a saved native copy. Do not save the test pose."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify import check_saved
check_saved()
