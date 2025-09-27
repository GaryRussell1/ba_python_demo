# betting_assistant.py
import os
import clr

DLL_PATH = r"C:\Program Files (x86)\Betting Assistant\BettingAssistantCom.dll"
if not os.path.exists(DLL_PATH):
    raise FileNotFoundError(f"Betting Assistant COM DLL not found at: {DLL_PATH}")

clr.AddReference(DLL_PATH)

# Re-export what you need so other files can import from this module
from BettingAssistantCom.Application import ComClass  # type: ignore

__all__ = ["ComClass"]
