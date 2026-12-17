"""Import a routed Specctra session into the generated carrier board.
Usage with KiCad Python: import_routes.py path/to/routed.ses
Run on a freshly generated unrouted board, before finish_board.py.
"""
import sys
from pathlib import Path
import pcbnew as p

board_file = Path(__file__).resolve().parent / "ComfyHVAC-carrier.kicad_pcb"
board = p.LoadBoard(str(board_file))
if not p.ImportSpecctraSES(board, str(Path(sys.argv[1]).resolve())):
    raise SystemExit("Specctra session import failed")
p.SaveBoard(str(board_file), board)
