import os
from dotenv import load_dotenv

_central = os.path.expanduser("~/.ai-keys/.env")
if os.path.exists(_central):
    load_dotenv(_central, override=True)
else:
    load_dotenv()
