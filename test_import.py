import sys, os
print('Python path:', sys.path)
print('Current directory:', os.getcwd())
try:
    import pydub
    print('Successfully imported pydub')
except Exception as e:
    print('Error importing pydub:', e)
    import traceback
    traceback.print_exc()
