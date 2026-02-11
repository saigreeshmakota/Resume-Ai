import subprocess
from moviepy.video.io.VideoFileClip import VideoFileClip
import speech_recognition as sr
import parselmouth
from parselmouth.praat import call
import wave
# import datetime
from datetime import datetime
# timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
def extract_audio_with_ffmpeg(input_video_path, output_audio_path):
    """
    Extracts audio from a video file using FFmpeg and saves it as a WAV file.
    """
    command = [
        "ffmpeg",
        "-i", input_video_path,  # Input video file
        "-vn",                   # Disable video
        "-acodec", "pcm_s16le",  # Set audio codec to PCM (WAV format)
        "-ar", "16000",          # Set audio sample rate to 16kHz
        "-ac", "1",              # Set number of audio channels to 1 (mono)
        output_audio_path        # Output file
    ]
    try:
        subprocess.run(command, check=True)
        print(f"Audio extracted successfully to {output_audio_path}")
    except subprocess.CalledProcessError as e:
        print(f"FFmpeg error: {e}")
        raise


def preprocess_audio(audio_path, output_path):
    """
    Preprocesses audio by resampling to 16kHz and converting to mono.
    """
    with wave.open(audio_path, 'rb') as wav_in:
        params = wav_in.getparams()
        assert params.sampwidth == 2, "Only 16-bit audio supported"
        assert params.nchannels in [1, 2], "Only mono or stereo audio supported"

        # Resample if necessary
        if params.framerate != 16000 or params.nchannels != 1:
            print("Resampling audio to 16kHz mono...")
            import audioop
            frames = wav_in.readframes(params.nframes)
            if params.nchannels == 2:
                frames = audioop.tomono(frames, params.sampwidth, 1, 1)
            frames = audioop.ratecv(frames, params.sampwidth, 1, params.framerate, 16000, None)[0]

            with wave.open(output_path, 'wb') as wav_out:
                wav_out.setnchannels(1)
                wav_out.setsampwidth(2)
                wav_out.setframerate(16000)
                wav_out.writeframes(frames)
            return output_path
    return audio_path


def split_audio(audio_path, chunk_length):
    """
    Splits audio into smaller chunks.
    """
    with wave.open(audio_path, 'rb') as wav:
        frame_rate = wav.getframerate()
        n_frames = wav.getnframes()
        duration = n_frames / frame_rate

        chunk_frames = int(chunk_length * frame_rate)
        chunks = []
        for i in range(0, n_frames, chunk_frames):
            wav.setpos(i)
            frames = wav.readframes(min(chunk_frames, n_frames - i))
            chunk_path = f"{audio_path}chunk{i // chunk_frames}.wav"
            with wave.open(chunk_path, 'wb') as chunk_wav:
                chunk_wav.setparams(wav.getparams())
                chunk_wav.writeframes(frames)
            chunks.append(chunk_path)
    return chunks


def transcribe_large_audio(audio_path):
    recognizer = sr.Recognizer()
    chunks = split_audio(audio_path, 30)  # Split into 30-second chunks
    full_transcript = ""

    for chunk in chunks:
        with sr.AudioFile(chunk) as source:
            audio = recognizer.record(source)
        try:
            text = recognizer.recognize_google(audio)
            full_transcript += text + " "
        except sr.UnknownValueError:
            full_transcript += "[Unintelligible] "
        except sr.RequestError as e:
            full_transcript += f"[Error: {e}] "
    return full_transcript.strip()


def speech_to_text(audio_path):
    """
    Converts speech to text.
    """
    return transcribe_large_audio(audio_path)


def keyword_matching(transcript, keywords):
    """
    Matches keywords in the transcript.
    """
    keyword_count = {keyword: transcript.lower().count(keyword.lower()) for keyword in keywords}
    return keyword_count


def analyze_voice(audio_path):
    """
    Analyzes voice features like pitch, intensity, and confidence score.
    """
    sound = parselmouth.Sound(audio_path)
    pitch = call(sound, "To Pitch", 0.0, 75, 600)
    mean_pitch = call(pitch, "Get mean", 0, 0, "Hertz")
    stdev_pitch = call(pitch, "Get standard deviation", 0, 0, "Hertz")
    intensity = call(sound, "To Intensity", 75, 0.0, True)
    mean_intensity = call(intensity, "Get mean", 0, 0, "energy")

    confidence_score = 100 - (stdev_pitch / mean_pitch) * 100
    print(mean_pitch, stdev_pitch, mean_intensity)
    # return {
    #     # "mean_pitch": mean_pitch,
    #     # "pitch_stdev": stdev_pitch,
    #     # "mean_intensity": mean_intensity,
    #     "confidence_score": confidence_score,
    # }
    
    return confidence_score


def main(video_path):
    """
    Main function to process a video file and extract insights.
    """
    # timestamp = datetime.now().strftime("%Y%m%d")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    wav_audio_path = f"E:/Resume AI/backend/uploads1/converted_audio_{timestamp}.wav"
    processed_audio_path = f"E:/Resume AI/backend/uploads1/processed_audio_{timestamp}.wav"
    keywords = ["teamwork", "leadership", "communication", "biological", "Stanford", "Windows", "doctor"]

    # Step 1: Extract audio directly as WAV
    extract_audio_with_ffmpeg(video_path, wav_audio_path)

    # Step 2: Preprocess audio
    preprocessed_audio = preprocess_audio(wav_audio_path, processed_audio_path)

    # Step 3: Convert audio to text
    transcript = speech_to_text(preprocessed_audio)
    print("Transcript:", transcript)

    # Step 4: Keyword matching
    keyword_counts = keyword_matching(transcript, keywords)
    print("Keyword counts:", keyword_counts)

    # Step 5: Voice analysis
    confidence_metrics = analyze_voice(preprocessed_audio)
    print("Confidence Metrics:", confidence_metrics)
    # print()
    print(confidence_metrics)
    return confidence_metrics
    # return {
    #     # "transcript": transcript,
    #     # "keyword_counts": keyword_counts,
    #     "confidence_metrics": confidence_metrics
    # }

# if __name__=="__main":
#     main(video_path='E:/Resume AI/backend/WIN_20250128_23_18_30_Pro.mp4')