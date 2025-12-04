import os
import struct
import wave
from .exceptions import (
    CorruptedAudioFileError,
    FileFormatError,
    CouldntDecodeError,
    PydubException
)
from .utils import mediainfo_json


def is_valid_audio_file(file_path):
    """
    Check if a file is a valid audio file
    
    Args:
        file_path (str): Path to the file
        
    Returns:
        bool: True if valid, False otherwise
    """
    if not os.path.exists(file_path):
        return False
    
    if not os.path.isfile(file_path):
        return False
    
    try:
        # Try to get media info
        info = mediainfo_json(file_path)
        if info is None:
            return False
        
        # Check if it has audio streams
        if 'streams' not in info:
            return False
        
        has_audio = any(stream.get('codec_type') == 'audio' for stream in info['streams'])
        return has_audio
    except Exception:
        return False


def detect_audio_format(file_path):
    """
    Detect the audio format of a file
    
    Args:
        file_path (str): Path to the file
        
    Returns:
        str: Detected format (e.g., 'wav', 'mp3', 'flac') or None if unknown
    """
    if not os.path.exists(file_path):
        return None
    
    # Check file extension first
    ext = os.path.splitext(file_path)[1].lower()[1:]  # Remove dot
    known_formats = ['wav', 'mp3', 'flac', 'ogg', 'm4a', 'aac', 'wma', 'ape', 'alac']
    if ext in known_formats:
        return ext
    
    # Try to detect by file signature
    try:
        with open(file_path, 'rb') as f:
            header = f.read(12)
            
            # WAV file signature
            if header.startswith(b'RIFF') and b'WAVE' in header:
                return 'wav'
            
            # MP3 file signature (ID3v2)
            if header.startswith(b'ID3'):
                return 'mp3'
            
            # FLAC file signature
            if header.startswith(b'fLaC'):
                return 'flac'
            
            # OGG file signature
            if header.startswith(b'OggS'):
                return 'ogg'
            
            # M4A/AAC file signature
            if header.startswith(b'ftyp'):
                if b'M4A ' in header[8:12] or b'm4a ' in header[8:12]:
                    return 'm4a'
                if b'AAC ' in header[8:12] or b'aac ' in header[8:12]:
                    return 'aac'
            
            # WMA file signature
            if header.startswith(b'3\x00\x00\x00'):
                return 'wma'
            
            # APE file signature
            if header.startswith(b'MAC '):
                return 'ape'
            
            # ALAC file signature
            if header.startswith(b'ftyp') and b'alac' in header[8:12]:
                return 'alac'
                
    except Exception:
        pass
    
    return None


def check_wav_file_integrity(file_path):
    """
    Check integrity of a WAV file
    
    Args:
        file_path (str): Path to the WAV file
        
    Returns:
        tuple: (is_valid, error_message)
    """
    try:
        with wave.open(file_path, 'rb') as wav_file:
            # Check basic properties
            params = wav_file.getparams()
            
            # Check if file has data
            if params.nframes == 0:
                return False, "WAV file has no audio data"
            
            # Check if sample rate is reasonable
            if params.framerate < 8000 or params.framerate > 192000:
                return False, f"Unsupported sample rate: {params.framerate}"
            
            # Check if bit depth is supported
            if params.sampwidth not in [1, 2, 3, 4]:  # 8, 16, 24, 32 bits
                return False, f"Unsupported bit depth: {params.sampwidth * 8} bits"
            
            # Check if channels are reasonable
            if params.nchannels < 1 or params.nchannels > 8:
                return False, f"Unsupported number of channels: {params.nchannels}"
            
            # Try to read some data to verify
            try:
                data = wav_file.readframes(1024)
                if not data:
                    return False, "Cannot read audio data from WAV file"
            except Exception as e:
                return False, f"Error reading WAV data: {e}"
            
            return True, "WAV file is valid"
            
    except wave.Error as e:
        return False, f"Wave error: {e}"
    except Exception as e:
        return False, f"Error checking WAV file: {e}"

