import os
import sys
print("Python path:", sys.path)
print("Current directory:", os.getcwd())

try:
    print("Trying to import pydub...")
    import pydub
    print("Successfully imported pydub")
    print("pydub version:", pydub.__version__ if hasattr(pydub, '__version__') else 'unknown')
except Exception as e:
    print("Error importing pydub:", e)
    import traceback
    traceback.print_exc()

try:
    print("\nTrying to import exceptions...")
    from pydub.exceptions import PydubException, FileFormatError
    print("Successfully imported exceptions")
except Exception as e:
    print("Error importing exceptions:", e)
    import traceback
    traceback.print_exc()

try:
    print("\nTrying to import utils...")
    from pydub.utils import run_ffmpeg_command
    print("Successfully imported utils")
except Exception as e:
    print("Error importing utils:", e)
    import traceback
    traceback.print_exc()

try:
    print("\nTrying to import resource_manager...")
    from pydub.resource_manager import get_resource_pool, MAX_AUDIO_FILE_MEMORY
    print("Successfully imported resource_manager")
    print("MAX_AUDIO_FILE_MEMORY:", MAX_AUDIO_FILE_MEMORY)
except Exception as e:
    print("Error importing resource_manager:", e)
    import traceback
    traceback.print_exc()