def check_mp3_file_integrity(file_path):
    """
    Check integrity of an MP3 file
    
    Args:
        file_path (str): Path to the MP3 file
        
    Returns:
        tuple: (is_valid, error_message)
    """
    try:
        # Check file size
        file_size = os.path.getsize(file_path)
        if file_size < 128:  # Minimum MP3 file size
            return False, "MP3 file is too small"
        
        # Check ID3 tag
        with open(file_path, 'rb') as f:
            header = f.read(10)
            
            # Check for ID3v2 tag
            if header.startswith(b'ID3'):
                # Read tag size
                tag_size = struct.unpack('>I', header[6:10])[0]
                # ID3v2 uses sync-safe integer
                tag_size = ((tag_size >> 21) & 0x7F) | \
                          ((tag_size >> 14) & 0x7F00) | \
                          ((tag_size >> 7) & 0x7F0000) | \
                          (tag_size & 0x7F000000)
                
                # Seek past ID3 tag
                f.seek(tag_size + 10)
            
            # Look for MP3 frames
            frame_found = False
            for _ in range(10):  # Check up to 10 positions
                data = f.read(4)
                if len(data) < 4:
                    break
                
                # Check for MP3 frame header
                sync_word = (data[0] << 8) | data[1]
                if (sync_word & 0xFFE0) == 0xFFE0:  # Valid sync word
                    frame_found = True
                    break
                
                f.seek(-3, os.SEEK_CUR)  # Move back 3 bytes to check next position
            
            if not frame_found:
                return False, "No valid MP3 frames found"
            
            return True, "MP3 file is valid"
            
    except Exception as e:
        return False, f"Error checking MP3 file: {e}"

def check_flac_file_integrity(file_path):
    """
    Check integrity of a FLAC file
    
    Args:
        file_path (str): Path to the FLAC file
        
    Returns:
        tuple: (is_valid, error_message)
    """
    try:
        with open(file_path, 'rb') as f:
            # Check FLAC signature
            header = f.read(4)
            if header != b'fLaC':
                return False, "Not a FLAC file"
            
            # Check for at least one metadata block
            block_found = False
            for _ in range(10):
                block_header = f.read(4)
                if len(block_header) < 4:
                    break
                
                # Check block type
                block_type = block_header[0] & 0x7F
                if block_type == 0:  # STREAMINFO block (required)
                    block_found = True
                    break
                
                # Calculate block size
                block_size = (block_header[1] << 16) | (block_header[2] << 8) | block_header[3]
                f.seek(block_size, os.SEEK_CUR)
            
            if not block_found:
                return False, "No STREAMINFO block found in FLAC file"
            
            return True, "FLAC file is valid"
            
    except Exception as e:
        return False, f"Error checking FLAC file: {e}"

def check_audio_file_integrity(file_path):
    """
    Check integrity of an audio file based on its format
    
    Args:
        file_path (str): Path to the audio file
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not os.path.exists(file_path):
        return False, "File does not exist"
    
    if not os.path.isfile(file_path):
        return False, "Path is not a file"
    
    file_format = detect_audio_format(file_path)
    if not file_format:
        return False, "Unknown audio format"
    
    checkers = {
        'wav': check_wav_file_integrity,
        'mp3': check_mp3_file_integrity,
        'flac': check_flac_file_integrity,
    }
    
    checker = checkers.get(file_format)
    if checker:
        return checker(file_path)
    else:
        # For unsupported formats, just check if it can be read by FFmpeg
        try:
            info = mediainfo_json(file_path)
            if info and 'streams' in info:
                has_audio = any(stream.get('codec_type') == 'audio' for stream in info['streams'])
                if has_audio:
                    return True, f"{file_format.upper()} file is valid"
                else:
                    return False, "No audio streams found"
            else:
                return False, "Cannot read file information"
        except Exception as e:
            return False, f"Error checking file: {e}"

def repair_wav_file(file_path, output_path=None):
    """
    Attempt to repair a corrupted WAV file
    
    Args:
        file_path (str): Path to the corrupted WAV file
        output_path (str): Path to save the repaired file (optional)
        
    Returns:
        str: Path to the repaired file
        
    Raises:
        CorruptedAudioFileError: If repair fails
    """
    if output_path is None:
        output_path = f"{file_path}_repaired.wav"
    
    try:
        # Try to open the corrupted file
        with open(file_path, 'rb') as f:
            data = f.read()
        
        # Check for RIFF header
        if not data.startswith(b'RIFF'):
            # Try to find RIFF header in the file
            riff_pos = data.find(b'RIFF')
            if riff_pos != -1:
                data = data[riff_pos:]
            else:
                raise CorruptedAudioFileError("No RIFF header found in file")
        
        # Check for WAVE format
        if b'WAVE' not in data[:12]:
            raise CorruptedAudioFileError("Not a WAV file")
        
        # Try to read and fix headers
        try:
            with wave.open(output_path, 'wb') as wav_out:
                # Try to get parameters from the corrupted file
                with wave.open(file_path, 'rb') as wav_in:
                    params = wav_in.getparams()
                    wav_out.setparams(params)
                    
                    # Try to read all frames
                    try:
                        frames = wav_in.readframes(params.nframes)
                        wav_out.writeframes(frames)
                        return output_path
                    except Exception:
                        # If reading all frames fails, try to read in chunks
                        chunk_size = 1024 * 1024  # 1MB chunks
                        total_frames = 0
                        
                        while True:
                            try:
                                frames = wav_in.readframes(chunk_size)
                                if not frames:
                                    break
                                wav_out.writeframes(frames)
                                total_frames += len(frames) // params.sampwidth // params.nchannels
                            except Exception:
                                # Skip corrupted chunks
                                continue
                        
                        if total_frames == 0:
                            raise CorruptedAudioFileError("No readable audio data found")
                        
                        return output_path
                        
        except wave.Error as e:
            # If standard wave module fails, try to manually reconstruct headers
            try:
                # Look for fmt chunk
                fmt_pos = data.find(b'fmt ')
                if fmt_pos == -1:
                    raise CorruptedAudioFileError("No fmt chunk found")
                
                # Read fmt chunk
                fmt_size = struct.unpack('<I', data[fmt_pos+4:fmt_pos+8])[0]
                if fmt_size < 16:
                    raise CorruptedAudioFileError("Invalid fmt chunk size")
                
                audio_format = struct.unpack('<H', data[fmt_pos+8:fmt_pos+10])[0]
                channels = struct.unpack('<H', data[fmt_pos+10:fmt_pos+12])[0]
                sample_rate = struct.unpack('<I', data[fmt_pos+12:fmt_pos+16])[0]
                bits_per_sample = struct.unpack('<H', data[fmt_pos+22:fmt_pos+24])[0]
                
                # Look for data chunk
                data_pos = data.find(b'data')
                if data_pos == -1:
                    raise CorruptedAudioFileError("No data chunk found")
                
                # Read data chunk
                data_size = struct.unpack('<I', data[data_pos+4:data_pos+8])[0]
                audio_data = data[data_pos+8:data_pos+8+data_size]
                
                # Create new WAV file
                with wave.open(output_path, 'wb') as wav_out:
                    wav_out.setnchannels(channels)
                    wav_out.setsampwidth(bits_per_sample // 8)
                    wav_out.setframerate(sample_rate)
                    wav_out.writeframes(audio_data)
                    
                return output_path
                
            except Exception as repair_e:
                raise CorruptedAudioFileError(f"Failed to repair WAV file: {repair_e}")
                
    except Exception as e:
        raise CorruptedAudioFileError(f"Error repairing WAV file: {e}")

def repair_audio_file(file_path, output_path=None):
    """
    Attempt to repair a corrupted audio file
    
    Args:
        file_path (str): Path to the corrupted audio file
        output_path (str): Path to save the repaired file (optional)
        
    Returns:
        str: Path to the repaired file
        
    Raises:
        CorruptedAudioFileError: If repair fails
        FileFormatError: If file format is not supported for repair
    """
    file_format = detect_audio_format(file_path)
    if not file_format:
        raise FileFormatError("Unknown audio format")
    
    repairers = {
        'wav': repair_wav_file,
    }
    
    repairer = repairers.get(file_format)
    if repairer:
        return repairer(file_path, output_path)
    else:
        raise FileFormatError(f"Repair not supported for {file_format.upper()} files")

def validate_audio_file(file_path, repair=False, output_path=None):
    """
    Validate an audio file and optionally repair it
    
    Args:
        file_path (str): Path to the audio file
        repair (bool): Whether to attempt repair if validation fails
        output_path (str): Path to save the repaired file (optional)
        
    Returns:
        tuple: (is_valid, message, repaired_path)
    """
    is_valid, message = check_audio_file_integrity(file_path)
    
    if is_valid:
        return True, message, None
    
    if repair:
        try:
            repaired_path = repair_audio_file(file_path, output_path)
            return True, f"File repaired successfully: {message}", repaired_path
        except Exception as e:
            return False, f"Validation failed and repair unsuccessful: {message}, {e}", None
    
    return False, message, None